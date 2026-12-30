# Kong comparison: men's unpaid gap and regional pattern (28 Dec 2026)

Setting: 2022, GLOBOCAN 2024 deaths scaled to Kong's 2022 totals by sex, C18-21, retirement 65, 3% discount, 2022 US$.
Kong figures: Kong et al., JNCI 2025, Table 2 and supplement Tables S4 and S8. "Without wage growth" = Kong / 1.205.
Code: run in the Claude Science kernel with Simulator/engine/simulator_core.py (calc), UNPAID_ALL_UNW switch for scenario C.

## 1. Ratio to Kong by sex and kind of work, four alternative assumptions

|                                                        |   ('Men', 'paid') |   ('Men', 'unpaid') |   ('Women', 'paid') |   ('Women', 'unpaid') |
|:-------------------------------------------------------|------------------:|--------------------:|--------------------:|----------------------:|
| ('A current model', 'off')                             |              1.02 |                0.93 |                1.06 |                  1.03 |
| ('A current model', 'on')                              |              0.98 |                0.89 |                1.01 |                  1.01 |
| ('B hourly value at 40 h/week', 'off')                 |              1.02 |                0.93 |                1.06 |                  0.9  |
| ('B hourly value at 40 h/week', 'on')                  |              0.98 |                0.89 |                1.01 |                  0.88 |
| ('C UN Women unpaid time for all', 'off')              |              1.02 |                0.95 |                1.06 |                  1.02 |
| ('C UN Women unpaid time for all', 'on')               |              0.98 |                0.91 |                1.01 |                  1    |
| ('D both B and C', 'off')                              |              1.02 |                0.95 |                1.06 |                  0.9  |
| ('D both B and C', 'on')                               |              0.98 |                0.92 |                1.01 |                  0.88 |
| ('E flat UN Women level, all ages', 'off')             |              1.02 |                0.84 |                1.06 |                  0.95 |
| ('E flat UN Women level, all ages', 'on')              |              0.98 |                0.8  |                1.01 |                  0.92 |
| ('E flat UN Women level, all ages + 40 h/week', 'off') |              1.02 |                0.84 |                1.06 |                  0.84 |
| ('E flat UN Women level, all ages + 40 h/week', 'on')  |              0.98 |                0.8  |                1.01 |                  0.81 |

- A current model; B hourly value of unpaid time at 40 h/week instead of hours actually worked; C UN Women/Pardee 2023 unpaid-time level
  for all countries (survey age pattern kept); D = B + C; E UN Women level flat across ages (no age pattern), as Kong's text suggests.
- Men's paid work and both kinds of work for women match Kong. Only men's unpaid work is low (0.89 with growth, 0.93 without).
- Neither the hourly value (B) nor the unpaid-time source (C, E) closes it: B leaves men unchanged, C adds 2.5 points, E makes it worse.
- Men's paid-to-unpaid ratio is 1.95 here vs 1.76 in Kong (women 0.69 in both). That ratio does not depend on wages, only on
  employment, hours worked and unpaid time, so the gap points at men's employment rates (survey-based here, ILO modelled in Kong;
  China imputed here) or men's unpaid hours. Next test: ILO modelled employment.

## 2. Loss per death by region (ours: colorectal; Kong: all cancers)

| region           | wage_growth   |   deaths |   ypll_per_death |   paid_per_death |   unpaid_per_death |   total_per_death |   kong_all_cancers |   ratio |
|:-----------------|:--------------|---------:|-----------------:|-----------------:|-------------------:|------------------:|-------------------:|--------:|
| Northern America | True          |    18569 |            10    |           477968 |             361683 |            839650 |             629174 |    1.33 |
| Northern Europe  | True          |     5487 |             9.37 |           299361 |             262776 |            562137 |             422753 |    1.33 |
| Eastern Asia     | True          |    74811 |             9.18 |            81183 |              57471 |            138654 |             176615 |    0.79 |
| Southern Europe  | True          |     8354 |             8.06 |           168136 |             165222 |            333359 |             306325 |    1.09 |
| Northern America | False         |    18569 |            10    |           446006 |             337203 |            783209 |             522136 |    1.5  |
| Northern Europe  | False         |     5487 |             9.37 |           290621 |             255620 |            546241 |             350832 |    1.56 |
| Eastern Asia     | False         |    74811 |             9.18 |            54299 |              35046 |             89345 |             146568 |    0.61 |
| Southern Europe  | False         |     8354 |             8.06 |           158192 |             156423 |            314615 |             254212 |    1.24 |

- Not a US problem only: Northern America and Northern Europe are both 1.33x Kong (with growth), Eastern Asia 0.79x.
  The world total matches Kong because these errors offset.
- Inputs (2024 US$/month, men 25-54): USA 7,364; Netherlands 7,069; UK 4,876; Canada 5,018; China 818 (employment imputed).
- Checks for tomorrow: does the ILOSTAT US earnings series cover full-time workers only? Which Chinese series is in ILOSTAT
  (urban units vs private units)? China has no ILOSTAT employment by age, so it takes a regional median.
- Caveat: Kong reports per-death values only for all cancers, which differ in age at death from colorectal cancer.
