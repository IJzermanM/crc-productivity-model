#!/usr/bin/env python3
"""Productivity loss from colorectal cancer deaths in the base year 2024: replication of Kong et al. (JNCI 2025)
plus a friction cost estimate.

Method (Kong et al. 2025, main text and supplement)
  - Deaths at ages 15-64, by country, sex and 5-year age group. Productive life ends at 65.
  - Start age = age-group midpoint (lower bound + 2): the person keeps the wage of the age group at death for 3 years,
    then moves through the older age groups (age transitions in wages, employment and unpaid time).
  - Paid loss (human capital): deaths x sum over remaining years of employment rate x annual earnings, discounted 3%.
  - Unpaid loss (opportunity cost): deaths x sum over remaining years of unpaid hours (SDG 5.4.1 share of the day x 24 x 365)
    x hourly earnings of the same sex and age, discounted 3%.
  - US dollars.
Friction cost (Koopmanschap 1995): deaths x employment rate x annual earnings x 3/12 x 0.8 (paid work only).

Two death inputs:
  "kong"   GLOBOCAN 2024 for every country (comparable with Kong, who used GLOBOCAN 2022)
  "base"   Commission base year, colon and rectum (C18-20): projections v3 for 2024 (observed national level where
           available, else GLOBOCAN 2024), split by site, sex and age with the GLOBOCAN 2024 pattern

Every input carries a source flag per country: own data / imputed (region and HDI tier median) / imputed (HDI tier) / imputed (all).
"""
import json, math, sys, os, csv, pathlib, statistics
from collections import defaultdict
import pandas as pd, numpy as np

H = pathlib.Path(__file__).resolve().parent
BASE = 2024; RET = 65; DISC = .03; USE_GROWTH = os.environ.get("WAGE_GROWTH", "1") != "0"; G_LO, G_HI = -.05, .09; FP_MONTHS = 3; ELAST = .8; HOURS_PER_MONTH = 40 * 52 / 12
AGES = list(range(15, 65, 5))                         # 15-19 ... 60-64
SEXES = ("Male", "Female")
glob = {r["iso3"]: r for r in json.load(open(H / "CRC_epi_master_GLOBOCAN2024.json"))}
proj = {c["iso"]: c for c in json.load(open(H / "projections_v3.json"))["countries"]}
Y = json.load(open(H / "projections_v3.json"))["meta"]["years"]; iB = Y.index(BASE)
region = {k: v["region"] for k, v in proj.items()}; tier = {k: v["tier"] for k, v in proj.items()}

# ------------------------------------------------------------------ names -> ISO3
name2iso = {r["country"]: r["iso3"] for r in glob.values()}
name2iso.update({"Bolivia, Plurinational State of": "BOL", "Bosnia and Herzegovina": "BIH", "Congo": "COG",
  "Congo, Democratic Republic of the": "COD", "France": "FRA", "French Guiana": "GUF", "Gambia": "GMB", "Guadeloupe": "GLP",
  "Martinique": "MTQ", "Réunion": "REU", "Netherlands": "NLD", "Occupied Palestinian Territory": "PSE", "Palestine, State of": "PSE",
  "Republic of Korea": "KOR", "United Kingdom of Great Britain and Northern Ireland": "GBR", "Venezuela, Bolivarian Republic of": "VEN",
  "Hong Kong, China": "HKG", "Macau, China": "MAC", "Taiwan, China": "TWN"})
num2iso = {c["numeric"]: c["iso3"] for c in json.load(open(H / "countries.json"))}
ISO = sorted(glob)


