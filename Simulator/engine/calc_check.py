#!/usr/bin/env python3
"""Run the model's calc() without the raw data sources, and check it against data/reference_results.json.

simulator_core.py prepares the inputs from the raw data sources (Part 1) and then calculates (Part 2, calc()).
Part 1 needs the project's data sources folder; Part 2 needs only data/sim_inputs.json. This script takes calc()
and its helpers straight out of simulator_core.py (the text between the "the calculation" marker and
'if __name__'), so it runs the same code, not a copy.

Run from the package folder:  python3 engine/calc_check.py
Also writes examples/five_countries_results.csv and examples/germany_2024_by_age.csv.
"""
import json, math, pathlib, csv
HERE = pathlib.Path(__file__).resolve().parents[1]
src = (HERE / "engine" / "simulator_core.py").read_text(encoding="utf-8")
seg = src[src.index("# ---------- the calculation"):src.index('if __name__ == "__main__":')]
S = json.load(open(HERE / "data" / "sim_inputs.json"))
M = S["meta"]
ns = {"math": math, "SEXES": tuple(M["sexes"]), "AGES": M["ages"], "AGES_D": M["ages_deaths"], "US22": M["us22"]}
exec(seg, ns)
calc = ns["calc"]

def opts(key):
    y, r = (int(v) for v in key.split("_")[:2])
    return dict(year=y, ret=r, intd=key.endswith("_intd"), hours="actual" if key.endswith("_hact") else "kong",
                alt_earn=key.endswith("_alt"), horizon="le" if key.endswith("_le") else "ret",
                **({"sites": ("c", "r", "a"), "timing": "kong"} if key.endswith("_kong") else {}))

ref = json.load(open(HERE / "data" / "reference_results.json"))
worst = 0.0; n = 0
for key, per in ref["countries"].items():
    for iso, w in per.items():
        o = calc(S["countries"][iso], **opts(key))
        for k, v in w.items():
            assert math.isfinite(o[k]), (key, iso, k)
            worst = max(worst, abs(o[k] / v - 1) if abs(v) > 1e-9 else abs(o[k] - v)); n += 1
print(f"country results: {n} values compared with reference_results.json (near-zero values absolutely), largest difference {worst:.2e}")
assert worst < 1e-9, "calc() does not reproduce reference_results.json"

# five countries, several settings
ISOS = ["DEU", "USA", "BRA", "IND", "NGA", "CAF"]
SET = {"2024 default (retirement 65)": {}, "2024 retirement 64": {"ret": 64}, "2024 retirement 70": {"ret": 70},
       "2024 life expectancy": {"horizon": "le"}, "2024 international $": {"intd": True},
       "2024 no wage growth": {"growth_on": False}, "2024 discount 0%": {"disc": 0.0},
       "2024 friction 6 months, elasticity 1.0": {"fp_months": 6, "elast": 1.0}, "2022 (Kong comparison)": {"year": 2022}}
with open(HERE / "examples" / "five_countries_results.csv", "w", newline="") as f:
    wr = csv.writer(f); keys = ["deaths", "ypll", "hc_paid", "hc_unpaid", "fc", "deaths_u50", "hc_paid_u50", "hc_unpaid_u50", "fc_u50"]
    wr.writerow(["iso3", "country", "setting"] + keys)
    for iso in ISOS:
        for lab, kw in SET.items():
            o = calc(S["countries"][iso], **kw)
            wr.writerow([iso, S["countries"][iso]["name"], lab] + [round(o[k], 2) for k in keys])

# Germany 2024, default settings, one row per sex and 5-year age group (calc() run on one group at a time)
c = json.loads(json.dumps(S["countries"]["DEU"])); D = c["D"]["2024"]; nA = len(M["ages_deaths"])
with open(HERE / "examples" / "germany_2024_by_age.csv", "w", newline="") as f:
    wr = csv.writer(f)
    wr.writerow(["sex", "age_group", "deaths_all_sites", "employment_rate", "monthly_earnings_usd", "unpaid_share_of_day",
                 "ypll", "hc_paid_usd", "hc_unpaid_usd", "fc_usd", "hc_paid_per_death", "hc_unpaid_per_death", "fc_per_death"])
    for si, s in enumerate(M["sexes"]):
        for ai, a in enumerate(M["ages_deaths"]):
            one = json.loads(json.dumps(c))
            for k in one["D"]["2024"]:
                one["D"]["2024"][k] = [v if j == si * nA + ai else 0.0 for j, v in enumerate(one["D"]["2024"][k])]
            o = calc(one)
            d = sum(D[k][si * nA + ai] for k in D)
            if a >= 65 or d <= 0: continue
            gi = si * 10 + min(60, a) // 5 - 3
            wr.writerow([s, f"{a}-{a+4}", round(d, 2), c["E"]["2024"][gi], c["W5"][gi], c["S"][gi], round(o["ypll"], 1),
                         round(o["hc_paid"]), round(o["hc_unpaid"]), round(o["fc"]),
                         round(o["hc_paid"] / o["deaths"]) if o["deaths"] else "", round(o["hc_unpaid"] / o["deaths"]) if o["deaths"] else "",
                         round(o["fc"] / o["deaths"]) if o["deaths"] else ""])
    t = calc(c); wr.writerow(["Total", "15-64", round(t["deaths"], 1), "", "", "", round(t["ypll"]), round(t["hc_paid"]), round(t["hc_unpaid"]), round(t["fc"]), "", "", ""])
print("wrote examples/five_countries_results.csv and examples/germany_2024_by_age.csv")
