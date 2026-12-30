/* Simulator calculation: productivity loss from colorectal cancer deaths in one year.
 * Mirrors calc() in engine/simulator_core.py line by line; tested against its reference_results.json
 * (see engine/test_page_engine.js). Inputs: data/sim_inputs.js (window.SIM_INPUTS), built by simulator_core.py.
 */
(function (root) {
  function grp(x) { return Math.min(60, Math.floor(x / 5) * 5); }
  function bandIdx(x) { var g = grp(x); return g < 25 ? 0 : (g < 55 ? 1 : 2); }
  var KEYS = ["deaths", "ypll", "hc_paid", "hc_unpaid", "fc"];

  function empty() {
    var o = {}; KEYS.forEach(function (k) { o[k] = 0; });
    return o;
  }

  /* c: one country of SIM_INPUTS.countries; meta: SIM_INPUTS.meta
   * o: {year: 2022|2024, ret: 64..70, sites: ["c","r","a"], paid: bool, unpaid: bool, growth: bool, disc: 0.03, fp: 3, elast: 0.8,
   *    intd: bool (international $ of that year instead of US$),
   *    hours: "kong" (hourly value = monthly earnings / 160, default) or "actual" (hours actually worked),
   *    horizon: "ret" (to the retirement age, default) or "le" (to remaining life expectancy, deaths 15-84; needs c.LE),
   *    altEarn: bool (use W5_alt where a country has one: China, average of private and non-private urban units)}
   * returns {total, Male: {u50, o50}, Female: {u50, o50}}, each with deaths, ypll, hc_paid, hc_unpaid, fc */
  function calc(c, meta, o) {
    var AG = meta.ages_deaths, NA = AG.length;
    var g = o.growth ? c.g : 0, cur = (o.year === 2022 ? meta.us22 : 1) / (o.intd ? c.plr[String(o.year)] : 1), D = c.D[String(o.year)];
    var elast = o.elast == null ? 0.8 : o.elast;
    var res = {total: empty(), Male: {u50: empty(), o50: empty()}, Female: {u50: empty(), o50: empty()}};
    for (var si = 0; si < 2; si++) {
      var sex = si === 0 ? "Male" : "Female";
      var Ey = c.E[String(o.year)], E65y = c.E65[String(o.year)];
      var emp = function (x) { return x >= 65 ? E65y[si] : Ey[si * 10 + grp(x) / 5 - 3]; };
      var W5 = o.altEarn && c.W5_alt ? c.W5_alt : c.W5;                     // alternative earnings (China: NBS average)
      var wage = function (x) { return W5[si * 10 + grp(x) / 5 - 3]; };     // ages 65-69 take 60-64
      var unp = function (x) { return c.S[si * 10 + grp(x) / 5 - 3]; };
      var hrs = function (x) { return c.H[si * 3 + bandIdx(x)]; };
      for (var ai = 0; ai < NA; ai++) {
        var a = AG[ai], d = 0;
        for (var k = 0; k < o.sites.length; k++) d += D[o.sites[k]][si * NA + ai];
        if (d <= 0) continue;
        var starts = [], le = o.horizon === "le";
        if (le) starts.push([a + 2, 1, c.LE[String(o.year)][si * NA + ai]]);     // to remaining life expectancy
        else {
          if (a >= o.ret) continue;
          if (a + 5 <= o.ret) starts.push([a + 2, 1, o.ret - (a + 2.5)]);        // Kong's convention
          else for (var y = a; y < a + 5; y++) if (y < o.ret) starts.push([y, 0.2, o.ret - (y + 0.5)]);  // group containing the retirement age
        }
        for (var s = 0; s < starts.length; s++) {
          var x0 = starts[s][0], dd = d * starts[s][1], yl = starts[s][2], pv = 0, uv = 0;
          var n = le ? Math.ceil(yl) : o.ret - x0;
          for (var t = 0; t < n; t++) {
            var x = x0 + t, wt = le ? Math.min(1, yl - t) : 1;                     // last year counts in part
            var f = Math.pow((1 + g) / (1 + o.disc), t) * wt, wm = wage(x);
            pv += emp(x) * wm * 12 * f;
            var hm = o.hours === "actual" ? hrs(x) * 52 / 12 : 160;              // hours per month
            uv += unp(x) * 24 * 365 * (wm / hm) * f;
          }
          var fc = emp(a) * wage(a) * 12 * o.fp / 12 * elast;
          if (le) fc *= a + 5 <= o.ret ? 1 : Math.max(0, o.ret - a) / 5;      // friction cost: deaths before retirement only, whatever the horizon
          var v = {deaths: dd, ypll: dd * yl, hc_paid: o.paid ? dd * pv * cur : 0, hc_unpaid: o.unpaid ? dd * uv * cur : 0, fc: o.paid ? dd * fc * cur : 0};
          var cell = res[sex][a < 50 ? "u50" : "o50"];
          KEYS.forEach(function (kk) { res.total[kk] += v[kk]; cell[kk] += v[kk]; });
        }
      }
    }
    return res;
  }

  function add(acc, r) {
    ["total"].forEach(function () { KEYS.forEach(function (k) { acc.total[k] += r.total[k]; }); });
    ["Male", "Female"].forEach(function (s) { ["u50", "o50"].forEach(function (b) { KEYS.forEach(function (k) { acc[s][b][k] += r[s][b][k]; }); }); });
    return acc;
  }
  function zero() { return {total: empty(), Male: {u50: empty(), o50: empty()}, Female: {u50: empty(), o50: empty()}}; }

  /* sum calc() over the countries whose ISO3 codes are in `isos` */
  function calcArea(sim, isos, o) {
    var acc = zero();
    isos.forEach(function (iso) { add(acc, calc(sim.countries[iso], sim.meta, o)); });
    return acc;
  }

  var api = {calc: calc, calcArea: calcArea, KEYS: KEYS};
  if (typeof module !== "undefined" && module.exports) module.exports = api; else root.SimEngine = api;
})(typeof window !== "undefined" ? window : this);
