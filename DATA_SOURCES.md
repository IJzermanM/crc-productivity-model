# Data sources

## In this repository

The files the model reads, as on 30 December 2026 (sha256, first 16 characters). `simulator_core.py` reads these and nothing else.

| File | MB | sha256 |
|---|---|---|
| `data sources/epidemiological data/2024 IARC data from Hyuna/CRC_age_specific_GLOBOCAN2024.csv` | 2.15 | `052f3ae13258a119` |
| `data sources/epidemiological data/CRC_epi_master_GLOBOCAN2024.json` | 0.11 | `7d0a3a765fb9691f` |
| `data sources/epidemiological data/UN WPP/life_expectancy_wpp2024_2022_2023.csv` | 0.53 | `ec795c430035379e` |
| `data sources/epidemiological data/UN WPP/wpp2024_life_table_2022_2023_extract.csv` | 0.60 | `138f6b402e3bb7dc` |
| `data sources/gdp_per_capita_wb.csv` | 0.00 | `f2efcea67be48b78` |
| `data sources/prices/worldbank_ppp_fx_2022_2024.csv` | 0.01 | `baf31dad4fd0a293` |
| `data sources/regions/un_subregions_kong.csv` | 0.01 | `909de3b285e7887e` |
| `data sources/wage data/ILOSTAT download 2026-12-28/EAP_2WAP_SEX_AGE_RT_A.csv.gz` | 1.77 | `308cc37756c3f3aa` |
| `data sources/wage data/ILOSTAT download 2026-12-28/EAR_EMTA_SEX_AGE_NB_A.csv.gz` | 0.55 | `b7876b23422369f8` |
| `data sources/wage data/ILOSTAT download 2026-12-28/UNE_2EAP_SEX_AGE_RT_A.csv.gz` | 0.56 | `9a349f76f34d2dd8` |
| `data sources/wage data/ILOSTAT_wages_master.json` | 1.24 | `f36a4b2fa578d710` |
| `data sources/wage data/countries.json` | 0.02 | `f31f4d7501164281` |
| `modelling outputs/productivity base year/earnings_sex_age.csv` | 11.99 | `e84ddf63ac0c6052` |
| `modelling outputs/productivity base year/employment_sex_age5.csv` | 8.21 | `0ed2ebc396f4d9ae` |
| `modelling outputs/productivity base year/hours_sex_age.csv` | 1.39 | `503c094346df9c16` |
| `modelling outputs/productivity base year/unpaid_time_sdg541.csv` | 0.23 | `54f1700b52e01b45` |
| `modelling outputs/productivity base year/unpaid_unwomen_2023.csv` | 0.01 | `32980c07fdc34b57` |
| `modelling outputs/productivity base year/unw/name2iso.json` | 0.00 | `69ab06e9e31187f9` |
| `modelling outputs/productivity base year/wage_growth_and_conversion.csv` | 0.02 | `4a56ffffb0dda0d9` |
| `modelling outputs/productivity base year/who_deaths_sex_age.csv` | 0.07 | `72ee938a1ecd197c` |
| `modelling outputs/projections v1/who_age_profile.json` | 0.00 | `7d433c1dbe7aa575` |
| `modelling outputs/projections v1/wpp2024_pop_5yr_1985_2052.csv` | 5.23 | `7c4b16679007efc0` |
| `modelling outputs/projections v3/projections_v3.json` | 1.22 | `f94e1f4b0f37c004` |

Sources: GLOBOCAN 2024 deaths by country, sex, age and site (IARC, shared with the Commission: check with IARC before sharing outside the Commission); ILOSTAT (employment, unemployment and earnings, download 28 December 2026); UN SDG 5.4.1 and UN Women (unpaid time); World Bank (GDP per capita, PPP and exchange rates); UN World Population Prospects 2024 (population, life tables); UN subregions as in Kong et al. (2025), supplement Table S1.

`data sources/epidemiological data/UN WPP/wpp2024_life_table_2022_2023_extract.csv` is made by `Simulator/engine/extract_life_tables.py` from the full abridged life tables below.

## Not in this repository

Kept only in the project folder (about 1.7 GB; some files exceed GitHub's 100 MB limit):

- UN WPP 2024 abridged life tables, `WPP2024_Life_Table_Abridged_Medium_1950-2023.csv.gz` (145 MB; the extract above holds the rows used), and population by age, other variants.
- WHO Mortality Database, ICD-10 parts (`Morticd10_part1`–`6`), used to prepare `modelling outputs/productivity base year/who_deaths_sex_age.csv`.
- CI5plus cancer registry data (IARC), for the planned incidence projections.
- Other downloads and literature in `data sources/`.

If the epidemiology work is split into its own module (reviewers' roadmap), its raw data can go to a data store with this kind of manifest rather than into git.
