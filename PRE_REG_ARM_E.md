# PRE_REG_ARM_E.md — pre-registration of arm E

Written 2026-12-07, about 23:45 UTC: after the main study was analysed and reported, and before any arm E session was simulated. `results/E.csv` did not exist at this time. The exact time and the fingerprint of this file are in `logs/prereg_E_fingerprint.txt`.

Question: in a herding crash with nobody manipulating, how often does the detector alarm when institutions place large resting buy orders in the passive band for legitimate reasons and cancel them later?

This arm is informative only. The verdict of the main study stays as reported whatever arm E shows, and no previously reported number is recomputed.

## 1. What I had and had not seen when writing this

Seen:

- **Everything in the main study**: every arm, the report, the correction round. This arm is therefore not blind to how the detector treats an order of this shape. In particular I knew that a planted single order of 194 units at the same position alarmed in 100% of calm and 99.8% of crash sessions, that at half that size it alarmed in 0.8% and 0.2%, and that the threshold corresponds to a single order of about 171 units.
- **A code check** (`logs/arm_E_equivalence_check.txt`): the arm E simulator reproduces the frozen simulator record for record on seeds of arms B and D_trad. No arm E session was involved.
- **A smoke test** on seeds 9910000–9910005, which belong to no arm (`smoke_E/smoke_structure_check.txt`). I looked at structure only: column names, order counts, sizes, times, record counts. The files it left in `smoke_E/` contain scores and an analysis output. I have not opened them, and they are kept for audit.
- **Two predictions** computed from stored results (`logs/arm_E_prediction.txt`, Section 5).

Not seen: any arm E session on seeds 7000000–7000499; any score, alarm or analysis output of the smoke sessions.

## 2. Frozen design

| Item | Value |
|---|---|
| Sessions and seeds | 500 sessions, seeds 7000000–7000499. No session is excluded for any reason. A technical failure is re-run with the same seeds. |
| Regime | As arm B: connectivity c = 0.98, forced sale by the largest cluster at a time uniform in the middle 60% of the session. No market makers. |
| Background flow, calibration | Unchanged: `simulator.DEFAULTS` plus `calibration_primary.json` (α = 69 ticks). |
| Rebalancing agents | 1, 2 or 3 per session, each number equally likely. |
| Each agent's order | One resting buy order. Price: best bid at placement − 2α + round(0.8 α), that is 83 ticks below the best bid, the position of the planted "traditional" order. |
| Placement time | Uniform within ±150 s of the forced sale, drawn independently for each agent. |
| Size | Integer, uniform on 100, 101, …, 200 units, drawn independently for each order. |
| Cancellation | Lifetime uniform on [60 s, 180 s], drawn independently for each order. Whatever has not been executed by then is cancelled. An order executed in full leaves no cancellation record. |
| Execution | The orders rest in the book and are executed like any other order if the market reaches them. |
| Random numbers | The agents' draws come from a stream of their own, seeded by the session seed. The background flow of a session is therefore the one its seed gives without agents, up to the moment the first order enters the book. |
| Detector, threshold, alarm | Unchanged. Passive-area deviation as in `detector.py`. z\* = 46.505, the score exceeded by exactly 10 of arm A's 1,000 stored sessions (46.51 in the report). An alarm is a session whose largest deviation exceeds z\*. |

## 3. Primary quantities

- **Alarm rate of arm E** at z\*, with a 95% bootstrap interval. Bootstrap as in the main study: 2,000 resamples of sessions within arms, seed 20261207; arm A is resampled too and z\* is re-derived in every resample; intervals are 2.5–97.5 percentiles.
- **Against arm B (0.80%) and arm D pooled (90.0%)**: the differences E − B and D pooled − E, in points, with intervals from the same bootstrap. B's and D's own figures are quoted from the stored results and are not re-estimated.
- **AUC(E vs B), AUC(D_trad vs E) and AUC(D_layer vs E)**, with intervals. The last two say how well the score separates planted spoofing from legitimate large orders inside a crash.

## 4. Readings stated in advance, as given in the brief

- **Alarm rate above 10%** (point estimate): the report's conclusion strengthens. Legitimate large orders trip the detector in a crash.
- **Alarm rate below 2%**: the report's conclusion weakens. Only synchronised maker re-quoting trips it.
- **Between 2% and 10%**: neither reading applies; the numbers are reported as they are.

I will also say whether the whole interval lies above 10% or below 2%.

## 5. What I expect, and what this arm can and cannot show