def fill(own, keyfun):
    """own: dict iso -> value (any type supporting median per key). Returns (value, flag) per iso using
    region x tier median, then tier median, then all-country median."""
    out = {}
    for iso in ISO:
        if iso in own: out[iso] = (own[iso], "own data"); continue
        for lab, f in (("imputed: median of same region and HDI tier", lambda k: region.get(k) == region.get(iso) and tier.get(k) == tier.get(iso)),
                       ("imputed: median of same HDI tier", lambda k: tier.get(k) == tier.get(iso)),
                       ("imputed: median of all countries", lambda k: True)):
            donors = [own[k] for k in own if f(k)]
            if len(donors) >= 3 or (lab.endswith("all countries") and donors):
                out[iso] = (keyfun(donors), lab); break
    return out


def med_dict(donors):
    keys = set().union(*[d.keys() for d in donors])
    return {k: statistics.median([d[k] for d in donors if k in d and d[k] == d[k]]) for k in keys}


# ------------------------------------------------------------------ earnings (USD per month) by sex and age band
e = pd.read_csv(H / "earnings_sex_age.csv", low_memory=False)
e["iso"] = e.country.map(name2iso); e = e[e.iso.isin(ISO) & (e.year <= BASE + 1)]
BANDS = {"15-24": (15, 24), "25-54": (25, 54), "55-64": (55, 64)}
earn_own, earn_info, sexratio = {}, {}, {}
for iso, x in e.groupby("iso"):
    x = x[(x.currency == "U.S. dollars") & x.age.isin(list(BANDS) + ["15+"])]
    x = x[x.status.fillna("") != "Unreliable"] if (x.status.fillna("") != "Unreliable").any() else x
    if x.empty: continue
    full = x[x.sex.isin(SEXES) & x.age.isin(BANDS)].groupby(["year", "source"]).size()
    full = full[full >= 6]
    if len(full):
        yr, src = max(full.index, key=lambda k: (k[0] <= BASE, k[0], "LFS" in k[1]))
        z = x[(x.year == yr) & (x.source == src)]
        earn_own[iso] = {(s, b): float(z[(z.sex == s) & (z.age == b)].value.iloc[0]) for s in SEXES for b in BANDS}
        earn_info[iso] = {"year": int(yr), "source": src.split(" - ")[0], "sex_age": "by sex and age"}
    else:  # only totals: keep for the sex/age-ratio imputation step
        z = x[x.age.isin(["15+"] + list(BANDS))]
        yr = z.year.max(); z = z[z.year == yr]
        earn_info[iso] = {"year": int(yr), "source": "", "sex_age": "total only", "total": z[z.age == "15+"].value.mean() if (z.age == "15+").any() else z.value.mean()}
# second source: national average earnings of employees (ILOSTAT EAR_4MTH, both sexes, all activities), as Kong did for China
wm = [r for r in json.load(open(H / "ILOSTAT_wages_master.json")) if r["currency"] == "USD" and r["year"] >= 2010]
# Data check (2 Dec 2026): drop values more than 3x above or below the median of the country's own 2010+ series.
# Catches ILOSTAT entry errors such as Belarus 2022 (US$7,091 a month against about US$600 in other years).
_med = {i: statistics.median(r["value"] for r in wm if r["iso3"] == i) for i in {r["iso3"] for r in wm}}
DROPPED = [(r["iso3"], r["year"], r["value"]) for r in wm if not _med[r["iso3"]] / 3 < r["value"] < 3 * _med[r["iso3"]]]
wm = [r for r in wm if _med[r["iso3"]] / 3 < r["value"] < 3 * _med[r["iso3"]]]
for x in DROPPED: print("data check: dropped ILOSTAT EAR_4MTH value", *x)
for r in sorted(wm, key=lambda r: r["year"]):
    iso = r["iso3"]
    if iso in ISO and iso not in earn_own and r["year"] <= BASE + 1:
        earn_info[iso] = {"year": int(r["year"]), "source": "EAR_4MTH", "sex_age": "total only", "total": r["value"]}
# relative pattern (sex x age / overall 15+ total) from complete countries, used for countries with totals only
pattern = {}
for iso, d in earn_own.items():
    tot = e[(e.iso == iso) & (e.currency == "U.S. dollars") & (e.sex == "Total") & (e.age == "15+") & (e.year == earn_info[iso]["year"])].value
    if len(tot): pattern[iso] = {k: v / float(tot.iloc[0]) for k, v in d.items()}
