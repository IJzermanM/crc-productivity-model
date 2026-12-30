# Productivity loss, base year 2024 (first version, 4 Nov 2026)

Replication of Kong et al. (JNCI 2025) for colorectal cancer deaths in 2024, plus friction cost (paid work).

- extract_inputs.py, who_sex_age.py   (already in this folder) build the compact inputs from "data sources"
- base_year_2024.py                    the calculation; writes base_year_2024.json (per country, with input source flags)
- summarise.py                         tables for the impact tool page

Run base_year_2024.py with, in the same folder: the four input CSVs, ILOSTAT_wages_master.json, countries.json,
CRC_epi_master_GLOBOCAN2024.json, who_age_profile.json, wpp2024_pop_5yr_1985_2052.csv and projections_v3.json.

Result (2 Dec 2026; GLOBOCAN 2024 deaths by sex and 5-year age, C18-21 as in Kong): 273,030 deaths at ages 15-64.
Without wage growth: human capital paid US$26.5 bn, unpaid US$20.7 bn, total US$47.2 bn, US$172,800 per death (Kong 2022 without
wage growth: US$160,400 per death). With wage growth: paid US$30.6 bn, unpaid US$24.1 bn, total US$54.7 bn.
Friction cost (paid): US$0.67 bn. Commission base year (C18-20, with wage growth): 258,564 deaths, paid US$29.1 bn, unpaid US$23.0 bn.

Data check (2 Dec 2026): ILOSTAT mean monthly earnings (EAR_4MTH) more than 3x above or below the median of the country's own
2010+ series are dropped, as are weekly hours below 10. This corrects Belarus (2022 earnings of US$7,091 instead of about US$650;
2025 hours of 3.9 instead of about 39), which had added US$0.35 bn paid and US$3.4 bn unpaid loss. Other dropped values are years
that were not used...
Also needed to run: GLOBOCAN2024_CRC_age_specific_by_site.csv (the file from Hyuna, renamed: data sources/epidemiological data/
2024 IARC data from Hyuna/CRC_age_specific_GLOBOCAN2024.csv) and gdp_per_capita_wb.csv (data sources).
Deaths input: GLOBOCAN2024_colorectum_deaths_by_sex_age_15-64.csv (data sources/epidemiological data/IARC data/By sex and age).
The checklist of remaining differences from Kong is on the impact tool page.

Sites (1 Dec 2026): the Commission base year uses colon and rectum (C18-20) by default. Run with SITES=colon,rectum,anus
(any combination) for other definitions; non-default runs write base_year_2024_sites-....json. The Kong comparison always
uses C18-21. See ../README_cancers_and_sites.md. summarise.py now also writes table 1b (t4): our deaths scaled to Kong's 2022
totals by sex, in 2022 US$.
