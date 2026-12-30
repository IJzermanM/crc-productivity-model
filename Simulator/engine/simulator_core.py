#!/usr/bin/env python3
"""Simulator core: productivity loss from colorectal cancer deaths in one year (2022 or 2024), by the human capital
method (paid and unpaid work) and the friction cost method (paid work only), with a retirement age from 64 to 70.

Run:  python simulator_core.py
Writes, in ../data/:
  sim_inputs.json, sim_inputs.js   the compact per-country inputs the page (lc-productivity-impact.html) computes from
  reference_results.json           results of calc() for every retirement age 64-70 and both years, to test the page

Part 1 (input preparation) is copied from modelling outputs/productivity base year/base_year_2024.py (version of
2 Dec 2026) with only the file locations changed, so earnings, employment, unpaid time, hours and wage growth are
prepared exactly as in the Kong replication. Part 2 is new.

Method (Kong et al., JNCI 2025, extended)
  - Deaths by country, sex and 5-year age (GLOBOCAN), ages 15-69, by site: colon (C18), rectum (C19-20), anus (C21).
  - A death in a 5-year group fully below the retirement age starts at the group's lower bound + 2 and loses every year
    up to the retirement age (Kong's convention). In the group that contains the retirement age (retirement 64, or
    66-69), deaths are spread evenly over its single years of age and only those below the retirement age count,
    each starting at its own age. Retirement at 65 or 70 therefore uses Kong's convention unchanged.
  - Paid work: employment rate x annual earnings per remaining year; unpaid work: unpaid share of the day x 24 x 365 x
    hourly earnings (monthly earnings / 160 hours, as Kong; hours="actual" uses hours actually worked x 52/12). Both
    discounted (default 3%), with real wage growth. Since 28 Dec 2026, as Kong: ILO modelled employment, earnings by 5-year
    age scaled with ILOSTAT 10-year bands, GDP-based earnings for countries without data (see "Kong-comparable choices").
  - Ages 65-69: employment rate of ages 65+ (ILOSTAT has no 65-69 group), earnings and hours of ages 55-64, unpaid
    time of ages 60-64.
  - Friction cost (Koopmanschap 1995): deaths before retirement x employment rate x annual earnings x friction
    period / 12 x 0.8; paid work only.
  - 2024: GLOBOCAN 2024 deaths, 2024 US$. 2022 (Kong's year): GLOBOCAN 2022 deaths if a file is present (see
    find_globocan2022), else GLOBOCAN 2024 deaths scaled to Kong's 2022 totals at ages 15-64 by sex; 2022 US$
    (US CPI 2022/2024).
"""
import pathlib, os, sys, glob as _glob
ROOT = pathlib.Path(__file__).resolve().parents[2]          # the project folder
_PB = ROOT / "modelling outputs" / "productivity base year"
_LOC = {
    "CRC_epi_master_GLOBOCAN2024.json": ROOT / "data sources/epidemiological data/CRC_epi_master_GLOBOCAN2024.json",
    "GLOBOCAN2024_CRC_age_specific_by_site.csv": ROOT / "data sources/epidemiological data/2024 IARC data from Hyuna/CRC_age_specific_GLOBOCAN2024.csv",
    "ILOSTAT_wages_master.json": ROOT / "data sources/wage data/ILOSTAT_wages_master.json",
    "countries.json": ROOT / "data sources/wage data/countries.json",
    "gdp_per_capita_wb.csv": ROOT / "data sources/gdp_per_capita_wb.csv",
    "projections_v3.json": ROOT / "modelling outputs/projections v3/projections_v3.json",
    "who_age_profile.json": ROOT / "modelling outputs/projections v1/who_age_profile.json",
    "wpp2024_pop_5yr_1985_2052.csv": ROOT / "modelling outputs/projections v1/wpp2024_pop_5yr_1985_2052.csv",
}
def P(name):
    """Where an input file sits in the project (default: modelling outputs/productivity base year/)."""
    return _LOC.get(name, _PB / name)

# =============================== Part 1: input preparation (from base_year_2024.py) ===============================

import json, math, sys, os, csv, pathlib, statistics
from collections import defaultdict
import pandas as pd, numpy as np

H = ROOT / "modelling outputs" / "productivity base year"
BASE = 2024; RET = 65; DISC = .03; USE_GROWTH = os.environ.get("WAGE_GROWTH", "1") != "0"; G_LO, G_HI = -.05, .09; FP_MONTHS = 3; ELAST = .8; HOURS_PER_MONTH = 40 * 52 / 12
AGES = list(range(15, 65, 5))                         # 15-19 ... 60-64
SEXES = ("Male", "Female")
glob = {r["iso3"]: r for r in json.load(open(P("CRC_epi_master_GLOBOCAN2024.json")))}
proj = {c["iso"]: c for c in json.load(open(P("projections_v3.json")))["countries"]}
Y = json.load(open(P("projections_v3.json")))["meta"]["years"]; iB = Y.index(BASE)
region = {k: v["region"] for k, v in proj.items()}; tier = {k: v["tier"] for k, v in proj.items()}

# ------------------------------------------------------------------ names -> ISO3
name2iso = {r["country"]: r["iso3"] for r in glob.values()}
name2iso.update({"Bolivia, Plurinational State of": "BOL", "Bosnia and Herzegovina": "BIH", "Congo": "COG",
  "Congo, Democratic Republic of the": "COD", "France": "FRA", "French Guiana": "GUF", "Gambia": "GMB", "Guadeloupe": "GLP",
  "Martinique": "MTQ", "Réunion": "REU", "Netherlands": "NLD", "Occupied Palestinian Territory": "PSE", "Palestine, State of": "PSE",
  "Republic of Korea": "KOR", "United Kingdom of Great Britain and Northern Ireland": "GBR", "Venezuela, Bolivarian Republic of": "VEN",
  "Hong Kong, China": "HKG", "Macau, China": "MAC", "Taiwan, China": "TWN"})
