# Design note: absenteeism and presenteeism (next stage, not built)

Draft for discussion, 28 December 2026 (Boman et al. added the same day). To be built after the base model is final. The base model counts only deaths. This note sets out what is needed to add the
productivity lost by people who live with colorectal cancer (CRC) while of working age.

## 1. Who is counted

- New cases of working age in the year, by country, sex and 5-year age (GLOBOCAN 2024 cases are already in
  data sources/epidemiological data/2024 IARC data from Hyuna/; GLOBOCAN 2022 for Kong's year).
- Survivors in later years after diagnosis (years 2-5), if the effects last beyond the first year. GLOBOCAN 5-year
  prevalence is in the folder only in two broad age bands (0-49, 50-85), so prevalence by 5-year age would need
  estimating from cases and survival.
- Only people employed at diagnosis lose paid work: cases x employment rate by sex and age (ILOSTAT, as now).
- People who die in the same year must not be counted twice: their absence before death and their death.

## 2. What is lost (the four components of Pearce et al. 2015)

| Component | Meaning | Human capital | Friction cost |
|---|---|---|---|
| Temporary time off | Absence during diagnosis and treatment, then return to work | days absent x daily earnings | days absent, capped at the friction period, x daily earnings x 0.8 |
| Reduced hours | Back at work, but fewer hours | hours lost x hourly earnings, for as long as it lasts | hours lost within the friction period (or not counted, a choice) |
| Permanent exit | Stops working because of the cancer | remaining working years to retirement, as for a death but for a survivor | one friction period, as for a death |
| Presenteeism | At work, but less productive | share of productivity lost x earnings x duration | not counted: friction cost does not capture presenteeism (Pearce et al. 2015) |

Pearce et al. (head and neck cancer, Ireland) found that permanent time off drove the human capital result, while
temporary time off was 73% of the friction cost total. The same pattern is likely for CRC, which makes the choice of
method matter here as much as for deaths.

## 3. Parameters to find (literature)

For each component, by stage or treatment if possible, and ideally by country income group:
- share of employed patients affected;
- duration (days absent; months or years of reduced hours; share of working time lost at work);
- share who stop working permanently, and when.

Starting points: Boman et al. 2024 (section 3a, CRC-specific, Sweden), Pearce et al. 2015 (in demonstration studies/),
the Irish CRC work of Hanly, Sharp and colleagues, and return-to-work studies after CRC. Values from high-income countries would have to be carried over to other
countries, which is the main weakness and needs a stated rule.

## 3a. Boman et al. 2024 (Sweden): the first CRC-specific source

Boman SE, Hed Myrberg I, Bruze G, et al. Earnings and work loss after colon and rectal cancer: a Swedish nationwide
matched cohort study. eClinicalMedicine 2024;75:102770 (demonstration studies/Boman_eClinMed_2024.pdf).
8,863 patients aged 20-60, curatively treated stage I-III (3,591 colon, 2007-2016; 5,272 rectal, 1995-2016), each
matched to six people from the general population. Work loss = sick leave plus disability pension (Swedish registers).

Mean months of work loss per year (Table 2, unadjusted; in brackets the excess over the matched comparators):

| Group | Year before | Year of diagnosis | Year 1 | Year 2 | Year 3 | Excess months, years 0-3 |
|---|---|---|---|---|---|---|
| Colon cancer | 1.63 | 3.67 (+2.00) | 3.74 (+2.02) | 2.65 (+0.88) | 2.60 (+0.77) | 5.7 |
| Rectal, no neoadjuvant RT | 1.61 | 3.61 (+1.94) | 3.87 (+2.15) | 2.96 (+1.19) | 2.97 (+1.14) | 6.4 |
| Rectal, neoadjuvant RT | 1.41 | 4.37 (+2.70) | 5.21 (+3.49) | 3.58 (+1.81) | 3.40 (+1.57) | 9.6 |
| Matched comparators | 1.59 | 1.67 | 1.72 | 1.77 | 1.83 | – |

Other results:
- Share with any work loss: 83-84% in the year of diagnosis (25-30% the year before); in year 1, 78% (rectal) and
  70% (colon) against 28-29% for comparators; after 5 years still about 44% against 28-30%.
- Earnings (median, 2020 euros), year before to year after diagnosis: colon 31,319 to 23,924; rectal 32,636 to
  22,647. In year 1 they were 7,989 (colon) and 9,463 (rectal) below the comparators, and never fully recovered
  within 5 years. Disposable income hardly fell, because Swedish benefits made up the difference.

How it could feed the simulator:
- Temporary absence and partial exit, human capital: excess months by year since diagnosis x employment rate x
  monthly earnings, for working-age survivors. Over the year of diagnosis and the next three years this is about
  5.7 excess months (colon), 6.4 (rectal without radiotherapy) and 9.6 (rectal with neoadjuvant radiotherapy).
- Friction cost: only absence within the friction period counts, so mainly the first year.
- Alternative: the earnings gap against comparators (about 8,000-9,500 euros in year 1) measures lost paid work
  directly and already includes reduced hours. It cannot be split into absence and reduced hours, and it is in
  Swedish earnings, so it would be used as a share of earnings (about a quarter to a third in year 1).

Limits for our use:
- Sweden only, with a generous welfare system; work loss in countries without sick pay may look different (people
  may keep working, or lose their job).
- Stage I-III, curatively treated; no stage IV, and recurrences are censored, so it understates work loss across
  all patients.
- Sick-leave spells under 15 days are paid by the employer and not in the register, so short absences are missed.
- Months of work loss do not say whether leave was full-time or part-time.
- Ages 20-60 only.

## 4. How it fits the simulator

- Same inputs as now for earnings, employment, hours, wage growth, discount rate and retirement age.
- Same controls; one more choice: "include morbidity (absence, reduced hours, permanent exit, presenteeism)".
- Unpaid work: whether reduced unpaid time of survivors is counted (Kong count unpaid work for deaths only).
- Results reported separately from deaths, so the Kong replication stays visible.

## 5. Decisions for the team

1. First year only, or years 2-5 after diagnosis as well?
2. Which parameter sources, and the rule for carrying high-income values to other countries.
3. Whether reduced hours count under friction cost.
4. Whether presenteeism is shown as a separate, clearly marked estimate (evidence is thin).
5. Whether survivors' unpaid work is included.
