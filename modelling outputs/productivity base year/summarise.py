"""Summary tables (HTML) and validation numbers for the base-year section (lc-productivity-impact.html) and the explainer"""
import json
d = json.load(open("base_year_2024.json")); C = d["countries"]
d0 = json.load(open("base_year_2024_nogrowth.json")); C0 = d0["countries"]
S = ("Male", "Female")
TOT = ' class="tot"'   # kept out of f-strings for Python 3.10
def tot(k, key, rows=None, sexes=S): return sum(r[k].get(f"{key}_{s}", 0) for r in (rows if rows is not None else C.values()) for s in sexes)
US22 = 134.211 / 143.857          # US CPI 2022 / 2024 (World Bank FP.CPI.TOTL): 2024 US$ -> 2022 US$, Kong's price year
# Kong et al. 2025, colorectum, 2022 (Tables S2-S4), main analysis with wage growth, 2022 US$
K = {"deaths": {"Male": 151101, "Female": 105106}, "ypll": {"Male": 1517079, "Female": 1148929},
     "paid": {"Male": 19523e6, "Female": 7742e6}, "unpaid": {"Male": 11124e6, "Female": 11138e6}}
K_PERDEATH = {"Male": 202828, "Female": 179625, "Both": 193309}            # Table S4
K_GROWTH = (305000 + 260000) / (251498 + 217260) - 1                     # all cancers, Table S3 world vs Table S8
def ours(key, sexes=S, rows=None, src=C): return sum(r["kong"].get(f"{key}_{s}", 0) for r in (rows or src.values()) for s in sexes)
V = []   # (label, kong, ours, fmt)
for lab, sx in (("Men", ("Male",)), ("Women", ("Female",)), ("Both sexes", S)):
    kd = sum(K["deaths"][s] for s in sx); od = ours("deaths", sx)
    kp = sum(K["paid"][s] for s in sx) / kd; op = ours("paid", sx) / od * US22
    ku = sum(K["unpaid"][s] for s in sx) / kd; ou = ours("unpaid", sx) / od * US22
    ky = sum(K["ypll"][s] for s in sx) / kd; oy = ours("ypll", sx) / od
    V.append({"group": lab, "ypll": (ky, oy), "paid": (kp, op), "unpaid": (ku, ou), "total": (kp + ku, op + ou)})
og = (ours("paid") + ours("unpaid")) / (ours("paid", src=C0) + ours("unpaid", src=C0)) - 1
shares = {"paid_share": (sum(K["paid"].values()) / (sum(K["paid"].values()) + sum(K["unpaid"].values())), ours("paid") / (ours("paid") + ours("unpaid"))),
          "male_share": ((K["paid"]["Male"] + K["unpaid"]["Male"]) / (sum(K["paid"].values()) + sum(K["unpaid"].values())),
                         (ours("paid", ("Male",)) + ours("unpaid", ("Male",))) / (ours("paid") + ours("unpaid"))),
          "growth_effect": (K_GROWTH, og)}
n = lambda v: f"{v:,.0f}"; bn = lambda v: f"{v/1e9:,.1f} bn"
t1 = ""
for v in V:
    for key, lab, f in (("ypll", "Years of productive life lost per death", lambda x: f"{x:.2f}"), ("paid", "Paid work lost per death (US$)", n),
                        ("unpaid", "Unpaid work lost per death (US$)", n), ("total", "Total per death (US$)", n)):
        k, o = v[key]
        t1 += f"<tr{TOT if key == 'total' else ''}><th>{v['group']}: {lab}</th><td>{f(k)}</td><td><b>{f(o)}</b></td><td>{o/k:.2f}</td></tr>"
for key, lab in (("paid_share", "Paid work as share of total loss"), ("male_share", "Men as share of total loss"), ("growth_effect", "Effect of wage growth on the total")):
    k, o = shares[key]
    t1 += f"<tr><th>{lab}</th><td>{('+' if key=='growth_effect' else '')}{k:.0%}{'*' if key=='growth_effect' else ''}</td><td><b>{('+' if key=='growth_effect' else '')}{o:.0%}</b></td><td>{o/k:.2f}</td></tr>"
# by HDI tier, Commission base year (2024 US$, with wage growth)
TN = {"vhigh": "Very high HDI", "high": "High HDI", "medium": "Medium HDI", "low": "Low HDI"}
t2 = ""
for t in ("vhigh", "high", "medium", "low", None):
    rs = [r for r in C.values() if (t is None or r["tier"] == t)]
    D, P, U, F = (tot("base", k, rs) for k in ("deaths", "paid", "unpaid", "fc"))
    Pu, Fu, Du = (tot("base", k, rs) for k in ("paid_u50", "fc_u50", "deaths_u50"))
    lab = "World" if t is None else TN[t]
    t2 += (f"<tr{TOT if t is None else ''}><th>{lab}</th><td>{n(D)}</td><td>{Du/D:.0%}</td><td>{bn(P)}</td><td>{bn(U)}</td><td>{bn(F)}</td>"
           f"<td>{F/P:.1%}</td><td>{Pu/P:.0%}</td><td>{Fu/F:.0%}</td></tr>")