num2iso = {c["numeric"]: c["iso3"] for c in json.load(open(P("countries.json")))}
ISO = sorted(glob)


# Kong's UN subregions (supplement Table S1), used first when filling missing inputs (28 Dec 2026). FILL_BY=region_tier reverts
# to the earlier order (World Bank region x HDI tier first).
SUBREG = {r["iso3"]: r["un_subregion"] for r in csv.DictReader(open(ROOT / "data sources" / "regions" / "un_subregions_kong.csv", encoding="utf-8"))}
FILL_BY = os.environ.get("FILL_BY", "un_subregion")


def _chain(iso, kind):
    """Donor groups in order: Kong's UN subregion (default), World Bank region x HDI tier, HDI tier (or region), all countries."""
    c = []
    if FILL_BY == "un_subregion":
        c.append((f"imputed: {kind} of same UN subregion ({SUBREG.get(iso)})", lambda k: SUBREG.get(k) is not None and SUBREG.get(k) == SUBREG.get(iso)))
    c.append((f"imputed: {kind} of same region and HDI tier", lambda k: region.get(k) == region.get(iso) and tier.get(k) == tier.get(iso)))
    return c


def fill(own, keyfun):
    """own: dict iso -> value (any type supporting median per key). Returns (value, flag) per iso using the median of
    Kong's UN subregion, then region x tier, then tier, then all countries (at least 3 donors at each step)."""
    out = {}
    for iso in ISO:
        if iso in own: out[iso] = (own[iso], "own data"); continue
        for lab, f in _chain(iso, "median") + [
                       ("imputed: median of same HDI tier", lambda k: tier.get(k) == tier.get(iso)),
                       ("imputed: median of all countries", lambda k: True)]:
            donors = [own[k] for k in own if f(k)]
            if len(donors) >= 3 or (lab.endswith("all countries") and donors):
                out[iso] = (keyfun(donors), lab); break
    return out


def med_dict(donors):
    keys = set().union(*[d.keys() for d in donors])
    return {k: statistics.median([d[k] for d in donors if k in d and d[k] == d[k]]) for k in keys}


# ------------------------------------------------------------------ earnings (USD per month) by sex and age band
e = pd.read_csv(P("earnings_sex_age.csv"), low_memory=False)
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
wm = [r for r in json.load(open(P("ILOSTAT_wages_master.json"))) if r["currency"] == "USD" and r["year"] >= 2010]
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
WG = {r["iso3"]: r for r in csv.DictReader(open(P("wage_growth_and_conversion.csv")))}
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
    for lab, f in _chain(iso, "geometric mean") + [
                   ("imputed: geometric mean of same region", lambda k: region.get(k) == region.get(iso)),
                   ("imputed: geometric mean of all countries", lambda k: True)]:
        donors = [g_own[k] for k in g_own if f(k)]
        if len(donors) >= 3 or lab.endswith("all countries"):
            growth[iso] = (gmean(donors), lab); break
if not USE_GROWTH: growth = {k: (0.0, "no wage growth (scenario)") for k in growth}

# ------------------------------------------------------------------ employment-to-population ratio by sex and 5-year age
m = pd.read_csv(P("employment_sex_age5.csv"), low_memory=False); m["iso"] = m.country.map(name2iso)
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
u = pd.read_csv(P("unpaid_time_sdg541.csv")); u["iso"] = u.GeoAreaCode.map(num2iso); u = u[u.iso.isin(ISO)]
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
_n2i = json.load(open(P("unw/name2iso.json")))
for r in csv.DictReader(open(P("unpaid_unwomen_2023.csv"))):
    UNW.setdefault(_n2i[r["country"]], {})[r["sex"]] = float(r["pct_2023"]) / 100
UNPAID_ALL_UNW = os.environ.get("UNPAID_ALL_UNW", "0") == "1"      # sensitivity: UN Women level for all countries
_lvl_own = {i: {s: statistics.mean(d[(s, a)] for a in AGES) for s in SEXES} for i, d in un_own.items()}
_shape = fill({i: {k: v / _lvl_own[i][k[0]] for k, v in d.items()} for i, d in un_own.items()}, med_dict)
for iso in ISO:
    if iso not in UNW or (iso in un_own and not UNPAID_ALL_UNW): continue
    shp = {k: v / _lvl_own[iso][k[0]] for k, v in un_own[iso].items()} if iso in un_own else _shape[iso][0]
    unp[iso] = ({(s, a): UNW[iso][s] * shp[(s, a)] for s in SEXES for a in AGES},
                "UN Women estimate 2023 (level by sex), age pattern " + ("own survey" if iso in un_own else "filled (" + _shape[iso][1].replace("imputed: ", "") + ")"))
# The territories with neither survey nor UN Women data take the average of their UN subregion, as Kong (supplement p. 3);
# donors are all countries of the subregion with survey or UN Women values (28 Dec 2026).
_have = {i for i in ISO if i in un_own or i in UNW}
for iso in ISO:
    if iso in _have or FILL_BY != "un_subregion": continue
    donors = [unp[k][0] for k in _have if SUBREG.get(k) == SUBREG.get(iso) and SUBREG.get(k) is not None]
    if donors: unp[iso] = ({kk: statistics.mean(d[kk] for d in donors) for kk in donors[0]}, f"imputed: mean of same UN subregion ({SUBREG.get(iso)}), as Kong")
GDP = {r.iso3: r.gdp_pc_usd for r in pd.read_csv(P("gdp_per_capita_wb.csv")).itertuples()}
_ok = [i for i in un_own if i in GDP]; REGS = sorted(set(region[i] for i in ISO))
_lvl = {i: {s: statistics.mean(un_own[i][(s, a)] for a in AGES) for s in SEXES} for i in _ok}
for s in SEXES:
    A = np.array([[1.0, math.log(GDP[i])] + [1.0 if region[i] == r else 0.0 for r in REGS[1:]] for i in _ok]); y = np.array([math.log(_lvl[i][s]) for i in _ok])
    bb = np.linalg.lstsq(A, y, rcond=None)[0]; print(f"unpaid-time check, {s}: R2 of log GDP per capita + region = {1 - (y - A @ bb).var() / y.var():.2f}")

