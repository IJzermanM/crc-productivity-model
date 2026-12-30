#!/usr/bin/env python3
"""Independent cohort/block calculation and six-country regression review.

Copy of the reviewer's script (review feedback 2026-12-30). Release 1.0: run with Kong's timing and all three sites, and without the
life-expectancy horizon (now survival-weighted; see test_v1_conventions.py). Also updated for one decision: friction cost counts deaths
before the retirement age only, also under the life-expectancy horizon (F02). Run from the Simulator folder:
    python3 engine/independent_regression.py .

Usage: python3 independent_regression.py "/path/to/review package 2026-12-30"
Uses only stdlib and optional Node.js for Python/JS parity; never writes to the model.
The oracle implements the documented conventions, not a normative alternative.
"""
import argparse, copy, itertools, json, math, pathlib, shutil, subprocess
from collections import defaultdict

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("package", type=pathlib.Path)
args = p.parse_args()
root = args.package.resolve()
S = json.loads((root / "data/sim_inputs.json").read_text())
M, C = S["meta"], S["countries"]
source = (root / "engine/simulator_core.py").read_text()
scope = dict(math=math, SEXES=tuple(M["sexes"]), AGES=M["ages"],
             AGES_D=M["ages_deaths"], US22=M["us22"])
exec(source[source.index("# ---------- the calculation"):source.index('if __name__ == "__main__":')], scope)
_calc = scope["calc"]
def calc(c, **kw):   # release 1.0: this oracle checks Kong's timing on all three sites; midpoint timing and survival are in test_v1_conventions.py
    kw.setdefault("timing", "kong"); kw.setdefault("sites", ("c", "r", "a")); return _calc(c, **kw)
ISOS = ("DEU", "USA", "BRA", "IND", "NGA", "CAF")
KEYS = ("deaths","ypll","hc_paid","hc_unpaid","fc","deaths_u50","hc_paid_u50","hc_unpaid_u50","fc_u50")
opts0 = dict(year=2024, ret=65, sites=("c","r","a"), paid=True, unpaid=True,
             growth_on=True, disc=.03, fp_months=3, elast=.8, hours="kong",
             intd=False, alt_earn=False, horizon="ret", timing="kong")