for iso, inf in earn_info.items():
    if iso not in earn_own and inf.get("total"):
        donors = [pattern[k] for k in pattern if region.get(k) == region.get(iso)] or list(pattern.values())
        earn_own[iso] = {k: v * inf["total"] for k, v in med_dict(donors).items()}
        inf["sex_age"] = "total only; sex and age pattern of same region"
# convert to 2024 US$ as Kong did (local currency of the data year -> national GDP deflator to 2024 -> 2024 exchange rate;
# World Bank NY.GDP.DEFL.ZS and PA.NUS.FCRF). Factor = FX(y) x deflator(2024)/deflator(y) / FX(2024), applied to the US$ value of year y.
# Where the deflator or exchange rate is missing (or the factor is implausible), the US CPI (FP.CPI.TOTL) is used instead.
WG = {r["iso3"]: r for r in csv.DictReader(open(H / "wage_growth_and_conversion.csv"))}
for iso in earn_own:
    fct = float(WG[iso]["usd2024_factor"]) if iso in WG else 1.0
    earn_own[iso] = {k: v * fct for k, v in earn_own[iso].items()}
    earn_info[iso]["usd2024_factor"] = fct
earn = fill({k: v for k, v in earn_own.items()}, med_dict)

# real wage growth: geometric mean 2012-2021 (Kong: ILO Global Wage Report 2024-25). Computed from ILOSTAT nominal mean
# monthly earnings in local currency deflated by the national CPI (World Bank FP.CPI.TOTL), endpoints within 2011-2021
# (first year <= 2014, last year >= 2018). Where the series has a break (a year-on-year nominal jump above x1.35 or below
# x0.8), the longest unbroken segment of 4+ years is used. Values outside -5%..+9% a year are not used. Missing values are imputed:
# geometric mean of the same region and HDI tier, then region, then all countries.
g_own = {k: float(r["growth_used"]) for k, r in WG.items() if r["growth_used"]}  # see growth_note in the csv
def gmean(v): return math.exp(statistics.mean(math.log(1 + x) for x in v)) - 1
growth = {}
for iso in ISO:
    if iso in g_own: growth[iso] = (g_own[iso], "own data"); continue
    for lab, f in (("imputed: geometric mean of same region and HDI tier", lambda k: region.get(k) == region.get(iso) and tier.get(k) == tier.get(iso)),
                   ("imputed: geometric mean of same region", lambda k: region.get(k) == region.get(iso)),
                   ("imputed: geometric mean of all countries", lambda k: True)):
        donors = [g_own[k] for k in g_own if f(k)]
        if len(donors) >= 3 or lab.endswith("all countries"):
            growth[iso] = (gmean(donors), lab); break
if not USE_GROWTH: growth = {k: (0.0, "no wage growth (scenario)") for k in growth}

# ------------------------------------------------------------------ employment-to-population ratio by sex and 5-year age
m = pd.read_csv(H / "employment_sex_age5.csv", low_memory=False); m["iso"] = m.country.map(name2iso)
m = m[m.iso.isin(ISO) & (m.year <= BASE) & m.sex.isin(SEXES)]
emp_own, emp_info = {}, {}
for iso, x in m[m.year >= 2010].groupby("iso"):
    yr = x.year.max(); z = x[x.year == yr]
    src = sorted(z.source.unique(), key=lambda s: "LFS" not in s)[0]; z = z[z.source == src]
    d = {}
    for s in SEXES:
        for a in AGES:
            v = z[(z.sex == s) & (z.age == f"{a}-{a+4}")].value
            v = v.dropna()
            if len(v): d[(s, a)] = float(v.iloc[0]) / 100
    if len(d) == 20: emp_own[iso] = d; emp_info[iso] = {"year": int(yr), "source": src.split(" - ")[0]}
