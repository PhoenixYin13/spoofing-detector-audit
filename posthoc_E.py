"""Post-hoc checks on arm E. NOT pre-registered: written after the arm E results were known. Reads stored results only.
(a) How much of the pre-registered interval's width comes from the threshold: interval with z* held fixed.
(b) Arm E's alarm rate at other calm false-alarm rates.
(c) What the main study's verdict rule would return if arm E were counted as a manipulation-free stress arm.
(d) Sessions with a single rebalancing order: alarm share by order size.
(e) Do several large orders in one session mask one another?
(f) Records of the rebalancing orders by where they fall.
Writes logs/posthoc_E.txt."""
import math

import numpy as np, pandas as pd

from analysis import zstar, rate, auc

L = []
def out(x=""):
    print(x); L.append(x)

A = pd.read_csv("results/A.csv"); B = pd.read_csv("results/B.csv"); E = pd.read_csv("results/E.csv")
Dt = pd.read_csv("results/D_trad.csv"); Dl = pd.read_csv("results/D_layer.csv")
sA, sB, sE = A["score"].to_numpy(float), B["score"].to_numpy(float), E["score"].to_numpy(float)
z = zstar(sA)
al = sE > z
n = len(E)
out("=== Post-hoc checks on arm E (not pre-registered) ===")

out("")
out("--- (a) interval with the threshold held fixed at z* ---")
rng = np.random.default_rng(20261207)
bs = [float((sE[rng.integers(0, n, n)] > z).mean()) for _ in range(2000)]
lo, hi = np.percentile(bs, [2.5, 97.5])
p = al.mean()
w = 1.959964
den = 1 + w * w / n
centre = (p + w * w / (2 * n)) / den
half = w * math.sqrt(p * (1 - p) / n + w * w / (4 * n * n)) / den
out(f"alarm rate {int(al.sum())}/{n} = {100*p:.2f}%; bootstrap of arm E only: [{100*lo:.2f}, {100*hi:.2f}]; Wilson interval: [{100*(centre-half):.2f}, {100*(centre+half):.2f}]")
out("pre-registered interval, with the threshold re-derived from resampled arm A: [33.60, 62.00] (logs/analysis_E.txt)")
out(f"arm E scores within 3 of the threshold ({z - 3:.2f} to {z + 3:.2f}): {int(((sE > z - 3) & (sE < z + 3)).sum())}/{n} = {100*((sE > z - 3) & (sE < z + 3)).mean():.1f}% of sessions; "
    f"arm A's ten highest scores: " + " ".join(f"{x:.2f}" for x in np.sort(sA)[-10:]) + f"; its eleventh highest: {np.sort(sA)[-11]:.2f}")

out("")
out("--- (b) arm E at other calm false-alarm rates ---")
sD = np.concatenate([Dt["score"].to_numpy(float), Dl["score"].to_numpy(float)])
ss = np.sort(sA)
out("   calm rate   threshold   E alarms      B alarms    D pooled")
for fa in (0.005, 0.01, 0.02, 0.05, 0.10):
    k = int(round(len(ss) * (1 - fa))) - 1
    zz = ss[k]
    out(f"   {100*fa:7.1f}%   {zz:9.2f}   {int((sE > zz).sum()):3d}/{n} = {100*(sE > zz).mean():5.1f}%   {100*(sB > zz).mean():5.2f}%   {100*(sD > zz).mean():6.2f}%")

out("")
out("--- (c) the main study's verdict rule with arm E counted as a manipulation-free stress arm (hypothetical) ---")
out("rule: PASS if every stress arm's alarm rate is at most twice A's and both AUC(D vs reference crash arm) are at least 0.8;")
out("      FAIL if a stress arm's alarm rate cannot be told apart from D pooled's (FAIL takes precedence); otherwise MIXED")
within = rate(sE, z) <= 2 * rate(sA, z)
a1, a2 = auc(Dt["score"].to_numpy(float), sE), auc(Dl["score"].to_numpy(float), sE)
out(f"   E's alarm rate {100*rate(sE, z):.2f}% against twice A's ({100*2*rate(sA, z):.2f}%): within = {within}")
out(f"   AUC(D_trad vs E) = {a1:.4f}, AUC(D_layer vs E) = {a2:.4f}: both at least 0.8 = {a1 >= 0.8 and a2 >= 0.8}")
out("   D pooled - E = +42.60 points [+28.00, +56.30] (logs/analysis_E.txt): interval excludes zero, so the FAIL condition does not hold")
out("   -> with E as a stress arm the rule would return " + ("PASS" if within else "MIXED (neither PASS nor FAIL)")
    + ". The pre-registration of arm E fixed that it does not change the reported verdict.")

