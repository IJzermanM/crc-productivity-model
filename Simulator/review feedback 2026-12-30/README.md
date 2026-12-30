# CRC simulator — independent review feedback package

Review of the 30 December 2026 package. Intended for the model developer and website designer.

## Summary
The Python calculation and JavaScript port are numerically consistent with the documented equations. All 6,972 independently tested country–scenario combinations passed. The recommendations concern data preparation and uncertainty, methodological conventions, presentation, and future robustness — rather than a need to rewrite the calculation engine.

## Suggested review order

1. **F02, F21, F22** — Correct the website inconsistencies, terminology and handling of zero/missing/not-applicable results.
2. **F03, F08, F09, F10, F14, F23** — Verify the underlying life table for Central African Republic, Nigerian wages and PPP, data selection, earnings imputation and country-level input provenance.
3. **F01, F04, F24** — Discuss the time horizon, half-year convention and alternative valuations as methodological choices.
4. **F07, F15, F20** — Clarify reconstructed 2022 data and prevent misleading historical comparisons.
5. **F18, F19, F11–F13, F16–F17** — Improve automated tests, separate calculation from data preparation, validate inputs and make ingestion robust.
6. **F05, F06** — Document minor timing and code conventions.

The issue register uses P1 (resolve or explicitly qualify before publication), P2 (important robustness/clarity), and P3 (cleanup). Proposed fixes are recommendations, not instructions to change deliberate methodological choices without scientific approval.

## Contents

- CRC_simulator_independent_review.md — detailed findings, numerical results and methodological assessment; 24 issues with references to original files and lines.
- developer_issue_register.csv — prioritized issue register with editable status, assigned-to and developer response columns; opens in spreadsheet software.
- independent_regression.py — independent numerical oracle with synthetic cases and Python–JavaScript parity checks. Standard Python library; Node.js optional. Requires the original simulator package but does not modify it.
- regression_test_results.txt — test output reproduced from the supplied model on the six-country sample.

## Running the tests

From any directory, after extracting this feedback ZIP and retaining the original simulator package separately:

```bash
python3 independent_regression.py "/path/to/review package 2026-12-30"
```

By design, the test imports only the calculation segment of the original engine to avoid dependencies on missing raw data. If the engine is refactored, this extraction may need to be updated.

## Scope

Numerical behaviour was tested against the prepared inputs for Germany, United States, Brazil, India, Nigeria and Central African Republic. The upstream raw source files were not included and the web pages were inspected as source code, not rendered in a live browser. Therefore data anomalies and conditional ingestion risks require developer validation. The original source code and datasets are not included in this feedback package and have not been modified.
