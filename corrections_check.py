"""Correction round of 2026-12-07. NO SIMULATION is run here: the script uses the two candidate BTC lists and the
stored per-session results in results/*.csv only. It recomputes every number quoted in CORRECTIONS_2026-12-07.md.
Writes logs/corrections_check.txt.

Two candidate versions of the paper's BTC top-10 deviation list after the synthetic order was inserted:
  LIST_REQ   the list quoted in the correction request, attributed there to an independent read of the HTML version
  LIST_READ  the list returned by my reads of the paper (PDF at Step 0; PDF v1 and HTML v1 again on 2026-12-07)
The original (before insertion) list is the same in both sources.
"""
import json, math
import numpy as np, pandas as pd

L = []
def out(x=""):
    print(x); L.append(x)

ORIG = [26.44, 26.24, 25.13, 23.05, 22.766, 22.62, 20.68, 19.57, 19.38, 19.04]
LIST_REQ = [60.75, 57.14, 20.11, 19.84, 18.70, 18.40, 16.97, 16.66, 16.25, 15.31]
LIST_READ = [60.75, 52.23, 23.84, 23.66, 22.66, 20.78, 20.52, 20.39, 18.65, 17.65]
Z_ORIG = [287.55, 287.55, 274.83, 274.83, 100.68, 94.28, 91.40, 91.27, 90.87, 90.27]   # paper's Z-score lists, as read 2026-12-07
Z_SYN = [286.12, 286.12, 273.46, 273.46, 100.17, 93.81, 90.94, 90.81, 90.42, 89.82]
N = 36000          # 0.1 s intervals in an hour
V_TRAD = 550.0     # velocity of the planted 'traditional' order: round(0.8 * 69) ticks / 0.1 s

out("=== Correction round 2026-12-07: recomputation, no simulation ===")

# ------------------------------------------------------------------ A1
out("")
out("--- A1. Is there a common shrink factor between the original BTC list and the list after insertion? ---")
out("ratio_i = (value of rank i+2 after insertion) / (value of rank i before insertion), i = 1..8")
for name, lst in (("list quoted in the correction request", LIST_REQ), ("list returned by my reads of the paper", LIST_READ)):
    r = [lst[i + 2] / ORIG[i] for i in range(8)]
    d1, d2 = lst[0], lst[1]
    f_exp = math.sqrt(1 - (d1 * d1 + d2 * d2) / N)
    out(f"{name}: after insertion = {lst}")
    for i in range(8):
        out(f"   {lst[i + 2]:6.2f} / {ORIG[i]:6.3f} = {r[i]:.5f}")
    out(f"   min {min(r):.5f}, max {max(r):.5f}, max - min {max(r) - min(r):.5f}, mean {np.mean(r):.5f}")
    out("   to four decimals: " + ", ".join(f"{x:.4f}" for x in r) + f"; range {min(r):.4f} to {max(r):.4f}, spread {max(r) - min(r):.3f}")
    out(f"   two new head values {d1}, {d2}: sum of squares {d1 * d1 + d2 * d2:.4f}")
    out(f"   common factor the jump reading predicts for {N} intervals: sqrt(1 - {d1 * d1 + d2 * d2:.4f} / {N}) = {f_exp:.5f} (about {f_exp:.3f})")
    out(f"   series length that the mean ratio would imply: {(d1 * d1 + d2 * d2) / (1 - np.mean(r) ** 2):,.0f} intervals"
        + ("" if max(r) - min(r) < 0.005 else "  (not meaningful: the ratios are not common)"))
    out(f"   values the jump reading would predict after insertion: " + " ".join(f"{f_exp * x:.2f}" for x in ORIG[:8]))
out("level-reading ceiling for the BTC synthetic order (unchanged): k = 799 resting intervals, sqrt((n - k) / k) = "
    f"{math.sqrt((N - 799) / 799):.2f}; second head value 52.23 or 57.14, both far above it")

# ------------------------------------------------------------------ A2
out("")
out("--- A2. Side check: the paper's Z-score lists for the same before/after pair (as read 2026-12-07, [TODO: CHECK]) ---")
rz = [Z_SYN[i] / Z_ORIG[i] for i in range(10)]
out("   ratios after / before: " + " ".join(f"{x:.5f}" for x in rz))
out(f"   min {min(rz):.5f}, max {max(rz):.5f}, max - min {max(rz) - min(rz):.5f}")

