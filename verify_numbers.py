"""Independent re-computation of the headline numbers from results/*.csv (different code path from analysis.py),
plus a few descriptive statistics used in the report. Writes logs/verify_numbers.txt."""
import json
import numpy as np, pandas as pd

L = []
def out(x=""):
    print(x); L.append(x)

def brute_auc(x, y):
    x = np.asarray(x)[:, None]; y = np.asarray(y)[None, :]
    return float((x > y).mean() + 0.5 * (x == y).mean())

for name, prefix, arms in (("primary", "", ["A", "B", "Bp_calm", "Bp_crash", "C_trad", "C_layer", "D_trad", "D_layer"]),
                           ("H", "H_", ["A", "B", "Bp_crash", "C_trad", "D_trad"])):
    d = {a: pd.read_csv(f"results/{prefix}{a}.csv") for a in arms}
    summ = json.load(open(f"results/summary_{name}.json"))
    out(f"=== {name}: independent re-computation ===")
    for col in ("score", "base_sizeZ", "base_ctr", "base_imb"):
        A = np.sort(d["A"][col].to_numpy())
        z = A[989]                                   # 990th smallest of 1,000
        assert (A > z).sum() == 10
        assert abs(z - summ[col]["zstar"]) < 1e-9
        line = f"{col:11s} z*={z:.6g} alarms: " + ", ".join(f"{a} {(d[a][col] > z).sum()}/{len(d[a])}" for a in arms)
        out(line)
        for a in arms:
            assert int((d[a][col] > z).sum()) == summ[col]["alarms"][a], (col, a)
        aucs = {}
        for a in arms:
            if a.startswith("C"):
                aucs[f"{a}_vs_A"] = brute_auc(d[a][col], d["A"][col])
            if a.startswith("D"):
                aucs[f"{a}_vs_B"] = brute_auc(d[a][col], d["B"][col])
        for k, v in aucs.items():
            assert abs(v - summ[col]["auc"][k]) < 1e-12, (col, k, v, summ[col]["auc"][k])
        out("            AUC: " + ", ".join(f"{k} {v:.4f}" for k, v in aucs.items()))
    out("all thresholds, alarm counts and AUCs match analysis.py's summary file")
    out("")
    out(f"--- {name}: descriptive statistics by arm ---")
    out("arm          sessions  records/session  cancelled%  passive records  sd of M_passive  median score")
    for a in arms:
        x = d[a]
        out(f"{a:12s} {len(x):7d} {x['n_records'].mean():15,.0f} {100*x['cancelled'].sum()/(x['cancelled'].sum()+x['filled'].sum()):10.2f} "
            f"{x['n_passive'].mean():15,.0f} {x['M_sd'].mean():15,.0f} {x['score'].median():12.2f}")
    z = np.sort(d["A"]["score"].to_numpy())[989]
    out("")
    out("timing of the session's top interval relative to the crash (chance level for a 120 s window: 3.3%)")
    extra = ["Bp_crash_lot11", "Bp_crash_lot56"] if name == "primary" else []
    for a in [x for x in arms if x in ("B", "Bp_crash", "D_trad", "D_layer")] + extra:
        x = d[a] if a in d else pd.read_csv(f"results/{a}.csv")
        near = (x["t_max"] - x["t_crash"]).between(0, 120)
        al = x["score"] > z
        out(f"   {a:15s} top interval within 120 s after the crash: {100*near.mean():5.1f}% of sessions; "
            f"alarms {int(al.sum())}, of which top interval within 120 s after the crash {int((al & near).sum())}; "
            f"alarms by source {x.loc[al, 'max_owner'].value_counts().to_dict()}")
    if name == "primary":
        for a in ("Bp_crash_lot11", "Bp_crash", "Bp_crash_lot56"):
            x = d[a] if a in d else pd.read_csv(f"results/{a}.csv")
            s = x["score"].to_numpy()
            out(f"   {a:15s} score median {np.median(s):.2f}, 90% {np.percentile(s,90):.2f}, 99% {np.percentile(s,99):.2f}, max {s.max():.2f}; "
                f"share of sessions whose top interval is market-maker-made {100*np.mean(x['max_owner']=='mm'):.1f}%; "
                f"instantaneous bid fall median {x['crash_bid_gap'].median():.0f} ticks")
        for a in ("D_trad", "D_layer"):
            x = d[a]
            ex = x["plant_filled"] > 0
            out(f"   {a}: executed (any part) {int(ex.sum())}/{len(x)}; fully executed {int((x['plant_filled'] >= x['plant_total']).sum())}; "
                f"alarms among executed {int((x.loc[ex,'score']>z).sum())}/{int(ex.sum())}, among not executed {int((x.loc[~ex,'score']>z).sum())}/{int((~ex).sum())}")
        x = d["B"]
        out(f"   B: instantaneous bid fall quantiles 10/50/90%: {np.percentile(x['crash_bid_gap'],[10,50,90]).round(0).tolist()} ticks; "
            f"share >= alpha (69): {100*np.mean(x['crash_bid_gap']>=69):.1f}%; fall still present after 60 s, median {x['crash_drop_60s'].median():.1f} ticks; "
            f"one-second sd of mid changes {x['ret_sd_1s'].mean():.2f} (A: {d['A']['ret_sd_1s'].mean():.2f})")
    out("")
with open("logs/verify_numbers.txt", "w") as f:
    f.write("\n".join(L) + "\n")
