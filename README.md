# CRC productivity loss model (Lancet Commission on Colorectal Cancer)

Model, inputs, tests and pages behind the **Productivity Loss Calculator**: lost paid and unpaid work from colorectal cancer deaths, by country, sex and 5-year age group, with the human capital method (paid work), the opportunity cost method (unpaid work) and the friction cost method (paid work). Burden of disease work stream, Lancet Commission on Colorectal Cancer.

Release: **1.0 (30 December 2026)**. What changed and why: `Simulator/CHANGELOG.md` and `Simulator/DECISIONS.md`.

Private repository; working draft, not for citation. Some inputs are shared with the Commission and must not be redistributed (see `DATA_SOURCES.md`).

## Layout

The folders mirror the project folder on the lead's computer, so the code's paths work in both places.

```
Simulator/                       the model and its pages
  engine/simulator_core.py         builds the inputs (data/sim_inputs.json/.js) and reference results; calc() is the model
  sim_engine.js                    the same calculation in JavaScript, run by the calculator page
  lc-productivity-methods.html     methods explainer
  lc-productivity-development.html model development and validation
  lc-productivity-impact.html      Productivity Loss Calculator
  data/                            prepared inputs, reference results, sensitivity analyses
  figures/                         tornado plot, slide map
  engine/test_*.js|py, calc_check.py, independent_regression.py   tests
  archive/                         snapshots from before version control (read-only history)
  review package 2026-12-30/, review feedback 2026-12-30/          external code review
data sources/                    the raw inputs the model reads (small files only)
modelling outputs/               prepared inputs from earlier steps, with the scripts that made them
```

## Run the checks

From the repository root (Python 3.10+ with pandas and numpy; Node 18+):

```
cd Simulator/engine && python3 simulator_core.py && cd ../..     # rebuilds inputs and reference results
node Simulator/engine/test_page_engine.js                          # JavaScript against Python
python3 Simulator/engine/calc_check.py                             # Python against stored references
python3 Simulator/engine/independent_regression.py Simulator      # external reviewer's independent implementation
python3 Simulator/engine/test_v1_conventions.py                    # known-answer checks for release 1.0
python3 Simulator/engine/sensitivity_2024.py                       # sensitivity analyses -> data/sensitivity_2024.csv
```

A rebuild gives identical inputs; reference results can differ in the last binary digit (about 1e-16) with other numpy versions. The same checks run on every push (`.github/workflows/checks.yml`).

## Working with this repository

- One change per commit, with a line in `Simulator/CHANGELOG.md`; a scientific decision also gets a row in `Simulator/DECISIONS.md`.
- A change that moves results is a new release (1.1, 1.2, ...): regenerate the reference results, rerun the sensitivity analyses, and put a before/after line in the change log. Tag releases (`v1.0`, ...) on GitHub under Releases, "Draft a new release" (tags cannot be pushed from Claude's sessions).
- Work on a branch and merge when the checks pass.

## Publishing to oncosystemshub.org

The website is a separate repository (`IJzermanM/OncoSystemsHub`, Cloudflare Pages, every push to `main` goes live). Only these files are copied there:

```
Simulator/lc-productivity-methods.html, lc-productivity-development.html, lc-productivity-impact.html
Simulator/sim_engine.js, Simulator/data/sim_inputs.js, Simulator/figures/tornado_2024.png
```

The website's own `lancet-nav.js` and `lancet.css` are kept there; the copies here are for local viewing.
