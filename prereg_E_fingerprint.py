"""Fingerprint step for arm E. Run once, after PRE_REG_ARM_E.md is written and BEFORE the first arm E session.

  python3 prereg_E_fingerprint.py           record: hashes of the pre-registration, of the frozen files, and of every
                                            stored result, log and document of the main study
  python3 prereg_E_fingerprint.py verify    after the run: show that none of the recorded files has changed
  python3 prereg_E_fingerprint.py verify final    the same check again after the addendum was written (separate log)
Writes logs/prereg_E_fingerprint.txt and logs/prereg_E_manifest.json (record), logs/arm_E_integrity.txt (verify),
logs/arm_E_integrity_final.txt (verify final). The verify modes were extended after the run; the record mode was not touched.
"""
import datetime, glob, hashlib, json, os, sys

FROZEN_MAIN = {"detector.py": "e0b9e5105726721b", "simulator.py": "026f9f5dfcd768b5", "run_arm.py": "48af831994193f44",
               "analysis.py": "4894ff57758eb026", "config.py": "e2f25d8c6d37327a",
               "calibration_primary.json": "4916087a00c545df", "step2_gate.py": "27e0e2da8c64127a",
               "PRE_REG_SPOOF.md": "6ee91fd0468a74b4"}
FROZEN_E = ["simulator_E.py", "run_arm_E.py", "analysis_E.py", "predict_arm_E.py", "PRE_REG_ARM_E.md"]
OWN = {"logs/prereg_E_fingerprint.txt", "logs/prereg_E_manifest.json", "logs/arm_E_integrity.txt", "logs/arm_E_integrity_final.txt"}


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def tracked():
    files = sorted(glob.glob("results/*")) + sorted(glob.glob("logs/*")) + sorted(glob.glob("*.md")) + sorted(glob.glob("*.py")) + sorted(glob.glob("*.json"))
    return [f for f in files if f not in OWN and os.path.isfile(f)]


if len(sys.argv) == 1:
    if os.path.exists("results/E.csv") or os.path.exists("logs/arm_E.txt"):
        sys.exit("arm E output already exists: the fingerprint must be taken before the first arm E session")
    now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    L = [f"arm E pre-registration fingerprint taken {now}, before the first arm E session",
         "results/E.csv and logs/arm_E.txt do not exist at this time",
         f"PRE_REG_ARM_E.md sha256[:16] {sha('PRE_REG_ARM_E.md')[:16]}",
         "frozen files of the main study (must equal the values in PRE_REG_SPOOF.md):"]
    ok = True
    for f, h in FROZEN_MAIN.items():
        cur = sha(f)[:16]
        ok &= cur == h
        L.append(f"   {f:26s} {cur}  {'unchanged' if cur == h else 'CHANGED (expected ' + h + ')'}")
    L.append("files of arm E, frozen now:")
    for f in FROZEN_E:
        L.append(f"   {f:26s} {sha(f)[:16]}")
    man = {f: sha(f) for f in tracked()}
    L.append(f"manifest: {len(man)} files hashed (every file in results/ and logs/, and every document, script and calibration file) -> logs/prereg_E_manifest.json")
    L.append("RESULT: " + ("frozen files of the main study are unchanged" if ok else "A FROZEN FILE HAS CHANGED"))
    with open("logs/prereg_E_manifest.json", "w") as f:
        json.dump(dict(taken=now, files=man), f, indent=1)
    with open("logs/prereg_E_fingerprint.txt", "w") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L))
else:
    m = json.load(open("logs/prereg_E_manifest.json"))
    now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    changed = [f for f, h in m["files"].items() if not os.path.exists(f) or sha(f) != h]
    new = [f for f in tracked() if f not in m["files"]]
    res_changed = [f for f in changed if f.startswith("results/")]
    L = [f"arm E integrity check, {now}; manifest taken {m['taken']}",
         f"files in the manifest: {len(m['files'])}; changed or missing since then: {len(changed)}",
         f"   stored result files (results/) changed: {len(res_changed)}"]
    L += [f"   changed: {f}" for f in changed]
    L.append(f"new files since the manifest: {len(new)}")
    L += [f"   new: {f}" for f in new]
    name = "logs/arm_E_integrity.txt" if len(sys.argv) < 3 else f"logs/arm_E_integrity_{sys.argv[2]}.txt"
    with open(name, "w") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L))
