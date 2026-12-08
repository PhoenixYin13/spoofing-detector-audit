"""Step 2: calm-regime calibration and gate check.

Uses a calibration batch of calm sessions whose seeds are used nowhere else.
Only prices, order flow and calm-session momentum are inspected; no alarm rate,
threshold or between-arm comparison is computed here.

Gate (written down before this script was first run on the full batch; see log header):
  returns = non-overlapping 10-second mid-price changes within each calm session
  G1  excess kurtosis: point estimate >= 1 and session-bootstrap 95% lower bound > 0
  G2  lag-1 autocorrelation: |rho_1| <= 0.05
One-second versions are reported for transparency but are not part of the gate.
"""
import json, sys, time, datetime
from multiprocessing import Pool
import numpy as np
from simulator import simulate_session, DEFAULTS, BUY, OWN_BG, SUBMIT
from detector import momentum, deviation

SEED0 = 900000
DT = 0.1


def pass1(seed_params):
    seed, params = seed_params
    s = simulate_session(seed, params, regime="calm")
    k = np.minimum((s["t"] / DT + 1e-9).astype(np.int64), len(s["grid_bid"]) - 1)
    dist = np.where(s["side"] == BUY, s["grid_bid"][k] - s["price"], s["price"] - s["grid_ask"][k])
    return np.bincount(np.clip(dist, 0, 4000), minlength=4001), int((dist < 0).sum())


def pass2(seed_params):
    seed, params = seed_params
    s = simulate_session(seed, params, regime="calm")
    d = s["diag"]
    alpha = params["alpha"]
    mom = momentum(s, alpha, DT)
    dev = deviation(mom["M_passive"])
    top10 = np.sort(dev)[-10:][::-1]
    sub = s["kind"] == SUBMIT
    return dict(sec_mid=s["sec_mid"], n_rec=d["n_records"], canc=d["n_cancelled_bg"], fill=d["n_filled_bg"],
                spread=s["sec_spread"].mean(), spread_med=float(np.median(s["sec_spread"])),
                depth=0.5 * (s["sec_depth_b"].mean() + s["sec_depth_a"].mean()),
                n_act=mom["n_active"], n_pas=mom["n_passive"], n_out=mom["n_outside"],
                maxabsM=float(np.abs(mom["M_passive"]).max()), top10=top10,
                size_mean=float(s["size"][sub].mean()), size_max=int(s["size"][sub].max()),
                mkt_vol=d["mkt_volume"], mkt_n=d["mkt_count"])


def kurt_acf(per_session, rng=None):
    r = np.concatenate(per_session)
    m = r.mean()
    kurt = float(((r - m) ** 4).mean() / r.var() ** 2 - 3.0)
    num = sum(float(((x - m)[1:] * (x - m)[:-1]).sum()) for x in per_session)
    den = float(((r - m) ** 2).sum())
    return kurt, num / den


def boot(per_session, B=1000, seed=7):
    rng = np.random.default_rng(seed)
    n = len(per_session)
    ks, as_ = [], []
    for _ in range(B):
        idx = rng.integers(0, n, n)
        k, a = kurt_acf([per_session[i] for i in idx])
        ks.append(k); as_.append(a)
    return np.percentile(ks, [2.5, 97.5]), np.percentile(as_, [2.5, 97.5])


