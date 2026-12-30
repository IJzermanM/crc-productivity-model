"""CRC deaths (C18-C21 + C26.0) by country, sex and 5-year age group, 2015-2019, from the WHO Mortality Database raw files.
Used only to split GLOBOCAN 2024 deaths (both sexes, under 50 / 50+) by sex and 5-year age group."""
import pandas as pd, json, pathlib
import sys; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent)); import cancer_config as CC
GRP = CC.current_group(); FN = CC.files(GRP); C3, CX = CC.who_causes(GRP)   # CANCER=... (default colorectum)
EPI = pathlib.Path(__file__).resolve().parent.parent.parent / "data sources" / "epidemiological data"; M = EPI / "Mortality WHO"
rows = []
for i in range(1, 7):
    for ch in pd.read_csv(M / f"Morticd10_part{i}", dtype=str, chunksize=400000):
        ch = ch[ch.Year.astype(int).between(2015, 2019) & ch.Frmat.isin(["00", "01"]) & ch.List.isin(["103", "104"]) &
                (ch.Cause.str[:3].isin(C3) | ch.Cause.isin(CX)) & ch.Admin1.isna() & ch.SubDiv.isna() & ch.Sex.isin(["1", "2"])]
        if not len(ch): continue
        n = lambda k: pd.to_numeric(ch[f"Deaths{k}"], errors="coerce").fillna(0)
        ages = {"0-14": sum(n(k) for k in range(2, 10))}
        for lab, k in zip(["15-19","20-24","25-29","30-34","35-39","40-44","45-49","50-54","55-59","60-64","65-69","70-74","75-79","80-84"], range(10, 24)):
            ages[lab] = n(k) if lab != "80-84" else n(22)
        ages["15-19"] = n(10); ages["85+"] = n(23) + n(24) + n(25)
        df = pd.DataFrame({"Country": ch.Country.values, "Sex": ch.Sex.values, **{k: v.values for k, v in ages.items()}})
        rows.append(df)
d = pd.concat(rows).groupby(["Country", "Sex"]).sum()
codes = pd.read_csv(M / "country_codes", dtype=str).set_index("country")["name"].to_dict()
master = json.load(open(EPI / "WHO_CRC_mortality_master.json")); n2i = {r["country_name"]: r["iso3"] for r in master}; n2i.update({"Turkey": "TUR", "Hong Kong SAR": "HKG"})
d = d.reset_index(); d["iso3"] = d.Country.map(lambda c: n2i.get(codes.get(c, "")))
d = d[d.iso3.notna()].drop(columns="Country").melt(id_vars=["iso3", "Sex"], var_name="age", value_name="deaths")
d["sex"] = d.Sex.map({"1": "Male", "2": "Female"})
d[["iso3", "sex", "age", "deaths"]].to_csv(pathlib.Path(__file__).parent / FN["who_sex_age"], index=False)
print(d.iso3.nunique(), "countries")
