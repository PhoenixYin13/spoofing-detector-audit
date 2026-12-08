"""Pre-registered analysis (see PRE_REG_SPOOF.md). Written before any arm was run.

Usage: python3 analysis.py [prefix]
  prefix ""   -> primary arms  (A, B, Bp_calm, Bp_crash, C_trad, C_layer, D_trad, D_layer)
  prefix "H_" -> heavy-tail sensitivity arms (H_A, H_B, H_Bp_crash, H_C_trad, H_D_trad)
Reads results/<arm>.csv, writes logs/analysis_<name>.txt and results/summary_<name>.json.
"""
import json, os, sys, datetime
import numpy as np
import pandas as pd

NBOOT = 2000
BOOT_SEED = 20261207
DOSE = (0.25, 0.5, 1.0, 2.0)
RES = os.environ.get("SPOOF_RES", "results")
LOGS = os.environ.get("SPOOF_LOGS", "logs")


def zstar(a):
    """Fixed threshold giving 1% session alarms in arm A: the ceil(0.99 n)-th smallest session score."""
    a = np.sort(np.asarray(a, dtype=float))
    return float(a[int(np.ceil(0.99 * len(a))) - 1])


def rate(x, z):
    return float(np.mean(np.asarray(x) > z))


def auc(x, y):
    """P(score_x > score_y) + 0.5 P(equal): probability that a random x session outranks a random y session."""
    ys = np.sort(np.asarray(y, dtype=float))
    x = np.asarray(x, dtype=float)
    lt = np.searchsorted(ys, x, side="left")
    le = np.searchsorted(ys, x, side="right")
    return float((lt + 0.5 * (le - lt)).sum() / (len(x) * len(ys)))


def ci(v):
    lo, hi = np.percentile(np.asarray(v, dtype=float), [2.5, 97.5])
    return float(lo), float(hi)


def run_tests(S, stress, plantedC, plantedD, crash_ref="B"):
    """S: dict arm -> score array. Returns point estimates and session-bootstrap 95% intervals."""
    rng = np.random.default_rng(BOOT_SEED)
    A = S["A"]
    z = zstar(A)
    out = dict(zstar=z, n={k: int(len(v)) for k, v in S.items()})
    out["rate"] = {k: rate(v, z) for k, v in S.items()}
    out["alarms"] = {k: int(np.sum(np.asarray(v) > z)) for k, v in S.items()}
    Dpool = np.concatenate([S[k] for k in plantedD]) if plantedD else None
    if Dpool is not None:
        out["rate"]["D_pooled"] = rate(Dpool, z)
        out["alarms"]["D_pooled"] = int(np.sum(Dpool > z)); out["n"]["D_pooled"] = int(len(Dpool))
    out["auc"] = {}
    for k in plantedC:
        out["auc"][f"{k}_vs_A"] = auc(S[k], A)
    for k in plantedD:
        out["auc"][f"{k}_vs_{crash_ref}"] = auc(S[k], S[crash_ref])
    boot = {f"rate_{k}": [] for k in S}
    boot.update({f"auc_{k}": [] for k in out["auc"]})
    boot.update({f"ratio_{k}": [] for k in stress})
    if Dpool is not None:
        boot["rate_D_pooled"] = []
        boot.update({f"diff_D_minus_{k}": [] for k in stress})
    for _ in range(NBOOT):
        R = {k: v[rng.integers(0, len(v), len(v))] for k, v in S.items()}
        zb = zstar(R["A"])
        rb = {k: rate(v, zb) for k, v in R.items()}
        for k in S:
            boot[f"rate_{k}"].append(rb[k])
        for k in stress:
            boot[f"ratio_{k}"].append(rb[k] / rb["A"] if rb["A"] > 0 else np.nan)
        if Dpool is not None:
            rd = rate(np.concatenate([R[k] for k in plantedD]), zb)
            boot["rate_D_pooled"].append(rd)
            for k in stress:
                boot[f"diff_D_minus_{k}"].append(rd - rb[k])
        for k in plantedC:
            boot[f"auc_{k}_vs_A"].append(auc(R[k], R["A"]))
        for k in plantedD:
            boot[f"auc_{k}_vs_{crash_ref}"].append(auc(R[k], R[crash_ref]))
    out["ci"] = {k: ci(v) for k, v in boot.items()}
    return out


