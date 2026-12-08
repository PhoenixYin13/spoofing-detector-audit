"""Code check for arm E, run BEFORE its pre-registration. No arm E session is simulated here.

simulator_E.simulate_session_E repeats the session loop of the frozen simulator.simulate_session with a list of
special orders in place of the single planted order. This script shows that the two give the same record stream:
  (i)  with no special order, on the first three seeds of arm B;
  (ii) with one special order set up exactly like the planted 'traditional' order (same draw from the session's
       random generator, size 194, cancelled 122.43 s later), on the first three seeds of arm D_trad.
It also scores the sessions with the frozen run_arm.score_session and compares with the stored results.
Nothing in results/ or in the arm logs is written. Writes logs/arm_E_equivalence_check.txt.
"""
import numpy as np, pandas as pd

from config import load
from run_arm import score_session
from simulator import simulate_session
from simulator_E import simulate_session_E

L = []
def out(x=""):
    print(x); L.append(x)

P, _ = load("primary")
KEYS = ("t", "kind", "side", "price", "size", "owner", "grid_bid", "grid_ask", "sec_mid", "sec_spread",
        "sec_depth_b", "sec_depth_a", "win_cancel", "win_trade")


def trad_like(rng, seed, t_crash, T):
    """The planted 'traditional' order of simulator.py, drawn from the session's own generator in the same place."""
    t_s = float(rng.uniform(max(60.0, t_crash - 150.0), min(T - 200.0, t_crash + 150.0)))
    return [(t_s, 0.80, int(P["plant_size"]), t_s + 122.43)]


def same(a, b):
    return all(a[k].shape == b[k].shape and bool(np.array_equal(a[k], b[k])) for k in KEYS)


out("=== Arm E code check: simulator_E against the frozen simulator (no arm E session involved) ===")
ok_all = True
for label, arm, seed0, plant, fn in (("(i) no special order", "B", 2000000, None, None),
                                     ("(ii) one special order like the planted 'traditional' order", "D_trad", 5000000, "trad", trad_like)):
    stored = pd.read_csv(f"results/{arm}.csv").set_index("seed")
    seeds = list(range(seed0, seed0 + 3))
    if plant:   # add the first sessions in which the stored planted order was partly and fully executed
        part = stored[(stored["plant_filled"] > 0) & (stored["plant_filled"] < stored["plant_total"])].index[:2].tolist()
        full = stored[stored["plant_filled"] == stored["plant_total"]].index[:2].tolist()
        seeds += [s for s in part + full if s not in seeds]
        out(label + f", seeds {seed0}..{seed0 + 2} of arm {arm}, plus sessions with a partly executed order {part} and a fully executed one {full}:")
    else:
        out(label + f", seeds {seed0}..{seed0 + 2} of arm {arm}:")
    for seed in seeds:
        a = simulate_session(seed, P, regime="crash", plant=plant)
        b = simulate_session_E(seed, P, regime="crash", orders_fn=fn)
        identical = same(a, b)
        diag_same = all(a["diag"][k] == b["diag"][k] for k in ("n_records", "mkt_count", "mkt_volume", "n_cancelled_bg",
                                                                 "n_filled_bg", "t_crash", "crash_size", "crash_bid_gap",
                                                                 "crash_drop_10s", "crash_drop_60s"))
        score = score_session(b, P)["score"]
        diff = abs(score - float(stored.loc[seed, "score"]))
        extra = ""
        if plant:
            sp = b["diag"]["special"][0]
            pl = a["diag"]["plant"]
            fill_same = sp["filled"] == pl["filled"] and sp["ev_idx"] == pl["ev_idx"] and abs(sp["t_submit"] - pl["t_submit"]) == 0.0
            diag_same = diag_same and fill_same
            extra = f"; special order: executed units and record positions identical: {fill_same}"
        ok = identical and diag_same and diff < 1e-9
        ok_all &= ok
        out(f"   seed {seed}: {len(a['t']):,} records; all {len(KEYS)} arrays identical: {identical}; diagnostics identical: {diag_same}; "
            f"|score - stored score| = {diff:.1e}{extra}")
out("RESULT: " + ("simulator_E reproduces the frozen simulator record for record" if ok_all else "MISMATCH - see lines above"))
with open("logs/arm_E_equivalence_check.txt", "w") as f:
    f.write("\n".join(L) + "\n")
