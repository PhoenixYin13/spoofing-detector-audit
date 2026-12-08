"""Independent check of arm E's headline numbers, written after the results were known. Overwrites nothing.
(1) Threshold and alarm count recomputed without the analysis code.
(2) The first three arm E sessions re-simulated from their seeds and compared with the stored rows.
(3) The rebalancing orders of every stored session checked against the pre-registered design.
Writes logs/verify_E.txt."""
import numpy as np, pandas as pd

from config import load
from run_arm_E import run_one

L = []
def out(x=""):
    print(x); L.append(x)

A = np.sort(pd.read_csv("results/A.csv")["score"].to_numpy())
E = pd.read_csv("results/E.csv")
z = A[989]                                   # 990th smallest of 1,000
assert (A > z).sum() == 10
out("=== Independent check of arm E ===")
out(f"(1) threshold {z:.3f} (exactly {int((A > z).sum())} of arm A's {len(A)} stored sessions above it); "
    f"arm E sessions above it: {int((E['score'] > z).sum())}/{len(E)} = {100*(E['score'] > z).mean():.2f}%")
out(f"    seeds {int(E['seed'].min())}..{int(E['seed'].max())}, {E['seed'].nunique()} distinct")

P, _ = load("primary")
stored = E.set_index("seed")
worst = 0.0
for seed in (7000000, 7000001, 7000002):
    row = run_one((seed, P))
    for c in ("score", "M_sd", "M_maxabs", "n_records", "n_passive", "score_norebal", "max_abs_order_m"):
        a, b = float(row[c]), float(stored.loc[seed, c])
        worst = max(worst, abs(a - b) / max(1.0, abs(b)))
    same_txt = all(str(row[c]) == str(stored.loc[seed, c]) for c in ("order_sizes", "order_lags", "order_lifetimes", "order_filled", "max_owner"))
    worst = max(worst, 0.0 if same_txt else 1.0)
out(f"(2) seeds 7000000..7000002 re-simulated: largest relative difference from the stored rows {worst:.2e}  {'identical' if worst < 1e-9 else 'DIFFERENT'}")

ok = True
n_orders = 0
for _, r in E.iterrows():
    sizes = [int(x) for x in str(r["order_sizes"]).split("|")]
    lags = [float(x) for x in str(r["order_lags"]).split("|")]
    lives = [float(x) for x in str(r["order_lifetimes"]).split("|")]
    fills = [int(x) for x in str(r["order_filled"]).split("|")]
    n_orders += len(sizes)
    ok &= (1 <= len(sizes) <= 3 and len(sizes) == r["n_orders"] and all(100 <= s <= 200 for s in sizes)
           and all(-150.0 <= x <= 150.0 for x in lags) and all(60.0 <= x <= 180.0 for x in lives)
           and all(0 <= f <= s for f, s in zip(fills, sizes)))
allsz = np.array([int(x) for v in E["order_sizes"] for x in str(v).split("|")])
out(f"(3) all {len(E)} sessions follow the pre-registered design (1 to 3 orders, sizes 100 to 200, placed within 150 s of the forced sale, "
    f"lifetimes 60 to 180 s): {bool(ok)}; orders {n_orders}; smallest size {allsz.min()}, largest {allsz.max()}, mean {allsz.mean():.1f}")
with open("logs/verify_E.txt", "w") as f:
    f.write("\n".join(L) + "\n")
