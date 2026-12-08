"""Pre-registered analysis of arm E (see PRE_REG_ARM_E.md). Written and fingerprinted before any arm E session was run.

Reads results/E.csv and, read-only, the stored results of arms A, B, D_trad and D_layer. Definitions (threshold,
alarm, AUC, bootstrap size and seed) are imported from the frozen analysis.py. Nothing of the main study is recomputed
or rewritten. Writes logs/analysis_E.txt and results/summary_E.json.

Environment overrides, used only for the code smoke test: SPOOF_E_CSV (path of the arm E file), SPOOF_E_OUT (output
directory for both output files).
"""
import datetime, json, os

import numpy as np
import pandas as pd

from analysis import zstar, rate, auc, ci, NBOOT, BOOT_SEED      # frozen definitions of the main study
from predict_arm_E import predict, predict_calibrated, BINS

E_CSV = os.environ.get("SPOOF_E_CSV", "results/E.csv")
OUT = os.environ.get("SPOOF_E_OUT", "")
LOG_PATH = os.path.join(OUT, "analysis_E.txt") if OUT else "logs/analysis_E.txt"
SUM_PATH = os.path.join(OUT, "summary_E.json") if OUT else "results/summary_E.json"
HI, LO = 0.10, 0.02          # readings stated in advance: above 10% / below 2%