# ------------------------------------------------------------------ hours actually worked per week by sex and age band
# ILOSTAT HOW_TEMP_SEX_AGE_NB: mean weekly hours actually worked per employed person. Used to turn monthly earnings into an
# hourly wage for valuing unpaid time (previously a fixed 40-hour week). Latest year 2010-2025 with sex x age bands; else the
# national 15+ value by sex with the regional age pattern; else the median of the same region and HDI tier.
hh = pd.read_csv(P("hours_sex_age.csv")); hh["iso"] = hh.country.map(name2iso); hh = hh[hh.iso.isin(ISO)]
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

# ------------------------------------------------------------------ earnings for countries without ILOSTAT data (28 Dec 2026)
# As Kong (GDP-based imputation for the countries without wage data): the level (men 25-54) is predicted from log GDP per
# capita (World Bank, gdp_per_capita_wb.csv) by least squares over the countries with their own data; the sex and age
# pattern stays the filled median pattern (UN subregion first). Countries without GDP keep the median.
# Kong used multiple imputation; a single regression prediction gives the same central value. EARN_IMPUTE=median reverts.
EARN_IMPUTE = os.environ.get("EARN_IMPUTE", "gdp")
_own = [i for i in ISO if earn[i][1] == "own data" and GDP.get(i, 0) > 0]
_x = np.array([math.log(GDP[i]) for i in _own]); _y = np.array([math.log(earn[i][0][("Male", "25-54")]) for i in _own])
_b, _a = np.polyfit(_x, _y, 1); _r2 = 1 - ((_y - (_a + _b * _x)) ** 2).sum() / ((_y - _y.mean()) ** 2).sum()
print(f"earnings imputation: log(men 25-54) = {_a:.2f} + {_b:.3f} log(GDP pc), R2 {_r2:.2f}, n {len(_own)}")
if EARN_IMPUTE == "gdp":
    for iso in ISO:
        if earn[iso][1] == "own data" or not GDP.get(iso, 0) > 0: continue
        pat, ref = earn[iso][0], earn[iso][0][("Male", "25-54")]
        lvl = math.exp(_a + _b * math.log(GDP[iso]))
        earn[iso] = ({k: v / ref * lvl for k, v in pat.items()}, "imputed: level from log GDP per capita; sex and age pattern " + earn[iso][1].replace("imputed: ", ""))
# Plausibility check (29 Dec 2026): annual earnings of men 25-54 above 10x GDP per capita are taken as data errors (Solomon
# Islands 19x, Syria 18x; the next highest is Yemen at 7.6x, and low-income countries mostly lie at 3-6x because employees are
# a small, better-paid part of the workforce). Those countries get the GDP-based level, keeping their own sex and age pattern.
EARN_MAX_RATIO = 10
for iso in ISO:
    if earn[iso][1] != "own data" or not GDP.get(iso, 0) > 0: continue
    pat, ref = earn[iso][0], earn[iso][0][("Male", "25-54")]
    if ref * 12 / GDP[iso] > EARN_MAX_RATIO:
        lvl = math.exp(_a + _b * math.log(GDP[iso]))
        print(f"data check: earnings of {iso} are {ref * 12 / GDP[iso]:.1f}x GDP per capita; level replaced from GDP")
        earn[iso] = ({k: v / ref * lvl for k, v in pat.items()}, f"ILOSTAT level {ref * 12 / GDP[iso]:.0f}x GDP per capita, replaced from log GDP per capita; own sex and age pattern")

# ------------------------------------------------------------------ China: private and non-private urban units (28 Dec 2026)
# ILOSTAT's mean monthly earnings for China (CNY 5,240 in 2021) are the National Bureau of Statistics average wage of urban
# private units (CNY 62,884 a year). Urban non-private units (state-owned, collective and other) averaged CNY 106,837 in 2021
# (NBS press releases of 20 May 2022). Decision (28 Dec 2026): ILOSTAT stays the default for every country, China included,
# as Kong; the average of the two NBS series is an alternative ("W5_alt" in the inputs, calc(alt_earn=True), page switch),
# i.e. China's earnings x (106,837 + 62,884) / 2 / 62,884 = 1.35.
CHN_FACTOR = (106837 + 62884) / 2 / 62884
ALT_EARN = {"CHN": (CHN_FACTOR, "average of urban private and non-private units (NBS 2021), x 1.35")}

# ------------------------------------------------------------------ Kong-comparable choices (28 Dec 2026)
# After Kong et al.'s explanation of their method (personal communication, 28 Dec 2026):
#  1. Employment: ILO modelled estimates (ILOEST, Nov 2026), as Kong. Employment rate = labour force participation
#     (EAP_2WAP_SEX_AGE_RT, bands 15-24, 25-54, 55-64, 65+) x (1 - unemployment rate (UNE_2EAP_SEX_AGE_RT, 15-24 and 25+)),
#     for the model year (2022 or 2024). The ILO does not publish these estimates by 5-year age. Countries without
#     modelled estimates keep the survey-based rates above. EMP_SOURCE=survey reverts to the survey rates.
#  2. Earnings by 5-year age: the broad-band ILOSTAT earnings (15-24, 25-54, 55-64) scaled by the ratio of each 10-year
#     band to its broad band (EAR_EMTA_SEX_AGE_NB, same source and year, latest year from 2010). Kong scaled with 5-year
#     ratios from national reports; ILOSTAT's 10-year bands are the closest systematic source. Countries without
#     10-year bands take the median ratios of the same region and HDI tier (Kong: area average ratios).
#  3. Hourly value of unpaid time: monthly earnings / 160 hours (20 days x 8 hours), as Kong; calc(hours="actual")
#     uses hours actually worked instead.
ILODL = ROOT / "data sources" / "wage data" / "ILOSTAT download 2026-12-28"
EMP_SOURCE = os.environ.get("EMP_SOURCE", "ilo_modelled")
_eap = pd.read_csv(ILODL / "EAP_2WAP_SEX_AGE_RT_A.csv.gz"); _une = pd.read_csv(ILODL / "UNE_2EAP_SEX_AGE_RT_A.csv.gz")
_SX = {"SEX_M": "Male", "SEX_F": "Female"}
def _ilo_rate(df, prefix, year):
    z = df[(df.time == year) & df.classif1.str.startswith(prefix) & df.sex.isin(_SX)]
    return {(r.ref_area, _SX[r.sex], r.classif1.split("_")[-1]): r.obs_value / 100 for r in z.itertuples()}
