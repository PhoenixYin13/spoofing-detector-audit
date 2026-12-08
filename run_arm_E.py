"""Run arm E: herding crash plus legitimate large resting buy orders (institutional rebalancing), nobody manipulating.

Design frozen in PRE_REG_ARM_E.md. Same crash regime as arm B (connectivity 0.98, forced sale by the largest cluster),
same background flow, same detector and baselines (run_arm.score_session, frozen), same calibration.
Added per session: 1 to 3 rebalancing agents. Each places ONE resting buy order
    price     best bid at placement - 2 alpha + round(0.8 alpha)   (the position of the planted 'traditional' order)
    time      uniform within +-150 s of the crash, drawn independently for each agent
    size      integer, uniform on 100..200 units
    lifetime  uniform on [60, 180] s; whatever has not been executed by then is cancelled
The agents' draws come from a random stream of their own (seeded by the session seed), so the background flow of a
session is the one its seed gives without agents.

Usage:  python3 run_arm_E.py            (500 sessions, seeds 7000000..7000499 -> results/E.csv, logs/arm_E.txt)
The console shows progress only; scores are written to the files, not printed.
"""
import argparse, datetime, hashlib, json, os, sys, time
from multiprocessing import Pool

import numpy as np
import pandas as pd

from config import load
from detector import momentum
from run_arm import score_session, DT          # frozen scorer: detector, baselines, rescaled-size columns
from simulator_E import simulate_session_E

REBAL = dict(n_min=1, n_max=3, size_min=100, size_max=200, window=150.0, life_min=60.0, life_max=180.0,
             frac=0.80, stream_key=20261207)


def rebal_orders(rng_main, seed, t_crash, T):
    """The rebalancing orders of one session: list of (t_submit, frac, size, t_cancel). Does not touch rng_main."""
    g = np.random.default_rng([int(seed), REBAL["stream_key"]])
    k = int(g.integers(REBAL["n_min"], REBAL["n_max"] + 1))
    lo, hi = max(60.0, t_crash - REBAL["window"]), min(T - 200.0, t_crash + REBAL["window"])
    orders = []
    for _ in range(k):
        t_s = float(g.uniform(lo, hi))
        size = int(g.integers(REBAL["size_min"], REBAL["size_max"] + 1))
        life = float(g.uniform(REBAL["life_min"], REBAL["life_max"]))
        orders.append((t_s, REBAL["frac"], size, t_s + life))
    return orders


