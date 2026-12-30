# Simulator: future productivity loss from colorectal cancer

This folder is the working copy of the simulator as it is presented. Make changes to the pages here.

Record of all changes: CHANGELOG.md. Scientific decisions and reasons: DECISIONS.md.

## Pages
- lc-productivity-impact.html: the simulator: one year (2022 or 2024), human capital and friction cost, retirement age 64-70,
  paid / unpaid / both, by area; plus the earlier Kong validation tables (folded away at the bottom)
- lc-productivity-methods.html: the methods explainer that goes with it
- lancet.css, lancet-nav.js: styling and workspace tab bar the pages need. These are COPIES; the originals stay in
  website templates/lancet-workspace/site-files/ because the other workspace pages use them too. If you change
  either one, copy it back there.

## Calculation
- sim_engine.js: the page's calculation (loaded by lc-productivity-impact.html).
- engine/simulator_core.py: the same calculation in Python; also builds the page's input files.
  Run: python engine/simulator_core.py  (from this folder or anywhere; it finds the project folder itself)
  Writes data/sim_inputs.json, data/sim_inputs.js and data/reference_results.json.
- engine/test_page_engine.js: checks that the page gives the same results as the Python engine.
  Run: node engine/test_page_engine.js  (from this folder)
- To use GLOBOCAN 2022 deaths: put a CSV named *GLOBOCAN*2022*.csv, laid out like the 2024 file (iso3, site, sex,
  age_group, deaths), anywhere under data sources/epidemiological data/, then re-run simulator_core.py.

- Currency: US$ of the year, or international $ (PPP) of the year. Price levels from data sources/prices/
  (World Bank PPP conversion factors and exchange rates, 2022 and 2024); rules in price_levels() in simulator_core.py.

## Data (data/)
- sim_inputs.js / sim_inputs.json: per-country inputs for 2022 and 2024 (made by simulator_core.py; the page reads the .js)
- reference_results.json: Python results for every retirement age 64-70, both years, for the test
Copies of the model outputs the tool shows or will use, as of 2 Dec 2026:
- base_section.html: the tables shown on the impact page (made by summarise.py)
- impact_data.json, impact_inputs.json: per-country data for the scenario controls (made by build_impact_data.py)
- base_year_2024.json, base_year_2024_nogrowth.json: base-year results per country (made by base_year_2024.py)
The scripts that make them stay in modelling outputs/productivity base year/. After re-running them, copy the new
outputs here.

## Publishing
To put a new version on the OncoSystems Hub workspace, copy the two lc-productivity-*.html pages, sim_engine.js and
data/sim_inputs.js (keeping the data/ folder), and lancet.css / lancet-nav.js if changed, into the root of the OncoSystemsHub repo, as described in
website templates/lancet-workspace/README.md.

Validation against Monteiro dos Santos 2026 (Brazil): modelling outputs/validation Monteiro 2026/.

Next stage (absenteeism and presenteeism): absenteeism_presenteeism_design.md.

## Change of 28 Dec 2026: Kong's choices as the default
- Unpaid time valued at monthly earnings / 160 hours (option on the page: hours actually worked).
- Employment: ILO modelled estimates (data sources/wage data/ILOSTAT download 2026-12-28); E and E65 in sim_inputs are now per year ("2022", "2024").
- Earnings: new W5 (sex x 5-year age 15-64) = broad-band earnings x ILOSTAT 10-year-band ratios; W (3 bands) kept for reference.
- Countries without ILOSTAT earnings: level from log GDP per capita. Sensitivities in Python: EMP_SOURCE=survey, EARN_IMPUTE=median.
- China's earnings: ILOSTAT by default; W5_alt (average with non-private urban units, x 1.35) behind a page switch.
- 29 Dec: missing inputs filled from Kong's UN subregions first (data sources/regions/un_subregions_kong.csv); FILL_BY=region_tier reverts.
- The previous engine, pages and inputs are in archive/before Kong choices 2026-12-28 (for reference only; the page there
  expects the old input format). Results of both versions: modelling outputs/validation Kong 2025/REPORT.md.

