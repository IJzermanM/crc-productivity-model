// Slide map: 2024 human capital loss as % of GDP by country (release 1.0 defaults). Run: node engine/map_hcm_gdp_2024.js <Simulator folder> (needs d3, topojson-client, world-atlas).
const fs = require("fs"), path = require("path");
const dir = process.argv[2];
const d3 = require("d3"), topojson = require("topojson-client"), W0 = require("world-atlas/countries-110m.json");
const SIM = JSON.parse(fs.readFileSync(path.join(dir, "data/sim_inputs.json"), "utf8")), M = SIM.meta, E = require(path.join(dir, "sim_engine.js"));
const o = {year: 2024, ret: 65, sites: ["c", "r"], paid: true, unpaid: true, growth: true, disc: 0.03, fp: 3, elast: 0.8, intd: false, hours: "kong", altEarn: false, horizon: "ret", timing: "midpoint"};
const rows = {}, BY = {}; let H = 0, G = 0;
for (const [i, c] of Object.entries(SIM.countries)) {
  const t = E.calc(c, M, o).total, h = t.hc_paid + t.hc_unpaid; H += h;
  if (c.gdp24_bn) G += c.gdp24_bn * 1e9;
  rows[i] = {i, name: c.name, tier: c.tier, h, d: t.deaths, pct: c.gdp24_bn ? 100 * h / (c.gdp24_bn * 1e9) : null}; BY[c.m49] = i;
}
const vs = Object.values(rows).map(r => r.pct).filter(v => v != null && v > 0);
const cols = ["#e6edf7", "#c3d3ea", "#94b0d6", "#5f86bb", "#335f99", "#16345f"], q = d3.scaleQuantile().domain(vs).range(cols);
const feats = topojson.feature(W0, W0.objects.countries).features.filter(f => f.id !== "010");
const proj = d3.geoNaturalEarth1().fitSize([1200, 600], {type: "FeatureCollection", features: feats}), gp = d3.geoPath(proj);
let svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 600" width="1200" height="600"><g stroke="#F6F4EF" stroke-width="0.6" stroke-linejoin="round">';
for (const f of feats) { const i = BY[f.id], r = i && rows[i]; const fill = r && r.pct != null && r.pct > 0 ? q(r.pct) : "#e2ded5"; const d = gp(f); if (d) svg += `<path d="${d.replace(/(\d+\.\d)\d+/g, "$1")}" fill="${fill}"/>`; }
svg += "</g></svg>"; fs.writeFileSync(path.join(dir, "figures/hcm_map_2024.svg"), svg);
const th = q.quantiles(), lab = cols.map((c, k) => [c, (k ? th[k - 1] : d3.min(vs)).toFixed(3), (k === 5 ? d3.max(vs) : th[k]).toFixed(3)]);
console.log("legend (dark first):", lab.reverse().map(x => x.join(" ")).join(" | "));
const med = {}; for (const t of ["low", "medium", "high", "vhigh"]) med[t] = d3.median(Object.values(rows).filter(r => r.tier === t && r.pct != null).map(r => r.pct)).toFixed(3);
console.log("medians", med, "world %", (100 * H / G).toFixed(3), "H", (H / 1e9).toFixed(2), "GDP tn", (G / 1e12).toFixed(1), "US+CHN share", ((rows.USA.h + rows.CHN.h) / H * 100).toFixed(1));
const s = Object.values(rows).filter(r => r.pct != null).sort((a, b) => a.pct - b.pct);
console.log("lowest", s.slice(0, 5).map(r => r.name + " " + r.pct.toFixed(3)).join(", "), "| highest", s.slice(-6).map(r => r.name + " " + r.pct.toFixed(3)).join(", "));