def run_one(args):
    seed, P = args
    s = simulate_session_E(seed, P, regime="crash", orders_fn=rebal_orders)
    row = score_session(s, P)
    # the frozen scorer labels special orders 'plant'; in this arm they are the rebalancing orders
    if row["max_owner"] == "plant":
        row["max_owner"] = "rebal"
    for old, new in (("score_noplant", "score_norebal"), ("plant_records", "rebal_records"),
                     ("plant_in_passive", "rebal_in_passive")):
        row[new] = row.pop(old)
    d = s["diag"]
    row.update(seed=seed, n_records=d["n_records"], cancelled=d["n_cancelled_bg"], filled=d["n_filled_bg"],
               largest_cluster=d["largest_cluster"], mean_spread=d["mean_spread"],
               ret_sd_1s=float(np.diff(s["sec_mid"]).std()),
               t_crash=d["t_crash"], crash_size=d["crash_size"], crash_bid_gap=d["crash_bid_gap"],
               crash_drop_10s=d["crash_drop_10s"], crash_drop_60s=d["crash_drop_60s"])
    sp = d["special"]
    mp = momentum(s, P["alpha"], DT)["event_m_passive"]
    place_m = [float(mp[o["ev_idx"][0]]) for o in sp]
    cancel_m = [float(mp[o["ev_idx"][1]]) if len(o["ev_idx"]) > 1 else 0.0 for o in sp]
    row.update(n_orders=len(sp),
               order_sizes="|".join(str(o["size"]) for o in sp),
               max_size=max(o["size"] for o in sp), sum_size=sum(o["size"] for o in sp),
               order_lags="|".join(f"{o['t_submit'] - d['t_crash']:.1f}" for o in sp),
               order_lifetimes="|".join(f"{o['t_cancel'] - o['t_submit']:.1f}" for o in sp),
               order_filled="|".join(str(o["filled"]) for o in sp),
               n_orders_executed=sum(o["filled"] > 0 for o in sp),
               n_orders_fully_executed=sum(o["filled"] >= o["size"] for o in sp),
               order_place_m="|".join(f"{x:.0f}" for x in place_m),
               order_cancel_m="|".join(f"{x:.0f}" for x in cancel_m),
               max_abs_order_m=max(max(abs(x) for x in place_m), max(abs(x) for x in cancel_m)))
    return row


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:16]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", default="E")
    ap.add_argument("--n", type=int, default=500)
    ap.add_argument("--seed0", type=int, default=7000000)
    ap.add_argument("--outdir", default="results")
    ap.add_argument("--logdir", default="logs")
    ap.add_argument("--procs", type=int, default=2)
    a = ap.parse_args()

    out_csv = os.path.join(a.outdir, f"{a.arm}.csv")
    if os.path.exists(out_csv):
        sys.exit(f"{out_csv} already exists; this script does not overwrite results")
    P, calib = load("primary")
    os.makedirs(a.outdir, exist_ok=True)
    os.makedirs(a.logdir, exist_ok=True)
    jobs = [(a.seed0 + i, P) for i in range(a.n)]
    t0 = time.time()
    rows = []
    with Pool(a.procs) as pool:
        for i, row in enumerate(pool.imap(run_one, jobs, chunksize=5)):
            rows.append(row)
            if (i + 1) % 100 == 0:
                print(f"  {a.arm}: {i+1}/{a.n} sessions, {time.time()-t0:.0f} s", flush=True)
    wall = time.time() - t0
    df = pd.DataFrame(rows).sort_values("seed").reset_index(drop=True)
    df.insert(0, "arm", a.arm)
    df.to_csv(out_csv, index=False)

    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(a.logdir, f"arm_{a.arm}.txt"), "w") as f:
        f.write(f"=== arm {a.arm} ===\n")
        f.write(f"run finished {datetime.datetime.now().isoformat(timespec='seconds')}; wall time {wall:.0f} s; processes {a.procs}\n")
        f.write(f"sessions {a.n}; seeds {a.seed0}..{a.seed0 + a.n - 1}; regime crash; market makers False; "
                f"special orders: rebalancing agents {json.dumps(REBAL, sort_keys=True)}\n")
        f.write("calibration tag primary; overrides after calibration {}\n")
        f.write("code sha256[:16]: " + ", ".join(f"{n} {sha(os.path.join(here, n))}" for n in
                                                 ("detector.py", "simulator.py", "run_arm.py", "config.py",
                                                  "simulator_E.py", "run_arm_E.py")) + "\n")
        f.write("parameters: " + json.dumps(P, sort_keys=True) + "\n")
        f.write(f"records per session: mean {df['n_records'].mean():,.0f}; cancelled share "
                f"{100*df['cancelled'].sum()/(df['cancelled'].sum()+df['filled'].sum()):.2f}%\n")
        cols = [c for c in ("seed", "score", "t_max", "max_owner", "top2", "top10", "M_sd", "n_passive", "score_level",
                            "base_sizeZ", "base_ctr", "base_imb", "t_crash", "crash_size", "crash_bid_gap",
                            "crash_drop_60s", "n_orders", "order_sizes", "order_lags", "order_lifetimes", "order_filled",
                            "order_place_m", "order_cancel_m", "score_norebal", "score_x0.25", "score_x0.5", "score_x2.0",
                            "rebal_records", "rebal_in_passive") if c in df.columns]
        f.write("per-session rows (" + ", ".join(cols) + "):\n")
        f.write(df[cols].to_string(index=False, float_format=lambda v: f"{v:.4g}") + "\n")
    print(f"{a.arm}: done, {a.n} sessions in {wall:.0f} s -> {out_csv}, {a.logdir}/arm_{a.arm}.txt")


if __name__ == "__main__":
    main()