- 29 Dec: time horizon option: retirement age (default) or remaining life expectancy (UN WPP 2024 life tables, deaths 15-84; calc(horizon="le")). World map (d3 and world-atlas from public CDNs). Earnings above 10x GDP per capita replaced from GDP (Solomon Islands, Syria).

### 29 Dec 2026 (evening): credibility wording after external review
- Both pages: 2022 called a reconstructed comparison (GLOBOCAN 2024 age pattern scaled to Kong totals), not a replication; friction cost = output lost until a worker is replaced (not employer cost); human capital "full employment" explained as no replacement of lost output, employment rates still applied; unpaid work and human capital horizon to retirement or life expectancy; friction period independent of horizon.
- Scope: production losses, not full welfare cost; unpaid work valued at local wages does not mean it is worth less in poorer countries.
- Anus (C21) labelled as part of GLOBOCAN colorectum and Kong (3.4% of deaths, 3.0% of loss); C18-C20 remains a setting. Map: GDP labelled as estimated. Methods section 5 renamed "Major assumptions and limitations".
- Backups: ~/work/impact.before_cred.html, methods.before_cred.html (VM).

### 30 Dec 2026: review package
- Simulator/review package 2026-12-30/ (and .zip): code, prepared inputs, reference results, calc_check.py (runs calc() from simulator_core.py without raw data), six-country examples, Germany by age, REVIEW_BRIEF.md with deliberate choices, validation, tasks and points to check.
- Methods page: corrected "27 countries ... from GDP" to 21 from GDP + 6 from UN subregion median.

### 30 Dec 2026: independent review feedback
- Feedback in review feedback 2026-12-30/ (review, issue register with developer responses, independent_regression.py). Verdict: engine numerically consistent; 6,972 independent cases pass.
- Fixed: F02 text (friction cost under life-expectancy horizon counts deaths 65-84), F18 tests (zero values, non-zero exit; engine/calc_check.py added), F20 (2022 reconstructed only in Over time), F21 (map message for friction cost with unpaid only, zero vs no data, at least one site), F22 regions are continents, not World Bank regions. Documented: F01 half-year convention (~5%), F04 life-expectancy horizon limits.
- Open: ETL validation (F08-F13, F16, F17), CAF 2022 life table (F03), Nigeria wages/PPP (F14), 2022 GDP proxy (F15), provenance panel (F23), sensitivity settings (F01, F24), decision on friction cost cohort under life expectancy (F02).
- Run: python3 "review feedback 2026-12-30/independent_regression.py" .  (from the Simulator folder)

### 30 Dec 2026: friction cost cohort (F02 decision)
- Friction cost counts only deaths before the retirement age under both horizons (employer perspective). simulator_core.py calc(), sim_engine.js, reference_results.json regenerated (sim_inputs.json unchanged, hash checked), both pages updated. engine/independent_regression.py = reviewer script with this rule; PASS. Old files in archive/before FC cohort 2026-12-30/.

### 30 Dec 2026: model development and validation page
- New lc-productivity-development.html (added to lancet-nav.js): validation by ISPOR-SMDM type (Eddy 2012), inputs and gap filling, verification, face validity (one-way sensitivity analyses, tornado plot figures/tornado_2024.png, data/sensitivity_2024.csv), scenarios, Kong and Islami comparisons, next steps. Methods page: validation section shortened to a pointer; calculator links to the new page.
- When publishing the website: also copy lc-productivity-development.html, figures/tornado_2024.png and the updated lancet-nav.js.

### 30 Dec 2026: release 1.0
- Midpoint timing, survival-weighted life-expectancy horizon, default sites colon + rectum. Before/after table and details in CHANGELOG.md; decisions in DECISIONS.md.
- New scripts: engine/test_v1_conventions.py, engine/sensitivity_2024.py, engine/map_hcm_gdp_2024.js. Run all checks from the Simulator folder: `python3 engine/simulator_core.py` (rebuilds inputs and references), `node engine/test_page_engine.js`, `python3 engine/calc_check.py`, `python3 engine/independent_regression.py .`, `python3 engine/test_v1_conventions.py`, `python3 engine/sensitivity_2024.py`.
- When publishing the website: copy the three pages, lancet-nav.js, sim_engine.js, data/sim_inputs.js (now with life tables) and figures/tornado_2024.png.