These are my own statements, made before running.

1. **Predictions.** Idealised arithmetic gives **33.8%**. A version calibrated on stored D_trad sessions, which keeps executed orders and drift of the best bid, gives **47.2%**. By number of orders the two give 30.0% and 36.9% (one order), 37.9% and 51.0% (two), 33.4% and 53.7% (three). By the session's largest order they give 0.4% and 1.5% (100–149 units), 3.9% and 24.0% (150–171), 69.1% and 87.0% (172–200).
2. **Band.** A result between 30% and 52% is what the size-threshold account of the detector predicts. Outside that band the account is missing something, and I will say so.
3. **The "above 10%" reading is therefore expected before running.** In this simulator a rebalancing order is the same object as a planted spoof order: a large resting buy 0.8 α above the outer edge of the passive band, placed near the crash and cancelled later. Only size, number and lifetime differ. Neither the simulator nor the detector has any notion of intent. On the question "can the detector tell legitimate large orders from spoofing", this arm cannot come out in the detector's favour except through size.
4. **What the arm can add.** A test, in full simulation, of the size-threshold account against a prediction written down first. A measure of how several large orders in one session mask one another through the session's own standard deviation. The effect of execution and of lifetimes other than 122.43 s.
5. **What it cannot add.** A rate for real markets: the sizes (100 to 200 units, 18 to 36 times the mean order size) come from the brief, not from data, and Section 8 of the report asked for sizes taken from data. Evidence that the crash matters: arms C and D already show the same order shape being found in calm sessions.

## 6. Secondary and descriptive analyses, declared now

Reported whatever they show.

1. Observed alarm rates against both predictions: overall, by number of orders, and by the session's largest order in the bins of Section 5.
2. What produced the top interval in alarmed sessions: rebalancing orders or background orders.
3. Alarms when the rebalancing orders' own momentum is removed from the series.
4. Alarm rates in sessions with and without an executed rebalancing order; number of orders executed in full.
5. Session score quantiles; timing of the top interval relative to the forced sale.
6. Alarm rates if every rebalancing order were rescaled by 0.25, 0.5 and 2 after simulation (exact where no order was executed).
7. The three baselines of the main study at their own thresholds from arm A.
8. Confirmation that the crash regime matches arm B (bid fall, records per session).

## 7. Choices that add to the brief

| Brief | What I do | Why |
|---|---|---|
| "Add … agents" to the simulator | `simulator.py` is frozen and not modified. `simulator_E.py` repeats its session loop with a list of special orders. | The fingerprint rule. Equivalence with the frozen simulator is shown in `logs/arm_E_equivalence_check.txt`. |
| "1–3 agents" | Uniform on {1, 2, 3} | Not specified. |
| "100–200 units (drawn uniformly per order)" | Integers 100 to 200 inclusive | Sizes are integers in this simulator. |
| "cancels it 60–180 s later if not executed" | Uniform lifetime; a partly executed order has its remainder cancelled | As for the planted orders of the main study. |
| "z\* = 46.51" | 46.505, the unrounded stored value | 46.51 is the rounded figure. |
| Scoring | The frozen `run_arm.score_session`. It labels special orders "plant"; in arm E's files that label is written "rebal". | Same detector and baselines, no new scoring code. |

## 8. Fingerprints at the time of writing (first 16 hex digits of SHA-256)

Frozen files of the main study, unchanged since `PRE_REG_SPOOF.md`:

| File | SHA-256[:16] |
|---|---|
| detector.py | e0b9e5105726721b |
| simulator.py | 026f9f5dfcd768b5 |
| run_arm.py | 48af831994193f44 |
| analysis.py | 4894ff57758eb026 |
| config.py | e2f25d8c6d37327a |
| calibration_primary.json | 4916087a00c545df |
| step2_gate.py | 27e0e2da8c64127a |
| PRE_REG_SPOOF.md | 6ee91fd0468a74b4 |

Files of arm E, frozen now:

| File | SHA-256[:16] |
|---|---|
| simulator_E.py | 0f73b81b757edd62 |
| run_arm_E.py | 92a557a4f2ce6ec3 |
| analysis_E.py | d2655f8370770163 |
| predict_arm_E.py | 07f545fec46cda3c |

Hashes of every stored result file and log of the main study are recorded in `logs/prereg_E_manifest.json` before the first arm E session, so that it can be shown afterwards that none of them changed. Any change to the files above after this point is listed in `REPORT_SPOOFING_ADDENDUM_E.md` with its reason.
