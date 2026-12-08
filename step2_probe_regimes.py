"""Step 2 (continued): price-only sanity probes of the crash regime and of the market makers. The detector is not run."""
import json, time, datetime
import numpy as np
from multiprocessing import Pool
from simulator import simulate_session, OWN_MM0, SUBMIT, CANCEL, BUY
from config import load

P, C = load("primary")

def one(args):
    seed, regime, mm = args
    s = simulate_session(seed, P, regime=regime, with_mm=mm)
    d = s["diag"]
    out = dict(regime=regime, mm=mm, n_rec=d["n_records"], spread=d["mean_spread"], depth=d["mean_depth"],
               ret_sd=float(np.diff(s["sec_mid"]).std()), canc=d["n_cancelled_bg"], fill=d["n_filled_bg"])
    if regime == "crash":
        out.update(cluster=d["crash_size"], gap=d["crash_bid_gap"], drop10=d["crash_drop_10s"], drop60=d["crash_drop_60s"])
    if mm:
        isMM = s["owner"] >= OWN_MM0
        out["mm_records"] = int(isMM.sum())
        out["mm_inv_final"] = d["mm_inv_final"]
        # how far from the same-side best quote do market makers post, and when
        k = np.minimum((s["t"] / 0.1 + 1e-9).astype(np.int64), len(s["grid_bid"]) - 1)
        dist = np.where(s["side"] == BUY, s["grid_bid"][k] - s["price"], s["price"] - s["grid_ask"][k])
        sub = isMM & (s["kind"] == SUBMIT)
        a = P["alpha"]
        out["mm_sub_total"] = int(sub.sum())
        out["mm_sub_passive"] = int((sub & (dist >= a) & (dist <= 2 * a)).sum())
        out["mm_sub_outside"] = int((sub & (dist > 2 * a)).sum())
        out["mm_max_dist"] = int(dist[sub].max()) if sub.any() else 0
    return out

def q(x):
    return np.round(np.percentile(x, [10, 25, 50, 75, 90]), 1).tolist()

if __name__ == "__main__":
    lines = []
    def out(x=""):
        print(x); lines.append(x)
    out(f"=== Step 2 regime probes (prices and order flow only), {datetime.datetime.now().isoformat(timespec='seconds')} ===")
    out("frozen calibration: " + json.dumps({k: C[k] for k in ("alpha", "mm_var0", "plant_size", "mm_lot", "size_mean")}))
    jobs = [(700000 + i, "crash", False) for i in range(100)] + [(710000 + i, "calm", True) for i in range(40)] + \
           [(720000 + i, "crash", True) for i in range(100)]
    t0 = time.time()
    with Pool(2) as pool:
        res = pool.map(one, jobs, chunksize=4)
    out(f"{len(jobs)} sessions in {time.time()-t0:.0f} s wall")
    cr = [r for r in res if r["regime"] == "crash" and not r["mm"]]
    out("CRASH regime without market makers (100 sessions; connectivity 0.98; largest cluster sells once)")
    out(f"  largest-cluster sale (units), q10 q25 q50 q75 q90: {q([r['cluster'] for r in cr])}")
    out(f"  instantaneous fall of the best bid (ticks):          {q([r['gap'] for r in cr])}")
    out(f"  largest fall of the mid within 10 s (ticks):         {q([r['drop10'] for r in cr])}")
    out(f"  fall of the mid still present after 60 s (ticks):    {q([r['drop60'] for r in cr])}")
    out(f"  share of sessions with instantaneous fall >= alpha: {np.mean([r['gap'] >= P['alpha'] for r in cr]):.2f}")
    out(f"  cancelled share {100*sum(r['canc'] for r in cr)/sum(r['canc']+r['fill'] for r in cr):.2f}%, "
        f"one-second sd of mid changes {np.mean([r['ret_sd'] for r in cr]):.2f} ticks (calm: 0.46)")
    for name, sel in (("CALM with market makers (40 sessions)", [r for r in res if r["regime"] == "calm" and r["mm"]]),
                      ("CRASH with market makers (100 sessions)", [r for r in res if r["regime"] == "crash" and r["mm"]])):
        out(name)
        out(f"  records per hour {np.mean([r['n_rec'] for r in sel]):,.0f} of which market-maker records {np.mean([r['mm_records'] for r in sel]):,.0f}")
        out(f"  mean spread {np.mean([r['spread'] for r in sel]):.2f} ticks; one-second sd of mid changes {np.mean([r['ret_sd'] for r in sel]):.2f}")
        out(f"  market-maker submissions per session: {np.mean([r['mm_sub_total'] for r in sel]):,.0f}; "
            f"in the passive band {np.mean([r['mm_sub_passive'] for r in sel]):.1f}; beyond it {np.mean([r['mm_sub_outside'] for r in sel]):.1f}")
        out(f"  farthest market-maker quote from the best quote (ticks), q10..q90: {q([r['mm_max_dist'] for r in sel])}")
        inv = np.array([r["mm_inv_final"] for r in sel], dtype=float)
        out(f"  end-of-session inventory per market maker (units): mean {inv.mean():+.1f}, sd {inv.std():.1f}, max |.| {np.abs(inv).max():.0f}")
        if sel[0]["regime"] == "crash":
            out(f"  instantaneous fall of the best bid (ticks): {q([r['gap'] for r in sel])}; fall after 60 s: {q([r['drop60'] for r in sel])}")
    with open("logs/step2_regime_probes.txt", "a") as f:
        f.write("\n".join(lines) + "\n\n")