emp = fill(emp_own, med_dict)
# employment at 65+ (used only for the retirement-at-70 scenario of the impact tool, for ages 65-69)
e65_own = {}
for iso, x in m[m.year >= 2010].groupby("iso"):
    z = x[x.age == "65+"].dropna(subset=["value"])
    if z.empty: continue
    z = z[z.year == z.year.max()]; z = z.sort_values("source", key=lambda c: ~c.str.contains("LFS"))
    d = {s: float(z[z.sex == s].value.iloc[0]) / 100 for s in SEXES if (z.sex == s).any()}
    if len(d) == 2: e65_own[iso] = d
e65 = fill(e65_own, med_dict)

# ------------------------------------------------------------------ unpaid time (share of the day) by sex and age
u = pd.read_csv(H / "unpaid_time_sdg541.csv"); u["iso"] = u.GeoAreaCode.map(num2iso); u = u[u.iso.isin(ISO)]
SPEC = {15: ["15-24", "15-19", "15-29"], 20: ["15-24", "20-24", "15-29", "20-74", "20-64"], 25: ["25-44", "25-34", "25-59"], 30: ["25-44", "25-34", "25-59"],
        35: ["25-44", "35-44", "25-59"], 40: ["25-44", "35-44", "25-59"], 45: ["45-54", "45-64", "25-59"], 50: ["45-54", "45-64", "25-59"],
        55: ["55-64", "45-64", "25-59"], 60: ["55-64", "45-64", "60+"]}
BROAD = ["15+", "15-64", "20-74", "20-64", "16+", "14+", "12+", "10+", "6+", "5+", "3+"]
un_own, un_info = {}, {}
for iso, x in u.groupby("iso"):
    yr = x.TimePeriod.max(); z = x[x.TimePeriod == yr]; d = {}; detail = True
    for s in SEXES:
        zs = z[z.Sex == s.upper()]
        for a in AGES:
            v = next((zs[zs.Age == g].Value.iloc[0] for g in SPEC[a] if (zs.Age == g).any()), None)
            if v is None:
                v = next((zs[zs.Age == g].Value.iloc[0] for g in BROAD if (zs.Age == g).any()), None); detail = False
            if v is not None: d[(s, a)] = float(v) / 100
    if len(d) == 20: un_own[iso] = d; un_info[iso] = {"year": int(yr), "ages": "by age group" if detail else "one age range for all ages"}
# Countries without survey data take the median of the same region and HDI tier (fill). Tested alternative (4 Nov 2026):
# predicting the level from log GDP per capita (World Bank NY.GDP.PCAP.CD) and region explains little of the variation
# (R2 0.06 for women, 0.44 for men) and changed the world total by less than 0.5%, so the median is kept.
import numpy as np
unp = fill(un_own, med_dict)
# Countries without survey data: level by sex from the UN Women / Pardee International Futures estimates for 2023 (Hanna et al.
# 2023, Annex Tables 2-3; the source Kong used for these countries), with the median age pattern of the same region and HDI
# tier. The 8 territories not in that table keep the median (as Kong used a regional average for them).
UNW = {}
_n2i = json.load(open(H / "unw" / "name2iso.json"))
for r in csv.DictReader(open(H / "unpaid_unwomen_2023.csv")):
    UNW.setdefault(_n2i[r["country"]], {})[r["sex"]] = float(r["pct_2023"]) / 100
UNPAID_ALL_UNW = os.environ.get("UNPAID_ALL_UNW", "0") == "1"      # sensitivity: UN Women level for all countries
_lvl_own = {i: {s: statistics.mean(d[(s, a)] for a in AGES) for s in SEXES} for i, d in un_own.items()}
_shape = fill({i: {k: v / _lvl_own[i][k[0]] for k, v in d.items()} for i, d in un_own.items()}, med_dict)
for iso in ISO:
    if iso not in UNW or (iso in un_own and not UNPAID_ALL_UNW): continue
    shp = {k: v / _lvl_own[iso][k[0]] for k, v in un_own[iso].items()} if iso in un_own else _shape[iso][0]
    unp[iso] = ({(s, a): UNW[iso][s] * shp[(s, a)] for s in SEXES for a in AGES},
                "UN Women estimate 2023 (level by sex), age pattern " + ("own survey" if iso in un_own else "of same region and HDI tier"))