def oracle(c, **changes):
    """Sum cohort exposure by age band using discounted geometric blocks.
    Each block has constant annual productivity. Independent of model helpers.
    """
    o = {**opts0, **changes}
    year = str(o["year"])
    conv = (M["us22"] if year == "2022" else 1) / (c["plr"][year] if o["intd"] else 1)
    q = (1 + (c["g"] if o["growth_on"] else 0)) / (1 + o["disc"])
    val = defaultdict(float)
    wages = c.get("W5_alt", c["W5"]) if o["alt_earn"] else c["W5"]
    def annual(s, age):
        ix = s*10 + min(9, (age-15)//5)
        e = c["E65"][year][s] if age >= 65 else c["E"][year][ix]
        h = c["H"][s*3 + (0 if age<25 else 1 if age<55 else 2)]
        return 12*e*wages[ix], 8760*c["S"][ix]*wages[ix]/(160 if o["hours"]=="kong" else 52*h/12)
    def block_pv(s, start, duration):
        # Split discounted exposure into constant-age-rate cells.
        end = start + duration
        t = 0
        paid_pv = unpaid_pv = 0.
        while start+t < end-1e-10:
            age = start+t
            boundary = 65 if age >= 60 and age < 65 else ((age//5)+1)*5 if age<60 else end
            delta = min(boundary-age, end-age)
            full = math.floor(delta + 1e-10)
            fraction = max(0, delta-full)
            if abs(q-1)<1e-10:
                weight = full + fraction
            else:
                weight = (1-q**full)/(1-q) + fraction*q**full
            weight *= q**t
            a,b = annual(s,age)
            paid_pv += a*weight
            unpaid_pv += b*weight
            t += delta
        return paid_pv, unpaid_pv
    for s, age in itertools.product(range(2), range(15,85,5)):
        i = s*14 +(age-15)//5
        d = sum(c["D"][year][site][i] for site in o["sites"])
        if not d: continue
        if o["horizon"] == "le":
            dur=c["LE"][year][i]
            cohorts=[(age+2, d, dur, dur)]
        elif age >= o["ret"]: continue
        elif age+5 <= o["ret"]:
            cohorts=[(age+2,d,o["ret"]-age-2,o["ret"]-age-2.5)]
        else:
            cohorts=[(a,d/5,o["ret"]-a,o["ret"]-a-.5) for a in range(age,o["ret"])]
        for start,count,duration,yl in cohorts:
            h,u=block_pv(s,start,duration)
            f=annual(s,age)[0]*o["fp_months"]/12*o["elast"]
            if o["horizon"]=="le": f*=1 if age+5<=o["ret"] else max(0,o["ret"]-age)/5   # 30 Dec 2026: friction cost counts deaths before retirement only (decision on F02)
            row=dict(deaths=count,ypll=count*yl,hc_paid=count*h*conv*o["paid"],
                     hc_unpaid=count*u*conv*o["unpaid"],fc=count*f*conv*o["paid"])
            for k,v in row.items():
                val[k]+=v
                if age<50 and k!="ypll": val[k+"_u50"]+=v
    return {k:val[k] for k in KEYS}

def compare(a,b,label):
    global worst, comparisons
    for k in KEYS:
        comparisons += 1
        worst=max(worst,abs(a[k]-b[k])/max(1,abs(b[k])))
        if not math.isclose(a[k],b[k],rel_tol=1e-10,abs_tol=1e-6):
            raise AssertionError((label,k,a[k],b[k]))

scenarios=[]
for year, (horizon,ret), (paid,unpaid), intd, hours, growth, disc in itertools.product(
    (2022,2024), [("ret",r) for r in range(64,71)],
    [(True,True),(True,False),(False,True)], (False,True), ("kong","actual"),
    (True,False), (0,.03,.05)):
    scenarios.append(dict(year=year,horizon=horizon,ret=ret,paid=paid,unpaid=unpaid,
                          intd=intd,hours=hours,growth_on=growth,disc=disc))
scenarios.extend([dict(sites=x) for x in [(),("c",),("r",),("a",),("c","r")]])
scenarios.extend([dict(fp_months=x,elast=e) for x,e in [(1,.6),(6,1),(3,.9),(0,.8)]])
scenarios.append(dict(alt_earn=True))
worst=0.;comparisons=0; js_cases=[]
for iso in ISOS:
    for o in scenarios:
        ref=oracle(C[iso],**o); result=calc(C[iso],**o)
        compare(result,ref,(iso,o))
        js_cases.append(dict(iso=iso,o={**opts0, **o},expected=result))
print(f"Independent oracle: {len(ISOS)*len(scenarios):,} cases, {comparisons:,} checks, max scaled error {worst:.3g}", flush=True)

# Hand-solvable edge cases and invariants: a constant annual wage of $1,200,
# employment 50%, unpaid time 10%, no growth/discount, only one death at 60–64.
toy=copy.deepcopy(C["DEU"])
toy["D"]["2024"]={site:[0]*28 for site in ("c","r","a")}
toy["D"]["2024"]["c"][9]=1
toy["E"]["2024"]=[.5]*20; toy["E65"]["2024"]=[.5]*2
toy["W5"]=[100]*20; toy["S"]=[.1]*20; toy["g"]=0
for r,expected in [(64,(.8,1.6,1200)),(65,(1,2.5,1800)),(70,(1,7.5,4800))]:
    v=calc(toy,ret=r,disc=0)
    # Annual unpaid loss = 8760*.1*100/160 = $547.50.
    d,yl,p=expected
    for k,x in dict(deaths=d,ypll=yl,hc_paid=p,hc_unpaid=p/600*547.5,fc=d*60*2).items():
        assert math.isclose(v[k],x,abs_tol=1e-8),(r,k,v[k],x)
zero=copy.deepcopy(toy); zero["D"]["2024"]["c"][9]=0
assert all(v==0 for v in calc(zero).values())
for iso in ISOS:
    c=C[iso]; base=calc(c); paid=calc(c,unpaid=False); unpaid=calc(c,paid=False)
    assert unpaid["fc"]==unpaid["hc_paid"]==paid["hc_unpaid"]==0
    assert paid["hc_paid"]==base["hc_paid"] and unpaid["hc_unpaid"]==base["hc_unpaid"]
    assert paid["fc"]==base["fc"]
    assert calc(c,fp_months=6,elast=1)["hc_paid"]==base["hc_paid"]
    assert math.isclose(calc(c,fp_months=6,elast=1)["fc"],base["fc"]*2.5)
    assert calc(c,disc=0)["hc_paid"]>=base["hc_paid"]>=calc(c,disc=.05)["hc_paid"]
    assert calc(c,disc=0)["fc"]==base["fc"]
    assert math.isclose(calc(c,intd=True)["hc_paid"],base["hc_paid"]/c["plr"]["2024"])
    for k in KEYS:
        v=[calc(c,ret=r)[k] for r in range(64,71)]
        assert all(x<=y+1e-7 for x,y in zip(v,v[1:])),(iso,k)
    for k in KEYS:
        assert math.isclose(sum(calc(c,sites=(s,))[k] for s in ("c","r","a")),base[k],rel_tol=1e-10,abs_tol=1e-6)
print("Synthetic cases, zero-death, work switches, site additivity, discount, friction, PPP and retirement monotonicity: PASS")

if shutil.which("node"):
    node = r'''
const fs = require("fs");
const root = process.argv[1];
const S = JSON.parse(fs.readFileSync(root+"/data/sim_inputs.json"));
const page = require(root+"/sim_engine.js");
const cases = JSON.parse(fs.readFileSync(0,"utf8"));
let max=0, checks=0;
for (const {iso,o,expected} of cases) {
 const opts = {...o, growth:o.growth_on, fp:o.fp_months, altEarn:o.alt_earn};
 const res=page.calc(S.countries[iso],S.meta,opts);
 const out={...res.total};
 for (const k of ["deaths","hc_paid","hc_unpaid","fc"]) out[k+"_u50"]=res.Male.u50[k]+res.Female.u50[k];
 for (const k of Object.keys(expected)) {
  const err=Math.abs(out[k]-expected[k])/Math.max(1,Math.abs(expected[k]));
  if (!Number.isFinite(err)||err>1e-10) throw Error(JSON.stringify({iso,o,k,actual:out[k],expected:expected[k]}));
  checks++; max=Math.max(max,err);
 }
}
console.log("JS parity: "+cases.length+" scenarios, "+checks+" checks, max scaled error "+max);
'''
    subprocess.run(["node","-e",node,str(root)],input=json.dumps(js_cases),text=True,check=True)
else: print("Node.js not installed; JS parity skipped")
