# REPORT_SPOOFING_ADDENDUM_E.md — arm E: legitimate large orders in a crash

Addendum to `REPORT_SPOOFING.md`. Run on 2026-12-07 after `PRE_REG_ARM_E.md` was fingerprinted. Simulation only. No earlier number was recomputed or changed, and the verdict of the main study is as reported.

## 0. Bottom line

- **Arm E alarmed in 47.4% of sessions** (237 of 500; 95% bootstrap interval 33.6 to 62.0). The crash alone gives 0.80% (arm B). Planted spoofing in a crash gives 90.0% (arm D pooled).
- **By the reading fixed in advance, the report's conclusion strengthens**: legitimate large orders trip the detector in a crash. The whole interval lies above 10%.
- **The result is a confirmation, not new evidence.** A prediction calibrated on stored D-trad sessions and written down before the run said 47.2%. In this simulator a rebalancing order is the same object as a planted spoof order, and only size separates the two.
- **Still open:** the sizes (100 to 200 units) are assumptions from the brief, not data.

## 1. What was run

| Item | Value |
|---|---|
| Sessions | 500, seeds 7000000–7000499, none excluded |
| Regime | As arm B: connectivity 0.98, forced sale by the largest cluster, no market makers |
| Added | 1 to 3 rebalancing agents per session (173, 158 and 169 sessions had 1, 2 and 3) |
| Each agent | One resting buy, 83 ticks below the best bid at placement (0.8 α above the outer edge of the passive band) |
| Timing | Placed uniformly within ±150 s of the forced sale; remainder cancelled after a lifetime uniform on 60 to 180 s |
| Size | Integer, uniform on 100 to 200 units (mean 149.8; 18 to 36 times the mean order size) |
| Detector and threshold | Unchanged: z\* = 46.505 from stored arm A, session-level alarm |

Order of events (UTC): pre-registration fingerprinted 23:45:16; arm simulated 23:45 to 23:47:28; analysis 23:47:39. `simulator.py` and the other frozen files were not modified. Arm E uses `simulator_E.py`, which repeats the frozen session loop with a list of special orders; on seeds of arms B and D-trad it reproduces the frozen simulator record for record (`logs/arm_E_equivalence_check.txt`). Right after the run, none of the 78 files recorded beforehand had changed (`logs/arm_E_integrity.txt`). The same check after this addendum was written is in `logs/arm_E_integrity_final.txt`: no result file, no log of the main study and no frozen file has changed; what has changed is listed there with the reason in Section 8.

## 2. Result

| Quantity | Value | 95% interval |
|---|---|---|
| Alarm rate, arm E | 47.40% (237 / 500) | 33.60 to 62.00 |
| Arm B, stored | 0.80% (4 / 500) | as reported |
| Arm D pooled, stored | 90.00% (900 / 1,000) | as reported |
| E − B, points | +46.60 | +33.40 to +61.20 |
| D pooled − E, points | +42.60 | +28.00 to +56.30 |
| Ratio to arm A | 47.40 | 35.19 to 68.00 |
| AUC(E vs B) | 0.9820 | 0.9738 to 0.9891 |
| AUC(D-trad vs E) | 0.8947 | 0.8745 to 0.9142 |
| AUC(D-layer vs E) | 0.8039 | 0.7708 to 0.8369 |

- **Reading fixed in advance:** above 10%, so the conclusion strengthens.
- **Why the interval is wide.** The bootstrap re-derives the threshold from resampled calm sessions, and arm E's scores sit on top of it: the median session score is 46.23 against a threshold of 46.51. With the threshold held fixed the interval would be 43.20 to 51.60 (post hoc).
- **Against D.** The score still ranks planted-spoof sessions above arm E sessions more often than not. That separation is size: the planted single order is 194 units, and arm E's largest order averages 164.7.

## 3. Against the predictions written down before the run

