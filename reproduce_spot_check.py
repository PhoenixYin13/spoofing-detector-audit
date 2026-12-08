"""Reproducibility spot check, written after the report draft. Re-simulates the first three sessions of several arms
with the frozen code and calibration and compares them with the stored rows in results/*.csv.
Nothing in results/ or in the arm logs is overwritten. Writes logs/reproduce_spot_check.txt."""
import numpy as np, pandas as pd
from config import load
from run_arm import run_one

ARMS = [  # arm, first seed, regime, market makers, planted, calibration tag, overrides after calibration
    ("A", 1000000, "calm", False, None, "primary", {}),
    ("B", 2000000, "crash", False, None, "primary", {}),
    ("Bp_calm", 3000000, "calm", True, None, "primary", {}),
    ("Bp_crash", 3100000, "crash", True, None, "primary", {}),
    ("Bp_crash_lot56", 3300000, "crash", True, None, "primary", {"mm_lot": 56}),
    ("C_trad", 4000000, "calm", False, "trad", "primary", {}),
    ("D_layer", 5100000, "crash", False, "layer", "primary", {}),
    ("H_A", 6000000, "calm", False, None, "heavy", {}),
    ("H_C_trad", 6300000, "calm", False, "trad", "heavy", {}),
]
COLS = ("score", "M_sd", "M_maxabs", "n_records", "n_passive", "base_sizeZ", "base_ctr", "base_imb")
L = []
def out(x=""):
    print(x); L.append(x)

out("=== Reproducibility spot check: first three seeds of each listed arm, re-simulated and compared with results/*.csv ===")
ok_all = True
for arm, seed0, regime, mm, plant, tag, over in ARMS:
    P, _ = load(tag)
    P.update(over)
    stored = pd.read_csv(f"results/{arm}.csv").set_index("seed")
    worst = 0.0
    for seed in range(seed0, seed0 + 3):
        row = run_one((seed, P, regime, mm, plant))
        for c in COLS:
            a, b = float(row[c]), float(stored.loc[seed, c])
            worst = max(worst, abs(a - b) / max(1.0, abs(b)))
        if row["max_owner"] != stored.loc[seed, "max_owner"]:
            worst = max(worst, 1.0)
    ok = worst < 1e-9
    ok_all &= ok
    out(f"   {arm:15s} seeds {seed0}..{seed0 + 2}: largest relative difference over {len(COLS)} columns = {worst:.2e}  {'identical' if ok else 'DIFFERENT'}")
out("RESULT: " + ("all re-simulated sessions match the stored results" if ok_all else "MISMATCH - see lines above"))

# ---- part 2: the vectorised detector against a plain loop written directly from the formulas -------------------
from simulator import simulate_session, BUY, SUBMIT, OWN_PLANT
from detector import momentum, deviation
out("")
out("=== Detector check: detector.momentum against a plain Python loop over records (Eq. 6, Eqs. 1-4 with 2 alpha) ===")
for arm, seed, regime, mm, plant in (("C_trad", 4000000, "calm", False, "trad"), ("D_layer", 5100001, "crash", False, "layer"),
                                     ("Bp_crash", 3100000, "crash", True, None)):
    P, _ = load("primary")
    s = simulate_session(seed, P, regime=regime, with_mm=mm, plant=plant)
    alpha, dt = P["alpha"], 0.1
    n = len(s["grid_bid"])
    M = [0.0] * n
    n_pas = 0
    for t, kind, side, price, size in zip(s["t"].tolist(), s["kind"].tolist(), s["side"].tolist(), s["price"].tolist(), s["size"].tolist()):
        k = min(int(t / dt + 1e-9), n - 1)                 # interval of the record
        b, a = int(s["grid_bid"][k]), int(s["grid_ask"][k])    # best quotes at the start of that interval
        if side == BUY:
            if not (b - 2 * alpha <= price <= b - alpha):
                continue
            v = (price - (b - 2 * alpha)) / dt if kind == SUBMIT else ((b - 2 * alpha) - price) / dt
        else:
            if not (a + alpha <= price <= a + 2 * alpha):
                continue
            v = (price - (a + 2 * alpha)) / dt if kind == SUBMIT else ((a + 2 * alpha) - price) / dt
        M[k] += size * v
        n_pas += 1
    M = np.asarray(M)
    mom = momentum(s, alpha, dt)
    diff = float(np.abs(M - mom["M_passive"]).max())
    line = (f"   {arm:9s} seed {seed}: {len(s['t']):,} records, {n_pas:,} in the passive band (detector: {mom['n_passive']:,}); "
            f"largest |difference| in per-interval momentum = {diff:.3g}; session score {deviation(M).max():.4f}")
    pm = s["owner"] == OWN_PLANT
    if pm.any():
        mp = mom["event_m_passive"][pm]
        line += f"; planted records' momentum: {', '.join(f'{x:+,.0f}' for x in mp)}"
    out(line)
    ok_all &= diff < 1e-6 and n_pas == mom["n_passive"]
out("RESULT: " + ("the loop and the vectorised detector agree" if ok_all else "MISMATCH - see lines above"))
with open("logs/reproduce_spot_check.txt", "w") as f:
    f.write("\n".join(L) + "\n")
