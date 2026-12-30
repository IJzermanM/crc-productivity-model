# Change log: CRC productivity loss model and pages

Every change to the model, its data, the three pages (methods explainer, model development and validation, Productivity Loss Calculator) and the slides, newest first. Scientific decisions and their reasons are in DECISIONS.md. Older copies of changed files are in archive/.

Kinds of change: **Model** (changes numbers), **Data**, **Pages** (wording, layout, no numbers changed), **Tests**, **Docs**.

## Planned for release 1.0 (not yet made)
- Model: earnings counted from the same midpoint as years of life lost (age + 2.5); Kong's implementation (earnings from age + 2) kept as a benchmark setting. Expected about −5% on the 2024 total.
- Model: life-expectancy horizon weighted by the probability of surviving each year (UN WPP life tables).
- Model: default sites colon and rectum (C18–C20), anus (C21) as an option (to confirm); Kong benchmark run with C18–C21.
- Then: rerun sensitivity analyses, tornado plot, map, slides; before/after table; version number on all three pages.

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