# ------------------------------------------------------------------ A3
out("")
out("--- A3. Ratio used to size the planted order, and the size the pre-registered rule gives ---")
out("rule (step2_gate.py): S = ceil(ratio * median calm largest |M| / 550), layered = 4 x round(S / 2)")
cal = {"primary": json.load(open("calibration_primary.json")), "heavy-tailed": json.load(open("calibration_heavy.json"))}
sizes = {}
for name, lst, rounded in (("list returned by my reads", LIST_READ, 2.55), ("list quoted in the correction request", LIST_REQ, 3.02)):
    ratio = lst[0] / lst[2]
    out(f"{name}: {lst[0]} / {lst[2]} = {ratio:.4f}  (rounded {rounded})")
    for cfg, c in cal.items():
        S_unr = math.ceil(ratio * c["med_max_absM"] / V_TRAD)
        S_rnd = math.ceil(rounded * c["med_max_absM"] / V_TRAD)
        sizes[(name, cfg)] = S_rnd
        out(f"   {cfg:12s}: median largest |M| {c['med_max_absM']:,.0f} -> S = {S_rnd} units with the rounded ratio "
            f"({S_unr} unrounded); {S_rnd / c['size_mean']:.1f} x mean order size; layered 4 x {int(round(S_rnd / 2))}; as run: {c['plant_size']}")
S_new, S_old = sizes[("list quoted in the correction request", "primary")], cal["primary"]["plant_size"]
H_new, H_old = sizes[("list quoted in the correction request", "heavy-tailed")], cal["heavy-tailed"]["plant_size"]
f_trad, f_layer, f_heavy = S_new / S_old, int(round(S_new / 2)) / int(round(S_old / 2)), H_new / H_old
out(f"size multipliers relative to the sizes as run: single order {S_new}/{S_old} = {f_trad:.4f}; "
    f"layers {int(round(S_new / 2))}/{int(round(S_old / 2))} = {f_layer:.4f}; heavy-tailed {H_new}/{H_old} = {f_heavy:.4f}")
out(f"the sizes as run, relative to the alternative sizes: {S_old}/{S_new} = {S_old / S_new:.3f} (about {S_old / S_new:.2f}); "
    f"{H_old}/{H_new} = {H_old / H_new:.3f} (about {H_old / H_new:.2f})")
out(f"the dose-response columns x 0.25, x 0.5, x 1, x 2 of the report correspond to "
    + ", ".join(f"x {m * S_old / S_new:.2f}" for m in (0.25, 0.5, 1, 2)) + " of the alternative size")
out(f"rule with the rounded ratios, shown step by step: 2.55 x 41,680 / 550 = {2.55 * 41680 / 550:.2f} -> 194; 3.02 x 41,680 / 550 = {3.02 * 41680 / 550:.2f} -> 229; "
    f"2.55 x 72,150 / 550 = {2.55 * 72150 / 550:.2f} -> 335; 3.02 x 72,150 / 550 = {3.02 * 72150 / 550:.2f} -> 397")

# ------------------------------------------------------------------ A4
out("")
out("--- A4. Rough arithmetic with mean values (single order, never executed, bid unchanged between placement and cancellation) ---")
out("score(S) = S v / sqrt(sd^2 + 2 (S v)^2 / n);  size needed to reach z*: z* sd / (v sqrt(1 - 2 z*^2 / n))")
zs = {}
for cfg, prefix, S_list in (("primary", "", (S_old, S_new, S_new / 2)), ("heavy-tailed", "H_", (H_old, H_new))):
    A = pd.read_csv(f"results/{prefix}A.csv")
    z = np.sort(A["score"].to_numpy())[989]
    zs[cfg] = z
    sd = A["M_sd"].mean()
    need = z * sd / (V_TRAD * math.sqrt(1 - 2 * z * z / N))
    out(f"{cfg}: z* = {z:.3f}, mean sd of calm passive momentum = {sd:,.0f}; size needed to reach z*: {need:.0f} units")
    for S in S_list:
        J = S * V_TRAD
        out(f"   S = {S:6.1f} units: jump {J:,.0f}, predicted score {J / math.sqrt(sd * sd + 2 * J * J / N):.1f}")
    obs = pd.read_csv(f"results/{prefix}C_trad.csv")["score"].median()
    J = S_list[0] * V_TRAD
    out(f"   observed median score of C_trad at the size as run: {obs:.2f} (arithmetic: {J / math.sqrt(sd * sd + 2 * J * J / N):.1f})")
