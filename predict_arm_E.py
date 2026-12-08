"""Arithmetic prediction for arm E, made and logged BEFORE any arm E session was run.

It uses only what was known beforehand: the threshold z* from stored arm A, the stored sessions of arm B (herding
crash without special orders: each session's top score and the standard deviation of its passive momentum),
n = 36,000 intervals, and the velocity of an order at the planted position, round(0.8 * 69) ticks / 0.1 s = 550.

Simplifications, on purpose:
  * every rebalancing order gives one placement jump and one cancellation jump of the same size, S x 550
    (never executed; best bid unchanged between placement and cancellation; both records in the passive band;
    no other momentum in the same 0.1 s interval);
  * the background of the session is a stored arm B session drawn at random; its own top deviation is deflated by
    the larger standard deviation that the orders cause.
Session score = max( largest S x 550 , background top momentum ) / sqrt( sd_B^2 + 2 * sum (S x 550)^2 / n ).

A second prediction, predict_calibrated(), replaces the idealised order by what stored arm D_trad sessions show for
an order at the same position and in the same +-150 s window (D_trad's order is 194 units and rests 122.43 s): each
D_trad session has its score without the order and with the order rescaled by 0.25, 0.5, 1 and 2, from which the
session's score for any order size follows (planted-driven score 1 / sqrt(A / f^2 + D), background-driven score
s0 / sqrt(1 + f^2 D / A), f = size / 194; A and D solved from the x1 and x2 scores). Several orders in one session are
treated as copies of that session's order pattern with size factors f_i: score = max( max f_i / sqrt(A + D sum f_i^2),
s0 / sqrt(1 + (D / A) sum f_i^2) ). This keeps what D_trad sessions contain (executed orders, bid drift, the crash)
and assumes that orders do not interact except through the session's standard deviation.

Writes logs/arm_E_prediction.txt when run as a script; analysis_E.py imports both functions to print them next to the result.
"""
import math

import numpy as np, pandas as pd

N_INT = 36000
V = 550.0
BINS = ((100, 149), (150, 171), (172, 200))     # largest order of the session; a single order needs about 171 units


def predict(n_mc=200000, seed=20261207):
    A = pd.read_csv("results/A.csv")
    B = pd.read_csv("results/B.csv")
    z = float(np.sort(A["score"].to_numpy())[989])
    rng = np.random.default_rng(seed)
    j = rng.integers(0, len(B), n_mc)
    sd_b = B["M_sd"].to_numpy()[j]
    bg_top = B["score"].to_numpy()[j] * sd_b                 # background top momentum (deviation x sd)
    k = rng.integers(1, 4, n_mc)
    S = rng.integers(100, 201, (n_mc, 3)).astype(float)
    S[np.arange(3)[None, :] >= k[:, None]] = 0.0
    J = S * V
    sd = np.sqrt(sd_b ** 2 + 2.0 * (J ** 2).sum(axis=1) / N_INT)
    s_orders = J.max(axis=1) / sd
    s_bg = bg_top / sd
    score = np.maximum(s_orders, s_bg)
    alarm = score > z
    smax = S.max(axis=1)
    out = dict(z=z, n_mc=n_mc, rate=float(alarm.mean()),
               by_orders=float((s_orders > z).mean()), by_background_only=float(((s_bg > z) & ~(s_orders > z)).mean()),
               by_k={int(q): float(alarm[k == q].mean()) for q in (1, 2, 3)},
               by_bin={f"{lo}-{hi}": float(alarm[(smax >= lo) & (smax <= hi)].mean()) for lo, hi in BINS},
               share_bin={f"{lo}-{hi}": float(((smax >= lo) & (smax <= hi)).mean()) for lo, hi in BINS},
               median_score=float(np.median(score)),
               single_order_size=float(z * B["M_sd"].mean() / (V * np.sqrt(1 - 2 * z * z / N_INT))),
               sd_b_mean=float(B["M_sd"].mean()), b_alarm_rate=float((B["score"] > z).mean()))
    return out


def _fit(s0, s1, s2, sh, sq):
    """Per-session (case, A, D) from the stored scores; the case with the smallest error on x0.5 and x0.25 is kept."""
    cands = []
    if s2 > s1:
        a = (4.0 / 3.0) * (1 / s1 ** 2 - 1 / s2 ** 2)
        d = 1 / s1 ** 2 - a
        if a > 0 and d > -1e-12:
            cands.append(("I", a, max(d, 0.0)))
    if s0 >= s1:
        r = (s0 / s1) ** 2 - 1
        cands.append(("II", 1 / (s2 ** 2 * (0.25 + r)), r / (s2 ** 2 * (0.25 + r))))
        cands.append(("III", None, r))
    best = None
    for case, a, d in cands:
        def s(f):
            if case == "III":
                return s0 / math.sqrt(1 + f * f * d)
            return max(1 / math.sqrt(a / (f * f) + d), s0 / math.sqrt(1 + f * f * d / a))
        err = max(abs(s(0.5) / sh - 1), abs(s(0.25) / sq - 1))
        if best is None or err < best[0]:
            best = (err, case, a, d)
    return best[1:]


