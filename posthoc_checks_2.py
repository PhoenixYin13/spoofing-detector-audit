"""Post-hoc checks, part 2. NOT pre-registered: run after the results were known, while the report was being written.
They do not enter the verdict. Reads results/*.csv and the calibration files only; nothing is re-simulated.
(a) Scale of market-maker momentum against the alarm threshold.
(b) How often the forced sale emptied the bid side down to the placement cap (2,000 ticks).
(c) Operating points other than 1%: detection of planted orders at calm false-alarm rates of 1, 2, 5 and 10%.
Writes logs/posthoc_checks_2.txt."""
import json
import numpy as np, pandas as pd

L = []
def out(x=""):
    print(x); L.append(x)

DT = 0.1
out("=== Post-hoc checks, part 2 (not pre-registered) ===")

# ---------------------------------------------------------------- (a)
cal = json.load(open("calibration_primary.json"))
alpha = cal["alpha"]
A = pd.read_csv("results/A.csv").sort_values("seed")
z = np.sort(A["score"].to_numpy())[989]
thr_m = z * A["M_sd"].mean()
vmax = alpha / DT                                   # largest velocity inside the passive band (at its inner edge)
out("--- (a) market-maker momentum against the threshold (primary configuration) ---")
out(f"threshold z* = {z:.3f}; z* x mean sd of M_passive in A = {thr_m:,.0f}")
out(f"largest velocity in the passive band = alpha / dt = {alpha} / {DT} = {vmax:.0f} per unit")
out(f"units that must enter the band at its inner edge within one interval to reach that momentum: {thr_m / vmax:.1f}")
out("if the quotes of all 4 makers on ONE side enter the band at its inner edge in the same interval (not a strict")
out("bound: cancellations on one side and submissions on the other can add with the same sign):")
for lot in (11, 28, 56):
    out(f"   lot {lot:2d}: 4 x {lot} x {vmax:.0f} = {4 * lot * vmax:,.0f}   ({4 * lot * vmax / thr_m:.2f} of the threshold momentum)")
out("observed, sessions whose top interval was market-maker-made:")
for arm, lot in (("Bp_calm", 28), ("Bp_crash_lot11", 11), ("Bp_crash", 28), ("Bp_crash_lot56", 56)):
    x = pd.read_csv(f"results/{arm}.csv")
    mm = x[x["max_owner"] == "mm"]
    if len(mm) == 0:
        out(f"   {arm:15s} lot {lot:2d}: 0 of {len(x)} sessions")
        continue
    m = mm["M_maxabs"].to_numpy()
    out(f"   {arm:15s} lot {lot:2d}: {len(mm)} of {len(x)} sessions; largest |M| median {np.median(m):,.0f}, 90% {np.percentile(m, 90):,.0f}, "
        f"max {m.max():,.0f}; above 4 x lot x {vmax:.0f}: {int((m > 4 * lot * vmax).sum())}; alarms {int((mm['score'] > z).sum())}")
x = pd.read_csv("results/Bp_crash.csv")
row = x[(x["max_owner"] == "mm") & (x["score"] > z)]
for _, r in row.iterrows():
    out(f"   the one market-maker-made alarm at lot 28: seed {int(r['seed'])}, score {r['score']:.2f}, largest |M| {r['M_maxabs']:,.0f}, "
        f"session sd {r['M_sd']:,.0f}, top interval {r['t_max'] - r['t_crash']:+.1f} s from the crash, bid fall {r['crash_bid_gap']:.0f} ticks")

for arm in ("Bp_crash", "Bp_crash_lot56"):
    x = pd.read_csv(f"results/{arm}.csv")
    al = x[x["score"] > z]
    lag = al["t_max"] - al["t_crash"]
    mmk = al["max_owner"] == "mm"
    parts = (("before the forced sale", lag < 0), ("0-120 s after it", (lag >= 0) & (lag <= 120)),
             ("more than 120 s after it", lag > 120))
    out(f"   {arm}: timing of the {len(al)} alarms relative to the forced sale: " +
        "; ".join(f"{lab} {int(m.sum())} (maker-made {int((m & mmk).sum())})" for lab, m in parts))
out(f"one maker alone, lot 56: its two quotes can add to at most 2 x 56 x {vmax:.0f} = {2 * 56 * vmax:,.0f}; "
    f"z* x session sd is at least {z * A['M_sd'].min():,.0f} in A and "
    f"{z * pd.read_csv('results/Bp_crash_lot56.csv')['M_sd'].min():,.0f} in the lot-56 arm (arithmetic, not simulated)")

# ---------------------------------------------------------------- (b)
out("")
out("--- (b) forced sale emptying the bid side down to the placement cap ---")
out("crash_bid_gap >= 2000 ticks means the sale consumed every resting bid within the 2,000-tick placement cap")
for arm in ("B", "Bp_crash", "Bp_crash_lot11", "Bp_crash_lot56", "D_trad", "D_layer", "H_B", "H_Bp_crash", "H_D_trad"):
    x = pd.read_csv(f"results/{arm}.csv")
    zz = z if not arm.startswith("H_") else np.sort(pd.read_csv("results/H_A.csv")["score"].to_numpy())[989]
    sw = x["crash_bid_gap"] >= 2000
    al = x["score"] > zz
    out(f"   {arm:15s} swept {int(sw.sum())}/{len(x)} = {100 * sw.mean():.1f}%; crash sale median {x['crash_size'].median():.0f} units; "
        f"alarms when swept {int((al & sw).sum())}/{int(sw.sum())}, otherwise {int((al & ~sw).sum())}/{int((~sw).sum())}")