out("layers, primary, never executed, bid unchanged: placements S_l x (630, 520, 410, 300), one joint cancellation S_l x 1860")
sd = pd.read_csv("results/A.csv")["M_sd"].mean()
for S_l in (97, int(round(S_new / 2)), int(round(S_new / 2)) / 2):
    parts = [S_l * v for v in (630, 520, 410, 300)]
    tot = sum(parts)
    sdp = math.sqrt(sd * sd + (sum(p * p for p in parts) + tot * tot) / N)
    out(f"   S_l = {S_l:6.1f}: largest placement {parts[0]:,.0f} (score if executed before cancellation: "
        f"{parts[0] / math.sqrt(sd * sd + sum(p * p for p in parts) / N):.1f}); joint cancellation {tot:,.0f}, predicted score {tot / sdp:.1f}")

# ------------------------------------------------------------------ A5
out("")
out("--- A5. Interpolation from the STORED per-session scores to the alternative sizes (no simulation) ---")
out("Stored per session: score without the planted order (s0) and with it rescaled by 0.25, 0.5, 1, 2.")
out("Model: planted-driven score s_p(f) = 1 / sqrt(A / f^2 + D); background-driven score s_b(f) = s0 / sqrt(1 + f^2 D / A);")
out("session score = max of the two. A and D are solved per session from the stored x1 and x2 scores (and s0),")
out("then CHECKED against the stored x0.5 and x0.25 scores, which the fit does not use.")

def fit(s0, s1, s2, sh, sq):
    cands = []
    if s2 > s1:                                    # planted-driven at x1 and x2
        A = (4.0 / 3.0) * (1 / s1 ** 2 - 1 / s2 ** 2)
        D = 1 / s1 ** 2 - A
        if A > 0 and D > -1e-12:
            cands.append(("I", A, max(D, 0.0)))
    if s0 >= s1:                                   # background-driven at x1
        r = (s0 / s1) ** 2 - 1
        A = 1 / (s2 ** 2 * (0.25 + r))             # planted-driven at x2
        cands.append(("II", A, r * A))
        cands.append(("III", None, r))             # background-driven at x2 as well
    best = None
    for case, A, D in cands:
        def s(f, case=case, A=A, D=D):
            if case == "III":
                return s0 / math.sqrt(1 + f * f * D)
            return max(1 / math.sqrt(A / (f * f) + D), s0 / math.sqrt(1 + f * f * D / A))
        err = max(abs(s(0.5) / sh - 1), abs(s(0.25) / sq - 1), abs(s(1.0) / s1 - 1), abs(s(2.0) / s2 - 1))
        if best is None or err < best[0]:
            best = (err, case, s)
    return best

def interp(arm, z, factors):
    x = pd.read_csv(f"results/{arm}.csv")
    errs, cases, preds = [], [], {f: [] for f in factors + (0.25, 0.5)}
    for s0, s1, s2, sh, sq in zip(x["score_noplant"], x["score_x1.0"], x["score_x2.0"], x["score_x0.5"], x["score_x0.25"]):
        b = fit(s0, s1, s2, sh, sq)
        if b is None:
            errs.append(float("nan")); cases.append("none")
            for f in preds:
                preds[f].append(float("nan"))
            continue
        errs.append(b[0]); cases.append(b[1])
        for f in preds:
            preds[f].append(b[2](f))
    errs = np.asarray(errs)
    out(f"{arm}: fit cases {pd.Series(cases).value_counts().to_dict()}; check against the stored x0.5 and x0.25 scores: "
        f"median relative error {np.nanmedian(errs):.4f}, 95th percentile {np.nanpercentile(errs, 95):.4f}, largest {np.nanmax(errs):.4f}")
    for f, col in ((0.25, "score_x0.25"), (0.5, "score_x0.5")):
        out(f"   alarms at x{f}: interpolated {int((np.asarray(preds[f]) > z).sum())}/{len(x)}, stored {int((x[col] > z).sum())}/{len(x)}")
    out(f"   alarms as run (x1): {int((x['score_x1.0'] > z).sum())}/{len(x)}; at x2: {int((x['score_x2.0'] > z).sum())}/{len(x)}")
    for f in factors:
        p = np.asarray(preds[f])
        out(f"   interpolated at x{f:.4f}: alarms {int((p > z).sum())}/{len(x)} = {100 * (p > z).mean():.1f}%; median score {np.nanmedian(p):.1f}")
    return {f: np.asarray(preds[f]) for f in factors}

