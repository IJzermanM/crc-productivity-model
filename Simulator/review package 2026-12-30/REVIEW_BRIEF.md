# Review package: productivity loss from colorectal cancer deaths

Lancet Commission on Colorectal Cancer, burden of disease work stream. Prepared 30 December 2026 for an independent review of the model code.
Contact: Maarten IJzerman.

The model estimates the work lost when people die of colorectal cancer, by country, sex and 5-year age group, for 2024 (base year) and 2022 (comparison with Kong et al., JNCI 2025). It values paid work with the human capital method, unpaid work with the opportunity cost method, and paid work again with the friction cost method. The methods are explained in `lc-productivity-methods.html`; the calculator is `lc-productivity-impact.html`.

**What we ask:** check that the code does what the methods page says, that the numbers are right, and where it could break. Please read "Deliberate choices" first: those are decisions we made on purpose. You are welcome to argue against them, but please report them as questions, not as errors.

## Files

| File | What it is |
|---|---|
| `engine/simulator_core.py` | The model. Part 1 (lines 1–600) prepares the inputs from the raw data sources; Part 2, `calc()` (from line 602), does the calculation |
| `sim_engine.js` | The same calculation in JavaScript, used by the calculator page |
| `engine/test_page_engine.js` | Test: JavaScript against Python results |
| `engine/calc_check.py` | Runs `calc()` straight from `simulator_core.py` on the prepared inputs, checks it against the reference results, and writes the examples |
| `data/sim_inputs.json` (and `.js`) | Prepared inputs for 186 countries: deaths, employment, earnings, unpaid time, hours, wage growth, prices, life expectancy, and the source of each value (`src`) |
| `data/reference_results.json` | Python results for many settings, world and per country |
| `examples/five_countries_inputs.json` | Inputs for Germany, United States, Brazil, India, Nigeria and Central African Republic (earnings imputed from GDP) |
| `examples/five_countries_results.csv` | Results for those six countries under nine settings |
| `examples/germany_2024_by_age.csv` | Germany 2024, default settings, one row per sex and age group, with the inputs needed to recompute each row by hand |
| `lc-productivity-impact.html`, `lc-productivity-methods.html`, `lancet.css`, `lancet-nav.js` | The two web pages (open the calculator in a browser; maps and charts need internet for d3 from cdnjs) |

## How to run

```
python3 engine/calc_check.py        # Python 3.8+, standard library only
node engine/test_page_engine.js     # Node 16+, no packages
```

Both should report differences of about 1e-16 or 0. Part 1 of `simulator_core.py` (the input preparation) cannot run without the project's raw data sources (ILOSTAT, GLOBOCAN, UN WPP, World Bank, UN Women), which are not included; it can still be reviewed by reading. The data are available on request.

## The calculation (`calc()`, simulator_core.py from line 602)

For each country, sex s and 5-year age group a with D deaths:

- **Start age and years** (retirement age R, default 65; Kong's convention): a death starts at a + 2. Money is counted for each year x = a+2, …, R−1; years of working life lost = R − (a + 2.5). In the group containing R (R = 64 or 66–69), deaths are spread over single years and only those below R count.
- **Paid work, human capital:** Σ_t E(x) · W(x) · 12 · ((1+g)/(1+r))^t, with t = 0 at the start age.
- **Unpaid work, opportunity cost:** Σ_t U(x) · 24 · 365 · W(x)/160 · ((1+g)/(1+r))^t. U is the share of the day on unpaid work; 160 hours per month as Kong ("actual" hours as an option).
- **Friction cost:** E(a) · W(a) · 12 · FP/12 · ε, paid work only (FP = 3 months, ε = 0.8).
- E employment rate, W monthly earnings (US$), g real wage growth, r discount rate (3%).
- **Life-expectancy horizon (option):** deaths at 15–84; years to remaining life expectancy at a + 2.5, last year counted in part; after 65, the employment rate of ages 65+ and earnings of 60–64.
- **Currency:** 2024 US$; 2022 US$ = 2024 US$ × US CPI 2022/2024; international $ = US$ / (PPP / exchange rate).

## Deliberate choices

1. Kong et al.'s conventions: start at a + 2, ILO modelled employment in broad bands (15–24, 25–54, 55–64, 65+) applied to 5-year ages, 160 hours a month for unpaid work.
2. Earnings: ILOSTAT broad-band earnings scaled to 5-year ages with ILOSTAT 10-year ratios. Of the 27 countries without ILOSTAT earnings, 21 get a level from log GDP per capita (R² 0.82) and 6 the median of their UN subregion. Earnings above 10× GDP per capita (Solomon Islands, Syria) are treated as data errors.
3. Gross earnings of employees stand for all workers, including the informal sector; no fringe benefits.
4. Real wage growth (country mean 2012–2021) with a real 3% discount rate; the first year is not discounted.
5. Unpaid work is valued for everyone, employed or not, at the earnings of their own age and sex.
6. Friction cost covers paid work only and does not depend on the time horizon.
7. Colorectal cancer includes the anus (C18–C21), as in GLOBOCAN's "colorectum" and Kong; C21 is 3.4% of deaths at 15–64.
8. 2022 is a reconstructed comparison: the GLOBOCAN 2024 age pattern scaled to Kong's 2022 totals by sex (until GLOBOCAN 2022 deaths by age are available).
9. Missing inputs are filled from the median of the UN subregion (Kong's Table S1), then region and HDI tier, then HDI tier, with at least 3 donor countries.

## Validation so far

- Kong et al. 2022, world, retirement 65: total US$49.8 bn against 49.5 (ratio 1.007); years of working life lost 0.99; paid and unpaid by sex within 0.96–1.07.
- Islami et al. 2026, United States, colon and rectum, paid work to life expectancy: US$18.4 bn against 18.6 (all ages); per death under 50, US$1.19 m against 1.16 m from their own inputs under our rules.
- JavaScript against Python: 13,020 country results, largest relative difference 3e-16. `calc_check.py`: 23,044 values identical.

## Specific tasks

1. **Recompute Germany by hand** from `examples/five_countries_inputs.json` (or the columns in `germany_2024_by_age.csv`). A start: men aged 15–19, friction cost per death = 0.5224 × 2,974.81 × 12 × 3/12 × 0.8 = US$3,730. Please recompute the paid and unpaid loss per death for men aged 40–44 and women aged 55–59, and the totals.
2. **Code against text:** check each line of "The calculation" above against `calc()` and against `sim_engine.js`.
3. **Edge cases:** retirement 64 and 70, paid only and unpaid only, life-expectancy horizon, international $, a country with no deaths in a group, countries whose inputs are imputed (see `src`).
4. **Points we would like your view on:**
   - a. Money counts R − a − 2 whole years, but years lost are R − (a + 2.5): a half-year difference. This is our reading of Kong's convention. Is it right, and does it matter?
   - b. Under the life-expectancy horizon, friction cost also counts deaths at 65–84 (at the 65+ employment rate). Should it?
   - c. Friction cost uses employment and earnings at the lower bound of the age group, not at a + 2.
   - d. The first year is undiscounted and wage growth starts at t = 0.
5. **Part 1 (reading only):** gap filling (`_chain`, `fill`, lines ~81–110), earnings imputation and the plausibility rule (~286–300), ILO employment by year (~333–350), currency and price levels (`price_levels`, ~515).

## How to report

One row per finding:

| ID | File and line | What you found | Why it matters | Suggested fix | Type: error / question / style |
|---|---|---|---|---|---|

## Suggested split (two reviewers)

- **Reviewer A, the model:** `simulator_core.py` `calc()` against the methods page, the hand recomputation (task 1), points 4a–d.
- **Reviewer B, the calculator:** `sim_engine.js` and `lc-productivity-impact.html`: does each setting change what it should, do the tables, map and charts agree with the headline figures, edge cases (task 3), and Part 1 by reading (task 5).
