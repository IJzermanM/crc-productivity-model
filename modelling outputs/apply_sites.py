"""Apply the colorectal site switch (colon, rectum, anus) to a projections file.

  python apply_sites.py add    IN.json OUT.json                 adds per-country site shares ("s") for web pages,
                                                               which multiply the counts by the selected sites
  python apply_sites.py select IN.json OUT.json --sites colon,rectum
                                                               writes a copy with every count scaled to the
                                                               selected sites (for analysis scripts)

Works on projections v1 (website: d.pop / d.trend) and v3 (d.pop / bapc / nord / rapc, ml, ci) files.
What each series covers before scaling:
  projections, ML benchmark, intervals   GLOBOCAN colorectum C18-21 (deaths for observed countries: C18-21 + C26.0)
  who (observed WHO deaths)              C18-21 + C26.0           -> scaled with the death shares
  ci5 (observed registry cases)          C18-20 (no anus)         -> scaled with selected / (colon + rectum)
Shares: site_shares_GLOBOCAN2024.json (site_shares.py), constant over time.
"""
import json, pathlib, sys
from cancer_config import GROUPS, parse_sites

H = pathlib.Path(__file__).resolve().parent
SITES = GROUPS["colorectum"]["sites"]
SH = json.load(open(H / "site_shares_GLOBOCAN2024.json"))["countries"]


def f(iso, m, b, sel):
    v = SH[iso][m][b]; return sum(v[SITES.index(s)] for s in sel)


def scale_list(x, k):
    return [None if v is None else round(v * k, 1) for v in x]


def select(P, sel):
    for c in P["countries"]:
        iso = c["iso"]
        if iso not in SH: continue
        for model, ms in c["d"].items():
            for m, bands in ms.items():
                for b in ("u", "o"):
                    if b in bands: bands[b] = scale_list(bands[b], f(iso, m, b, sel))
        for m, bands in (c.get("ml") or {}).items():
            for b in ("u", "o"):
                if b in bands and bands[b]: bands[b] = scale_list(bands[b], f(iso, m, b, sel))
        for m, bands in (c.get("ci") or {}).items():
            for b, lohi in bands.items():
                if not lohi: continue
                if b in ("u", "o"): k = f(iso, m, b, sel)
                else:   # "all": weight the band shares by the central projection in 2024
                    d = c["d"].get("bapc", c["d"].get("trend"))[m]; i = len(d["u"]) // 3
                    k = (d["u"][i] * f(iso, m, "u", sel) + d["o"][i] * f(iso, m, "o", sel)) / max(d["u"][i] + d["o"][i], 1e-9)
                bands[b] = [scale_list(x, k) for x in lohi]
        w = c.get("who")
        if w:
            for b in ("u", "o"): w[b] = scale_list(w[b], f(iso, "mort", b, sel))
            w["t"] = [None if a is None or o is None else round(a + o, 1) for a, o in zip(w["u"], w["o"])]
        r = c.get("ci5")
        if isinstance(r, dict) and "u" in r:
            cr = ["colon", "rectum"]
            for b in ("u", "o"): r[b] = scale_list(r[b], f(iso, "inc", b, sel) / f(iso, "inc", b, cr))
            r["t"] = [round(a + o, 1) for a, o in zip(r["u"], r["o"])]
    P["meta"]["sites"] = sel
    P["meta"]["sites_note"] = "counts scaled to the selected sites with GLOBOCAN 2024 site shares (site_shares_GLOBOCAN2024.json), constant over time"
    return P


def add(P):
    for c in P["countries"]:
        if c["iso"] in SH: c["s"] = SH[c["iso"]]
    P["meta"]["site_shares"] = {"sites": SITES, "order": "colon, rectum, anus", "source": "GLOBOCAN 2024 by site (IARC)",
                                "covers": "projected counts are GLOBOCAN colorectum C18-21; WHO observed deaths C18-21 + C26.0"}
    return P


if __name__ == "__main__":
    mode, src, dst = sys.argv[1:4]
    P = json.load(open(src))
    if mode == "add": P = add(P)
    elif mode == "select":
        sel = parse_sites(sys.argv[sys.argv.index("--sites") + 1] if "--sites" in sys.argv else "")
        P = select(P, sel)
    else: raise SystemExit(__doc__)
    json.dump(P, open(dst, "w"), separators=(",", ":"))
    print(mode, dst, P["meta"].get("sites", ""))
