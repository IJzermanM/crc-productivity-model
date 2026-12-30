"""Site shares within colorectal cancer (colon C18, rectum C19-20, anus C21), by country, measure and age band.

Source: GLOBOCAN 2024 cases and deaths by country, site, sex and 5-year age group (IARC, provided by H. Sung,
November 2026): data sources/epidemiological data/2024 IARC data from Hyuna/CRC_age_specific_GLOBOCAN2024.csv.

  inc   share of new cases            (cases, both sexes)
  mort  share of deaths               (deaths, both sexes)
  prev  share of 5-year prevalence    approximation: cases x (1 - deaths/cases), the same mortality-to-incidence
                                      idea the projections use for survival; GLOBOCAN prevalence by site is not available
Bands: u = ages 0-49, o = 50+.
The shares are held constant over 2010-2050 (the site mix of 2024), so selecting sites scales each country's
projection without changing its trend. Countries with no cases in a band take the median share of their HDI tier.

Output: site_shares_GLOBOCAN2024.json  {meta, countries: {iso3: {inc|mort|prev: {u|o: [colon, rectum, anus]}}}}
"""
import json, pathlib, statistics
import pandas as pd
from cancer_config import GROUPS

H = pathlib.Path(__file__).resolve().parent
EPI = H.parent / "data sources" / "epidemiological data"
SITES = GROUPS["colorectum"]["sites"]                       # colon, rectum, anus
LAB = {"Colon": "colon", "Rectum": "rectum", "Anus": "anus"}

g = pd.read_csv(EPI / "2024 IARC data from Hyuna" / "CRC_age_specific_GLOBOCAN2024.csv", encoding="utf-8-sig")
g = g[g.sex != "Both sexes"].copy()
g["band"] = g.age_group.str.split("-").str[0].str.rstrip("+").astype(int).map(lambda a: "u" if a < 50 else "o")
g["site"] = g.site.map(LAB)
t = g.groupby(["iso3", "band", "site"])[["cases", "deaths"]].sum()
tier = {r["iso3"]: r["income_tier"] for r in json.load(open(EPI / "CRC_epi_master_GLOBOCAN2024.json"))}


def shares(iso, band):
    out = {}
    for m in ("inc", "mort", "prev"):
        v = []
        for s in SITES:
            c, d = (t.loc[(iso, band, s)] if (iso, band, s) in t.index else (0.0, 0.0))
            v.append(c if m == "inc" else d if m == "mort" else c * max(0.05, 1 - (d / c if c else 1)))
        tot = sum(v)
        out[m] = [round(x / tot, 5) for x in v] if tot > 0 else None
    return out


res = {iso: {b: shares(iso, b) for b in "uo"} for iso in sorted(g.iso3.unique())}
filled = []
for iso, r in res.items():
    for b in "uo":
        for m in ("inc", "mort", "prev"):
            if r[b][m] is None:
                pool = [x[b][m] for k, x in res.items() if x[b][m] and tier.get(k) == tier.get(iso)] or [x[b][m] for x in res.values() if x[b][m]]
                med = [statistics.median(p[i] for p in pool) for i in range(3)]
                r[b][m] = [round(x / sum(med), 5) for x in med]; filled.append(f"{iso} {m} {b}")
out = {iso: {m: {b: r[b][m] for b in "uo"} for m in ("inc", "mort", "prev")} for iso, r in res.items()}
W = g.groupby(["band", "site"])[["cases", "deaths"]].sum()
world = {b: {s: {"cases": round(float(W.loc[(b, s)].cases) / float(W.loc[b].cases.sum()), 4),
                 "deaths": round(float(W.loc[(b, s)].deaths) / float(W.loc[b].deaths.sum()), 4)} for s in SITES} for b in "uo"}
meta = {"sites": SITES, "bands": {"u": "0-49", "o": "50+"}, "source": "GLOBOCAN 2024 by site, sex and 5-year age (IARC, H. Sung, Nov 2026)",
        "prev": "cases x (1 - deaths/cases), floor 0.05", "constant_over_time": True, "filled_with_tier_median": filled, "world": world}
json.dump({"meta": meta, "countries": out}, open(H / "site_shares_GLOBOCAN2024.json", "w"), indent=0)
print(len(out), "countries; filled:", filled); print(json.dumps(world, indent=1))