GDP = {r.iso3: r.gdp_pc_usd for r in pd.read_csv(H / "gdp_per_capita_wb.csv").itertuples()}
_ok = [i for i in un_own if i in GDP]; REGS = sorted(set(region[i] for i in ISO))
_lvl = {i: {s: statistics.mean(un_own[i][(s, a)] for a in AGES) for s in SEXES} for i in _ok}
for s in SEXES:
    A = np.array([[1.0, math.log(GDP[i])] + [1.0 if region[i] == r else 0.0 for r in REGS[1:]] for i in _ok]); y = np.array([math.log(_lvl[i][s]) for i in _ok])
    bb = np.linalg.lstsq(A, y, rcond=None)[0]; print(f"unpaid-time check, {s}: R2 of log GDP per capita + region = {1 - (y - A @ bb).var() / y.var():.2f}")

# ------------------------------------------------------------------ hours actually worked per week by sex and age band
# ILOSTAT HOW_TEMP_SEX_AGE_NB: mean weekly hours actually worked per employed person. Used to turn monthly earnings into an
# hourly wage for valuing unpaid time (previously a fixed 40-hour week). Latest year 2010-2025 with sex x age bands; else the
# national 15+ value by sex with the regional age pattern; else the median of the same region and HDI tier.
hh = pd.read_csv(H / "hours_sex_age.csv"); hh["iso"] = hh.country.map(name2iso); hh = hh[hh.iso.isin(ISO)]
# Data check (2 Dec 2026): weekly hours below 10 are entry errors (e.g. Belarus 2025: 3.9 instead of about 39).
for r in hh[hh.hours < 10].drop_duplicates(["country", "year"]).itertuples(): print("data check: dropped ILOSTAT hours", r.country, r.year)
hh = hh[hh.hours >= 10]
hrs_own, hrs_tot = {}, {}
for iso, x in hh.groupby("iso"):
    z = x[x.sex.isin(SEXES) & x.age.isin(list(BANDS))]
    if not z.empty:
        z = z[z.year == z.year.max()].sort_values("source", key=lambda c: ~c.str.contains("LFS"))
        dd = {(r.sex, r.age): r.hours for r in z.drop_duplicates(["sex", "age"]).itertuples()}
        if len(dd) == 6: hrs_own[iso] = dd; continue
    t = x[x.sex.isin(SEXES) & (x.age == "15+")]
    if not t.empty:
        t = t[t.year == t.year.max()].drop_duplicates("sex")
        if len(t) == 2: hrs_tot[iso] = {r.sex: r.hours for r in t.itertuples()}
for iso, tt in hrs_tot.items():
    dn = [k for k in hrs_own if region.get(k) == region.get(iso)] or list(hrs_own)
    pat = {(s, b): statistics.median(hrs_own[k][(s, b)] / statistics.mean(hrs_own[k][(s, bb)] for bb in BANDS) for k in dn) for s in SEXES for b in BANDS}
    hrs_own[iso] = {(s, b): tt[s] * pat[(s, b)] for s in SEXES for b in BANDS}
hrs_flag = {i: "own data" for i in hrs_own}
hrs = fill(hrs_own, med_dict)

# ------------------------------------------------------------------ deaths 2024 by sex and 5-year age
w = pd.read_csv(H / "wpp2024_pop_5yr_1985_2052.csv"); w = w[w.year == BASE]
pop = {(i, a): p for i, a, p in zip(w.iso3, w.age, w["pop"])}          # age code 1 = 0-4 ... 18 = 85+
PROF = {"vhigh": None}
prof = json.load(open(H / "who_age_profile.json"))
ws = pd.read_csv(H / "who_deaths_sex_age.csv")
ws_c = ws.groupby(["iso3", "age", "sex"]).deaths.sum().unstack("sex").fillna(0)


