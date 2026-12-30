/* Lancet Commission workspace navigation.
 * One place to define the four workspace sections and their pages.
 * Loaded on every workspace page. It draws a bar at the top of <body> with a button back to the
 * workspace overview (lancet.html) and the name of the current page. Moving between pages always
 * goes through the overview.
 *
 * - lc-*.html pages always show the bar.
 * - Existing public tool pages (crc-cost-tool.html etc.) show it only when opened
 *   from the workspace, i.e. with "?lc" in the URL, so public visitors from
 *   tools.html see the page unchanged.
 *
 * To add or rename a sub-page: edit LC_SECTIONS below. Nothing else needs to change.
 * status: "live" (published), "review" (built, under review), "template" (structure only)
 */
(function () {
  var LC_SECTIONS = [
    { id: "epi", label: "Epidemiology estimates", pages: [
      { href: "crc-incidence-mortality.html", label: "Current estimates", status: "review" },
      { href: "lc-epi-projections.html", label: "Projections 2010\u20132050", status: "review" },
      { href: "lc-early-onset-map.html", label: "Early onset and data coverage map", status: "review" }
    ]},
    { id: "cost", label: "Total cost to society", pages: [
      { href: "crc-cost-tool.html", label: "Global cost map", status: "review",
        also: ["crc-cost-tool-data.html", "crc-cost-tool-references.html"] },
      { href: "direct-medical-cost.html", label: "Direct medical cost per patient", status: "review",
        also: ["direct-medical-cost-data.html", "direct-medical-cost-references.html"] },
      { href: "crc-lancet-evidence-table.html", label: "Review of original cost studies", status: "review" }
    ]},
    { id: "umbrella", label: "Umbrella review", pages: [
      { href: "lc-umbrella-manuscript.html", label: "Manuscript", status: "template" },
      { href: "lc-umbrella-supplement.html", label: "Supplementary files", status: "template" },
      { href: "lc-umbrella-included.html", label: "Included reviews", status: "template" }
    ]},
    { id: "productivity", label: "Productivity loss", pages: [
      { href: "lc-productivity-methods.html", label: "Methods explainer", status: "review" },
      { href: "lc-productivity-development.html", label: "Model development and validation", status: "review" },
      { href: "lc-productivity-impact.html", label: "Productivity Loss Calculator", status: "template" }
    ]}
  ];
  window.LC_SECTIONS = LC_SECTIONS;

  var file = (location.pathname.split("/").pop() || "index.html").toLowerCase();
  var isWorkspacePage = file.indexOf("lc-") === 0;
  var fromWorkspace = /(^|[?&])lc(=|&|$)/.test(location.search.slice(1));
  if (!isWorkspacePage && !fromWorkspace) return;

  var current = null, currentPage = null;
  LC_SECTIONS.forEach(function (s) {
    s.pages.forEach(function (p) {
      var names = [p.href].concat(p.also || []);
      if (names.indexOf(file) !== -1) { current = s; currentPage = p; }
    });
  });

  // Keep the workspace flag on links between existing tool pages (data/references tabs)
  if (fromWorkspace && !isWorkspacePage) {
    document.addEventListener("DOMContentLoaded", function () {
      document.querySelectorAll("a[href]").forEach(function (a) {
        var h = a.getAttribute("href");
        if (/^(crc-|direct-medical-cost)[a-z-]*\.html$/.test(h)) a.setAttribute("href", h + "?lc");
      });
    });
  }

  var css = [
    ".lcbar{position:sticky;top:0;z-index:1000;background:#0e2545;color:#fff;font-family:Inter,system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;font-size:14px;line-height:1.3;box-shadow:0 2px 10px rgba(8,20,40,.25)}",
    ".lcbar *{box-sizing:border-box}",
    ".lcbar a{color:inherit;text-decoration:none}",
    ".lcbar .lcin{max-width:1240px;margin:0 auto;padding:10px max(16px,env(safe-area-inset-right,0px)) 10px max(16px,env(safe-area-inset-left,0px));display:flex;align-items:center;gap:16px;flex-wrap:wrap}",
    ".lcbar .lchome{display:inline-flex;align-items:center;gap:8px;background:#efb02a;color:#0e2545;font-weight:700;padding:8px 16px;border-radius:999px;white-space:nowrap}",
    ".lcbar .lchome:hover{background:#f6c55a}",
    ".lcbar .lccrumb{display:flex;align-items:center;gap:8px;flex-wrap:wrap;color:#c9d4e6;min-width:0}",
    ".lcbar .lccrumb b{color:#fff;font-weight:600}",
    ".lcbar .lccrumb .sep{opacity:.5}",
    ".lcbar .st{font-size:10px;font-weight:700;letter-spacing:.04em;text-transform:uppercase;padding:2px 7px;border-radius:999px;margin-left:4px}",
    ".lcbar .st.live{background:#3aa06e;color:#fff}",
    ".lcbar .st.review{background:#efb02a;color:#0e2545}",
    ".lcbar .st.template{background:rgba(255,255,255,.18);color:#fff}",
    ".lcbar a:focus-visible{outline:2px solid #fff;outline-offset:2px}"
  ].join("\n");

  function build() {
    var style = document.createElement("style");
    style.textContent = css;
    document.head.appendChild(style);
    var bar = document.createElement("nav");
    bar.className = "lcbar";
    bar.setAttribute("aria-label", "Lancet Commission workspace");
    var h = '<div class="lcin"><a class="lchome" href="lancet.html">← Workspace overview</a><div class="lccrumb">';
    if (current) {
      var n = LC_SECTIONS.indexOf(current) + 1;
      h += '<span>' + n + ' · ' + current.label + '</span><span class="sep">›</span><b>' + currentPage.label + '</b>' +
        '<span class="st ' + currentPage.status + '">' +
        (currentPage.status === "live" ? "Live" : currentPage.status === "review" ? "For review" : "Template") + "</span>";
    } else {
      h += "<span>Lancet Commission workspace</span>";
    }
    h += "</div></div>";
    bar.innerHTML = h;
    var mount = document.getElementById("lc-nav");
    if (mount) mount.replaceWith(bar); else document.body.insertBefore(bar, document.body.firstChild);
  }
  if (document.body) build(); else document.addEventListener("DOMContentLoaded", build);
})();
