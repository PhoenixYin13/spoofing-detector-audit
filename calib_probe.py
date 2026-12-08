"""Calm-regime probe used while tuning the simulator (prices and order flow only; the detector is not run)."""
import sys, time, json
import numpy as np
from simulator import simulate_session, SUBMIT, CANCEL, BUY, SELL

def area_shares(s, alpha, dt=0.1):
    k = np.minimum((s["t"] / dt + 1e-9).astype(np.int64), len(s["grid_bid"]) - 1)
    b = s["grid_bid"][k]; a = s["grid_ask"][k]
    buy = s["side"] == BUY
    dist = np.where(buy, b - s["price"], s["price"] - a)      # distance behind the same-side best quote
    return dist

def probe(params, n_sessions=20, seed0=1000, regime="calm", with_mm=False):
    t0 = time.time()
    rets, spreads, depths, canc, fill, recs, dists, mk, mv, drops = [], [], [], 0, 0, 0, [], 0, 0, []
    per_sess_ret = []
    for i in range(n_sessions):
        s = simulate_session(seed0 + i, params, regime=regime, with_mm=with_mm)
        d = s["diag"]
        r = np.diff(s["sec_mid"])
        per_sess_ret.append(r)
        spreads.append(s["sec_spread"]); depths.append(0.5 * (s["sec_depth_b"] + s["sec_depth_a"]))
        canc += d["n_cancelled_bg"]; fill += d["n_filled_bg"]; recs += d["n_records"]; mk += d["mkt_count"]; mv += d["mkt_volume"]
        dists.append(area_shares(s, params.get("alpha", 70)))
        if regime == "crash":
            drops.append((d["crash_size"], d["crash_bid_gap"], d["crash_drop_10s"], d["crash_drop_60s"]))
    el = time.time() - t0
    r = np.concatenate(per_sess_ret)
    sp = np.concatenate(spreads); dp = np.concatenate(depths); dist = np.concatenate(dists)
    kurt = float(((r - r.mean()) ** 4).mean() / r.var() ** 2 - 3.0)
    def acf(x, lag):
        x = x - x.mean()
        return float((x[lag:] * x[:-lag]).mean() / x.var())
    # pooled lag-1 autocorrelation computed within sessions
    num = sum(float(((x - r.mean())[1:] * (x - r.mean())[:-1]).sum()) for x in per_sess_ret)
    den = sum(float(((x - r.mean()) ** 2).sum()) for x in per_sess_ret)
    out = dict(
        sessions=n_sessions, sec_per_session=round(el / n_sessions, 3), records_per_s=round(recs / n_sessions / 600.0, 1),
        cancel_share=round(canc / max(1, canc + fill), 4), mkt_orders_per_s=round(mk / n_sessions / 600.0, 3),
        mkt_vol_per_s=round(mv / n_sessions / 600.0, 3),
        spread_mean=round(float(sp.mean()), 2), spread_median=float(np.median(sp)), spread_p90=float(np.percentile(sp, 90)),
        depth_2alpha_mean=round(float(dp.mean()), 1),
        ret_sd_1s=round(float(r.std()), 3), frac_zero_ret=round(float((r == 0).mean()), 3),
        excess_kurtosis=round(kurt, 2), acf1=round(num / den, 4), acf2=round(acf(r, 2), 4), acf5=round(acf(r, 5), 4),
        acf1_abs=round(acf(np.abs(r), 1), 4),
    )
    for q in (0.90, 0.937, 0.95, 0.97):
        out[f"dist_q{q}"] = float(np.quantile(dist, q))
    al = params.get("alpha", 70)
    out["share_active"] = round(float((dist <= al).mean()), 4)
    out["share_passive"] = round(float(((dist > al) & (dist <= 2 * al)).mean()), 4)
    out["share_outside"] = round(float((dist > 2 * al).mean()), 4)
    if drops:
        dr = np.array(drops, dtype=float)
        out["crash_cluster_median"] = float(np.median(dr[:, 0])); out["crash_bid_gap_median"] = float(np.median(dr[:, 1]))
        out["crash_drop10_median"] = float(np.median(dr[:, 2])); out["crash_drop60_median"] = float(np.median(dr[:, 3]))
        out["crash_bid_gap_q10_q90"] = [float(np.percentile(dr[:, 1], 10)), float(np.percentile(dr[:, 1], 90))]
    return out

if __name__ == "__main__":
    params = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {}
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    regime = sys.argv[3] if len(sys.argv) > 3 else "calm"
    mm = (sys.argv[4] == "mm") if len(sys.argv) > 4 else False
    print(json.dumps(probe(params, n, regime=regime, with_mm=mm), indent=1))