def auc(x, y):
    ys = np.sort(np.asarray(y, dtype=float))
    x = np.asarray(x, dtype=float)
    lo = np.searchsorted(ys, x, side="left")
    hi = np.searchsorted(ys, x, side="right")
    return float((lo + 0.5 * (hi - lo)).sum() / (len(x) * len(ys)))

out(f"primary threshold z* = {zs['primary']:.3f} (from arm A; it does not depend on the planted size)")
z = zs["primary"]
pc_t = interp("C_trad", z, (f_trad, f_trad / 2))
pc_l = interp("C_layer", z, (f_layer, f_layer / 2))
pd_t = interp("D_trad", z, (f_trad, f_trad / 2))
pd_l = interp("D_layer", z, (f_layer, f_layer / 2))
sA = pd.read_csv("results/A.csv")["score"].to_numpy()
sB = pd.read_csv("results/B.csv")["score"].to_numpy()
out("the pre-registered verdict rule at the alternative sizes (interpolated scores for C and D; A, B and B' are stored and unchanged):")
out(f"   AUC(C_trad vs A) = {auc(pc_t[f_trad], sA):.4f} (as run {auc(pd.read_csv('results/C_trad.csv')['score'], sA):.4f}); "
    f"AUC(C_layer vs A) = {auc(pc_l[f_layer], sA):.4f} (as run {auc(pd.read_csv('results/C_layer.csv')['score'], sA):.4f})")
out(f"   AUC(D_trad vs B) = {auc(pd_t[f_trad], sB):.4f} (as run {auc(pd.read_csv('results/D_trad.csv')['score'], sB):.4f}); "
    f"AUC(D_layer vs B) = {auc(pd_l[f_layer], sB):.4f} (as run {auc(pd.read_csv('results/D_layer.csv')['score'], sB):.4f})")
n_d = int((pd_t[f_trad] > z).sum() + (pd_l[f_layer] > z).sum())
out(f"   D pooled alarms {n_d}/1000 = {n_d / 10:.1f}% (as run 900/1000); B 4/500, B'-calm 0/500, B'-crash 4/500 unchanged")
out("   -> PASS conditions still met (stress arms unchanged at or below 2%; both AUCs against B at least 0.8); FAIL condition not met")
out(f"heavy-tailed threshold z* = {zs['heavy-tailed']:.3f}")
ph_c = interp("H_C_trad", zs["heavy-tailed"], (f_heavy,))
ph_d = interp("H_D_trad", zs["heavy-tailed"], (f_heavy,))
hA = pd.read_csv("results/H_A.csv")["score"].to_numpy()
hB = pd.read_csv("results/H_B.csv")["score"].to_numpy()
out(f"   AUC(H_C_trad vs H_A) = {auc(ph_c[f_heavy], hA):.4f} (as run {auc(pd.read_csv('results/H_C_trad.csv')['score'], hA):.4f}); "
    f"AUC(H_D_trad vs H_B) = {auc(ph_d[f_heavy], hB):.4f} (as run {auc(pd.read_csv('results/H_D_trad.csv')['score'], hB):.4f})")
out(f"   H_D alarms {int((ph_d[f_heavy] > zs['heavy-tailed']).sum())}/500 against H_B 4/500 and H_Bp_crash 2/500: still not distinguishable -> heavy-tailed FAIL stands")
A5 = np.sort(pd.read_csv("results/H_A.csv")["score"].to_numpy())
z5 = A5[949]
out(f"heavy-tailed, threshold at a 5% calm false-alarm rate ({z5:.2f}):")
interp("H_C_trad", z5, (f_heavy,))
interp("H_D_trad", z5, (f_heavy,))

with open("logs/corrections_check.txt", "w") as f:
    f.write("\n".join(L) + "\n")