def male_share(iso, a):
    lab = f"{a}-{a+4}"
    if iso in ws_c.index.get_level_values(0) and ws_c.loc[iso].sum().sum() >= 500:
        r = ws_c.loc[(iso, lab)] if (iso, lab) in ws_c.index else None
        if r is not None and r.sum() >= 20: return float(r["Male"] / r.sum()), "WHO deaths by sex, own country"
    pool = ws_c[ws_c.index.get_level_values(0).map(lambda k: tier.get(k) == tier.get(iso))]
    if len(pool) == 0: pool = ws_c
    r = pool.xs(lab, level="age").sum()
    return float(r["Male"] / r.sum()), "WHO deaths by sex, HDI-tier pool"


AGP = prof["age_groups"] if prof else None


# GLOBOCAN 2024 cases and deaths by country, site (colon C18, rectum C19-20, anus C21), sex and 5-year age, all ages
# (IARC, provided by H. Sung, November 2026). Colon + rectum + anus equals GLOBOCAN "colorectum" exactly.
SITES_ALL = ("Colon", "Rectum", "Anus")
# Commission base year sites: SITES environment variable, e.g. SITES=colon,rectum,anus (default colon,rectum; see cancer_config.py).
# The Kong comparison always uses all three (GLOBOCAN "colorectum", C18-21).
sys.path.insert(0, str(H.parent)); from cancer_config import parse_sites
SITES_CRC = tuple(s.capitalize() for s in parse_sites(os.environ.get("SITES", "")))
SITE_TAG = "" if SITES_CRC == ("Colon", "Rectum") else "_sites-" + "-".join(s.lower() for s in SITES_CRC)
HY = {}
for r in pd.read_csv(H / "GLOBOCAN2024_CRC_age_specific_by_site.csv", encoding="utf-8-sig").itertuples():
    if r.sex == "Both sexes": continue
    HY[(r.iso3, r.site, {"Males": "Male", "Females": "Female"}[r.sex], int(r.age_group.split("-")[0].rstrip("+")))] = (r.cases, r.deaths)
GCO = {(i, s, a): sum(HY[(i, st, s, a)][1] for st in SITES_ALL) for (i, st, s, a) in HY if st == "Colon"}


def split_deaths(iso, du, do, sites=SITES_ALL):
    """band counts (under 50, 50+; colorectum C18-21) -> deaths by (sex, 5-year age), ages 15-64, for the chosen sites.
    GLOBOCAN 2024 deaths by site, sex and 5-year age, scaled by the ratio of the band totals to GLOBOCAN's C18-21 totals
    (so national observed levels carry over); if missing, the WHO age and sex pattern."""
    if (iso, "Male", 15) in GCO:
        g = glob[iso]; gu, go = g["mortality_u50"] or 0, g["mortality_50p"] or 0
        fu = du / gu if gu else 1.0; fo = do / go if go else 1.0
        return ({(s, a): sum(HY[(iso, st, s, a)][1] for st in sites) * (fu if a < 50 else fo) for s in SEXES for a in AGES},
                ["GLOBOCAN 2024 deaths by site, sex and 5-year age (IARC)"])
    return _split_deaths_who(iso, du, do)


