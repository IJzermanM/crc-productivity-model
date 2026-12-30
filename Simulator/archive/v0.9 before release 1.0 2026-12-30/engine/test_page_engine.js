// Test: the page's calculation (sim_engine.js) against simulator_core.py (data/reference_results.json).
// Run from the Simulator folder:  node engine/test_page_engine.js
const fs = require("fs"), path = require("path");
const here = path.join(__dirname, "..");
global.window = {};
eval(fs.readFileSync(path.join(here, "data/sim_inputs.js"), "utf8"));
const SIM = window.SIM_INPUTS, E = require(path.join(here, "sim_engine.js"));
const ref = JSON.parse(fs.readFileSync(path.join(here, "data/reference_results.json"), "utf8"));
const isos = Object.keys(SIM.countries);
let worst = 0, n = 0, rows = [];
for (const key of Object.keys(ref.world)) {
  const [year, ret] = key.split("_").map(Number), intd = key.endsWith("_intd"), hours = key.endsWith("_hact") ? "actual" : "kong", altEarn = key.endsWith("_alt"), horizon = key.endsWith("_le") ? "le" : "ret";
  const o = {year, ret, sites: ["c", "r", "a"], paid: true, unpaid: true, growth: true, disc: 0.03, fp: 3, intd, hours, altEarn, horizon};
  const r = E.calcArea(SIM, isos, o).total, w = ref.world[key];
  const rel = {};
  for (const k of E.KEYS) { rel[k] = w[k] ? Math.abs(r[k] / w[k] - 1) : Math.abs(r[k]); worst = Math.max(worst, rel[k]); n++; }
  rows.push({key, deaths: Math.round(r.deaths), hc_paid_bn: +(r.hc_paid / 1e9).toFixed(3), hc_unpaid_bn: +(r.hc_unpaid / 1e9).toFixed(3), fc_bn: +(r.fc / 1e9).toFixed(3),
             max_rel_diff: Math.max(...Object.values(rel)).toExponential(2)});
}
// country level, three settings
let cworst = 0, cn = 0;
for (const key of Object.keys(ref.countries)) {
  const [year, ret] = key.split("_").map(Number), intd = key.endsWith("_intd"), hours = key.endsWith("_hact") ? "actual" : "kong", altEarn = key.endsWith("_alt"), horizon = key.endsWith("_le") ? "le" : "ret";
  for (const iso of isos) {
    const r = E.calc(SIM.countries[iso], SIM.meta, {year, ret, sites: ["c", "r", "a"], paid: true, unpaid: true, growth: true, disc: 0.03, fp: 3, intd, hours, altEarn, horizon}).total;
    const w = ref.countries[key][iso];
    for (const k of E.KEYS) { const d = Math.abs(w[k]) > 1e-9 ? Math.abs(r[k] / w[k] - 1) : Math.abs(r[k] - w[k]); if (!Number.isFinite(r[k])) cworst = Infinity; else cworst = Math.max(cworst, d); cn++; }
  }
}
console.table(rows);
console.log(`world: ${n} comparisons, largest relative difference ${worst.toExponential(2)}`);
console.log(`countries: ${cn} comparisons, largest relative difference ${cworst.toExponential(2)}`);
const ok = worst < 1e-3 && cworst < 1e-3;
console.log(ok ? "PASS (within 0.1%; values near zero compared absolutely)" : "FAIL");
if (!ok) process.exitCode = 1;
