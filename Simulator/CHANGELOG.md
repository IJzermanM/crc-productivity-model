# Change log: CRC productivity loss model and pages

Every change to the model, its data, the three pages (methods explainer, model development and validation, Productivity Loss Calculator) and the slides, newest first. Scientific decisions and their reasons are in DECISIONS.md. Older copies of changed files are in archive/.

Kinds of change: **Model** (changes numbers), **Data**, **Pages** (wording, layout, no numbers changed), **Tests**, **Docs**.

## 31 December 2026
- Docs: version control. Private repository IJzermanM/crc-productivity-model holds the Simulator folder and the input files the model reads (DATA_SOURCES.md lists the raw data kept only in the project folder); its checks run on GitHub on every push and passed for release 1.0. The model now reads a small extract of the UN WPP life tables (engine/extract_life_tables.py), with identical results, because the full file (145 MB) exceeds GitHub's limit.
- Pages: release 1.0 pages pushed to the website repository (IJzermanM/OncoSystemsHub) on branch productivity-release-1.0, not yet merged into main (live site).

## Release 1.0, 30 December 2026
Three model changes, each against the release 0.9 snapshot (archive/v0.9 before release 1.0 2026-12-30/). World 2024, retirement at 65:

| Step | Deaths 15–64 | Years lost | Human capital, US$ bn | Friction cost, US$ bn | HC share under 50 |
|---|---|---|---|---|---|
| Release 0.9 (Kong's timing, colon + rectum + anus) | 273,030 | 2,823,100 | 57.31 | 0.703 | 47.1% |
| + midpoint timing (earnings from age + 2.5) | 273,030 | 2,823,100 | 54.40 (−5.1%) | 0.703 | |
| + colon and rectum only (anus optional) = **release 1.0** | 263,879 | 2,709,932 | **52.78** (−3.0%) | **0.682** | 48.6% |
| Life-expectancy horizon (scenario): 0.9 → 1.0 survival-weighted | 749,941 (15–84) | | 199.82 → 191.21 | 0.682 | |

- Model: earnings counted from the same midpoint as years of life lost: half a year at the age group's wage, then whole years, growth and discounting from the midpoint. Kong's implementation (earnings from age + 2, whole years) is a setting ("Timing within the age group") and the Kong benchmark (reference key `2022_65_kong`, `2024_65_kong`), which reproduces release 0.9 exactly.
- Model: life-expectancy horizon weighted by survival: UN WPP 2024 abridged life tables (l(x) at 15–100 and e(100), by sex; 2023 for 2024), log-linear within 5-year ages, exponential beyond 100, to age 110. New inputs `LX`, `LX_E100` in data/sim_inputs.json.
- Model: default sites colon and rectum (C18–C20); anus (C21) an option. Inputs carry `meta.version` 1.0 and the new defaults.
- Model: fixed in the rewrite before any results were made: friction cost under the life-expectancy horizon is counted once per death (no double weight).
- Data: reference results regenerated (data/reference_results.json); sensitivity analyses and scenarios rerun with release 1.0 defaults (engine/sensitivity_2024.py → data/sensitivity_2024.csv; figures/tornado_2024.png). New share of deaths under 50: 22.4% (sensitivity 20.2% / 24.6%: human capital ±3.6%, friction cost ±0.4%).
- Data: slide map redrawn (engine/map_hcm_gdp_2024.js → figures/hcm_map_2024.svg): HC loss 0.05% of world GDP; medians very high 0.049%, low 0.046%, high 0.031%, medium 0.027%.
- Comparisons: Kong 2022 unchanged (benchmark: total 1.007). Islami US 2023, colon and rectum, paid to life expectancy: US$17.4 bn (was 18.4) against 18.6, ratio 0.93; deaths under 50 US$5.2 bn (was 5.4) against 7.1, ratio 0.73. Bridge Kong 2022 US$49.5 bn → 2024 US$52.8 bn: +3.6 prices, +3.5 deaths, +0.4 employment, +0.4 model, −2.9 midpoint timing, −1.6 anus left out.
- Tests: page test 15,000 comparisons (largest difference 4·10⁻¹⁶) including the Kong benchmark; calc_check 26,784 values identical; independent regression run with Kong's timing and all three sites, without the life-expectancy horizon (6,108 cases, 2.5·10⁻¹⁵); new engine/test_v1_conventions.py (16 known-answer checks: midpoint, retirement-age group, discounting, survival weighting, friction cost under both horizons, default sites).
- Pages: calculator defaults colon + rectum (anus unchecked, labelled optional), new setting "Timing within the age group" (Midpoint / Kong's convention), life-expectancy pop-up says survival-weighted, year pop-up tells how to compare with Kong, results note shows Kong's timing when chosen; methods and development pages updated with release 1.0 numbers, technical note marked implemented; "Release 1.0 · 30 December 2026" in the eyebrow (methods, development) and the footer of all three pages.
- Slides: explainer step 2, validation ("with Kong's conventions"), 2024 results, map and comparison updated to release 1.0.

## 30 December 2026
- Pages: development page, technical note on timing within the 5-year age group (Kong's description vs their worked example; alignment planned for v1.0).
- Pages: wording after the reviewers' roadmap (no numbers changed): hours actually worked "about 0.6%" (was an outdated 1.5%); friction cost uses one friction period for all countries; unpaid work "not valued under this method" (not "has no value"); calculator pop-up: friction cost follows the retirement-age setting; development page terms "computational verification", "model-behaviour tests", face validity = external review; Islami gap for deaths under 50 (24% lower) shown beside the all-ages agreement; methods page: early onset defined by age at diagnosis, model outputs called deaths under 50.
- Docs: DECISIONS.md (decision log) and this change log started.
- Model (sensitivity analysis only): tornado row "deaths under 50 ±10%" (a count) replaced by the share of deaths under 50 with total deaths fixed (22.7% → 20.4% / 24.9%: human capital ±3.4%, friction cost ±0.3%). "+1 point" wage growth explained as each country's rate plus one percentage point.
- Pages: new model development and validation page (lc-productivity-development.html), added to the workspace menu: validation at a glance (Eddy et al. 2012), inputs, verification, sensitivity analyses (tornado plot, checks, scenarios), Kong and Islami comparisons, next steps. Methods page validation section shortened to a pointer.
- Model (sensitivity analysis): one-way sensitivity analyses of ten parameters and five scenarios for 2024 (data/sensitivity_2024.csv, figures/tornado_2024.png).
- Pages: calculator setting renamed "Years counted up to (human capital method)".
- Model: friction cost counts only deaths before the retirement age under both time horizons (employer perspective). World 2024 friction cost US$0.70 bn under either horizon. Reference results regenerated; inputs unchanged. Old files: archive/before FC cohort 2026-12-30/.
- Tests: page test compares values near zero and fails with a non-zero exit; engine/calc_check.py asserts; engine/independent_regression.py (reviewer's test with the friction cost rule) passes.
- Pages (review F20–F22): Over time shows 2022 as "reconstructed only"; map explains friction cost with unpaid work only; zero shown apart from "no data"; at least one site stays selected; regions are continents, not World Bank regions.
- Docs: independent review feedback stored (review feedback 2026-12-30/, issue register with responses). Review package sent (review package 2026-12-30/).
- Pages: methods page corrected: of 27 countries without ILOSTAT earnings, 21 from GDP per capita, 6 from their UN subregion.
- Slides: deck updated to explainer, validation, 2024 results, world map (% of GDP) and comparison with published estimates (Kong 2025; Islami 2026, colon and rectum, all ages and under 50; Kong 2022 → our 2024 bridge).

## 29 December 2026
- Pages: wording after the first external review: 2022 a reconstructed comparison; friction cost is output lost until replacement; "full employment" explained; production losses, not welfare cost; anus (C21) labelled; GDP for the map labelled as estimated; methods section 5 "Major assumptions and limitations".
- Pages: calculator: year selector (2022, 2024 default, 2030/2035 shown as coming), map by method, "% under 50" columns, Over time tab with charts (2024 only), results tables, pop-ups for settings and currency.
- Pages: methods explainer restructured (method first, projections 2030 and 2035 only, early-onset birth-cohort design).
- Model: life-expectancy horizon option (UN WPP 2024 life tables, deaths at 15–84). Earnings above 10× GDP per capita replaced from GDP (Solomon Islands, Syria). Missing inputs filled from Kong's UN subregions first.

## 28 December 2026
- Model: Kong's choices as the default: ILO modelled employment, earnings by 5-year age from ILOSTAT 10-year ratios, GDP-based earnings for countries without data, unpaid time at monthly earnings / 160 hours (actual hours as an option), China's alternative earnings as an option. Old files: archive/before Kong choices 2026-12-28/. Comparison: modelling outputs/validation Kong 2025/REPORT.md.

Earlier steps (base model for 2022 and 2024, retirement age 64–70, currencies, Monteiro and Kong validation) are described in README.md and modelling outputs/.