def main():
    A = pd.read_csv("results/A.csv"); B = pd.read_csv("results/B.csv")
    Dt = pd.read_csv("results/D_trad.csv"); Dl = pd.read_csv("results/D_layer.csv")
    E = pd.read_csv(E_CSV)
    L = []
    def out(x=""):
        print(x); L.append(x)
    S = {"A": A["score"].to_numpy(float), "B": B["score"].to_numpy(float), "D_trad": Dt["score"].to_numpy(float),
         "D_layer": Dl["score"].to_numpy(float), "E": E["score"].to_numpy(float)}
    z = zstar(S["A"])
    n_e = len(E)
    out(f"=== Analysis of arm E, {datetime.datetime.now().isoformat(timespec='seconds')} ===")
    out(f"arm E file {E_CSV}: {n_e} sessions, seeds {int(E['seed'].min())}..{int(E['seed'].max())}")
    out(f"threshold z* from stored arm A (1% of its {len(A)} sessions above it): {z:.3f}")
    out(f"bootstrap: {NBOOT} resamples of sessions within arms (A, B, D_trad, D_layer, E), seed {BOOT_SEED}; "
        "the threshold is re-derived from the resampled arm A each time")

    # ---------------- primary quantities ----------------
    Dpool = np.concatenate([S["D_trad"], S["D_layer"]])
    r = {k: rate(v, z) for k, v in S.items()}
    r["D_pooled"] = rate(Dpool, z)
    al_e = int((S["E"] > z).sum())
    point = dict(rate_E=r["E"], E_minus_B=r["E"] - r["B"], D_minus_E=r["D_pooled"] - r["E"], ratio_E_to_A=r["E"] / r["A"],
                 auc_E_vs_B=auc(S["E"], S["B"]), auc_Dtrad_vs_E=auc(S["D_trad"], S["E"]), auc_Dlayer_vs_E=auc(S["D_layer"], S["E"]))
    rng = np.random.default_rng(BOOT_SEED)
    boot = {k: [] for k in point}
    for _ in range(NBOOT):
        R = {k: v[rng.integers(0, len(v), len(v))] for k, v in S.items()}
        zb = zstar(R["A"])
        rb = {k: rate(v, zb) for k, v in R.items()}
        rd = rate(np.concatenate([R["D_trad"], R["D_layer"]]), zb)
        boot["rate_E"].append(rb["E"]); boot["E_minus_B"].append(rb["E"] - rb["B"]); boot["D_minus_E"].append(rd - rb["E"])
        boot["ratio_E_to_A"].append(rb["E"] / rb["A"] if rb["A"] > 0 else np.nan)
        boot["auc_E_vs_B"].append(auc(R["E"], R["B"])); boot["auc_Dtrad_vs_E"].append(auc(R["D_trad"], R["E"]))
        boot["auc_Dlayer_vs_E"].append(auc(R["D_layer"], R["E"]))
    CI = {k: ci(v) for k, v in boot.items()}

    out("")
    out("--- PRIMARY: session alarm rate of arm E at z* ---")
    out(f"   E         {al_e:4d}/{n_e:<4d} = {100*r['E']:6.2f}%  [95% {100*CI['rate_E'][0]:.2f}, {100*CI['rate_E'][1]:.2f}]"
        f"   ratio to A {point['ratio_E_to_A']:.2f} [{CI['ratio_E_to_A'][0]:.2f}, {CI['ratio_E_to_A'][1]:.2f}]")
    out(f"   stored, unchanged: A {int((S['A'] > z).sum())}/{len(A)} = {100*r['A']:.2f}%; B {int((S['B'] > z).sum())}/{len(B)} = {100*r['B']:.2f}%; "
        f"D_trad {int((S['D_trad'] > z).sum())}/{len(Dt)}; D_layer {int((S['D_layer'] > z).sum())}/{len(Dl)}; "
        f"D pooled {int((Dpool > z).sum())}/{len(Dpool)} = {100*r['D_pooled']:.2f}%")
    out(f"   E - B        = {100*point['E_minus_B']:+7.2f} points  [95% {100*CI['E_minus_B'][0]:+.2f}, {100*CI['E_minus_B'][1]:+.2f}]")
    out(f"   D pooled - E = {100*point['D_minus_E']:+7.2f} points  [95% {100*CI['D_minus_E'][0]:+.2f}, {100*CI['D_minus_E'][1]:+.2f}]")
    out(f"   AUC(E vs B)       = {point['auc_E_vs_B']:.4f}  [95% {CI['auc_E_vs_B'][0]:.4f}, {CI['auc_E_vs_B'][1]:.4f}]")
    out(f"   AUC(D_trad vs E)  = {point['auc_Dtrad_vs_E']:.4f}  [95% {CI['auc_Dtrad_vs_E'][0]:.4f}, {CI['auc_Dtrad_vs_E'][1]:.4f}]")
    out(f"   AUC(D_layer vs E) = {point['auc_Dlayer_vs_E']:.4f}  [95% {CI['auc_Dlayer_vs_E'][0]:.4f}, {CI['auc_Dlayer_vs_E'][1]:.4f}]")
    if r["E"] > HI:
        reading = "ABOVE 10%: by the reading stated in advance the report's conclusion strengthens (legitimate large orders trip the detector in a crash)"
    elif r["E"] < LO:
        reading = "BELOW 2%: by the reading stated in advance the report's conclusion weakens (only synchronised maker re-quoting trips it)"
    else:
        reading = "BETWEEN 2% and 10%: neither reading stated in advance applies"
    out("reading stated in advance: " + reading)
    out(f"   whole 95% interval above 10%: {CI['rate_E'][0] > HI}; whole 95% interval below 2%: {CI['rate_E'][1] < LO}")

    # ---------------- predictions made before the run ----------------
    p, q = predict(), predict_calibrated()
    out("")
    out("--- Predictions logged before the run (logs/arm_E_prediction.txt) against the result ---")
    out(f"   alarm rate: observed {100*r['E']:.1f}%; idealised arithmetic {100*p['rate']:.1f}%; calibrated on stored D_trad {100*q['rate']:.1f}%")
    out(f"   inside the band stated in advance (30% to 52%): {0.30 <= r['E'] <= 0.52}")
    al = E["score"] > z
    for k in (1, 2, 3):
        m = E["n_orders"] == k
        out(f"   {k} order(s): observed {int((al & m).sum())}/{int(m.sum())} = {100*al[m].mean():.1f}%; "
            f"arithmetic {100*p['by_k'][k]:.1f}%; calibrated {100*q['by_k'][k]:.1f}%")
    for lo, hi in BINS:
        m = (E["max_size"] >= lo) & (E["max_size"] <= hi)
        b = f"{lo}-{hi}"
        out(f"   largest order {b} units: observed {int((al & m).sum())}/{int(m.sum())} = {100*al[m].mean() if m.any() else float('nan'):.1f}%; "
            f"arithmetic {100*p['by_bin'][b]:.1f}%; calibrated {100*q['by_bin'][b]:.1f}%")
    out(f"   median session score: observed {E['score'].median():.1f}; arithmetic {p['median_score']:.1f}; calibrated {q['median_score']:.1f}")

    # ---------------- descriptives ----------------
    out("")
    out("--- Descriptives ---")
    s = S["E"]
    out(f"session score quantiles (median, 90%, 99%, max): {np.median(s):.2f} {np.percentile(s, 90):.2f} {np.percentile(s, 99):.2f} {s.max():.2f}")
    out(f"what produced the top interval: all sessions {E['max_owner'].value_counts().to_dict()}; alarmed sessions {E.loc[al, 'max_owner'].value_counts().to_dict()}")
    nr = E["score_norebal"] > z
    out(f"alarms when the rebalancing orders' own momentum is removed from the series: {int(nr.sum())}/{n_e} = {100*nr.mean():.2f}%")
    out(f"number of orders per session: {E['n_orders'].value_counts().sort_index().to_dict()}; mean order size "
        f"{np.mean([int(x) for v in E['order_sizes'] for x in str(v).split('|')]):.1f}; mean of the largest order per session {E['max_size'].mean():.1f}")
    ex = E["n_orders_executed"] > 0
    out(f"sessions with at least one rebalancing order (partly) executed: {int(ex.sum())}/{n_e}; alarm rate there {100*al[ex].mean() if ex.any() else float('nan'):.1f}%, "
        f"otherwise {100*al[~ex].mean():.1f}%; orders executed in full: {int(E['n_orders_fully_executed'].sum())} of {int(E['n_orders'].sum())}")
    out(f"records of the rebalancing orders per session: {E['rebal_records'].mean():.2f}, of which in the passive band {E['rebal_in_passive'].mean():.2f}")
    near = (E["t_max"] - E["t_crash"]).between(-150, 330)
    out(f"top interval between 150 s before and 330 s after the forced sale: {100*near.mean():.1f}% of sessions; among alarmed sessions {100*near[al].mean() if al.any() else float('nan'):.1f}%")
    out(f"crash regime as in arm B: median instantaneous bid fall {E['crash_bid_gap'].median():.0f} ticks (B: {B['crash_bid_gap'].median():.0f}); "
        f"records per session {E['n_records'].mean():,.0f} (B: {B['n_records'].mean():,.0f}); "
        f"mean sd of passive momentum {E['M_sd'].mean():,.0f} (B: {B['M_sd'].mean():,.0f}; D_trad: {Dt['M_sd'].mean():,.0f})")
    out("alarm rate if every rebalancing order were rescaled (exact where no order was executed): "
        + ", ".join(f"x {f}: {100*rate(E[f'score_x{f}'], z):.2f}%" for f in (0.25, 0.5, 1.0, 2.0)))
    out("baselines at their own 1% thresholds from stored arm A (alarm rates E / B / D pooled):")
    for title, col in (("order-size Z-score", "base_sizeZ"), ("cancel-to-trade ratio", "base_ctr"), ("book imbalance", "base_imb")):
        zc = zstar(A[col].to_numpy(float))
        dp = np.concatenate([Dt[col].to_numpy(float), Dl[col].to_numpy(float)])
        out(f"   {title:22s} z* {zc:.4g}: {100*rate(E[col], zc):.2f}% / {100*rate(B[col], zc):.2f}% / {100*rate(dp, zc):.2f}%")

    summary = dict(zstar=z, n=n_e, alarms=al_e, point=point, ci=CI, reading=reading,
                   predicted_arithmetic=p["rate"], predicted_calibrated=q["rate"],
                   alarms_by_owner=E.loc[al, "max_owner"].value_counts().to_dict(), alarms_without_orders=int(nr.sum()))
    with open(LOG_PATH, "w") as f:
        f.write("\n".join(L) + "\n")
    with open(SUM_PATH, "w") as f:
        json.dump(summary, f, indent=1, default=float)


if __name__ == "__main__":
    main()
