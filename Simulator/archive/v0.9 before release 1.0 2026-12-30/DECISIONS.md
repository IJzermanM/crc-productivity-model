# Decision log: CRC productivity loss model

One entry per scientific decision: date, decision, reason, status. Formula changes are made as separate versions with a before/after comparison (external review, 30 Dec 2026).

| Date | Decision | Reason | Status |
|---|---|---|---|
| 28 Dec 2026 | Follow Kong et al. for inputs: ILO modelled employment, ILOSTAT earnings with 10-year age ratios, GDP-based imputation, 160-hour month for unpaid time (actual hours as an option); ILOSTAT for every country, China included (alternative earnings as an option) | Comparability with Kong; no country treated differently | Implemented |
| 30 Dec 2026 | Friction cost counts only deaths before the retirement age under both time horizons | Employer perspective | Implemented |
| 30 Dec 2026 | Life expectancy kept as a time-horizon option for the human capital method only | Work at older ages may displace younger workers; retirement age preferred | Implemented |
| 30 Dec 2026 | Timing made consistent: earnings and years of life lost both counted from the midpoint of the 5-year age group (age + 2.5), as Kong does for years lost. Modelling the age distribution within the group would only matter with earnings by single year of age, which are not available (earnings are by 5-year group) | Reviewers M05: earnings now start half a year earlier than years lost (about +5%) | To implement in v1.0, with Kong's convention kept as the benchmark setting |
| 30 Dec 2026 | Kong et al. describe the midpoint for both years lost and wages, but their worked example counts 3 years at the first group's wage (earnings from age + 2). The current model reproduces that implementation; the v1.0 main estimate aligns earnings with the mortality midpoint, with Kong's implementation as a benchmark setting. A technical note is on the development page | Kong JNCI 2025, methods, "Lost wages" paragraph | Note added; change to implement in v1.0 |
| 30 Dec 2026 | Modelling the distribution of age at death within the 5-year group: not now; only useful for probabilistic simulation, since earnings are by 5-year group | No change in the point estimate | Deferred |
| 30 Dec 2026 | Life-expectancy horizon weighted by the probability of surviving each year (UN WPP life tables) instead of a fixed number of remaining years | Reviewers M04; methodologically sounder | To implement in v1.0 |
| 30 Dec 2026 | Extensions (absenteeism, presenteeism, informal care) use the year of diagnosis (incidence cohort). The mortality output stays deaths in a year; projected deaths in year t are to be derived from incidence in earlier years (t−10 … t−1) with survival | Morbidity estimates rest on incidence, not mortality; reviewers section 8 | Design for v2.0; projections route for v1.1–1.2 |
| 30 Dec 2026 | Anal cancer (C21) kept as an option; sites stay separately selectable so other cancers (e.g. lung) can be added | Team choice; extensibility | To confirm: default colon + rectum (C18–C20), anus optional; Kong benchmark run with C18–C21 |
| 30 Dec 2026 | Model outputs called "deaths under 50", not "early-onset cancer" (defined by age at diagnosis) | Reviewers M03 | Implemented in wording |
