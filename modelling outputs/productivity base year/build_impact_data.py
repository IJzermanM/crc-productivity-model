"""Data file for the impact prediction tool (lc-productivity-impact.html).
Per country: base-year inputs (impact_inputs.json, from base_year_2024.py) plus, for 2024-2050,
  pr  population at each 5-year age 15-64 relative to 2024 (UN WPP 2024, both sexes)
  R   per projection model and band (under 50, 50+): change in projected deaths since 2024,
      divided by the population-only change since 2024 = the death-rate trend of the model (1 in 2024, so all models share the base year).
Deaths(sex, age, year, model) = D2024(sex, age) x pr(age, year) x R(model, band of age, year)."""
import json, pandas as pd, pathlib
H = pathlib.Path(__file__).resolve().parent
P = json.load(open(H / "projections_v3.json")); Y = P["meta"]["years"]; YS = list(range(2024, 2051)); ix = [Y.index(y) for y in YS]
I = json.load(open(H / "impact_inputs.json"))
w = pd.read_csv(H / "wpp2024_pop_5yr_1985_2052.csv"); w = w[w.year.between(2024, 2050) & w.age.between(4, 13)]
W = w.set_index(["iso3", "age", "year"])["pop"]
out = {}
for c in P["countries"]:
    iso = c["iso"]; x = dict(I["countries"][iso])
    pr = []
    for code in range(4, 14):
        b = float(W.get((iso, code, 2024), 0)) or 1.0
        pr.append([round(float(W.get((iso, code, y), 0)) / b, 4) for y in YS])
    pb = {b: [c["d"]["pop"]["mort"][b][i] for i in ix] for b in "uo"}
    R = {}
    for k in ("bapc", "nord", "rapc"):
        m0 = {b: c["d"][k]["mort"][b][ix[0]] for b in "uo"}
        R[k] = {b: [round((c["d"][k]["mort"][b][i] / m0[b]) / (pb[b][j] / pb[b][0]), 4) if m0[b] > 0 and pb[b][0] > 0 and pb[b][j] > 0 else 1.0
                    for j, i in enumerate(ix)] for b in "uo"}
    fl = c["flag"]["mort"]
    x.update({"n": c["name"], "t": c["tier"], "r": c["region"], "f": fl["level"], "pr": pr, "R": R})
    out[iso] = x
meta = {"years": YS, "ages": I["ages"], "bands": I["bands"], "hpm": round(I["hours_per_month"], 3), "built": P["meta"]["built"],
        "flags": {"own": "own national death series", "tier": "trend borrowed from countries of the same HDI tier", "none": "no trend data: rates held at 2024"}}
json.dump({"meta": meta, "countries": out}, open(H / "impact_data.json", "w"), separators=(",", ":"))
print(len(out), round(len(open(H / "impact_data.json").read()) / 1e3), "kB")