def main():
    overrides = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {}
    n1 = int(sys.argv[2]) if len(sys.argv) > 2 else 60
    n2 = int(sys.argv[3]) if len(sys.argv) > 3 else 200
    attempt = sys.argv[4] if len(sys.argv) > 4 else "?"
    P = dict(DEFAULTS); P.update(overrides)
    lines = []
    def out(x=""):
        print(x); lines.append(x)
    out(f"=== Step 2 gate, attempt {attempt}, {datetime.datetime.now().isoformat(timespec='seconds')} ===")
    out("parameter overrides relative to simulator.DEFAULTS: " + json.dumps(overrides))
    t0 = time.time()
    with Pool(2) as pool:
        res1 = pool.map(pass1, [(SEED0 + i, P) for i in range(n1)], chunksize=4)
    hist = sum(r[0] for r in res1)
    neg = sum(r[1] for r in res1)
    cdf = np.cumsum(hist) / (hist.sum())
    alpha = int(np.searchsorted(cdf, 0.937))
    out(f"pass 1: {n1} calm sessions, {int(hist.sum())} submission+cancellation records, {neg} placed inside the spread")
    out(f"alpha rule: smallest depth with >= 93.7% of records within the active area -> alpha = {alpha} ticks")
    P["alpha"] = alpha
    with Pool(2) as pool:
        res = pool.map(pass2, [(SEED0 + i, P) for i in range(n2)], chunksize=4)
    out(f"pass 2: {n2} calm sessions of {P['T']:.0f} s simulated in {time.time()-t0:.0f} s wall (both passes)")

    r1 = [np.diff(x["sec_mid"]) for x in res]
    r10 = [np.diff(x["sec_mid"][::10]) for x in res]
    k10, a10 = kurt_acf(r10); (k10lo, k10hi), (a10lo, a10hi) = boot(r10)
    k1, a1 = kurt_acf(r1); (k1lo, k1hi), (a1lo, a1hi) = boot(r1, B=300)
    out("")
    out("GATE (10-second mid-price changes, pooled over calm sessions)")
    out(f"  G1 excess kurtosis = {k10:.2f}  [95% session bootstrap {k10lo:.2f}, {k10hi:.2f}]   need >= 1 and lower bound > 0")
    out(f"  G2 lag-1 autocorrelation = {a10:+.4f}  [95% {a10lo:+.4f}, {a10hi:+.4f}]   need |rho_1| <= 0.05")
    g1 = (k10 >= 1.0) and (k10lo > 0.0)
    g2 = abs(a10) <= 0.05
    out(f"  G1 {'PASS' if g1 else 'FAIL'}   G2 {'PASS' if g2 else 'FAIL'}   ->  GATE {'PASSED' if (g1 and g2) else 'NOT PASSED'}")
    out("for transparency, one-second changes (not gated):")
    out(f"  excess kurtosis = {k1:.2f} [{k1lo:.2f}, {k1hi:.2f}]; lag-1 autocorrelation = {a1:+.4f} [{a1lo:+.4f}, {a1hi:+.4f}]; "
        f"share of zero changes = {np.mean(np.concatenate(r1) == 0):.3f}; sd = {np.concatenate(r1).std():.3f} ticks")
    absr = [np.abs(x) for x in r10]
    _, av = kurt_acf(absr)
    out(f"  lag-1 autocorrelation of |10 s change| = {av:+.4f} (volatility clustering, informational)")

    canc = sum(x["canc"] for x in res); fill = sum(x["fill"] for x in res)
    n_act = sum(x["n_act"] for x in res); n_pas = sum(x["n_pas"] for x in res); n_out = sum(x["n_out"] for x in res)
    tot = n_act + n_pas + n_out
    rec_h = np.mean([x["n_rec"] for x in res]) * 3600.0 / P["T"]
    out("")
    out("PLAUSIBILITY TARGETS (paper values are as extracted, [TODO: CHECK])")
    out(f"  orders ending cancelled: {100*canc/(canc+fill):.2f}%   (paper: about 98.6%)")
    out(f"  records per hour: {rec_h:,.0f}   (paper, LUNA 16:00-17:00: 248,796)")
    out(f"  active / passive / outside: {100*n_act/tot:.1f}% / {100*n_pas/tot:.1f}% / {100*n_out/tot:.1f}%   (paper: 93.7% / 3.3% / 3.0%)")
    out(f"  passive records per hour: {n_pas/len(res)*3600.0/P['T']:,.0f}   (paper: 8,302)")
    out(f"  spread: mean {np.mean([x['spread'] for x in res]):.2f} ticks, median {np.median([x['spread_med'] for x in res]):.0f}")
    out(f"  depth within 2 alpha of the best quote, per side: {np.mean([x['depth'] for x in res]):.0f} units")
    out(f"  market orders per second {np.mean([x['mkt_n'] for x in res])/P['T']:.3f}, volume per second {np.mean([x['mkt_vol'] for x in res])/P['T']:.2f} units")
    size_mean = float(np.mean([x["size_mean"] for x in res]))
    out(f"  order size: mean {size_mean:.2f} units, median over sessions of the largest order {np.median([x['size_max'] for x in res]):.0f}")
    top = np.median(np.array([x["top10"] for x in res]), axis=0)
    out("  calm top-10 deviations, median over sessions by rank: " + " ".join(f"{v:.1f}" for v in top))
    out("     paper, BTC original hour: 26.44 26.24 25.13 23.05 22.77 22.62 20.68 19.57 19.38 19.04")

    var1 = float(np.concatenate(r1).var())
    med_max = float(np.median([x["maxabsM"] for x in res]))
    v_trad = round(0.8 * alpha) / DT
    S = int(np.ceil(2.55 * med_max / v_trad))
    mm_lot = int(round(5 * size_mean))
    out("")
    out("CALIBRATION CONSTANTS (fixed from this batch, then frozen)")
    out(f"  alpha = {alpha} ticks")
    out(f"  calm variance of one-second mid changes = {var1:.4f} ticks^2/s (initial value of the market makers' volatility estimate)")
    out(f"  median over calm sessions of the largest |per-interval passive momentum| = {med_max:,.0f}")
    out(f"  planted 'traditional' order size S = ceil(2.55 * {med_max:,.0f} / ({round(0.8*alpha)} ticks / 0.1 s)) = {S} units "
        f"({S/size_mean:.1f} x mean order size); layered = 4 x {max(1,int(round(S/2)))} units")
    out(f"  market-maker lot = round(5 x mean order size) = {mm_lot} units")
    calib = dict(alpha=alpha, mm_var0=var1, plant_size=S, mm_lot=mm_lot, size_mean=size_mean, med_max_absM=med_max,
                 gate_passed=bool(g1 and g2), overrides=overrides, n_sessions=n2,
                 gate=dict(kurt10=k10, kurt10_ci=[float(k10lo), float(k10hi)], acf10=a10, acf10_ci=[float(a10lo), float(a10hi)]))
    tag = overrides.get("_tag", "primary")
    with open(f"calibration_{tag}.json", "w") as f:
        json.dump(calib, f, indent=1)
    with open("logs/step2_gate.txt", "a") as f:
        f.write("\n".join(lines) + "\n\n")
    out(f"wrote calibration_{tag}.json and appended logs/step2_gate.txt")


if __name__ == "__main__":
    main()
