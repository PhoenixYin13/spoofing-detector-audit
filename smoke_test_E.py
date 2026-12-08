"""Code smoke test for arm E, run BEFORE its pre-registration, on seeds that belong to no arm (9910000..9910005).

It runs the full arm E pipeline on 6 sessions into the folder smoke_E/ and then prints STRUCTURE ONLY: column names,
order counts, sizes, times, record counts, and whether the background flow is untouched before the first rebalancing
order. It does not print scores, momentum, alarms or any analysis output. The files it leaves in smoke_E/ do contain
scores; they are kept for audit and are not opened before the pre-registration is fingerprinted.
Writes smoke_E/smoke_structure_check.txt.
"""
import os, subprocess, sys

import numpy as np, pandas as pd

from config import load
from run_arm_E import rebal_orders
from simulator import simulate_session
from simulator_E import simulate_session_E

L = []
def out(x=""):
    print(x); L.append(x)

os.makedirs("smoke_E", exist_ok=True)
for f in ("E_smoke.csv", "arm_E_smoke.txt", "analysis_E.txt", "summary_E.json"):
    if os.path.exists(os.path.join("smoke_E", f)):
        os.remove(os.path.join("smoke_E", f))
r = subprocess.run([sys.executable, "run_arm_E.py", "--arm", "E_smoke", "--n", "6", "--seed0", "9910000",
                    "--outdir", "smoke_E", "--logdir", "smoke_E"], capture_output=True, text=True)
out("=== Arm E smoke test: structure only (no scores shown) ===")
out(f"run_arm_E.py exit status {r.returncode}; stderr lines {len(r.stderr.splitlines())}")
if r.returncode != 0:
    out(r.stderr[-2000:])
df = pd.read_csv("smoke_E/E_smoke.csv")
out(f"rows {len(df)}; columns ({len(df.columns)}): " + ", ".join(df.columns))
ok = True
for _, row in df.iterrows():
    sizes = [int(x) for x in str(row["order_sizes"]).split("|")]
    lags = [float(x) for x in str(row["order_lags"]).split("|")]
    lives = [float(x) for x in str(row["order_lifetimes"]).split("|")]
    fills = [int(x) for x in str(row["order_filled"]).split("|")]
    good = (1 <= row["n_orders"] <= 3 and len(sizes) == row["n_orders"] and all(100 <= s <= 200 for s in sizes)
            and all(-150 <= x <= 150 for x in lags) and all(60 <= x <= 180 for x in lives)
            and all(0 <= f <= s for f, s in zip(fills, sizes))
            and row["rebal_records"] == row["n_orders"] + sum(f < s for f, s in zip(fills, sizes))
            and row["max_size"] == max(sizes) and row["sum_size"] == sum(sizes))
    ok &= bool(good)
    out(f"   seed {int(row['seed'])}: orders {int(row['n_orders'])}, sizes {sizes}, lags to the crash {lags}, lifetimes {lives}, "
        f"units executed {fills}, records by the agents {int(row['rebal_records'])} ({int(row['rebal_in_passive'])} in the passive band); consistent: {bool(good)}")

P, _ = load("primary")
for seed in (9910000, 9910001):
    a = simulate_session(seed, P, regime="crash")                      # frozen simulator, no agents
    b = simulate_session_E(seed, P, regime="crash", orders_fn=rebal_orders)
    t_first = min(o["t_submit"] for o in b["diag"]["special"])
    na = int((a["t"] < t_first).sum()); nb = int((b["t"] < t_first).sum())
    same = na == nb and all(np.array_equal(a[k][:na], b[k][:nb]) for k in ("t", "kind", "side", "price", "size", "owner"))
    same_crash = a["diag"]["t_crash"] == b["diag"]["t_crash"] and a["diag"]["crash_size"] == b["diag"]["crash_size"]
    ok &= bool(same and same_crash)
    out(f"   seed {seed}: the {na:,} records before the first rebalancing order are identical to the same seed without agents: {same}; "
        f"same crash time and size: {same_crash}")

env = dict(os.environ, SPOOF_E_CSV="smoke_E/E_smoke.csv", SPOOF_E_OUT="smoke_E")
r2 = subprocess.run([sys.executable, "analysis_E.py"], capture_output=True, text=True, env=env)
n_lines = len(open("smoke_E/analysis_E.txt").read().splitlines()) if os.path.exists("smoke_E/analysis_E.txt") else 0
out(f"analysis_E.py on the smoke file: exit status {r2.returncode}; wrote smoke_E/analysis_E.txt with {n_lines} lines (contents not shown)")
if r2.returncode != 0:
    out(r2.stderr[-3000:])
ok &= r.returncode == 0 and r2.returncode == 0
out("RESULT: " + ("pipeline runs and the structure is as designed" if ok else "PROBLEM - see lines above"))
with open("smoke_E/smoke_structure_check.txt", "w") as f:
    f.write("\n".join(L) + "\n")