def verdict(t, stress, plantedD, crash_ref="B"):
    rA = t["rate"]["A"]
    within = {k: t["rate"][k] <= 2.0 * rA for k in stress}
    aucs = {k: t["auc"][f"{k}_vs_{crash_ref}"] >= 0.8 for k in plantedD}
    pass_cond = all(within.values()) and all(aucs.values())
    indist = {k: (t["ci"][f"diff_D_minus_{k}"][0] <= 0.0 <= t["ci"][f"diff_D_minus_{k}"][1]) for k in stress}
    fail_cond = any(indist.values())
    v = "FAIL" if fail_cond else ("PASS" if pass_cond else "MIXED (neither PASS nor FAIL)")
    return v, dict(within_twice_A=within, auc_ge_0_8=aucs, indistinguishable_from_D=indist,
                   pass_condition=pass_cond, fail_condition=fail_cond)


def main():
    prefix = sys.argv[1] if len(sys.argv) > 1 else ""
    name = "primary" if prefix == "" else prefix.rstrip("_")
    want = ["A", "B", "Bp_calm", "Bp_crash", "C_trad", "C_layer", "D_trad", "D_layer"]
    df = {}
    for a in want:
        p = os.path.join(RES, f"{prefix}{a}.csv")
        if os.path.exists(p):
            df[a] = pd.read_csv(p)
    stress = [a for a in ("B", "Bp_calm", "Bp_crash") if a in df]
    plantedC = [a for a in ("C_trad", "C_layer") if a in df]
    plantedD = [a for a in ("D_trad", "D_layer") if a in df]
    L = []
    def out(x=""):
        print(x); L.append(x)
    out(f"=== Analysis '{name}', {datetime.datetime.now().isoformat(timespec='seconds')} ===")
    out("arms found: " + ", ".join(f"{a} (n={len(d)})" for a, d in df.items()))
    out(f"bootstrap: {NBOOT} resamples of sessions within arms; the threshold is re-derived from the resampled arm A each time")
    summary = dict(name=name)

    detectors = [("MOMENTUM DEVIATION (primary detector)", "score"),
                 ("baseline: order-size Z-score", "base_sizeZ"),
                 ("baseline: cancel-to-trade ratio", "base_ctr"),
                 ("baseline: book imbalance", "base_imb"),
                 ("secondary: momentum, level reading", "score_level"),
                 ("secondary: momentum on a calm-baseline scale (largest |M|)", "M_maxabs")]
    for title, col in detectors:
        S = {a: d[col].to_numpy(dtype=float) for a, d in df.items()}
        t = run_tests(S, stress, plantedC, plantedD)
        summary[col] = t
        out("")
        out(f"--- {title} ---")
        out(f"threshold z* (1% of arm A sessions above it): {t['zstar']:.4g}")
        out("session alarm rates at z*:")
        for a in ["A"] + stress + plantedC + plantedD + (["D_pooled"] if plantedD else []):
            lo, hi = t["ci"][f"rate_{a}"]
            extra = ""
            if a in stress:
                rlo, rhi = t["ci"][f"ratio_{a}"]
                ratio = t['rate'][a] / t['rate']['A'] if t['rate']['A'] > 0 else float('nan')
                extra = f"   ratio to A {ratio:.2f} [{rlo:.2f}, {rhi:.2f}]"
            out(f"   {a:9s} {t['alarms'][a]:4d}/{t['n'][a]:<4d} = {100*t['rate'][a]:6.2f}%  [95% {100*lo:.2f}, {100*hi:.2f}]{extra}")
        if plantedC:
            out("(i) sensitivity, AUC of planted-calm against calm:")
            for a in plantedC:
                lo, hi = t["ci"][f"auc_{a}_vs_A"]
                out(f"   AUC({a} vs A) = {t['auc'][f'{a}_vs_A']:.4f}  [95% {lo:.4f}, {hi:.4f}]")
        out("(ii) specificity under stress: see alarm rates of " + ", ".join(stress) + " above")
        if plantedD:
            out("(iii) discrimination inside a crash, AUC of planted-crash against crash:")
            for a in plantedD:
                lo, hi = t["ci"][f"auc_{a}_vs_B"]
                out(f"   AUC({a} vs B) = {t['auc'][f'{a}_vs_B']:.4f}  [95% {lo:.4f}, {hi:.4f}]")
            out("alarm-rate difference, D pooled minus stress arm (interval containing 0 = cannot be told apart):")
            for a in stress:
                lo, hi = t["ci"][f"diff_D_minus_{a}"]
                out(f"   D - {a:9s} = {100*(t['rate']['D_pooled']-t['rate'][a]):+7.2f} points  [95% {100*lo:+.2f}, {100*hi:+.2f}]")
            v, parts = verdict(t, stress, plantedD)
            summary[col]["verdict"] = v
            summary[col]["verdict_parts"] = parts
            out(f"verdict by the pre-registered rule: {v}")
            out("   " + json.dumps(parts))

    # ---------- descriptives for the primary detector ----------
    z = summary["score"]["zstar"]
    out("")
    out("--- Descriptives, primary detector ---")
    out("session score quantiles (median, 90%, 99%, max) and who produced the top interval among alarmed sessions:")
    for a, d in df.items():
        s = d["score"].to_numpy()
        al = d[d["score"] > z]
        owners = al["max_owner"].value_counts().to_dict() if len(al) else {}
        out(f"   {a:9s} {np.median(s):7.2f} {np.percentile(s,90):7.2f} {np.percentile(s,99):7.2f} {s.max():7.2f}   alarms by source {owners}")
    for a in ("B", "Bp_crash"):
        if a in df:
            d = df[a]
            big = d["crash_bid_gap"] >= d["crash_bid_gap"].median()
            out(f"   {a}: alarm rate when the instantaneous bid fall is below / at-or-above its median ({d['crash_bid_gap'].median():.0f} ticks): "
                f"{100*rate(d.loc[~big,'score'], z):.2f}% / {100*rate(d.loc[big,'score'], z):.2f}%")
    for a in plantedC + plantedD:
        d = df[a]
        filled = d["plant_filled"] > 0
        out(f"   {a}: planted order (partly) executed in {filled.sum()}/{len(d)} sessions; alarm rate executed / not executed: "
            f"{100*rate(d.loc[filled,'score'], z) if filled.any() else float('nan'):.2f}% / {100*rate(d.loc[~filled,'score'], z):.2f}%; "
            f"top interval produced by the planted order in {100*np.mean(d['max_owner']=='plant'):.1f}% of sessions")
    for a in ("Bp_calm", "Bp_crash"):
        if a in df:
            d = df[a]
            out(f"   {a}: market-maker records per session {d['mm_records'].mean():,.0f}, of which in the passive band {d['mm_passive_records'].mean():.1f}")

    # ---------- planted-size dose response (post-hoc rescaling) ----------
    if plantedC or plantedD:
        out("")
        out("--- Planted-size dose response (secondary; sizes rescaled after simulation) ---")
        out("exact for sessions in which the planted order was never executed; the 'all' columns include the others")
        A = df["A"]["score"].to_numpy()
        for a in plantedC + plantedD:
            d = df[a]
            ref = A if a.startswith("C") else df["B"]["score"].to_numpy()
            refname = "A" if a.startswith("C") else "B"
            nf = d["plant_filled"] == 0
            for f in DOSE:
                col = f"score_x{f}"
                out(f"   {a} size x{f:<4}: alarm rate all {100*rate(d[col], z):6.2f}%, not executed {100*rate(d.loc[nf, col], z):6.2f}%; "
                    f"AUC vs {refname} all {auc(d[col].to_numpy(), ref):.4f}, not executed {auc(d.loc[nf, col].to_numpy(), ref):.4f}")
            summary[f"dose_{a}"] = {str(f): dict(rate_all=rate(d[f"score_x{f}"], z), auc_all=auc(d[f"score_x{f}"].to_numpy(), ref)) for f in DOSE}
        zs = summary["base_sizeZ"]["zstar"]
        out("   size Z-score baseline under the same rescaling (alarm rate at its own threshold):")
        for a in plantedC + plantedD:
            d = df[a]
            out("      " + a + ": " + ", ".join(f"x{f}: {100*rate(d[f'base_sizeZ_x{f}'], zs):.1f}%" for f in DOSE))

    # ---------- secondary market-maker size arms ----------
    extra = [f for f in sorted(os.listdir(RES)) if f.startswith(f"{prefix}Bp_crash_lot") and f.endswith(".csv")]
    if extra:
        out("")
        out("--- Market-maker size (secondary arms, crash sessions with market makers) ---")
        for fn in extra:
            d = pd.read_csv(os.path.join(RES, fn))
            s = d["score"].to_numpy()
            al = d[d["score"] > z]
            out(f"   {fn[:-4]}: alarms {int((s>z).sum())}/{len(s)} = {100*rate(s, z):.2f}%; top interval produced by "
                f"{al['max_owner'].value_counts().to_dict() if len(al) else {}}; market-maker passive records per session {d['mm_passive_records'].mean():.1f}")
            summary[fn[:-4]] = dict(rate=rate(s, z), alarms=int((s > z).sum()), n=int(len(s)))

    with open(os.path.join(LOGS, f"analysis_{name}.txt"), "w") as f:
        f.write("\n".join(L) + "\n")
    with open(os.path.join(RES, f"summary_{name}.json"), "w") as f:
        json.dump(summary, f, indent=1, default=float)


if __name__ == "__main__":
    main()