def _broad(a): return "Y15-24" if a < 25 else ("Y25-54" if a < 55 else "Y55-64")
emp_y, e65_y, emp_src_y = {}, {}, {}
for _yr in (2022, 2024):
    L = _ilo_rate(_eap, "AGE_AGGREGATE", _yr); U = _ilo_rate(_une, "AGE_YTHADULT", _yr)
    for iso in ISO:
        try:
            d = {(s, a): L[(iso, s, _broad(a))] * (1 - U[(iso, s, "Y15-24" if a < 25 else "YGE25")]) for s in SEXES for a in AGES}
            d65 = {s: L[(iso, s, "YGE65")] * (1 - U[(iso, s, "YGE25")]) for s in SEXES}
            if EMP_SOURCE == "survey": raise KeyError
            emp_y[(iso, _yr)], e65_y[(iso, _yr)] = d, d65; emp_src_y[iso] = "ILO modelled estimates (participation x (1 - unemployment))"
        except KeyError:
            emp_y[(iso, _yr)], e65_y[(iso, _yr)] = emp[iso][0], e65[iso][0]
            emp_src_y[iso] = "survey: " + emp[iso][1] if EMP_SOURCE != "survey" else emp[iso][1]

_ear = pd.read_csv(ILODL / "EAR_EMTA_SEX_AGE_NB_A.csv.gz", low_memory=False)
_ear = _ear[(_ear.time >= 2010) & (_ear.time <= BASE) & _ear.sex.isin(_SX) & _ear.obs_value.notna()]
_ear["band"] = _ear.classif1.str.split("_").str[-1]
_TEN = {25: "Y25-34", 30: "Y25-34", 35: "Y35-44", 40: "Y35-44", 45: "Y45-54", 50: "Y45-54", 55: "Y55-64", 60: "Y55-64"}
rat_own = {}
for iso, g in _ear[_ear.ref_area.isin(ISO)].groupby("ref_area"):
    d = {}
    for s in SEXES:
        gs = g[g.sex.map(_SX) == s]
        for (src, yr), h in sorted(gs.groupby(["source", "time"]), key=lambda t: -t[0][1]):
            v = dict(zip(h.band, h.obs_value))
            if all(k in v and v[k] > 0 for k in ("Y25-34", "Y35-44", "Y45-54", "Y55-64", "Y25-54", "Y55-64")):
                for a in AGES: d[(s, a)] = 1.0 if a < 25 else v[_TEN[a]] / v[_broad(a)]
                break
    if len(d) == 20: rat_own[iso] = d
rat10 = fill(rat_own, med_dict)

# ------------------------------------------------------------------ deaths 2024 by sex and 5-year age
w = pd.read_csv(P("wpp2024_pop_5yr_1985_2052.csv")); w = w[w.year == BASE]
pop = {(i, a): p for i, a, p in zip(w.iso3, w.age, w["pop"])}          # age code 1 = 0-4 ... 18 = 85+
PROF = {"vhigh": None}
prof = json.load(open(P("who_age_profile.json")))
ws = pd.read_csv(P("who_deaths_sex_age.csv"))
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
sys.path.insert(0, str(ROOT / "modelling outputs")); from cancer_config import parse_sites
SITES_CRC = tuple(s.capitalize() for s in parse_sites(os.environ.get("SITES", "")))
SITE_TAG = "" if SITES_CRC == ("Colon", "Rectum") else "_sites-" + "-".join(s.lower() for s in SITES_CRC)
HY = {}
for r in pd.read_csv(P("GLOBOCAN2024_CRC_age_specific_by_site.csv"), encoding="utf-8-sig").itertuples():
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




# =============================== Part 2: one year, any retirement age 64-70 ===============================
AGES_D = list(range(15, 85, 5))                       # deaths 15-19 ... 80-84 (70-84 count only with the life-expectancy horizon)
SITE_KEYS = {"Colon": "c", "Rectum": "r", "Anus": "a"}
KONG_2022 = {"Male": 151101, "Female": 105106}        # Kong et al. 2025: CRC deaths at ages 15-64, GLOBOCAN 2022
US22 = 134.211 / 143.857                              # US CPI 2022/2024 (World Bank FP.CPI.TOTL), as in summarise.py


def find_globocan2022():
    """A GLOBOCAN 2022 file with the same layout as the 2024 one (iso3, site, sex, age_group, deaths), named
    *GLOBOCAN2022*.csv anywhere under data sources/epidemiological data/. None if not there yet."""
    hits = sorted(_glob.glob(str(ROOT / "data sources/epidemiological data/**/*GLOBOCAN*2022*.csv"), recursive=True))
    return pathlib.Path(hits[0]) if hits else None