| | Observed | Calibrated on D-trad | Idealised arithmetic |
|---|---|---|---|
| Alarm rate | 47.4% | 47.2% | 33.8% |
| One order | 34.1% (59 / 173) | 36.9% | 30.0% |
| Two orders | 51.3% (81 / 158) | 51.0% | 37.9% |
| Three orders | 57.4% (97 / 169) | 53.7% | 33.4% |
| Largest order 100–149 units | 1.4% (2 / 142) | 1.5% | 0.4% |
| Largest order 150–171 units | 16.3% (17 / 104) | 24.0% | 3.9% |
| Largest order 172–200 units | 85.8% (218 / 254) | 87.0% | 69.1% |
| Median session score | 46.2 | 46.0 | 44.2 |

The result is inside the band stated in advance (30% to 52%). The calibrated prediction is close throughout. The idealised arithmetic is too low, and the post-hoc record counts are consistent with the reason given in advance: it ignores drift of the best bid. Drift made the cancellation jump larger than the placement jump for 366 of the 744 cancellations that registered, and moved 165 of 909 cancellations out of the band, which lowers the session's standard deviation.

## 4. Descriptives declared in advance

- **What produced the top interval.** A rebalancing order in 491 of 500 sessions. Of the 237 alarms, 236 were produced by rebalancing orders and 1 by a background order.
- **Without the orders' own momentum** the same sessions give 4 alarms in 500 (0.80%), the same rate as arm B.
- **Execution.** At least one order was partly executed in 164 sessions; 87 of 996 orders were executed in full. Alarm rates were 49.4% with an executed order and 46.4% without.
- **Rescaled sizes.** With every order at a quarter or half its size, 0.60% of sessions alarm. At twice the size, 100.00%.
- **Scores.** Median 46.23, 90th percentile 53.59, 99th percentile 59.16.
- **Baselines** (E / B / D pooled): order-size Z-score 1.20% / 1.00% / 1.20%; cancel-to-trade ratio 0.00% throughout; book imbalance 56.40% / 70.20% / 58.60%.
- **Regime check.** Records per session 250,173 (B: 250,213). Median instant fall of the best bid 58 ticks (B: 70); the seeds differ, and resting rebalancing orders add depth below the bid.

## 5. Post-hoc checks (not pre-registered)

From `logs/posthoc_E.txt`.

1. **Other operating points.** Alarm rates of E and D pooled at other calm false-alarm rates:

   | Calm rate | Threshold | E | B | D pooled |
   |---|---|---|---|---|
   | 0.5% | 48.35 | 35.8% | 0.40% | 89.70% |
   | 1% | 46.51 | 47.4% | 0.80% | 90.00% |
   | 2% | 43.09 | 66.4% | 1.40% | 90.30% |
   | 5% | 35.69 | 88.8% | 4.80% | 90.80% |
   | 10% | 31.18 | 97.6% | 9.20% | 95.90% |

   At a 5% calm false-alarm rate, legitimate orders and planted spoofing alarm about equally often.
2. **If arm E had been one of the pre-registered stress arms**, the main rule would have returned MIXED, not PASS: E's 47.40% is far above twice A's rate (2.00%), while D remains distinguishable from E. This is hypothetical. The pre-registration of arm E fixed that it does not change the verdict.
3. **Masking.** Among sessions whose largest order was 172 to 200 units, the alarm rate was 96.1% with one order (49 / 51), 86.2% with two (75 / 87) and 81.0% with three (94 / 116). Extra large orders raise the session's standard deviation and so hide the largest one. For a given largest order, more legitimate large orders in the session make an alarm less likely.
4. **Single orders by size.** 0 / 37 at 100–119 units, 1 / 34 at 120–139, 1 / 11 at 140–149, 1 / 25 at 150–159, 5 / 12 at 160–169, 12 / 14 at 170–179, 18 / 19 at 180–189, 21 / 21 at 190–200. The switch sits where stored D-trad sessions put it, at about 165 units.
5. **Records.** 996 placements and 909 cancellations; 91.4% of these records fell in the passive band. 989 placements carried exactly size × 550.