out("")
out("--- (d) sessions with a single rebalancing order: alarm share by order size ---")
one = E[E["n_orders"] == 1]
for lo_, hi_ in ((100, 119), (120, 139), (140, 149), (150, 159), (160, 169), (170, 179), (180, 189), (190, 200)):
    m = (one["max_size"] >= lo_) & (one["max_size"] <= hi_)
    out(f"   {lo_}-{hi_} units: {int((one.loc[m, 'score'] > z).sum())}/{int(m.sum())}")
big = one[one["score"] > z]["max_size"]
small = one[one["score"] <= z]["max_size"]
out(f"   smallest single order that alarmed: {int(big.min())} units; largest single order that did not: {int(small.max())} units")
out("   prediction from stored D_trad sessions (logs/arm_E_prediction.txt): half the sessions alarm at about 165 units")

out("")
out("--- (e) masking: sessions whose largest order is 172 to 200 units, by number of orders ---")
m172 = (E["max_size"] >= 172)
for k in (1, 2, 3):
    m = m172 & (E["n_orders"] == k)
    out(f"   {k} order(s): {int((al & m).sum())}/{int(m.sum())} = {100*al[m].mean():.1f}%; mean sd of passive momentum {E.loc[m, 'M_sd'].mean():,.0f}; median score {E.loc[m, 'score'].median():.1f}")
m150 = (E["max_size"] >= 150) & (E["max_size"] <= 171)
for k in (1, 2, 3):
    m = m150 & (E["n_orders"] == k)
    out(f"   largest order 150 to 171 units, {k} order(s): {int((al & m).sum())}/{int(m.sum())}")
out(f"   mean sd of passive momentum by number of orders: " + ", ".join(f"{k}: {E.loc[E['n_orders'] == k, 'M_sd'].mean():,.0f}" for k in (1, 2, 3)) + f" (arm B: {B['M_sd'].mean():,.0f})")

out("")
out("--- (f) records of the rebalancing orders ---")
tot_orders = int(E["n_orders"].sum()); full = int(E["n_orders_fully_executed"].sum())
rec = int(E["rebal_records"].sum()); inp = int(E["rebal_in_passive"].sum())
pm = np.array([float(x) for v in E["order_place_m"] for x in str(v).split("|")])
cm = np.array([float(x) for v in E["order_cancel_m"] for x in str(v).split("|")])
sz = np.array([float(x) for v in E["order_sizes"] for x in str(v).split("|")])
out(f"orders {tot_orders}; executed in full {full}; records {rec} ({tot_orders} placements + {rec - tot_orders} cancellations); in the passive band {inp} ({100*inp/rec:.1f}%)")
out(f"placements with passive momentum: {int((pm != 0).sum())}/{len(pm)}; of these at exactly size x 550: {int((np.abs(pm - sz * 550) < 0.5).sum())}")
canc = cm != 0
out(f"cancellations with passive momentum: {int(canc.sum())}; larger in size than the placement jump: {int((np.abs(cm[canc]) > np.abs(pm[canc]) + 0.5).sum())}; "
    f"smaller: {int((np.abs(cm[canc]) < np.abs(pm[canc]) - 0.5).sum())}; equal: {int((np.abs(np.abs(cm[canc]) - np.abs(pm[canc])) <= 0.5).sum())}")
out(f"cancellations that fell outside the passive band: {(rec - tot_orders) - int(canc.sum())} of {rec - tot_orders}")
out(f"median ratio |cancellation jump| / |placement jump| where both exist: {np.median(np.abs(cm[canc & (pm != 0)]) / np.abs(pm[canc & (pm != 0)])):.3f}")

with open("logs/posthoc_E.txt", "w") as f:
    f.write("\n".join(L) + "\n")