def predict_calibrated(n_mc=200000, seed=20261208):
    A = pd.read_csv("results/A.csv")
    D = pd.read_csv("results/D_trad.csv")
    z = float(np.sort(A["score"].to_numpy())[989])
    fits = [_fit(*r) for r in zip(D["score_noplant"], D["score_x1.0"], D["score_x2.0"], D["score_x0.5"], D["score_x0.25"])]
    s0 = D["score_noplant"].to_numpy()
    case3 = np.array([c == "III" for c, _, _ in fits])
    a = np.array([x if x is not None else 1.0 for _, x, _ in fits])
    d = np.array([x for _, _, x in fits])
    rng = np.random.default_rng(seed)
    j = rng.integers(0, len(D), n_mc)
    k = rng.integers(1, 4, n_mc)
    S = rng.integers(100, 201, (n_mc, 3)).astype(float)
    S[np.arange(3)[None, :] >= k[:, None]] = 0.0
    f = S / 194.0
    f2 = (f ** 2).sum(axis=1)
    fmax = f.max(axis=1)
    s_orders = np.where(case3[j], 0.0, fmax / np.sqrt(a[j] + d[j] * f2))
    s_bg = np.where(case3[j], s0[j] / np.sqrt(1 + d[j] * f2), s0[j] / np.sqrt(1 + d[j] / a[j] * f2))
    score = np.maximum(s_orders, s_bg)
    alarm = score > z
    smax = S.max(axis=1)
    single = {int(q): float(np.mean([(max(1 / math.sqrt(a[i] / (q / 194.0) ** 2 + d[i]), s0[i] / math.sqrt(1 + (q / 194.0) ** 2 * d[i] / a[i]))
                                      if not case3[i] else s0[i] / math.sqrt(1 + (q / 194.0) ** 2 * d[i])) > z for i in range(len(D))]))
              for q in (100, 140, 150, 160, 165, 170, 180, 200)}
    return dict(rate=float(alarm.mean()), by_orders=float((s_orders > z).mean()),
                by_k={int(q): float(alarm[k == q].mean()) for q in (1, 2, 3)},
                by_bin={f"{lo}-{hi}": float(alarm[(smax >= lo) & (smax <= hi)].mean()) for lo, hi in BINS},
                median_score=float(np.median(score)), single=single, cases=pd.Series([c for c, _, _ in fits]).value_counts().to_dict())


def lines(p):
    L = ["=== Arithmetic prediction for arm E (made before the arm was run; no simulation) ===",
         f"threshold z* = {p['z']:.3f}; stored arm B: mean sd of passive momentum {p['sd_b_mean']:,.0f}, alarm rate {100*p['b_alarm_rate']:.2f}%",
         f"single order at the planted position needed to reach z* on its own: {p['single_order_size']:.0f} units",
         f"Monte Carlo over {p['n_mc']:,} synthetic sessions: 1 to 3 orders, sizes uniform on 100..200, background = a stored arm B session",
         f"PREDICTED alarm rate of arm E: {100*p['rate']:.1f}%",
         f"   alarms produced by the rebalancing orders: {100*p['by_orders']:.1f}%; by the background alone: {100*p['by_background_only']:.2f}%",
         "   by number of orders: " + ", ".join(f"{q}: {100*v:.1f}%" for q, v in p["by_k"].items()),
         "   by largest order of the session: " + ", ".join(f"{b} units: {100*v:.1f}% (share of sessions {100*p['share_bin'][b]:.1f}%)" for b, v in p["by_bin"].items()),
         f"   predicted median session score: {p['median_score']:.1f}",
         "what the arithmetic leaves out: executed orders (no cancellation jump), drift of the best bid between placement",
         "and cancellation (changes the cancellation jump, or moves it out of the band), orders placed while the bid side is",
         "depleted right after the forced sale, and background momentum landing in the same interval."]
    return L


def lines_calibrated(q):
    return ["",
            "=== Second prediction, calibrated on stored arm D_trad sessions (also made before the arm was run) ===",
            f"fit cases over the 500 D_trad sessions: {q['cases']}",
            "one order of a given size in a D_trad session, share of sessions above z*: "
            + ", ".join(f"{sz} units {100*v:.1f}%" for sz, v in q["single"].items()),
            f"PREDICTED alarm rate of arm E (calibrated): {100*q['rate']:.1f}%",
            f"   alarms produced by the rebalancing orders: {100*q['by_orders']:.1f}%",
            "   by number of orders: " + ", ".join(f"{k}: {100*v:.1f}%" for k, v in q["by_k"].items()),
            "   by largest order of the session: " + ", ".join(f"{b} units: {100*v:.1f}%" for b, v in q["by_bin"].items()),
            f"   predicted median session score: {q['median_score']:.1f}"]


if __name__ == "__main__":
    L = lines(predict()) + lines_calibrated(predict_calibrated())
    print("\n".join(L))
    with open("logs/arm_E_prediction.txt", "w") as f:
        f.write("\n".join(L) + "\n")