## 6. What this does to the paper's conclusion

The paper reads its largest deviations during the LUNA crash as spoofing and layering. Arm E shows, inside this simulator, that the same signature comes from an order with no manipulative purpose: a large resting buy placed away from the touch near a crash and cancelled one to three minutes later. At a 1% calm false-alarm rate such orders raised an alarm in 47.4% of sessions, against 0.80% for the crash alone, and under a ranking rule like the paper's they would head the list in 491 of 500 sessions. The only thing that separated them from planted spoof orders was size. A flag from this detector therefore cannot by itself support a claim about intent; that needs evidence the detector does not use, such as who placed the order and what else they did. This does not show that the LUNA flags were legitimate, and it does not show that they were manipulative. A verdict from a simulator is conditional on the simulator and cannot establish what happened in the LUNA crash.

## 7. Limitations

1. **The label is the only difference.** Neither the simulator nor the detector has a notion of intent. The arm tests a size threshold, and its outcome was predictable from the main study.
2. **Sizes are assumptions.** 100 to 200 units is 18 to 36 times the mean order size. Nothing here says how common such orders are in a real crash. Section 8 of the report asked for sizes taken from data; that is still missing.
3. **One position.** All orders sit 0.8 α above the outer edge of the passive band, where an order's velocity is high. Orders deeper in the band would need to be larger; orders inside the active area would not register at all.
4. **Buy orders only**, one per agent, with no reaction to the market.
5. **The crash plays no role.** Arms C and D already showed the same order shape being found in calm sessions. Arm E has no calm counterpart.
6. **The 1% threshold rests on ten calm sessions**, and arm E's scores sit on top of it. The rate moves from 35.8% to 66.4% between calm false-alarm rates of 0.5% and 2%.
7. Everything in Section 9 of the report applies, including the unverified formulas.

## 8. Files and fingerprints

- Pre-registration: `PRE_REG_ARM_E.md` (SHA-256 begins `7bfa49d3fc2b3338`), `logs/prereg_E_fingerprint.txt`, `logs/prereg_E_manifest.json`.
- Code: `simulator_E.py`, `run_arm_E.py`, `analysis_E.py`, `predict_arm_E.py` (all four fingerprinted before the run and unchanged since); `check_simulator_E.py`, `smoke_test_E.py`, `prereg_E_fingerprint.py`; `posthoc_E.py` and `verify_E.py` (written after the results were known).
- Logs: `logs/arm_E.txt` (one line per session), `logs/analysis_E.txt`, `logs/arm_E_prediction.txt`, `logs/arm_E_equivalence_check.txt`, `logs/arm_E_integrity.txt`, `logs/arm_E_integrity_final.txt`, `logs/posthoc_E.txt`, `logs/verify_E.txt` (alarm count recomputed by a second code path; three sessions re-simulated from their seeds and identical).
- Results: `results/E.csv`, `results/summary_E.json`.
- Smoke test: folder `smoke_E/`, 6 sessions on seeds 9910000–9910005. Its score files were not opened before the fingerprint.
- Changes to fingerprinted files after the pre-registration: none.
- Other files changed after the manifest was taken, all by design: `REPORT_SPOOFING.md` (a dated line at the top, one paragraph in Section 8 and one line in Section 12 were added; nothing was removed or altered), `logs/check_report_numbers.txt` (the number check was re-run and now covers this addendum), and `prereg_E_fingerprint.py` (its verify mode writes a second log).

To reproduce: `python3 run_arm_E.py` writes `results/E.csv` (it refuses to overwrite an existing file), then `python3 analysis_E.py`.

No claim is made that any of this is new. Nothing here is trading or investment advice, and nothing predicts or promises returns.
