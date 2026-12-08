"""Run one arm of the experiment: simulate sessions, score each with the detector and the baselines, log.

Usage examples
  python3 run_arm.py --arm A --n 1000 --seed0 1000000 --regime calm
  python3 run_arm.py --arm D_layer --n 500 --seed0 5100000 --regime crash --plant layer
  python3 run_arm.py --arm Bp_crash --n 500 --seed0 3100000 --regime crash --mm

Outputs: results/<arm>.csv (one row per session) and logs/arm_<arm>.txt.
The console shows progress only; scores are written to the files, not printed.
"""
import argparse, datetime, hashlib, json, os, time
from multiprocessing import Pool

import numpy as np
import pandas as pd

from config import load
from detector import momentum, deviation, deviation_level
from simulator import simulate_session, OWN_BG, OWN_PLANT, OWN_MM0, SUBMIT

DT = 0.1
DOSE = (0.25, 0.5, 1.0, 2.0)   # planted-size multipliers for the post-hoc dose-response


def score_session(s, P):
    alpha = P["alpha"]
    mom = momentum(s, alpha, DT)
    M = mom["M_passive"]
    dev = deviation(M)
    kmax = int(np.argmax(dev))
    top = np.sort(dev)[-10:][::-1]
    row = dict(score=float(dev[kmax]), t_max=kmax * DT, top2=float(top[1]), top10=float(top[9]),
               M_mean=float(M.mean()), M_sd=float(M.std()), M_maxabs=float(np.abs(M).max()),
               score_level=float(deviation_level(M).max()),
               n_active=mom["n_active"], n_passive=mom["n_passive"], n_outside=mom["n_outside"])
    ev_k, mp, owner = mom["event_interval"], mom["event_m_passive"], s["owner"]
    at = ev_k == kmax
    contrib = [abs(float(mp[at & (owner == OWN_BG)].sum())), abs(float(mp[at & (owner == OWN_PLANT)].sum())),
               abs(float(mp[at & (owner >= OWN_MM0)].sum()))]
    row["max_owner"] = ("bg", "plant", "mm")[int(np.argmax(contrib))]

    sub = s["kind"] == SUBMIT
    sizes = s["size"][sub].astype(float)
    row["base_sizeZ"] = float((sizes.max() - sizes.mean()) / sizes.std())
    R = s["win_cancel"] / np.maximum(s["win_trade"], 1.0)
    row["base_ctr"] = float((R.max() - R.mean()) / R.std()) if R.std() > 0 else 0.0
    Db, Da = s["sec_depth_b"].astype(float), s["sec_depth_a"].astype(float)
    tot = Db + Da
    imb = np.where(tot > 0, (Db - Da) / np.where(tot > 0, tot, 1.0), 0.0)
    row["base_imb"] = float(np.abs(imb - imb.mean()).max() / imb.std()) if imb.std() > 0 else 0.0

    pm = owner == OWN_PLANT
    if pm.any():
        Pk = np.bincount(ev_k[pm], weights=mp[pm], minlength=M.shape[0])
        base = M - Pk
        row["score_noplant"] = float(deviation(base).max())
        for f in DOSE:
            row[f"score_x{f}"] = float(deviation(base + f * Pk).max())
            sz = s["size"].astype(float).copy()
            sz[pm] *= f
            sz = sz[sub]
            row[f"base_sizeZ_x{f}"] = float((sz.max() - sz.mean()) / sz.std())
        row["plant_records"] = int(pm.sum())
        row["plant_in_passive"] = int(mom["event_in_passive"][pm].sum())
    mm = owner >= OWN_MM0
    row["mm_records"] = int(mm.sum())
    row["mm_passive_records"] = int((mm & mom["event_in_passive"]).sum())
    return row


