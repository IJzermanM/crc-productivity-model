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
   *    horizon: "ret" (to the retirement age, default) or "le" (every year weighted by survival, UN WPP life tables c.LX; deaths 15-84),
   *    timing: "midpoint" (default, release 1.0: earnings and years lost from age + 2.5) or "kong" (Kong et al.'s implementation),
   *    altEarn: bool (use W5_alt where a country has one: China, average of private and non-private urban units)}
   * returns {total, Male: {u50, o50}, Female: {u50, o50}}, each with deaths, ypll, hc_paid, hc_unpaid, fc */
  /* number alive at exact age x from l(x) at ages 15, 20, ..., 100 and e(100): log-linear between ages; beyond 100 exponential */
  function surv(lx, e100, x) {
    if (x >= 100) return e100 > 0 ? lx[lx.length - 1] * Math.exp(-(x - 100) / e100) : 0;
    var i = Math.floor((x - 15) / 5), x0 = 15 + 5 * i, l0 = lx[i], l1 = lx[i + 1];
    if (l0 <= 0 || l1 <= 0) return l0 + (l1 - l0) * (x - x0) / 5;
    return l0 * Math.pow(l1 / l0, (x - x0) / 5);
  }

  function calc(c, meta, o) {
    var AG = meta.ages_deaths, NA = AG.length, NL = 18;
    var g = o.growth ? c.g : 0, cur = (o.year === 2022 ? meta.us22 : 1) / (o.intd ? c.plr[String(o.year)] : 1), D = c.D[String(o.year)];
    var elast = o.elast == null ? 0.8 : o.elast, timing = o.timing || "midpoint", q = (1 + g) / (1 + o.disc);
    var res = {total: empty(), Male: {u50: empty(), o50: empty()}, Female: {u50: empty(), o50: empty()}};
    for (var si = 0; si < 2; si++) {
      var sex = si === 0 ? "Male" : "Female";
      var Ey = c.E[String(o.year)], E65y = c.E65[String(o.year)];
      var emp = function (x) { return x >= 65 ? E65y[si] : Ey[si * 10 + grp(x) / 5 - 3]; };
      var W5 = o.altEarn && c.W5_alt ? c.W5_alt : c.W5;                     // alternative earnings (China: NBS average)
      var wage = function (x) { return W5[si * 10 + grp(x) / 5 - 3]; };     // ages 65+ take 60-64
      var unp = function (x) { return c.S[si * 10 + grp(x) / 5 - 3]; };
      var hrs = function (x) { return c.H[si * 3 + bandIdx(x)]; };
      var value = function (x, w) {                                         // paid and unpaid value of one year at age x, weight w
        var wm = wage(x), hm = o.hours === "actual" ? hrs(x) * 52 / 12 : 160;
        return [emp(x) * wm * 12 * w, unp(x) * 24 * 365 * (wm / hm) * w];
      };
      for (var ai = 0; ai < NA; ai++) {
        var a = AG[ai], d = 0;
        for (var k = 0; k < o.sites.length; k++) d += D[o.sites[k]][si * NA + ai];
        if (d <= 0) continue;
        var le = o.horizon === "le", cohorts = [], pv, uv, yl, pu, t;
        if (le) {                                                             // every year weighted by survival to it
          var lx = c.LX[String(o.year)].slice(si * NL, (si + 1) * NL), e100 = c.LX_E100[String(o.year)][si];
          var s0 = a + 2.5, l0 = surv(lx, e100, s0);
          if (l0 <= 0) continue;
          pv = 0; uv = 0; yl = 0;
          for (var kk2 = 0; ; kk2++) {
            var start = kk2 === 0 ? s0 : a + 2 + kk2, ln = kk2 === 0 ? 0.5 : 1;
            if (start >= 110) break;
            var w = ln * surv(lx, e100, start + ln / 2) / l0; yl += w;
            pu = value(a + 2 + kk2, w * Math.pow(q, start - s0)); pv += pu[0]; uv += pu[1];
          }
          cohorts.push([1, yl, pv, uv]);
        } else {
          if (a >= o.ret) continue;
          var whole = a + 5 <= o.ret, firsts = [];
          if (whole) firsts.push([a, 1]); else for (var y = a; y < a + 5; y++) if (y < o.ret) firsts.push([y, 0.2]);
          for (var f = 0; f < firsts.length; f++) {
            var xs = whole ? a + 2 : firsts[f][0];
            yl = whole ? o.ret - (a + 2.5) : o.ret - (firsts[f][0] + 0.5); pv = 0; uv = 0;
            if (timing === "kong") {
              for (t = 0; t < o.ret - xs; t++) { pu = value(xs + t, Math.pow(q, t)); pv += pu[0]; uv += pu[1]; }
            } else {
              pu = value(xs, 0.5); pv += pu[0]; uv += pu[1];                // first half year at the own group's wage
              for (t = 1; t < o.ret - xs; t++) { pu = value(xs + t, Math.pow(q, t - 0.5)); pv += pu[0]; uv += pu[1]; }
            }
            cohorts.push([firsts[f][1], yl, pv, uv]);
          }
        }
        var fc = emp(a) * wage(a) * 12 * o.fp / 12 * elast;                   // at the age group of death
        if (le) fc *= a + 5 <= o.ret ? 1 : Math.max(0, o.ret - a) / 5;       // friction cost: deaths before retirement only
        for (var h = 0; h < cohorts.length; h++) {
          var dd = d * cohorts[h][0];
          var v = {deaths: dd, ypll: dd * cohorts[h][1], hc_paid: o.paid ? dd * cohorts[h][2] * cur : 0,
                   hc_unpaid: o.unpaid ? dd * cohorts[h][3] * cur : 0, fc: o.paid ? dd * fc * cur : 0};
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