# ---------------------------------------------------------------- (c)
out("")
out("--- (c) operating points other than the pre-registered 1% ---")
out("threshold = the score exceeded by the stated share of arm A's 1,000 sessions; entries are alarm rates in %")
for name, prefix, arms in (("primary", "", ["B", "Bp_calm", "Bp_crash", "C_trad", "C_layer", "D_trad", "D_layer"]),
                           ("heavy-tailed sizes", "H_", ["B", "Bp_crash", "C_trad", "D_trad"])):
    s = np.sort(pd.read_csv(f"results/{prefix}A.csv")["score"].to_numpy())
    d = {a: pd.read_csv(f"results/{prefix}{a}.csv")["score"].to_numpy() for a in arms}
    out(f"{name}:")
    out("   calm false-alarm rate   threshold   " + "   ".join(f"{a:>8s}" for a in arms))
    for fa in (0.01, 0.02, 0.05, 0.10):
        k = int(round(len(s) * (1 - fa))) - 1          # 1% -> index 989
        zz = s[k]
        assert (s > zz).sum() == int(round(len(s) * fa))
        out(f"   {100 * fa:19.0f}%   {zz:9.2f}   " + "   ".join(f"{100 * (d[a] > zz).mean():8.2f}" for a in arms))

# ---------------------------------------------------------------- (d)
def auc(x, y):
    """P(x > y) + 0.5 P(x == y), by sorting (same definition as the pre-registration)."""
    ys = np.sort(np.asarray(y, dtype=float))
    x = np.asarray(x, dtype=float)
    lo = np.searchsorted(ys, x, side="left")
    hi = np.searchsorted(ys, x, side="right")
    return float((lo + 0.5 * (hi - lo)).sum() / (len(x) * len(ys)))

out("")
out("--- (d) does stress shift the whole score distribution, even where the 1% alarm rate does not move? ---")
out("AUC of each manipulation-free stress arm against calm arm A (0.5 = same distribution); 95% session bootstrap, 2,000 resamples")
rng = np.random.default_rng(20261208)
for name, prefix, arms in (("primary", "", ["B", "Bp_calm", "Bp_crash", "Bp_crash_lot11", "Bp_crash_lot56"]),
                           ("heavy-tailed sizes", "H_", ["B", "Bp_crash"])):
    a = pd.read_csv(f"results/{prefix}A.csv")["score"].to_numpy()
    out(f"{name}:")
    for arm in arms:
        fn = f"results/{arm}.csv" if arm.startswith("Bp_crash_lot") else f"results/{prefix}{arm}.csv"
        x = pd.read_csv(fn)["score"].to_numpy()
        bs = [auc(x[rng.integers(0, len(x), len(x))], a[rng.integers(0, len(a), len(a))]) for _ in range(2000)]
        lo, hi = np.percentile(bs, [2.5, 97.5])
        out(f"   AUC({arm} vs A) = {auc(x, a):.4f}  [95% {lo:.4f}, {hi:.4f}]; median score {np.median(x):.2f} (A: {np.median(a):.2f})")

from math import comb
def fisher_two_sided(a, n1, b, n2):
    """Two-sided Fisher exact p for a/n1 against b/n2 (sum of table probabilities not larger than the observed one)."""
    k = a + b
    den = comb(n1 + n2, k)
    p = [comb(n1, i) * comb(n2, k - i) / den for i in range(max(0, k - n2), min(k, n1) + 1)]
    obs = comb(n1, a) * comb(n2, b) / den
    return sum(x for x in p if x <= obs * (1 + 1e-9))
zc = np.sort(pd.read_csv("results/A.csv")["score"].to_numpy())[989]
n_calm = int((pd.read_csv("results/Bp_calm.csv")["score"] > zc).sum())
n_crash = int((pd.read_csv("results/Bp_crash.csv")["score"] > zc).sum())
out(f"market-maker arms against their own no-crash control: Bp_crash {n_crash}/500 against Bp_calm {n_calm}/500, "
    f"Fisher exact two-sided p = {fisher_two_sided(n_crash, 500, n_calm, 500):.3f}")

# ---------------------------------------------------------------- (e)
out("")
out("--- (e) order-size Z-score baseline in the market-maker arms ---")
out("median session score of the size Z-score baseline (largest (size - mean) / sd over the session's submissions):")
for arm in ("A", "B", "Bp_calm", "Bp_crash", "C_trad", "D_trad"):
    x = pd.read_csv(f"results/{arm}.csv")
    out(f"   {arm:10s} median {x['base_sizeZ'].median():6.2f}; market-maker records per session {x['mm_records'].mean():,.0f}")

with open("logs/posthoc_checks_2.txt", "w") as f:
    f.write("\n".join(L) + "\n")