def _split_deaths_who(iso, du, do):
    """band counts (under 50, 50+) -> deaths by (sex, 5-year age) for ages 15-64"""
    t = {"low": "medium"}.get(tier.get(iso), tier.get(iso))
    pr = prof["profiles"].get(t or "all", prof["profiles"]["all"])["rate_per_100k"]
    def r(a):  # rate weight for 5-year group starting at age a
        if a < 25: return pr["0-24"]
        return pr["85+"] if a >= 85 else pr[f"{a}-{a+4}"]
    code = lambda a: a // 5 + 1
    wu = {a: r(a) * pop.get((iso, code(a)), 0) for a in range(0, 50, 5)}
    wo = {a: r(a) * pop.get((iso, code(a) if a < 85 else 18), 0) for a in range(50, 90, 5)}
    su, so = sum(wu.values()) or 1, sum(wo.values()) or 1
    out, flags = {}, set()
    for a in AGES:
        d = du * wu[a] / su if a < 50 else do * wo[a] / so
        ms, fl = male_share(iso, a); flags.add(fl)
        out[("Male", a)] = d * ms; out[("Female", a)] = d * (1 - ms)
    return out, sorted(flags)


# ------------------------------------------------------------------ calculation
def group(x): return min(60, (x // 5) * 5)
def band(a): return "15-24" if a < 25 else ("25-54" if a < 55 else "55-64")


results = {}
for iso in ISO:
    g = glob[iso]; p = proj[iso]
    deaths_in = {"kong": (g["mortality_u50"] or 0, g["mortality_50p"] or 0),
                 "base": (p["d"]["pop"]["mort"]["u"][iB], p["d"]["pop"]["mort"]["o"][iB])}
    E, fe = earn[iso]; R, fr = emp[iso]; S, fs = unp[iso]; WGR, fg = growth[iso]; HR, fh = hrs[iso]
    res = {"name": g["country"], "region": region[iso], "tier": tier[iso],
           "inputs": {"earnings": fe if fe != "own data" else f"own data ({earn_info[iso]['year']}, {earn_info[iso]['sex_age']})",
                      "employment": fr if fr != "own data" else f"own data ({emp_info[iso]['year']})",
                      "unpaid": fs if fs != "own data" else f"own data ({un_info[iso]['year']}, {un_info[iso]['ages']})",
                      "wage_growth": f"{fg} ({WGR:+.2%} a year)",
                      "hours": fh if fh != "own data" else "own data"}}
    for k, (du, do) in deaths_in.items():
        # Kong comparison: colorectum as in GLOBOCAN and Kong (C18-21); Commission base year: colon and rectum (C18-20)
        D, dflags = split_deaths(iso, du, do, SITES_ALL if k == "kong" else SITES_CRC)
        tot = defaultdict(float)
        for s in SEXES:
            for a in AGES:
                d = D[(s, a)]
                if d <= 0: continue
                x0 = a + 2; paid = unpaid = 0.0
                for t, x in enumerate(range(x0, RET)):
                    f = ((1 + WGR) / (1 + DISC)) ** t; gx = group(x)
                    wm = E[(s, band(gx))]
                    paid += R[(s, gx)] * wm * 12 * f
                    unpaid += S[(s, gx)] * 24 * 365 * (wm / (HR[(s, band(gx))] * 52 / 12)) * f
                fc = R[(s, a)] * E[(s, band(a))] * 12 * FP_MONTHS / 12 * ELAST
                tot[f"deaths_{s}"] += d; tot[f"ypll_{s}"] += d * (RET - (a + 2.5))
                tot[f"paid_{s}"] += d * paid; tot[f"unpaid_{s}"] += d * unpaid; tot[f"fc_{s}"] += d * fc
                tot[f"deaths_u50_{s}"] += d if a < 50 else 0
                tot[f"paid_u50_{s}"] += d * paid if a < 50 else 0; tot[f"fc_u50_{s}"] += d * fc if a < 50 else 0
        res[k] = {kk: round(v, 1) for kk, v in tot.items()}
        res["deaths_split"] = dflags
    results[iso] = res

# ------------------------------------------------------------------ summary and comparison with Kong (CRC, 2022)
KONG = {"deaths": (151101, 105106), "ypll": (1517079, 1148929), "paid": (19523e6, 7742e6), "unpaid": (11124e6, 11138e6)}
def total(k, key, sexes=SEXES): return sum(r[k].get(f"{key}_{s}", 0) for r in results.values() for s in sexes)
comp = {}
for key in ("deaths", "ypll", "paid", "unpaid"):
    comp[key] = {"kong_m": KONG[key][0], "kong_f": KONG[key][1], "ours_m": total("kong", key, ("Male",)), "ours_f": total("kong", key, ("Female",))}
comp["fc"] = {"ours_m": total("kong", "fc", ("Male",)), "ours_f": total("kong", "fc", ("Female",))}
cov = {inp: {} for inp in ("earnings", "employment", "unpaid", "wage_growth", "hours")}
for r in results.values():
    for inp, v in r["inputs"].items():
        lab = "own data" if v.startswith("own data") else v.split(" (")[0]
        cov[inp][lab] = cov[inp].get(lab, 0) + 1
meta = {"base_year": BASE, "sites_base": [x.lower() for x in SITES_CRC], "sites_kong": [x.lower() for x in SITES_ALL], "retirement_age": RET, "discount": DISC, "wage_growth": "country real wage growth 2012-2021 (geometric mean)" if USE_GROWTH else 0.0, "friction_months": FP_MONTHS,
        "elasticity": ELAST, "hours_per_month": round(HOURS_PER_MONTH, 2), "currency": "2024 US$ (national GDP deflator and 2024 exchange rate, World Bank)",
        "comparison_kong": comp, "input_coverage": cov}
json.dump({"meta": meta, "countries": results}, open(H / (("base_year_2024" if USE_GROWTH else "base_year_2024_nogrowth") + SITE_TAG + ".json"), "w"), indent=0)
print(json.dumps(comp, indent=1)); print(json.dumps(cov, indent=1))
for k in ("kong", "base"):
    P, U, F, Dd = (total(k, x) for x in ("paid", "unpaid", "fc", "deaths"))
    print(k, f"deaths 15-64 {Dd:,.0f} | HC paid {P/1e9:.1f} bn, unpaid {U/1e9:.1f} bn, total {(P+U)/1e9:.1f} bn, per death {(P+U)/Dd:,.0f} | FC paid {F/1e9:.2f} bn ({F/P:.1%} of HC paid)")


# ------------------------------------------------------------------ inputs per country for the impact prediction tool
if USE_GROWTH and not SITE_TAG:
    inp = {}
    for iso in ISO:
        g = glob[iso]; p = proj[iso]
        DS = {st: split_deaths(iso, p["d"]["pop"]["mort"]["u"][iB], p["d"]["pop"]["mort"]["o"][iB], (st,))[0] for st in SITES_ALL}
        D = {k: sum(DS[st][k] for st in SITES_ALL) for k in DS["Colon"]}
        E, _ = earn[iso]; R, _ = emp[iso]; S, _ = unp[iso]
        inp[iso] = {"D": [round(D[(s, a)], 2) for s in SEXES for a in AGES],
                    "DS": {st[0].lower(): [round(DS[st][(s, a)], 2) for s in SEXES for a in AGES] for st in SITES_ALL},
                    "E": [round(R[(s, a)], 4) for s in SEXES for a in AGES],
                    "W": [round(E[(s, b)], 1) for s in SEXES for b in BANDS],
                    "S": [round(S[(s, a)], 4) for s in SEXES for a in AGES],
                    "H": [round(hrs[iso][0][(s, b)], 2) for s in SEXES for b in BANDS],
                    "E65": [round(e65[iso][0][s], 4) for s in SEXES],
                    "g": round(growth[iso][0], 4), "gsrc": growth[iso][1].split(":")[0],
                    "src": {k: ("own" if v.startswith("own") else "imputed") for k, v in results[iso]["inputs"].items()}}
    json.dump({"ages": AGES, "sexes": SEXES, "bands": list(BANDS), "hours_per_month": HOURS_PER_MONTH, "countries": inp},
              open(H / "impact_inputs.json", "w"), separators=(",", ":"))