# totals with our deaths scaled to Kong's 2022 deaths, per sex (2022 US$). Scaling keeps our age pattern and our values per death,
# so any remaining difference comes from the method and its inputs, not from the number of deaths (2022 vs 2024).
def scaled(src, sx):
    o = {k: 0.0 for k in ("deaths", "ypll", "paid", "unpaid")}
    for s in sx:
        f = K["deaths"][s] / ours("deaths", (s,), src=src)
        for k in o: o[k] += ours(k, (s,), src=src) * f * (US22 if k in ("paid", "unpaid") else 1)
    return o
T4 = []
for lab, sx in (("Men", ("Male",)), ("Women", ("Female",)), ("Both sexes", S)):
    kk = {k: sum(K[k][s] for s in sx) for k in K}; kk["total"] = kk["paid"] + kk["unpaid"]
    og, on = scaled(C, sx), scaled(C0, sx)
    for o in (og, on): o["total"] = o["paid"] + o["unpaid"]
    T4.append({"group": lab, "kong": kk, "ours_growth": og, "ours_nogrowth": on,
               "unscaled_deaths": ours("deaths", sx), "scale": kk["deaths"] / ours("deaths", sx)})
t4 = ""
for r in T4:
    k, o, z = r["kong"], r["ours_growth"], r["ours_nogrowth"]
    kn = {x: k[x] / (1 + K_GROWTH) for x in ("paid", "unpaid", "total")}
    for key, lab in (("paid", "paid"), ("unpaid", "unpaid"), ("total", "total")):
        t4 += (f"<tr{TOT if key == 'total' else ''}><th>{r['group']}, {lab}</th><td>{bn(k[key])}</td><td><b>{bn(o[key])}</b></td><td>{o[key]/k[key]:.2f}</td>"
               f"<td>{bn(kn[key])}</td><td><b>{bn(z[key])}</b></td><td>{z[key]/kn[key]:.2f}</td></tr>")
cov = d["meta"]["input_coverage"]
def c(inp):
    v = cov[inp]; own = v.get("own data", 0); return own, sum(x for k, x in v.items() if k != "own data")
t3 = "".join(f"<tr><th>{lab}</th><td>{c(k)[0]}</td><td>{c(k)[1]}</td><td>{src}</td></tr>" for lab, k, src in (
    ("Earnings by sex and age", "earnings", "ILOSTAT, average monthly earnings of employees by sex, age and currency (EAR_EMTA_SEX_AGE_CUR_NB); converted to 2024 US$ with the national GDP deflator and the 2024 exchange rate (World Bank)"),
    ("Employment rate by sex and 5-year age", "employment", "ILOSTAT, employment-to-population ratio by sex and age (EMP_DWAP_SEX_AGE_RT)"),
    ("Unpaid work time by sex and age", "unpaid", "UN SDG Global Database, indicator 5.4.1 (SL_DOM_TSPD), survey data; other countries: UN Women / Pardee estimates for 2023 (Hanna et al. 2023, Annex Tables 2–3) by sex, with the age pattern of the same region and HDI tier"),
    ("Hours actually worked by sex and age", "hours", "ILOSTAT, mean weekly hours actually worked per employed person by sex and age (HOW_TEMP_SEX_AGE_NB); turns monthly earnings into an hourly wage to value unpaid time"),
    ("Real wage growth 2012–2021", "wage_growth", "ILOSTAT mean nominal monthly earnings (EAR_4MTH, EAR_EMTA) deflated by the national consumer price index (World Bank FP.CPI.TOTL); geometric mean per year")))
summ = {"world": {k: tot("base", k) for k in ("deaths", "paid", "unpaid", "fc", "deaths_u50", "paid_u50", "fc_u50")},
        "kong_variant": {k: ours(k) for k in ("deaths", "paid", "unpaid", "fc")}, "V": V, "shares": shares, "us22": US22, "scaled_to_kong": T4}
open("base_section.html", "w").write(json.dumps({"t1": t1, "t2": t2, "t3": t3, "t4": t4, "summary": summ}))
print(json.dumps({"V": V, "shares": shares}, indent=1)); print(t2.replace("</tr>", "</tr>\n"))
print(json.dumps(T4, indent=1)); print(t4.replace("</tr>", "</tr>\n"))
