#!/usr/bin/env python3
"""Sensitivity analyses for 2024 (release 1.0 defaults): one parameter at a time over the ranges in DECISIONS.md, plus
scenarios. Runs calc() straight from simulator_core.py on data/sim_inputs.json; writes data/sensitivity_2024.csv.
Run from anywhere:  python3 engine/sensitivity_2024.py
"""
import json, math, copy, pathlib, csv
HERE = pathlib.Path(__file__).resolve().parents[1]
src = (HERE / "engine" / "simulator_core.py").read_text(encoding="utf-8")
S = json.loads((HERE / "data" / "sim_inputs.json").read_text()); M = S["meta"]
ns = {"math": math, "SEXES": tuple(M["sexes"]), "AGES": M["ages"], "AGES_D": M["ages_deaths"], "US22": M["us22"]}
exec(src[src.index("def _grp(x)"):src.index('if __name__ == "__main__":')], ns)
calc = ns["calc"]; NA = len(M["ages_deaths"]); U50 = range(0, 7); A50_64 = range(7, 10)

def world(countries=None, **kw):
    tot = {}
    for iso, c in (countries or S["countries"]).items():
        for k, v in calc(c, 2024, **kw).items(): tot[k] = tot.get(k, 0.0) + v
    tot["hc"] = tot["hc_paid"] + tot["hc_unpaid"]; tot["hc_u50"] = tot["hc_paid_u50"] + tot["hc_unpaid_u50"]
    return tot

def modified(fn):
    out = {}
    for iso, c in S["countries"].items():
        c2 = copy.deepcopy(c); fn(iso, c2); out[iso] = c2
    return out

def scale_list(c, key, f, cap=None):
    c[key] = {y: [min(cap, x * f) if cap else x * f for x in v] for y, v in c[key].items()} if isinstance(c[key], dict) else [x * f for x in c[key]]

def earnings(f_meas, f_imp):
    def fn(iso, c):
        f = f_imp if c["src"]["earnings"].startswith("imputed") else f_meas
        for k in ("W5", "W5_alt"):
            if k in c: c[k] = [x * f for x in c[k]]
    return fn

def u50_share(k):
    def fn(iso, c):
        for y, sites in c["D"].items():
            for s, v in sites.items():
                for si in (0, 1):
                    o = si * NA; t = sum(v[o + i] for i in list(U50) + list(A50_64)); u = sum(v[o + i] for i in U50); r = t - u
                    if t <= 0 or r <= 0: continue
                    for i in U50: v[o + i] *= k
                    f = (t - u * k) / r
                    for i in A50_64: v[o + i] *= f
    return fn

base = world()
def row(name, lo_set, hi_set, lo, hi):
    pct = lambda x, k: round(100 * (x[k] / base[k] - 1), 1) if base[k] else 0.0
    sh = lambda x, a, b: round(100 * x[a] / x[b], 1)
    return [name, lo_set, hi_set, pct(lo, "hc"), pct(hi, "hc"), pct(lo, "fc"), pct(hi, "fc"), pct(lo, "deaths"), pct(hi, "deaths"),
            sh(lo, "deaths_u50", "deaths"), sh(hi, "deaths_u50", "deaths"), sh(lo, "hc_u50", "hc"), sh(hi, "hc_u50", "hc")]

g_up = modified(lambda iso, c: c.__setitem__("g", c["g"] + 0.01))
rows = [
    row("Retirement age", "64", "70", world(ret=64), world(ret=70)),
    row("Discount rate", "0%", "5%", world(disc=0.0), world(disc=0.05)),
    row("Real wage growth", "none", "+1 percentage point", world(growth_on=False), world(g_up)),
    row("Earnings (±10% measured, ±20% imputed)", "lower", "higher", world(modified(earnings(0.9, 0.8))), world(modified(earnings(1.1, 1.2)))),
    row("Deaths, all ages", "−10%", "+10%", world(modified(lambda i, c: [v.__setitem__(s, [x * 0.9 for x in v[s]]) for v in c["D"].values() for s in list(v)])),
        world(modified(lambda i, c: [v.__setitem__(s, [x * 1.1 for x in v[s]]) for v in c["D"].values() for s in list(v)]))),
    row("Unpaid time", "−20%", "+20%", world(modified(lambda i, c: scale_list(c, "S", 0.8))), world(modified(lambda i, c: scale_list(c, "S", 1.2)))),
    row("Employment rates", "−10%", "+10%", world(modified(lambda i, c: (scale_list(c, "E", 0.9, 1), scale_list(c, "E65", 0.9, 1)))),
        world(modified(lambda i, c: (scale_list(c, "E", 1.1, 1), scale_list(c, "E65", 1.1, 1))))),
]
lo_u, hi_u = world(modified(u50_share(0.9))), world(modified(u50_share(1.1)))
rows.append(row("Share of deaths under 50", f"{100*lo_u['deaths_u50']/lo_u['deaths']:.1f}%", f"{100*hi_u['deaths_u50']/hi_u['deaths']:.1f}%", lo_u, hi_u))
rows += [row("Friction period", "1 month", "6 months", world(fp_months=1), world(fp_months=6)),
         row("Elasticity", "0.6", "1.0", world(elast=0.6), world(elast=1.0))]
scen = [("Life expectancy instead of retirement (human capital only)", world(horizon="le")),
        ("International dollars (PPP)", world(intd=True)),
        ("Anus added (C18–C21)", world(sites=("c", "r", "a"))),
        ("Kong's timing (earnings from age + 2, whole years)", world(timing="kong")),
        ("Hours actually worked instead of 160 a month", world(hours="actual")),
        ("China: average of private and non-private earnings", world(alt_earn=True))]
with open(HERE / "data" / "sensitivity_2024.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["parameter", "low_setting", "high_setting", "hc_low_pct", "hc_high_pct", "fc_low_pct", "fc_high_pct", "deaths_low_pct", "deaths_high_pct",
                "deaths_u50_share_low", "deaths_u50_share_high", "hc_u50_share_low", "hc_u50_share_high"])
    w.writerows(rows); w.writerow([]); w.writerow(["scenario", "", "", "hc_pct", "", "fc_pct"])
    for n, x in scen: w.writerow([n, "", "", round(100 * (x["hc"] / base["hc"] - 1), 1), "", round(100 * (x["fc"] / base["fc"] - 1), 1)])
print("base 2024 (release 1.0):", {k: round(base[k] / 1e9, 3) if k.startswith(("hc", "fc")) else round(base[k]) for k in ("deaths", "ypll", "hc", "hc_paid", "hc_unpaid", "fc", "deaths_u50", "hc_u50", "fc_u50")})
for r in rows: print(r)
for n, x in scen: print(n, round(100 * (x["hc"] / base["hc"] - 1), 1), round(100 * (x["fc"] / base["fc"] - 1), 1), round(x["hc"] / 1e9, 2))
