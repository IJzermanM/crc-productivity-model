"""Compact inputs for the 2024 base-year productivity calculation (Kong et al. 2025 replication).
Writes: earnings_sex_age.csv, employment_sex_age5.csv, unpaid_time_sdg541.csv, who_deaths_sex_age.csv"""
import pandas as pd, pathlib
DS = pathlib.Path(__file__).resolve().parent.parent.parent / "data sources"
OUT = pathlib.Path(__file__).resolve().parent
# earnings: ILOSTAT EAR_EMTA_SEX_AGE_CUR_NB_A (average monthly earnings of employees by sex, age and currency)
e = pd.read_csv(DS / "wage data" / "EAR_EMTA_SEX_AGE_CUR_NB_A-20261104T0753.csv.gz", low_memory=False)
e = e[e["classif1.label"].str.startswith("Age (Aggregate bands)") & e["sex.label"].isin(["Male", "Female", "Total"])]
e = e.rename(columns={"ref_area.label": "country", "source.label": "source", "sex.label": "sex", "classif1.label": "age",
                      "classif2.label": "currency", "time": "year", "obs_value": "value", "obs_status.label": "status", "note_source.label": "note"})
e["age"] = e.age.str.replace("Age (Aggregate bands): ", "", regex=False)
e["currency"] = e.currency.str.replace("Currency: ", "", regex=False)
e[["country", "source", "sex", "age", "currency", "year", "value", "status", "note"]].to_csv(OUT / "earnings_sex_age.csv", index=False)
# employment-to-population ratio by sex and 5-year age band
m = pd.read_excel(DS / "employment data ILOSTAT" / "EMP_DWAP_SEX_AGE_RT_A-20260715T2057.xlsx")
m = m[m["classif1.label"].str.startswith("Age (5-year bands)") & m["sex.label"].isin(["Male", "Female", "Total"])]
m = m.rename(columns={"ref_area.label": "country", "source.label": "source", "sex.label": "sex", "classif1.label": "age", "time": "year", "obs_value": "value"})
m["age"] = m.age.str.replace("Age (5-year bands): ", "", regex=False)
m[["country", "source", "sex", "age", "year", "value"]].to_csv(OUT / "employment_sex_age5.csv", index=False)
# unpaid time SDG 5.4.1 (UN SDG Global Database)
u = pd.read_excel(DS / "unpaid work" / "extracted" / "Goal5.xlsx", sheet_name="data")
u = u[(u.SeriesCode == "SL_DOM_TSPD") & (u.Location == "ALLAREA")]
u[["GeoAreaCode", "GeoAreaName", "TimePeriod", "Age", "Sex", "Value", "Nature", "Source"]].to_csv(OUT / "unpaid_time_sdg541.csv", index=False)
print(len(e), len(m), len(u))
