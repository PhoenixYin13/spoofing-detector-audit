"""Post-hoc checks, NOT pre-registered, run after the results were known. They do not enter the verdict.
(a) Out-of-sample threshold: calibrate z* on the first 500 sessions of arm A, evaluate on the second 500 and on the other arms.
(b) Order size equivalent to the threshold: z* x mean sd of M_passive in arm A / (55 ticks per 0.1 s), i.e. the size of a single
    order at the 'traditional' planted position (0.8 alpha above the outer edge) whose jump would just reach the threshold.
Writes logs/posthoc_checks.txt."""
import json, numpy as np, pandas as pd
L = []
def out(x=""):
    print(x); L.append(x)
out("=== Post-hoc checks (not pre-registered) ===")
for name, prefix, arms in (("primary", "", ["B", "Bp_calm", "Bp_crash", "C_trad", "C_layer", "D_trad", "D_layer", "Bp_crash_lot11", "Bp_crash_lot56"]),
                           ("heavy-tailed sizes", "H_", ["B", "Bp_crash", "C_trad", "D_trad"])):
    A = pd.read_csv(f"results/{prefix}A.csv").sort_values("seed")
    s = A["score"].to_numpy()
    z_full = np.sort(s)[989]
    z_half = np.sort(s[:500])[494]          # 495th smallest of the first 500: 5 of those 500 lie above it
    out(f"--- {name} ---")
    out(f"(a) threshold from all 1,000 A sessions: {z_full:.3f}; from the first 500 only: {z_half:.3f}")
    out(f"    alarm rate of the second 500 A sessions at the first-half threshold: {(s[500:] > z_half).sum()}/500 = {100*(s[500:] > z_half).mean():.2f}%")
    for a in arms:
        try:
            x = pd.read_csv(f"results/{prefix}{a}.csv") if not a.startswith("Bp_crash_lot") else pd.read_csv(f"results/{a}.csv")
        except FileNotFoundError:
            continue
        out(f"    {a:15s} alarms at first-half threshold {(x['score'] > z_half).sum()}/{len(x)} = {100*(x['score'] > z_half).mean():.2f}%   "
            f"(at the pre-registered threshold {(x['score'] > z_full).sum()}/{len(x)})")
    sd = A["M_sd"].mean()
    calib = json.load(open("calibration_primary.json" if prefix == "" else "calibration_heavy.json"))
    eq = z_full * sd / (55 / 0.1)
    out(f"(b) mean sd of per-interval passive momentum in A: {sd:,.0f}; z* x sd = {z_full*sd:,.0f}; "
        f"equivalent single order at the planted position: {eq:.0f} units = {eq/calib['size_mean']:.0f} x mean order size "
        f"(planted order: {calib['plant_size']} units = {calib['plant_size']/calib['size_mean']:.1f} x mean)")
    out("    approximation: uses the mean sd of calm sessions and ignores that a large order raises its own session's sd")
with open("logs/posthoc_checks.txt", "w") as f:
    f.write("\n".join(L) + "\n")
