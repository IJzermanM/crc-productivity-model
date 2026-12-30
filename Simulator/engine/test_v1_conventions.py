#!/usr/bin/env python3
"""Known-answer tests for the release 1.0 conventions (30 Dec 2026): midpoint timing and the survival-weighted
life-expectancy horizon. Runs calc() straight from simulator_core.py on synthetic inputs. Run from the Simulator folder:
    python3 engine/test_v1_conventions.py
"""
import json, math, pathlib, copy
HERE = pathlib.Path(__file__).resolve().parents[1]
src = (HERE / "engine" / "simulator_core.py").read_text(encoding="utf-8")
S = json.loads((HERE / "data" / "sim_inputs.json").read_text()); M = S["meta"]
ns = {"math": math, "SEXES": tuple(M["sexes"]), "AGES": M["ages"], "AGES_D": M["ages_deaths"], "US22": M["us22"]}
exec(src[src.index("def _grp(x)"):src.index('if __name__ == "__main__":')], ns)
calc = ns["calc"]
NA = len(M["ages_deaths"])

def toy():
    c = copy.deepcopy(S["countries"]["DEU"])
    for y in ("2022", "2024"):
        c["D"][y] = {k: [0.0] * (2 * NA) for k in ("c", "r", "a")}
        c["E"][y] = [0.5] * 20; c["E65"][y] = [0.5, 0.5]
        c["LX"][y] = [100000.0] * 36; c["LX_E100"][y] = [0.0, 0.0]      # nobody dies before 100, nobody survives it
    c["W5"] = [100.0] * 20; c["S"] = [0.1] * 20; c["g"] = 0.0
    return c
paid_year = 0.5 * 100 * 12          # 600 per year
unpaid_year = 0.1 * 8760 * 100 / 160  # 547.5 per year
ok = 0
def check(v, x, what):
    global ok
    assert math.isclose(v, x, rel_tol=1e-12, abs_tol=1e-9), (what, v, x); ok += 1

# 1. one death at 40-44, retirement 65, no growth or discounting: midpoint gives 22.5 years of earnings = years lost
c = toy(); c["D"]["2024"]["c"][5] = 1.0
o = calc(c, ret=65, disc=0.0)
check(o["ypll"], 22.5, "years lost, midpoint"); check(o["hc_paid"], 22.5 * paid_year, "paid, midpoint"); check(o["hc_unpaid"], 22.5 * unpaid_year, "unpaid, midpoint")
k = calc(c, ret=65, disc=0.0, timing="kong")
check(k["ypll"], 22.5, "years lost, Kong"); check(k["hc_paid"], 23 * paid_year, "paid, Kong: 23 whole years")
# 2. group containing the retirement age (60-64, retirement 64): deaths spread over 60..63, years 64 - (y + 0.5)
c = toy(); c["D"]["2024"]["c"][9] = 1.0
o = calc(c, ret=64, disc=0.0)
check(o["deaths"], 0.8, "deaths counted below 64"); check(o["ypll"], 0.2 * (3.5 + 2.5 + 1.5 + 0.5), "years lost at 64"); check(o["hc_paid"], 0.2 * 8 * paid_year, "paid at 64, midpoint")
# 3. discounting: first half year undiscounted, then exponents 0.5, 1.5, ...
c = toy(); c["D"]["2024"]["c"][9] = 1.0          # 60-64, retirement 65: 2.5 years from 62.5
o = calc(c, ret=65, disc=0.03, growth_on=False)
check(o["hc_paid"], paid_year * (0.5 + 1.03 ** -0.5 + 1.03 ** -1.5), "discounting, midpoint")
# 4. life-expectancy horizon, flat survival to 100 then none: years from 42.5 to 100 = 57.5; paid at E65 after 65
c = toy(); c["D"]["2024"]["c"][5] = 1.0
o = calc(c, horizon="le", disc=0.0)
check(o["ypll"], 57.5, "survival-weighted years, flat to 100"); check(o["hc_paid"], 57.5 * paid_year, "paid to 100")
# 5. survival halves every 5 years from age 15: weights follow the log-linear life table exactly
c = toy(); c["D"]["2024"]["c"][5] = 1.0
c["LX"]["2024"] = [100000.0 * 0.5 ** i for i in range(18)] * 2; c["LX_E100"]["2024"] = [5 / math.log(2)] * 2
o = calc(c, horizon="le", disc=0.0)
h = 5 / math.log(2)                                # mean remaining life with a constant hazard of ln2/5 a year
expected = sum((0.5 if k == 0 else 1.0) * 0.5 ** (((42.5 if k == 0 else 42 + k) + (0.25 if k == 0 else 0.5) - 42.5) / 5) for k in range(0, 200) if (42.5 if k == 0 else 42 + k) < 110)
check(o["ypll"], expected, "survival-weighted years, constant hazard")
assert abs(o["ypll"] - h) / h < 0.01, (o["ypll"], h); ok += 1   # close to the exact mean remaining life
# 6. friction cost is the same under both horizons
c = toy(); c["D"]["2024"]["c"][5] = 1.0; c["D"]["2024"]["c"][12] = 1.0   # deaths at 40-44 and 75-79
check(calc(c)["fc"], calc(c, horizon="le")["fc"], "friction cost independent of horizon")
# 7. default sites are colon and rectum; anus adds
c = toy(); c["D"]["2024"]["a"][5] = 1.0
check(calc(c)["deaths"], 0.0, "anus not in the default"); check(calc(c, sites=("c", "r", "a"))["deaths"], 1.0, "anus as an option")
print(f"release 1.0 conventions: {ok} checks PASS")