def _who_split(iso, du, do, ages):
    """Deaths (C18-21) by sex and 5-year age from band totals, with the WHO age profile and male shares
    (same as _split_deaths_who in base_year_2024.py, extended to ages 65-69)."""
    t = {"low": "medium"}.get(tier.get(iso), tier.get(iso))
    pr = prof["profiles"].get(t or "all", prof["profiles"]["all"])["rate_per_100k"]
    def r(a):
        if a < 25: return pr["0-24"]
        return pr["85+"] if a >= 85 else pr[f"{a}-{a+4}"]
    code = lambda a: a // 5 + 1
    wu = {a: r(a) * pop.get((iso, code(a)), 0) for a in range(0, 50, 5)}
    wo = {a: r(a) * pop.get((iso, code(a) if a < 85 else 18), 0) for a in range(50, 90, 5)}
    su, so = sum(wu.values()) or 1, sum(wo.values()) or 1
    out = {}
    for a in ages:
        d = du * wu[a] / su if a < 50 else do * wo[a] / so
        ms, _ = male_share(iso, min(a, 60)) if a < 65 else male_share(iso, 60)
        out[("Male", a)] = d * ms; out[("Female", a)] = d * (1 - ms)
    return out


def deaths_2024(iso):
    """{site: {(sex, age): deaths}} for ages 15-84, GLOBOCAN 2024."""
    if (iso, "Male", 15) in GCO:
        return {st: {(s, a): HY[(iso, st, s, a)][1] for s in SEXES for a in AGES_D} for st in SITES_ALL}, "GLOBOCAN 2024 by site, sex and age"
    g = glob[iso]; tot = _who_split(iso, g["mortality_u50"] or 0, g["mortality_50p"] or 0, AGES_D)
    pool = [i for i in ISO if (i, "Male", 15) in GCO and tier.get(i) == tier.get(iso)] or [i for i in ISO if (i, "Male", 15) in GCO]
    sh = {st: sum(HY[(i, st, s, a)][1] for i in pool for s in SEXES for a in AGES_D) for st in SITES_ALL}
    tt = sum(sh.values()) or 1
    return {st: {k: v * sh[st] / tt for k, v in tot.items()} for st in SITES_ALL}, "GLOBOCAN 2024 totals, WHO age and sex pattern, site shares of same HDI tier"


def deaths_2022_all(d24):
    f = find_globocan2022()
    if f is not None:
        import pandas as _pd
        HY22 = {}
        for r in _pd.read_csv(f, encoding="utf-8-sig").itertuples():
            if r.sex == "Both sexes": continue
            HY22[(r.iso3, r.site, {"Males": "Male", "Females": "Female"}[r.sex], int(str(r.age_group).split("-")[0].rstrip("+")))] = r.deaths
        out = {}
        for iso in ISO:
            if (iso, "Colon", "Male", 15) in HY22:
                out[iso] = {st: {(s, a): HY22[(iso, st, s, a)] for s in SEXES for a in AGES_D} for st in SITES_ALL}
            else:  # not in the 2022 file: scale 2024 by the world 2022/2024 ratio below
                out[iso] = None
        src = f"GLOBOCAN 2022 ({f.name})"
    else:
        out = {iso: None for iso in ISO}; src = "GLOBOCAN 2024 scaled to Kong's 2022 totals at ages 15-64, by sex"
    tot24 = {s: sum(d24[i][st][(s, a)] for i in ISO for st in SITES_ALL for a in AGES_D if a < 65) for s in SEXES}
    fac = {s: KONG_2022[s] / tot24[s] for s in SEXES}
    for iso in ISO:
        if out[iso] is None:
            out[iso] = {st: {(s, a): d24[iso][st][(s, a)] * fac[s] for s in SEXES for a in AGES_D} for st in SITES_ALL}
    return out, src, fac


PLR_LO, PLR_HI = 0.1, 2.0
PLR_SAME_AS = {"GLP": "FRA", "GUF": "FRA", "MTQ": "FRA", "REU": "FRA", "PYF": "FRA", "NCL": "FRA", "GUM": "USA"}
PLR_EXCLUDE = {"IRN"}                                   # official exchange rate far from the market rate


def price_levels():
    """Price level ratio (PPP conversion factor / exchange rate) per country for 2022 and 2024, with a source flag.
    International $ = US$ / ratio. Data: data sources/prices/worldbank_ppp_fx_2022_2024.csv (World Bank WDI)."""
    import pandas as _pd
    w = _pd.read_csv(ROOT / "data sources/prices/worldbank_ppp_fx_2022_2024.csv").set_index("iso3")
    out = {}
    def ok(v): return v == v and PLR_LO <= v <= PLR_HI
    for iso in ISO:
        out[iso] = {}
        for y, oth in (("2022", "2024"), ("2024", "2022")):
            r = (w.loc[iso, f"ppp_{y}"] / w.loc[iso, f"fx_{y}"]) if iso in w.index else float("nan")
            r2 = (w.loc[iso, f"ppp_{oth}"] / w.loc[iso, f"fx_{oth}"]) if iso in w.index else float("nan")
            if iso in PLR_EXCLUDE: out[iso][y] = None
            elif ok(r): out[iso][y] = (float(r), "World Bank PPP and exchange rate")
            elif ok(r2): out[iso][y] = (float(r2), f"World Bank, {oth} value ({y} missing or implausible)")
            else: out[iso][y] = None
    for iso, src in PLR_SAME_AS.items():
        if iso in out:
            for y in ("2022", "2024"):
                if out[iso][y] is None: out[iso][y] = (out[src][y][0], f"same as {src}")
    for y in ("2022", "2024"):
        for iso in ISO:
            if out[iso][y] is not None: continue
            for lab, f in (("median of same region and HDI tier", lambda k: region.get(k) == region.get(iso) and tier.get(k) == tier.get(iso)),
                           ("median of same HDI tier", lambda k: tier.get(k) == tier.get(iso)), ("median of all countries", lambda k: True)):
                dn = [out[k][y][0] for k in ISO if k != iso and out[k][y] is not None and out[k][y][1].startswith("World Bank PPP") and f(k)]
                if len(dn) >= 3: out[iso][y] = (statistics.median(dn), "imputed: " + lab); break
    return out


