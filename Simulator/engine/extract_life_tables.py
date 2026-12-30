#!/usr/bin/env python3
"""Extract from the UN WPP 2024 abridged life tables (145 MB, not kept in git) the rows the model uses: 2022 and 2023, both sexes
separately, ages 15+, columns ISO3_code, Time, Sex, AgeGrpStart, lx, ex. Writes wpp2024_life_table_2022_2023_extract.csv next to
the full file. Run from the project folder: python3 Simulator/engine/extract_life_tables.py"""
import pathlib, pandas as pd
D = pathlib.Path(__file__).resolve().parents[2] / "data sources" / "epidemiological data" / "UN WPP"
t = pd.read_csv(D / "WPP2024_Life_Table_Abridged_Medium_1950-2023.csv.gz", usecols=["ISO3_code", "Time", "Sex", "AgeGrpStart", "lx", "ex"], low_memory=False)
t = t[t.Time.isin([2022, 2023]) & t.ISO3_code.notna() & t.Sex.isin(["Male", "Female"]) & (t.AgeGrpStart >= 15)]
t.sort_values(["ISO3_code", "Time", "Sex", "AgeGrpStart"]).to_csv(D / "wpp2024_life_table_2022_2023_extract.csv", index=False)
print(len(t), "rows")