def run_one(args):
    seed, P, regime, with_mm, plant = args
    s = simulate_session(seed, P, regime=regime, with_mm=with_mm, plant=plant)
    row = score_session(s, P)
    d = s["diag"]
    row.update(seed=seed, n_records=d["n_records"], cancelled=d["n_cancelled_bg"], filled=d["n_filled_bg"],
               largest_cluster=d["largest_cluster"], mean_spread=d["mean_spread"],
               ret_sd_1s=float(np.diff(s["sec_mid"]).std()))
    if d["t_crash"] is not None:
        row.update(t_crash=d["t_crash"], crash_size=d["crash_size"], crash_bid_gap=d["crash_bid_gap"],
                   crash_drop_10s=d["crash_drop_10s"], crash_drop_60s=d["crash_drop_60s"])
    if "plant" in d:
        p = d["plant"]
        row.update(plant_t_submit=p["t_submit"], plant_t_cancel=p["t_cancel"], plant_total=p["total"], plant_filled=p["filled"])
    return row


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:16]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", required=True)
    ap.add_argument("--n", type=int, required=True)
    ap.add_argument("--seed0", type=int, required=True)
    ap.add_argument("--regime", choices=("calm", "crash"), required=True)
    ap.add_argument("--mm", action="store_true")
    ap.add_argument("--plant", choices=("trad", "layer"), default=None)
    ap.add_argument("--tag", default="primary")
    ap.add_argument("--set", default="{}", help="JSON of parameter overrides applied after calibration")
    ap.add_argument("--outdir", default="results")
    ap.add_argument("--logdir", default="logs")
    ap.add_argument("--procs", type=int, default=2)
    a = ap.parse_args()

    P, calib = load(a.tag)
    P.update(json.loads(a.set))
    os.makedirs(a.outdir, exist_ok=True)
    os.makedirs(a.logdir, exist_ok=True)
    jobs = [(a.seed0 + i, P, a.regime, a.mm, a.plant) for i in range(a.n)]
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
    df.to_csv(os.path.join(a.outdir, f"{a.arm}.csv"), index=False)

    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(a.logdir, f"arm_{a.arm}.txt"), "w") as f:
        f.write(f"=== arm {a.arm} ===\n")
        f.write(f"run finished {datetime.datetime.now().isoformat(timespec='seconds')}; wall time {wall:.0f} s; processes {a.procs}\n")
        f.write(f"sessions {a.n}; seeds {a.seed0}..{a.seed0 + a.n - 1}; regime {a.regime}; market makers {a.mm}; planted {a.plant}\n")
        f.write(f"calibration tag {a.tag}; overrides after calibration {a.set}\n")
        f.write("code sha256[:16]: " + ", ".join(f"{n} {sha(os.path.join(here, n))}" for n in
                                                 ("detector.py", "simulator.py", "run_arm.py", "config.py")) + "\n")
        f.write("parameters: " + json.dumps(P, sort_keys=True) + "\n")
        f.write(f"records per session: mean {df['n_records'].mean():,.0f}; cancelled share "
                f"{100*df['cancelled'].sum()/(df['cancelled'].sum()+df['filled'].sum()):.2f}%\n")
        cols = [c for c in ("seed", "score", "t_max", "max_owner", "top2", "top10", "M_sd", "n_passive", "score_level",
                            "base_sizeZ", "base_ctr", "base_imb", "t_crash", "crash_size", "crash_bid_gap",
                            "crash_drop_60s", "plant_t_submit", "plant_total", "plant_filled", "score_noplant",
                            "score_x0.25", "score_x0.5", "score_x2.0", "mm_records", "mm_passive_records") if c in df.columns]
        f.write("per-session rows (" + ", ".join(cols) + "):\n")
        f.write(df[cols].to_string(index=False, float_format=lambda v: f"{v:.4g}") + "\n")
    print(f"{a.arm}: done, {a.n} sessions in {wall:.0f} s -> {a.outdir}/{a.arm}.csv, {a.logdir}/arm_{a.arm}.txt")


if __name__ == "__main__":
    main()