# Remaining life expectancy for the life-expectancy horizon (29 Dec 2026): UN WPP 2024 abridged life tables; 2022 uses 2022,
# 2024 uses 2023 (the latest estimate year). For a death in age group a (starting at a + 2, as Kong), years lost = e(a + 2.5),
# the mean of e(a) and e(a + 5).
_lt = pd.read_csv(ROOT / "data sources" / "epidemiological data" / "UN WPP" / "life_expectancy_wpp2024_2022_2023.csv")
_EX = {(r.iso3, int(r.year), r.sex, int(r.age)): float(r.ex) for r in _lt.itertuples()}
LE_YEAR = {2022: 2022, 2024: 2023}
def life_exp(iso, year):
    y = LE_YEAR[year]
    if (iso, y, "Male", 15) not in _EX: return None
    return [round((_EX[(iso, y, s, a)] + _EX[(iso, y, s, a + 5)]) / 2, 3) for s in SEXES for a in AGES_D]
# Survival for the life-expectancy horizon (release 1.0): l(x) at ages 15, 20, ..., 100 and e(100), by sex, from the UN WPP 2024
# abridged life tables (2022 uses 2022, 2024 uses 2023).
# Read from the extract made by engine/extract_life_tables.py (the full 145 MB file is not kept in git).
_lt_raw = pd.read_csv(ROOT / "data sources" / "epidemiological data" / "UN WPP" / "wpp2024_life_table_2022_2023_extract.csv")
_lt_raw = _lt_raw[_lt_raw.Time.isin([2022, 2023]) & _lt_raw.ISO3_code.notna() & _lt_raw.Sex.isin(["Male", "Female"]) & (_lt_raw.AgeGrpStart >= 15)]
_LX = {(r.ISO3_code, int(r.Time), r.Sex, int(r.AgeGrpStart)): (float(r.lx), float(r.ex)) for r in _lt_raw.itertuples()}
def life_table(iso, year):
    y = LE_YEAR[year]
    if any((iso, y, sx, a) not in _LX for sx in SEXES for a in range(15, 105, 5)): return None, None
    return ([round(_LX[(iso, y, sx, a)][0], 3) for sx in SEXES for a in range(15, 105, 5)], [round(_LX[(iso, y, sx, 100)][1], 4) for sx in SEXES])
_i2n = {c["iso3"]: str(int(c["numeric"])).zfill(3) for c in json.load(open(P("countries.json"))) if c.get("numeric")}
_i2n.update({"CUW": "531", "GLP": "312", "GUF": "254", "GUM": "316", "MTQ": "474", "NCL": "540", "PRI": "630", "PYF": "258", "REU": "638"})  # UN M49


def build_inputs():
    D24, dsrc = {}, {}
    for iso in ISO: D24[iso], dsrc[iso] = deaths_2024(iso)
    D22, src22, fac22 = deaths_2022_all(D24)
    PL = price_levels()
    C = {}
    for iso in ISO:
        E, _ = earn[iso]; R, _ = emp[iso]; S, _ = unp[iso]
        _pt = sum(pop.get((iso, k), 0) for k in range(1, 19))
        C[iso] = {"name": glob[iso]["country"], "region": region[iso], "tier": tier[iso], "m49": _i2n.get(iso, ""),
                  "gdp24_bn": round(GDP[iso] * _pt / 1e9, 3) if GDP.get(iso, 0) > 0 and _pt > 0 else None,
                  "LE": {str(y): life_exp(iso, y) for y in (2022, 2024)},
                  "LX": {str(y): life_table(iso, y)[0] for y in (2022, 2024)},
                  "LX_E100": {str(y): life_table(iso, y)[1] for y in (2022, 2024)},
                  "D": {str(y): {SITE_KEYS[st]: [round(DD[iso][st][(s, a)], 3) for s in SEXES for a in AGES_D] for st in SITES_ALL}
                        for y, DD in ((2024, D24), (2022, D22))},
                  "E": {str(y): [round(emp_y[(iso, y)][(s, a)], 4) for s in SEXES for a in AGES] for y in (2022, 2024)},
                  "E65": {str(y): [round(e65_y[(iso, y)][s], 4) for s in SEXES] for y in (2022, 2024)},
                  "W": [round(E[(s, b)], 2) for s in SEXES for b in BANDS],
                  "W5": [round(E[(s, _band(a))] * rat10[iso][0][(s, a)], 2) for s in SEXES for a in AGES],
                  **({"W5_alt": [round(E[(s, _band(a))] * rat10[iso][0][(s, a)] * ALT_EARN[iso][0], 2) for s in SEXES for a in AGES],
                      "alt_earn": ALT_EARN[iso][1]} if iso in ALT_EARN else {}),
                  "S": [round(S[(s, a)], 4) for s in SEXES for a in AGES],
                  "H": [round(hrs[iso][0][(s, b)], 2) for s in SEXES for b in BANDS],
                  "g": round(growth[iso][0], 5),
                  "plr": {y: round(PL[iso][y][0], 5) for y in ("2022", "2024")},
                  "src": {"deaths_2024": dsrc[iso], "earnings": earn[iso][1], "employment": emp_src_y[iso], "employment_survey": emp[iso][1], "employment_65plus": e65[iso][1],
                          "earnings_age_ratios": "ILOSTAT 10-year bands" if rat10[iso][1] == "own data" else rat10[iso][1],
                          "unpaid": unp[iso][1], "hours": hrs[iso][1], "wage_growth": growth[iso][1],
                          "price_level_2022": PL[iso]["2022"][1], "price_level_2024": PL[iso]["2024"][1]}}
    meta = {"ages_deaths": AGES_D, "ages": AGES, "sexes": list(SEXES), "bands": list(BANDS), "sites": {"c": "Colon (C18)", "r": "Rectum (C19-20)", "a": "Anus (C21)"},
            "us22": US22, "gdp_note": "GDP 2024 = World Bank GDP per capita (current US$) x UN WPP 2024 population; for 2022 deflated by US CPI", "kong_2022_deaths_15_64": KONG_2022, "deaths_2022_source": src22, "deaths_2022_scale": fac22,
            "currency": {"2024": "2024 US$ (national GDP deflator and 2024 exchange rate, World Bank)", "2022": "2022 US$ (2024 US$ x US CPI 2022/2024)",
                         "intd": "international $ of the same year: US$ / (PPP conversion factor / exchange rate), World Bank WDI PA.NUS.PPP and PA.NUS.FCRF"},
            "version": "1.0", "defaults": {"year": 2024, "ret": 65, "intd": False, "hours": "kong", "timing": "midpoint", "sites": ["c", "r"], "paid": True, "unpaid": True, "growth": True, "disc": 0.03, "fp_months": 3, "elasticity": 0.8},
            "built_by": "Simulator/engine/simulator_core.py"}
    return {"meta": meta, "countries": C}


