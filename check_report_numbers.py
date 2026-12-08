"""Mechanical cross-check of REPORT_SPOOFING.md and (since the correction round of 2026-12-07) of
CORRECTIONS_2026-12-07.md: every number in them must appear in a log, a results summary, a calibration file, the
pre-registration, DETECTOR_FORMULAS.md or simulator.DEFAULTS, or be on the short list of derived values below
(each with its derivation). Reads files only. Writes logs/check_report_numbers.txt."""
import glob, json, re

NUM = re.compile(r"(?<![A-Za-z0-9_.])[-+]?\d[\d,]*(?:\.\d+)?(?![A-Za-z0-9_]|\.\d)")

def norm(tok):
    t = tok.replace(",", "").lstrip("+-")
    if "." in t:
        t = t.rstrip("0").rstrip(".")
    return t.lstrip("0") or "0"

def tokens(text):
    text = text.replace("−", "-").replace("–", " ").replace("—", " ")
    return [norm(m.group(0)) for m in NUM.finditer(text)]

corpus_files = (sorted(glob.glob("logs/*.txt")) + ["PRE_REG_SPOOF.md", "DETECTOR_FORMULAS.md", "calibration_primary.json",
                "calibration_heavy.json", "results/summary_primary.json", "results/summary_H.json", "simulator.py"])
corpus_files = [f for f in corpus_files if not f.endswith("check_report_numbers.txt")]
corpus = set()
for f in corpus_files:
    corpus.update(tokens(open(f, encoding="utf-8").read()))

# Values in the report that are derived from logged values rather than printed in a log, with the derivation.
DERIVED = {
    "8500": "4,500 + 1,000 + 3,000 arm sessions (arm logs)",
    "4500": "1,000 + 7 x 500 primary arm sessions (pre-registration, arm table)",
    "3000": "1,000 + 4 x 500 heavy-tailed arm sessions (pre-registration, secondary 5)",
    "112": "4 makers x 28 units per side",
    "224": "4 makers x 56 units per side",
    "44": "4 makers x 11 units per side",
    "128": "127.9 units, rounded (posthoc_checks_2.txt)",
    "138": "2 x alpha = 2 x 69 ticks",
    "92": "share of the geometric component: 1 - 0.08 (simulator.DEFAULTS w_far)",
    "14": "62 - 31 - 17 lot-56 alarms more than 120 s after the forced sale (posthoc_checks_2.txt)",
    "0.95": "AUC 0.9538, rounded",
    "0.97": "AUC 0.9671, rounded",
    "0.78": "AUC 0.7774, rounded",
    "0.86": "AUC 0.8634, rounded",
    "0.57": "AUC 0.5721, rounded",
    "0.64": "AUC 0.6417, rounded",
    "0.52": "AUC 0.5181, rounded",
    "0.49": "AUC 0.4926 / 0.4938 / 0.4851, rounded",
    "0.5": "AUC 0.4991, rounded; also alpha = 0.5 in the paper and the no-shift value of an AUC",
    "0.37": "AUC 0.3737, rounded",
    "35": "194 / 5.52 = 35.2 x mean order size, rounded; also 35 limit orders per second",
    "50": "335 / 6.64 = 50.4 x mean order size, rounded",
    "29": "160 / 5.52, as printed in posthoc_checks.txt",
    "12.4": "62 / 500 in percent",
    "36.8": "C_layer x0.5 alarm rate (analysis_primary.txt prints 36.80)",
    "2022": "date of the LUNA window in the paper (DETECTOR_FORMULAS.md)",
}

DERIVED = {norm(k): v for k, v in DERIVED.items()}

L = []
for doc in ("REPORT_SPOOFING.md", "CORRECTIONS_2026-12-07.md"):
    report = open(doc, encoding="utf-8").read()
    # file names, section references and seeds contain digits that are not results; strip code spans first
    body = re.sub(r"`[^`]*`", " ", report)
    missing = {}
    n = 0
    for line_no, line in enumerate(body.splitlines(), 1):
        for t in tokens(line):
            n += 1
            if t in corpus or t in DERIVED:
                continue
            missing.setdefault(t, []).append(line_no)
    L += [f"=== check of numbers in {doc} against {len(corpus_files)} source files ===",
          f"numeric tokens in the document (outside code spans): {n}",
          f"tokens accepted as derived values: {len(DERIVED)} (listed in check_report_numbers.py with their derivation)",
          f"tokens found in neither a source file nor the derived list: {len(missing)}"]
    for t, lines in sorted(missing.items(), key=lambda kv: kv[1][0]):
        L.append(f"   {t:>10s}  line(s) {lines[:6]}")
print("\n".join(L))
with open("logs/check_report_numbers.txt", "w") as f:
    f.write("\n".join(L) + "\n")