# ---------- the calculation (the page's JavaScript mirrors this function line by line) ----------
def _grp(x): return min(60, (x // 5) * 5)
def _band(x): return "15-24" if x < 25 else ("25-54" if x < 55 else "55-64")
def _bi(b): return ["15-24", "25-54", "55-64"].index(b)


LX_AGES = list(range(15, 105, 5))                                                    # life-table ages in c["LX"] (15..100)


def _surv(lx, e100, x):
    """Number alive at exact age x (life-table radix), log-linear between 5-year ages; beyond 100, l100 * exp(-(x-100)/e100)."""
    if x >= 100: return lx[-1] * math.exp(-(x - 100) / e100) if e100 > 0 else 0.0
    i = int((x - 15) // 5); x0 = 15 + 5 * i; l0, l1 = lx[i], lx[i + 1]
    if l0 <= 0 or l1 <= 0: return l0 + (l1 - l0) * (x - x0) / 5
    return l0 * (l1 / l0) ** ((x - x0) / 5)


def calc(c, year=2024, ret=65, sites=("c", "r"), paid=True, unpaid=True, growth_on=True, disc=0.03, fp_months=3, elast=0.8, hours="kong", intd=False, alt_earn=False, horizon="ret", timing="midpoint"):
    """One country c (an entry of sim_inputs['countries']).
    Release 1.0 (30 Dec 2026):
      timing "midpoint" (default): a death in a 5-year group fully below the retirement age counts from the group's midpoint
        (age + 2.5) for both years lost and earnings: half a year at the group's own wage, then whole years. In the group
        containing the retirement age, deaths are spread over its single years and count from y + 0.5.
        Growth and discounting follow the time elapsed since death (0, 0.5, 1.5, ... years).
      timing "kong": Kong et al.'s implementation (earnings from age + 2, whole years; years lost from age + 2.5).
      horizon "ret": up to the retirement age; "le": every future year weighted by the probability of surviving to it
        (UN WPP 2024 life tables, c["LX"]), deaths at ages 15-84, always with midpoint timing.
      Friction cost counts only deaths before the retirement age (employer perspective), also under "le".
    Default sites: colon and rectum (C18-C20); anus (C21) as an option.
    Returns deaths counted, YPLL, human capital paid and unpaid, friction cost, each also for deaths under 50. Money in the
    year's US$, or in international $ of that year with intd=True."""
    g = c["g"] if growth_on else 0.0
    cur = (US22 if year == 2022 else 1.0) / (c["plr"][str(year)] if intd else 1.0)
    D = c["D"][str(year)]
    q = (1 + g) / (1 + disc)
    out = dict.fromkeys(["deaths", "ypll", "hc_paid", "hc_unpaid", "fc", "deaths_u50", "hc_paid_u50", "hc_unpaid_u50", "fc_u50"], 0.0)
    nl = len(LX_AGES)
    for si, s in enumerate(SEXES):
        def emp_(x): return c["E65"][str(year)][si] if x >= 65 else c["E"][str(year)][si * 10 + _grp(x) // 5 - 3]
        W5 = c["W5_alt"] if alt_earn and "W5_alt" in c else c["W5"]
        def wage(x): return W5[si * 10 + _grp(x) // 5 - 3]                          # ages 65+ take 60-64
        def unp_(x): return c["S"][si * 10 + _grp(x) // 5 - 3]
        def hrs_(x): return c["H"][si * 3 + _bi(_band(_grp(x)))]
        def value(x, w):                                                            # paid and unpaid value of one year at age x, weight w
            wm = wage(x); hm = 160.0 if hours == "kong" else hrs_(x) * 52 / 12      # hours per month
            return emp_(x) * wm * 12 * w, unp_(x) * 24 * 365 * (wm / hm) * w
        for ai, a in enumerate(AGES_D):
            d = sum(D[k][si * len(AGES_D) + ai] for k in sites)
            if d <= 0: continue
            if horizon == "le":
                lx = c["LX"][str(year)][si * nl:(si + 1) * nl]; e100 = c["LX_E100"][str(year)][si]
                s0 = a + 2.5; l0 = _surv(lx, e100, s0)
                if l0 <= 0: continue
                pv = uv = yl = 0.0; k = 0
                while True:                                                         # intervals [s0, a+3), [a+3, a+4), ...
                    start = s0 if k == 0 else a + 2 + k; ln = 0.5 if k == 0 else 1.0
                    if start >= 110: break
                    sv = _surv(lx, e100, start + ln / 2) / l0                       # probability of being alive in the interval
                    w = ln * sv; yl += w
                    p_, u_ = value(a + 2 + k, w * q ** (start - s0)); pv += p_; uv += u_
                    k += 1
                cohorts = [(1.0, yl, pv, uv)]
            else:
                if a >= ret: continue
                cohorts = []
                firsts = [(a, 1.0)] if a + 5 <= ret else [(y, 0.2) for y in range(a, a + 5) if y < ret]
                for y0, w0 in firsts:
                    whole = a + 5 <= ret                                            # group fully below the retirement age
                    xs = a + 2 if whole else y0                                     # age whose wage applies first
                    yl = ret - (a + 2.5) if whole else ret - (y0 + 0.5)
                    pv = uv = 0.0
                    if timing == "kong":
                        for t in range(ret - xs):
                            p_, u_ = value(xs + t, q ** t); pv += p_; uv += u_
                    else:
                        p_, u_ = value(xs, 0.5); pv += p_; uv += u_                 # first half year at the own group's wage
                        for t in range(1, ret - xs):
                            p_, u_ = value(xs + t, q ** (t - 0.5)); pv += p_; uv += u_
                    cohorts.append((w0, yl, pv, uv))
            fc = emp_(a) * wage(a) * 12 * fp_months / 12 * elast              # at the age group of death
            if horizon == "le":                                               # friction cost: deaths before retirement only
                fc *= 1.0 if a + 5 <= ret else (max(0, ret - a) / 5)
            for w0, yl, pv, uv in cohorts:
                dd = d * w0
                vals = {"deaths": dd, "ypll": dd * yl, "hc_paid": dd * pv * cur if paid else 0.0,
                        "hc_unpaid": dd * uv * cur if unpaid else 0.0, "fc": dd * fc * cur if paid else 0.0}
                for kk, v in vals.items():
                    out[kk] += v
                    if a < 50 and kk != "ypll": out[kk + "_u50"] += v
    return out


if __name__ == "__main__":
    import json
    OUT = ROOT / "Simulator" / "data"
    S_IN = build_inputs()
    json.dump(S_IN, open(OUT / "sim_inputs.json", "w"), separators=(",", ":"))
    open(OUT / "sim_inputs.js", "w").write("window.SIM_INPUTS = " + json.dumps(S_IN, separators=(",", ":")) + ";\n")
    ref = {"settings": "release 1.0 defaults: sites colon+rectum, midpoint timing, paid and unpaid, wage growth on, discount 3%, friction 3 months x 0.8; keys ending _kong: Kong benchmark (Kong timing, colon+rectum+anus)", "world": {}, "countries": {}}
    for y in (2022, 2024):
        for r in range(64, 71):
            tot = dict.fromkeys(["deaths", "ypll", "hc_paid", "hc_unpaid", "fc", "deaths_u50", "hc_paid_u50", "hc_unpaid_u50", "fc_u50"], 0.0)
            for iso, c in S_IN["countries"].items():
                o = calc(c, y, r)
                if r in (64, 65, 70): ref["countries"].setdefault(f"{y}_{r}", {})[iso] = o
                for k in tot: tot[k] += o[k]
            ref["world"][f"{y}_{r}"] = tot
            print(y, r, {k: (round(v / 1e9, 3) if k.startswith(("hc", "fc")) else round(v)) for k, v in tot.items()})
    for y in (2022, 2024):
        tot = dict.fromkeys(["deaths", "ypll", "hc_paid", "hc_unpaid", "fc", "deaths_u50", "hc_paid_u50", "hc_unpaid_u50", "fc_u50"], 0.0)
        for iso, c in S_IN["countries"].items():
            o = calc(c, y, 65, intd=True)
            ref["countries"].setdefault(f"{y}_65_intd", {})[iso] = o
            for k in tot: tot[k] += o[k]
        ref["world"][f"{y}_65_intd"] = tot
        print(y, 65, "international $", {k: round(v / 1e9, 3) for k, v in tot.items() if k.startswith(("hc", "fc"))})
    for y in (2022, 2024):
        tot = dict.fromkeys(["deaths", "ypll", "hc_paid", "hc_unpaid", "fc", "deaths_u50", "hc_paid_u50", "hc_unpaid_u50", "fc_u50"], 0.0)
        for iso, c in S_IN["countries"].items():
            o = calc(c, y, 65, hours="actual")
            ref["countries"].setdefault(f"{y}_65_hact", {})[iso] = o
            for k in tot: tot[k] += o[k]
        ref["world"][f"{y}_65_hact"] = tot
    for y in (2022, 2024):
        tot = dict.fromkeys(["deaths", "ypll", "hc_paid", "hc_unpaid", "fc", "deaths_u50", "hc_paid_u50", "hc_unpaid_u50", "fc_u50"], 0.0)
        for iso, c in S_IN["countries"].items():
            o = calc(c, y, 65, alt_earn=True)
            ref["countries"].setdefault(f"{y}_65_alt", {})[iso] = o
            for k in tot: tot[k] += o[k]
        ref["world"][f"{y}_65_alt"] = tot
        print(y, 65, "alternative earnings (China average)", {k: round(v / 1e9, 3) for k, v in tot.items() if k.startswith(("hc", "fc"))})
        print(y, 65, "hours actually worked", {k: round(v / 1e9, 3) for k, v in tot.items() if k.startswith(("hc", "fc"))})
    for y in (2022, 2024):
        tot = dict.fromkeys(["deaths", "ypll", "hc_paid", "hc_unpaid", "fc", "deaths_u50", "hc_paid_u50", "hc_unpaid_u50", "fc_u50"], 0.0)
        for iso, c in S_IN["countries"].items():
            o = calc(c, y, 65, horizon="le")
            ref["countries"].setdefault(f"{y}_65_le", {})[iso] = o
            for k in tot: tot[k] += o[k]
        ref["world"][f"{y}_65_le"] = tot
        print(y, "life expectancy", {k: (round(v / 1e9, 3) if k.startswith(("hc", "fc")) else round(v)) for k, v in tot.items()})
    for y in (2022, 2024):
        tot = dict.fromkeys(["deaths", "ypll", "hc_paid", "hc_unpaid", "fc", "deaths_u50", "hc_paid_u50", "hc_unpaid_u50", "fc_u50"], 0.0)
        for iso, c in S_IN["countries"].items():
            o = calc(c, y, 65, sites=("c", "r", "a"), timing="kong")
            ref["countries"].setdefault(f"{y}_65_kong", {})[iso] = o
            for k in tot: tot[k] += o[k]
        ref["world"][f"{y}_65_kong"] = tot
        print(y, "Kong benchmark", {k: (round(v / 1e9, 3) if k.startswith(("hc", "fc")) else round(v)) for k, v in tot.items()})
    json.dump(ref, open(OUT / "reference_results.json", "w"), indent=0)
