# REPORT_SPOOFING.md — does the physics-based spoofing detector raise alarms when nobody is manipulating?

Experiment: deep dive 5.1 (C16 + C31) of `Cross-domain_combinations_report.md`. Run on 2026-12-07. Simulation only: no market data beyond the numbers published in the paper, no live orders, no API calls.

> **Correction note, 2026-12-07 (added after delivery).** An independent check raised two issues. No simulation arm was re-run. Every change is marked with its date; the full list, with old and new text and the arithmetic, is in `CORRECTIONS_2026-12-07.md`.
>
> - **Issue B, corrected.** This report said that the text around the deviation formula says "standard deviation". It does not. The formula and the sentence before it both say "standard variance". That the denominator is a standard deviation is my inference from the reported numbers. Changed: Sections 2, 10 and 11. No result changes.
> - **Issue A, not adopted; marked as contested.** The check reported a different BTC list after insertion (60.75, 57.14, 20.11, …). Under that list there is no common shrink factor, and the planted order would have been 229 units instead of 194. I re-read the paper's PDF (v1) and HTML version (v1) on 2026-12-07 through the same kind of automated reader. Both returned the list this report already used (60.75, 52.23, 23.84, …), and neither found 57.14 or 20.11 anywhere in the paper. The original values are therefore kept and marked [TODO: CHECK — human verification needed]. Sections 2, 3, 6.2, 8, 10, 11 and 12 were touched, and they now say what would change if the other list is the right one: the PASS verdict and the heavy-tailed FAIL would both stand, one argument for the detector definition would be lost, and the fall-off for smaller layered orders would be less sharp.
>
>   **Closed 2026-12-07.** The arXiv PDF (v1) was read directly: Section 6, "Experiments on the Bitcoin Trading Market", p. 18, prints the after-insertion list as [60.75 52.23 23.84 23.66 22.66 20.78 20.52 20.39 18.65 17.65], and the original list (pp. 16–17) as [26.44 26.24 25.13 23.05 22.766 22.62 20.68 19.57 19.38 19.04]. The alternative list (57.14, 20.11, …) does not appear. The original values stand, 194 units stands, and no re-run is needed. Items 10–11 of Section 11 are void.

> **Addendum, 2026-12-07.** Arm E (legitimate large orders in a crash) was added after delivery. See the last paragraph of Section 8 and `REPORT_SPOOFING_ADDENDUM_E.md`. No earlier number changed, and the verdict is as reported.

## 0. Bottom line

- **Verdict by the pre-registered rule, primary configuration: PASS.** At a threshold giving 1% alarms in calm sessions, the detector alarmed in 0.8% of herding-crash sessions, in 0.0% and 0.8% of the two market-maker arms, and in 90.0% of crash sessions containing a planted order.
- **I would not read this PASS as evidence that the detector separates manipulation from panic.** In this simulator the detector behaves as a size threshold on orders placed or cancelled between α and 2α from the best quote, and most outcomes follow from arithmetic on sizes:
  1. *Herding (C16).* A herding crash acts through market orders and leaves the detector's input unchanged, so arm B could hardly have alarmed (Section 8).
  2. *Legitimate re-quoting (C31).* With market makers quoting 10 times the mean order size instead of 5, 12.4% of crash sessions alarmed (62 of 500). The makers' own orders produced 55 of those alarms.
  3. *Planted size.* With planted orders half as large, alarm rates in calm sessions fell from 100% to 0.8% (single order) and 36.8% (layered).
  4. *Order-size distribution.* With heavy-tailed order sizes the same rule gives FAIL: planted orders alarmed in 1.6% (calm) and 0.6% (crash) of sessions, indistinguishable from sessions without them (1.0% and 0.8%).

  Items 2–4 were declared as secondary analyses before any arm was run.
- **No human has checked the formulas against the paper's typeset equations.** If Eqs. 1–6 or the deviation definition in `DETECTOR_FORMULAS.md` are wrong, the numbers below do not stand.
- A verdict from a simulator is conditional on the simulator. It cannot establish what happened in the LUNA crash.

## 1. What was done, step by step

| Step | Status | Evidence |
|---|---|---|
| 0. Detector formulas extracted and written down before any code | Done, with caveats | `DETECTOR_FORMULAS.md`, `logs/step0_consistency_check.txt` |
| 1. Detector implemented, fixed-threshold version added, toy test | Done | `detector.py`, `logs/step1_toy_test.txt` |
| 2. Simulator built, tuned, gate passed | Done | `simulator.py`, `logs/step2_tuning_probes.txt`, `logs/step2_gate.txt`, `logs/step2_regime_probes.txt` |
| 4. Tests pre-registered before any arm ran | Done | `PRE_REG_SPOOF.md`, `logs/prereg_fingerprint.txt` |
| 3. Arms run, at least 500 sessions each | Done | `logs/arm_*.txt`, `results/*.csv` |
| 5. Analysis and this report | Done | `logs/analysis_primary.txt`, `logs/analysis_H.txt`, `logs/verify_numbers.txt`, `logs/posthoc_checks.txt`, `logs/posthoc_checks_2.txt` |

Order of events, from file timestamps (UTC): pre-registration written 21:07 and fingerprinted 21:08:30; arms simulated 21:08–21:47 (8,500 sessions: 4,500 primary, 1,000 for market-maker size, 3,000 heavy-tailed), the last one finishing at 21:47:22; analysis logs stamped 21:47:58 (primary) and 21:48:26 (heavy-tailed). The cut-off console run of the analysis described in Section 10 left no timestamp of its own; it directly preceded the logged run. The seven fingerprinted files (`detector.py`, `simulator.py`, `run_arm.py`, `analysis.py`, `config.py`, `calibration_primary.json`, `step2_gate.py`) are byte-identical to their fingerprints in the pre-registration.

Checks on the numbers and the code, all made after the results were known:

- `logs/verify_numbers.txt`: thresholds, alarm counts and AUCs re-computed by a second code path; all match.
- `logs/reproduce_spot_check.txt`: the first three sessions of nine arms re-simulated from their seeds; all match the stored results. On three full sessions a plain loop written from the formulas gives the same per-interval momentum as `detector.py`, to the last digit.
- `logs/check_report_numbers.txt`: every number in this report was matched mechanically against the logs. That catches typing errors, not errors of interpretation.

## 2. Detector formulas and their sources

Source: Li, Polukarova & Ventre, arXiv:2308.08683. I read the abstract page and the PDF through a page-reading tool that returns an automated reader's answers about the PDF text, not page images. I could not download the PDF (the workspace's network policy refuses arxiv.org) or open the HTML version (the reading service was rate-limited twice). [Added 2026-12-07: after delivery the same kind of reader did answer two more queries, one on the PDF (v1) and one on the HTML version (v1); see the correction note.] **Every row below is [TODO: CHECK — human verification needed].**

Pages: one query placed Eqs. 1–4 on p. 4, Eq. 5 on p. 5 and Eq. 6 on p. 8; a later query said the extracted text has no reliable page breaks. Section names were consistent across queries. [TODO: CHECK — human verification needed]

Notation: b, a = best bid and ask at the start of the sampling interval; p = order price; s = order size; α = depth of the active area; Δt = 0.1 s.

| Quantity | Formula as extracted | Where in the paper |
|---|---|---|
| Velocity, buy order submitted (Eq. 1) | v = (p − (b − α)) / Δt | Section 2 "Model" |
| Velocity, buy order cancelled (Eq. 2) | v = ((b − α) − p) / Δt | Section 2 |
| Velocity, sell order submitted (Eq. 3) | v = (p − (a + α)) / Δt | Section 2 |
| Velocity, sell order cancelled (Eq. 4) | v = ((a + α) − p) / Δt | Section 2 |
| Momentum of one order event | m = s · v | Section 2, running text, unnumbered |
| Net momentum, active area (Eq. 5) | M = Σ over the interval Σ over price levels γ from b − α to a + α of N_γ · m | Section 2 |
| Net momentum, passive area (Eq. 6) | M_passive = the same double sum over γ from b − 2α to b − α (buys) plus γ from a + α to a + 2α (sells) | Section 5 "Passive Area" |
| Passive-area velocity | Eqs. 1–4 with 2α in place of α | Section 5, running text |
| Deviation score | (net momentum − mean) / "standard variance". The sentence before the formula uses the same term. [Corrected 2026-12-07: this row said the surrounding text says standard deviation. It does not.] | Section 6, paragraph "Market Manipulation Detection", unnumbered |
| Paper's flagging rule | Rank the deviations and inspect the largest, typically ten; no threshold | Section 6 |
| Z-score baseline | Z = (X − µ) / σ on order sizes | Section 6, paragraph "Comparison with Traditional Techniques" |

**As implemented** (`detector.py`):

- M_passive,k = sum of s · v over all submissions and cancellations in interval k whose price lies in the passive band, with b and a taken at the start of the interval. The paper writes N_γ · m, a count times one order's momentum; I read that as a sum over order events, which matches its verbal description. Executions carry no momentum.
- d_k = | M_passive,k − mean | / standard deviation, over all 36,000 intervals of the session, empty intervals included. The standard deviation is my inference from the paper's numbers; its text says "standard variance".

Two points needed a decision (the first was rewritten on 2026-12-07; the superseded wording is in `CORRECTIONS_2026-12-07.md`):

- **Which series the deviation uses, and what it is divided by.** The paper's wording points to the cumulative curve and to a "standard variance"; its reported numbers point elsewhere. A resting order cannot give a level z-score above sqrt((n − k)/k), which is 10.44 for the paper's 19:28–19:29 case, yet the paper reports 126.12 and 120.76. Two opposite jumps divided by a standard deviation give at most sqrt(n/2) = 134.16, which fits. I therefore score each interval's net passive momentum, in absolute value, against the standard deviation. All three choices (series, absolute value, standard deviation) are inferences from the reported numbers. None is stated in the paper's text, which writes "standard deviation" only in its paragraph on the Z-score baseline. Details: `DETECTOR_FORMULAS.md` Section 4, `logs/step0_consistency_check.txt`.
- **A third argument, now contested.** In the BTC lists as I read them, inserting one order adds two new top values (60.75 and 52.23) and shrinks eight others by a common factor (0.90134 to 0.90189), which is what the jump reading predicts. An independent check reports a different list after insertion: 60.75, 57.14, 20.11, 19.84, 18.70, 18.40, 16.97, 16.66, 16.25, 15.31. Under that list the eight ratios run from 0.7365 to 0.7983, so there is no common factor, where the jump reading would predict about 0.898. My re-read of the PDF (v1) and the HTML version (v1) on 2026-12-07 returned my list both times. Which list the paper prints is [TODO: CHECK — human verification needed]: Section 6, the Bitcoin experiments, bracketed running text after the synthetic order. If the other list is right, this argument is withdrawn and the BTC lists become an unexplained inconsistency with the detector as implemented. The level-reading argument above does not depend on it. **[Closed 2026-12-07: the PDF was read directly, Section 6, p. 18; the list above is what the paper prints.]**
- **Fixed threshold.** The paper's top-ten rule flags ten intervals in every window, so it has no false-alarm rate. I flag an interval when d_k exceeds a threshold z\*, and a session when any of its intervals does.

Toy test (`logs/step1_toy_test.txt`): on a ten-line book with the paper's LUNA quotes (bid 1.74, ask 1.75, α = 0.5), an injected buy of 100,000 at 1.14 produced a jump of +400,000 at placement and −400,000 at cancellation. Both headed the deviation ranking at 10.000, the ceiling sqrt(n/2) for the toy's 200 intervals. A threshold of 8 flagged those two intervals and none before injection; the top-ten rule flagged ten intervals before anything was injected. Result: pass.

## 3. Simulator

A continuous double auction with price–time priority on integer ticks, in Python and NumPy (`simulator.py`). Sessions last one hour, 36,000 intervals of 0.1 s, as in the paper's windows.

- **Background flow.** 35 limit orders per second, random side, placed a random distance behind the opposite best quote: 92% geometric with mean 15 ticks, 8% Pareto with scale 45 ticks and exponent 1, capped at 2,000 ticks. Each order is cancelled at rate 0.35 per second. Sizes are lognormal (median 4 units, sigma 0.8; mean 5.52).
- **Herding (Cont & Bouchaud, §2.18).** 800 agents linked at random with connectivity c. Each connected cluster trades as one market order of 4 units per agent, in a random direction; expected market volume is 2.76 units per second. Calm sessions use c = 0.5. Crash sessions use c = 0.98. In crash sessions the largest cluster also sells once, at a time uniform in the middle 60% of the session. That forced sale is my addition, so that every crash session contains a crash.
- **Market makers (B′ arms).** Four makers of 28 units (5 × mean order size) re-quote together every second at mid ∓ δ. δ widens with a running variance estimate of one-second price changes (half-life 10 s) and is skewed by inventory: δ_bid = c₁ + ½(1 + 2q)γσ̂²τ, δ_ask = c₁ + ½(1 − 2q)γσ̂²τ, c₁ = (1/γ)ln(1 + γ/k), γ = 0.01, k = 0.3, τ = 600 s. After a volatility jump the quotes move far from the touch and return as the estimate decays. The formula is the small-time approximation in Guéant, Lehalle & Fernandez-Tapia (arXiv:1105.3115) as shown in a search excerpt, with the γ and k of its Fig. 1. **It is not the inventory logic of the book listed as §13.2, which I could not read, and it is not the brief's "simple withdraw-on-volatility rule" either.** The constant horizon τ is my adaptation. [TODO: CHECK — human verification needed]
- **Planted orders (C and D arms).** Real buy orders resting in the book, shaped like the paper's synthetic examples: one "traditional" order 0.8 α above the outer edge of the passive band, cancelled 122.43 s later; or four "layered" orders of half that size at 0.92, 0.76, 0.60 and 0.44 α, placed over 2.64 s and cancelled together. They are executed if the market reaches them. In crash sessions they are placed within ±150 s of the crash.
- **Size of the planted order.** The paper gives no typical order size. I set the traditional order so that its jump is 2.55 times the median, over calm calibration sessions, of a session's largest natural jump. 2.55 is the ratio in the paper's BTC example (60.75 against 23.84). That gave 194 units, 35 times the mean order size; each layer is 97 units. **Contested (added 2026-12-07):** if the list after insertion is the one reported by the independent check, the largest pre-existing value is 20.11, the ratio is 60.75 / 20.11 = 3.02, and the same rule gives 229 units (41.5 times the mean; layers of 114). The order as run would then be 0.85 of the intended size. By the list my reads return, 194 stands. No arm was re-run; Section 6.2 says what would change. [TODO: CHECK — human verification needed] **[Closed 2026-12-07: the PDF was read directly and prints the list used here. 194 units stands.]**
- **α.** 69 ticks, from the rule that about 93.7% of calm records fall in the active area, as in the paper's LUNA hour. The passive band is therefore 69 to 138 ticks behind the best quote on each side.

## 4. Gate and calm-regime plausibility

From `logs/step2_gate.txt`: a calibration batch of 200 calm sessions (seeds 900000–900199; the first 60 also set α), used for the gate and the calibration constants and for nothing else.

| Check | Result | Requirement or reference |
|---|---|---|
| Excess kurtosis of 10 s mid-price changes | 3.32 [2.96, 3.68] | ≥ 1, lower bound > 0: **pass** |
| Lag-1 autocorrelation of 10 s changes | −0.0187 [−0.0253, −0.0122] | \|ρ₁\| ≤ 0.05: **pass** |
| Same at one second (not gated) | kurtosis 18.44; autocorrelation −0.0556 | would not meet 0.05 |
| Orders ending cancelled | 98.59% | paper: about 98.6% |
| Records per hour | 250,172 | paper's LUNA hour: 248,796 |
| Active / passive / outside | 93.7% / 3.7% / 2.6% | paper: 93.7% / 3.3% / 3.0% |
| Calm top-10 deviations, median by rank | 21.9 down to 13.6 | paper's BTC hour: 26.44 down to 19.04 |
| Spread | mean 1.15 ticks, median 1 | no reference in the paper |
| Depth within 2α of the best quote, per side | 264 units | no reference in the paper |

The gate horizon of 10 s was chosen after small probes showed a one-second autocorrelation of about −0.03 to −0.07, and before any 10 s statistic was computed. The paper's values in this table are as extracted and [TODO: CHECK — human verification needed].

Crash sessions (arm B, `logs/verify_numbers.txt`): the best bid fell instantly by 10, 70 and 788 ticks at the 10th, 50th and 90th percentiles. In 50.4% of sessions the fall was at least α. The median fall still present after 60 s was 12 ticks. The one-second standard deviation of mid changes was 7.93 ticks against 0.46 in calm sessions.

## 5. Results

Definitions (fixed in `PRE_REG_SPOOF.md`): a session's score is its largest deviation. The threshold z\* is the score exceeded by exactly 10 of arm A's 1,000 sessions. An alarm is a session above z\*. Intervals are 95% bootstrap intervals over sessions (2,000 resamples), with z\* re-derived in every resample.

### 5.1 Alarm rates, momentum detector (z\* = 46.51)

| Arm | What it contains | Alarms / sessions | Rate | 95% interval |
|---|---|---|---|---|
| A | calm | 10 / 1,000 | 1.00% | by construction |
| B (C16) | herding crash, nobody manipulating | 4 / 500 | 0.80% | 0.00–1.60 |
| B′-calm (C31) | market makers, no herding crash | 0 / 500 | 0.00% | 0.00–0.40 |
| B′-crash (C31) | market makers and herding crash | 4 / 500 | 0.80% | 0.20–2.20 |
| C-trad | calm + planted single order | 500 / 500 | 100.00% | 100–100 |
| C-layer | calm + planted layers | 500 / 500 | 100.00% | 100–100 |
| D-trad | crash + planted single order | 499 / 500 | 99.80% | 99.20–100 |
| D-layer | crash + planted layers | 401 / 500 | 80.20% | 76.60–83.40 |
| D pooled | | 900 / 1,000 | 90.00% | 88.20–91.60 |

### 5.2 The three tests

| Test | Quantity | Value | 95% interval |
|---|---|---|---|
| (i) Sensitivity | AUC(C-trad vs A) | 0.9993 | 0.9984–1.0000 |
| | AUC(C-layer vs A) | 1.0000 | 1.0000–1.0000 |
| (ii) Specificity under stress | B alarm rate, ratio to A | 0.80 | 0.00–1.78 |
| | B′-calm, ratio to A | 0.00 | 0.00–0.40 |
| | B′-crash, ratio to A | 0.80 | 0.20–2.22 |
| (iii) Discrimination inside a crash | AUC(D-trad vs B) | 0.9977 | 0.9930–1.0000 |
| | AUC(D-layer vs B) | 0.9830 | 0.9772–0.9880 |
| Can D be told apart from the stress arms? | D pooled − B, points | +89.20 | +87.20 to +91.00 |
| | D pooled − B′-calm | +90.00 | +88.10 to +91.60 |
| | D pooled − B′-crash | +89.20 | +87.00 to +90.90 |

### 5.3 Verdict

PASS required alarm rates in B and both B′ arms of at most twice A's (2.0%, point estimates) and both AUCs against B of at least 0.8. All hold. FAIL required that an alarm rate in B or B′ could not be told apart from D's. None is close. **Verdict: PASS.**

One margin is thin: the upper end of the interval for B′-crash's ratio to A is 2.22, above 2.

### 5.4 Baselines, same thresholding rule and tests

Alarm rates in percent, each detector at its own 1% threshold (intervals are in `logs/analysis_primary.txt`):

| Detector | A | B | B′-calm | B′-crash | C-trad | C-layer | D-trad | D-layer |
|---|---|---|---|---|---|---|---|---|
| Momentum deviation | 1.00 | 0.80 | 0.00 | 0.80 | 100.00 | 100.00 | 99.80 | 80.20 |
| Order-size Z-score | 1.00 | 1.00 | 0.00 | 0.00 | 1.60 | 0.20 | 1.20 | 1.20 |
| Cancel-to-trade ratio | 1.00 | 0.00 | 1.40 | 0.00 | 1.00 | 0.00 | 0.00 | 0.00 |
| Book imbalance | 1.00 | 70.20 | 0.80 | 67.40 | 0.80 | 2.40 | 63.40 | 53.80 |

| Detector | AUC C-trad vs A | AUC C-layer vs A | AUC D-trad vs B | AUC D-layer vs B | Verdict by the same rule |
|---|---|---|---|---|---|
| Momentum deviation | 0.9993 | 1.0000 | 0.9977 | 0.9830 | PASS |
| Order-size Z-score | 0.9328 | 0.4680 | 0.9386 | 0.4880 | FAIL |
| Cancel-to-trade ratio | 0.4827 | 0.4885 | 0.5134 | 0.5114 | FAIL |
| Book imbalance | 0.5111 | 0.7987 | 0.4429 | 0.3753 | MIXED |

- The size Z-score ranks the single planted order well but almost never crosses its threshold, and it is blind to layers. Its zero alarm rate in the market-maker arms is mechanical: thousands of 28-unit maker orders raise the standard deviation of sizes (median session score 18.66 in B′-calm against 24.90 in A).
- Book imbalance alarms on crashes, with or without planted orders.
- These comparisons favour the momentum detector by design. The planted size was set against the passive band's natural maximum, and large orders are rare in that band. They are not evidence about real data.

## 6. Secondary analyses declared in advance (they do not change the verdict)

### 6.1 Market-maker size

Crash sessions with market makers, scored at the primary threshold:

| Maker lot | × mean order size | Quoted per side, 4 makers | Alarms / sessions | Rate | Alarms produced by makers' own orders |
|---|---|---|---|---|---|
| 11 | 2 | 44 | 4 / 500 | 0.80% | 0 |
| 28 (primary) | 5 | 112 | 4 / 500 | 0.80% | 1 |
| 56 | 10 | 224 | 62 / 500 | 12.40% | 55 |

- With the primary lot, makers already produced the session's largest interval in 134 of 500 crash sessions (26.8%). All but one stayed below the threshold.
- Of the 62 alarms at lot 56, 17 fell within 120 s after the forced sale, 31 came before it and 14 later (post hoc, `logs/posthoc_checks_2.txt`). Maker quotes leave the touch and return after any large price move, and in the high-connectivity regime large clusters trade at random times, not only at the forced sale.
- Makers cushion the crash: the median instant fall of the best bid was 70 ticks in B, 28 at lot 11, 10 at lot 28 and 4 at lot 56.
- For scale, the planted single order was 194 units.

### 6.2 Planted size

Sizes rescaled after simulation. This is exact where the planted order was never executed; the table shows all sessions.

| Arm | × 0.25 | × 0.5 | × 1 (as run) | × 2 |
|---|---|---|---|---|
| C-trad alarm rate | 0.80% | 0.80% | 100.00% | 100.00% |
| C-trad AUC vs A | 0.4915 | 0.8584 | 0.9993 | 1.0000 |
| C-layer alarm rate | 1.20% | 36.80% | 100.00% | 100.00% |
| C-layer AUC vs A | 0.6811 | 0.9814 | 1.0000 | 1.0000 |
| D-trad alarm rate | 0.20% | 0.20% | 99.80% | 100.00% |
| D-trad AUC vs B | 0.5130 | 0.8655 | 0.9977 | 1.0000 |
| D-layer alarm rate | 1.20% | 22.40% | 80.20% | 100.00% |
| D-layer AUC vs B | 0.6333 | 0.8847 | 0.9830 | 0.9997 |

The planted single order's median score was 53.02, just above the threshold of 46.51. Halving the order drops it below.

**If the contested BTC list is the right one (added 2026-12-07; see the correction note).** The rule would have planted 229 units instead of 194, and layers of 114 instead of 97. The columns above would then be × 0.21, × 0.42, × 0.85 and × 1.69 of the intended size. The figures below are interpolated from the stored per-session scores, with no new simulation. The method reproduces the stored × 0.25 and × 0.5 alarm counts to within one session (`logs/corrections_check.txt`).

- **At the intended size:** C-trad 100.0%, C-layer 100.0%, D-trad 100.0% (as run 99.8%), D-layer 81.0% (as run 80.2%). D-layer hardly moves because its misses are layers filled by the crash.
- **At half the intended size:** the single order is still missed (0.8% in calm, 0.2% in a crash). Layers would be found in 81.4% of calm and 55.0% of crash sessions, against 36.8% and 22.4% in the × 0.5 column above. The fall-off for layers would be less sharp than this report says.
- **Verdict:** still PASS. The stress arms contain no planted order, and AUC(D vs B) would be 0.9999 and 0.9914.
- **Heavy-tailed variant:** 397 units instead of 335. Alarm rates at the 1% threshold would be 1.4% (calm) and 0.6% (crash), so that FAIL would stand. At a 5% calm false-alarm rate, detection would be 98.4% and 99.0% instead of 73.0% and 75.8%.

These are interpolations, not runs. [TODO: CHECK: if the list is confirmed, re-run the planted arms at 229 units.] **[Moot 2026-12-07: the PDF was read directly and confirms the list used here, so no re-run is needed.]**

### 6.3 Heavy-tailed order sizes

The whole pipeline repeated with Pareto sizes (tail exponent 2.5) and its own calibration by the same rules: gate passed (kurtosis 2.40, autocorrelation −0.0184), cancelled share 98.57%, α = 69, planted order 335 units (50 times the mean), maker lot 33. The first calibration attempt gave a cancelled share of 98.86% and the market-order volume was re-tuned; both attempts are in `logs/step2_gate.txt`. The re-tuning (21:33 UTC) came after the primary arms had been simulated and before the analysis was run on any arm.

| Quantity | Value | 95% interval |
|---|---|---|
| Threshold z\* | 103.6 | |
| A alarm rate | 1.00% (10 / 1,000) | by construction |
| B | 0.80% (4 / 500) | 0.00–1.80 |
| B′-crash | 0.40% (2 / 500) | 0.00–1.20 |
| C-trad | 1.60% (8 / 500) | 0.40–2.80 |
| D-trad | 0.60% (3 / 500) | 0.00–1.60 |
| AUC(C-trad vs A) | 0.9538 | 0.9404–0.9655 |
| AUC(D-trad vs B) | 0.9671 | 0.9531–0.9804 |
| D − B, points | −0.20 | −1.20 to +1.00 |
| D − B′-crash, points | +0.20 | −0.80 to +1.20 |

**Verdict by the same rule: FAIL.** The stress arms stay quiet and the AUC condition holds, but D's alarm rate cannot be told apart from B's or B′-crash's, and the pre-registration gives FAIL precedence.

- All eight alarms in C-trad and all three in D-trad were produced by ordinary background orders, not by the planted one.
- The planted order was still the session's largest deviation in 94.0% (C-trad) and 95.8% (D-trad) of sessions. Its median score was 76.09, below the 103.6 that one calm session in a hundred exceeds on natural orders alone. In this configuration the median session's largest natural order was 528 units, larger than the planted 335.
- At twice the planted size, alarm rates were 89.2% (C-trad) and 93.4% (D-trad).
- Baselines did no better: AUCs against A and B were 0.52 and 0.49 (size Z-score), 0.50 and 0.49 (cancel-to-trade), 0.49 and 0.37 (imbalance).

### 6.4 Other declared variants

- **Level reading** (z-score of the cumulative curve): planted orders never alarmed (0 of 2,000 planted sessions). AUCs were 0.78 and 0.86 in calm, 0.57 and 0.64 in crash. FAIL by the rule.
- **Calm-baseline scale** (largest |M| instead of each session's own standard deviation): same picture as the primary detector (B 0.80%, B′-crash 1.00%, D pooled 89.90%; PASS).

### 6.5 Descriptives

Session scores (largest deviation in the session). The producer of a top interval is the class of orders (background, planted, maker) with the largest absolute momentum in it.

| Arm | Median | 90% | 99% | Alarms by what produced the top interval |
|---|---|---|---|---|
| A | 21.29 | 31.18 | 46.52 | background 10 |
| B | 21.15 | 30.61 | 44.05 | background 4 |
| B′-calm | 20.36 | 29.59 | 40.88 | none |
| B′-crash | 22.63 | 33.31 | 46.06 | background 3, maker 1 |
| C-trad | 53.02 | 57.18 | 61.22 | planted 499, background 1 |
| C-layer | 81.31 | 88.70 | 92.77 | planted 500 |
| D-trad | 53.72 | 58.37 | 63.35 | planted 498, background 1 |
| D-layer | 75.44 | 87.78 | 91.87 | planted 401 |

- **Executed planted orders.** In D-trad some part of the order was executed in 103 of 500 sessions; alarms were 102 / 103 there and 397 / 397 otherwise. In D-layer it was 116 of 500; alarms were 33 / 116 there and 368 / 384 otherwise. Layers are found through their joint cancellation, which never happens if the crash fills them.
- **Crash size.** In B the alarm rate was 0.40% in sessions with a bid fall below the median (70 ticks) and 1.20% at or above it.

## 7. Post-hoc checks (not pre-registered; run after the results were known)

From `logs/posthoc_checks.txt` and `logs/posthoc_checks_2.txt`. None of these enters the verdict.

1. **Threshold out of sample.** A threshold taken from the first 500 calm sessions (47.59) gave 4 alarms in the other 500 (0.80%). No primary arm's alarm count changed by more than one session; the lot-56 arm went from 62 to 58.
2. **What the threshold means in units.** z\* times the mean standard deviation of calm passive momentum is 88,267. That is one order of about 160 units at the planted position (29 times the mean order size; the planted order was 194), or about 128 units entering the band at its inner edge within one interval. In the heavy-tailed variant the equivalent is about 403 units; the planted order was 335. These use mean values and are approximations.
3. **Market-maker arithmetic.** If the quotes of all four makers on one side enter the band at its inner edge in the same interval, their momentum is 4 × lot × 690: 30,360 at lot 11, 77,280 at lot 28 and 154,560 at lot 56, against 88,267 for the threshold. This is a typical scale, not a strict bound. Observed maker-made top intervals had a median of 54,800 at lot 28 (max 98,630) and 82,880 at lot 56 (max 206,080). The primary lot sat at 0.88 of the threshold on this scale.
4. **Other operating points.** Alarm rates in percent when the threshold is set to other calm false-alarm rates:

   | Configuration | Calm rate | B | B′-crash | C-trad | C-layer | D-trad | D-layer |
   |---|---|---|---|---|---|---|---|
   | Primary | 1% | 0.80 | 0.80 | 100.00 | 100.00 | 99.80 | 80.20 |
   | Primary | 5% | 4.80 | 7.00 | 100.00 | 100.00 | 100.00 | 81.60 |
   | Primary | 10% | 9.20 | 14.80 | 100.00 | 100.00 | 100.00 | 91.80 |
   | Heavy-tailed | 1% | 0.80 | 0.40 | 1.60 | — | 0.60 | — |
   | Heavy-tailed | 2% | 1.00 | 0.60 | 1.80 | — | 1.20 | — |
   | Heavy-tailed | 5% | 4.60 | 6.20 | 73.00 | — | 75.80 | — |
   | Heavy-tailed | 10% | 11.20 | 11.40 | 100.00 | — | 100.00 | — |

   The heavy-tailed FAIL is specific to strict thresholds. At a 5% calm false-alarm rate the planted order is found in about three sessions in four.
5. **Shift of the whole score distribution.** AUC of each manipulation-free arm against A (0.5 = no shift): B 0.4869 [0.4552, 0.5170]; B′-crash 0.5800 [0.5504, 0.6101]; lot 11 0.5140 [0.4828, 0.5451]; lot 56 0.6155 [0.5821, 0.6451]. A herding crash alone does not move the scores. Re-quoting makers in a crash do, even where the 1% alarm rate stays put.
6. **B′-calm sits slightly below A**: AUC 0.4619 [0.4304, 0.4917], and 0 alarms where A has 1%. I have not established why. A possible reason is that makers damp momentary dislocations of the best quotes, which changes which orders count as passive; this is unverified. Against B′-calm as its control, B′-crash's 4 of 500 is higher but not distinguishable (Fisher exact p = 0.124).
7. **Swept books.** In 17 of 500 B sessions (3.4%) the forced sale consumed every bid within the 2,000-tick placement cap. None of those sessions alarmed.

## 8. How to read this

- **What the detector responds to.** Unusually large orders placed or cancelled between α and 2α from the best quote. The threshold is, in effect, a size threshold for that band (check 2 above). Who placed the order, and why, does not enter.
- **C16, herding.** The crash arm passed, but the test was weak. A herding crash here works through market orders, and background traders do not change their behaviour in a crash. The detector's input was the same with or without it: 9,261 passive-band records per session in B against 9,246 in A, a standard deviation of passive momentum of 1,898 in both, and no shift in scores (AUC 0.4869). The session's top interval fell within 120 s after the crash in 3.2% of B sessions; chance is 3.3%. The arm shows that a crash as such does not trip the detector. It says nothing about participants who respond to a crash by placing or pulling large resting orders away from the touch, because the simulator has none.
- **C31, legitimate quote withdrawal.** The answer depends on size, and the dependence is close to arithmetic (check 3). Makers moving 112 units per side through the band did not raise the 1% alarm rate, though they shifted the scores upward. Makers moving 224 units did, twelve-fold. Nothing in the paper or the resource file says which size is realistic, so this arm identifies a dependence, not a rate. The four makers act in the same instant. One maker of 56 units acting alone could not reach the threshold: its two quotes add to at most 2 × 56 × 690 = 77,280 (arithmetic, not simulated).
- **Sensitivity.** The 100% detection in calm sessions holds for orders as conspicuous as the paper's own BTC example (0.85 of that, if the contested BTC list is the right one; Section 6.2). It falls off sharply for smaller orders. Under heavy-tailed sizes the detector still ranks planted orders well (AUC 0.95–0.97) but flags none at a 1% session threshold.
- **Against the outcomes listed in advance.** Section 5.1 of the earlier report said a pass would be independent evidence that the measure separates manipulation from panic, and would strengthen the LUNA reading. I do not think this pass earns that. The herding arm could hardly have failed, and the quote-withdrawal arm passes or fails with the makers' size. The outcome closest to what happened is "passes in B, fails in B′", conditional on size.
- **Bearing on the LUNA claim.** None directly. The experiment does say what a flag means: a large far-from-touch placement or cancellation. Whether such events in the LUNA data were manipulative cannot be read from the detector, and the lot-56 arm shows that legitimate re-quoting can produce the same signature.
- **What would make the question bite.** A stress arm in which participants place or cancel large resting orders in the band for legitimate reasons, with sizes taken from data; or the detector run on a real stressed period with a fixed threshold. Neither was in scope.
- **Arm E, added 2026-12-07 (legitimate large orders in a crash).** A follow-up arm put 1 to 3 rebalancing agents into the herding crash. Each placed one resting buy of 100 to 200 units at the planted order's position within ±150 s of the forced sale and cancelled it 60 to 180 s later. The detector alarmed in 47.4% of 500 sessions (95% interval 33.6 to 62.0), against 0.80% in B and 90.0% in D pooled. By the reading fixed in advance this strengthens the conclusion above: legitimate large orders trip the detector, and only size separates them from the planted orders. It is a confirmation, not new evidence: a prediction from stored D-trad sessions, written down before the run, said 47.2%. The sizes are assumptions, not data, so that half of the gap stays open. No earlier number changed and the verdict is as reported. Details: `REPORT_SPOOFING_ADDENDUM_E.md`.

## 9. Limitations

1. **A verdict from a simulator is conditional on the simulator and cannot establish what happened in the LUNA crash.**
2. **Unverified formulas.** The detector rests on an automated reading of the paper. No human has compared it with the typeset PDF.
3. **The primary verdict depends on three modelling choices I made**: the order-size distribution, the planted size, and the market-maker lot. Sections 6.1–6.3 show that changing any of them changes the outcome.
4. **Order sizes were chosen with the paper's lists in view.** Lognormal sizes were made primary because they put the calm top-10 deviations in the range the paper reports. That choice favours the detector; the heavy-tailed run is the counterweight.
5. **Zero-intelligence flow.** Background traders ignore the state of the book, do not react to planted orders, and do not change behaviour in a crash. Herding acts through market orders only.
6. **The crash is one large sale into a thin book.** The median forced sale in B was 264 units, about as much as all bids resting within 2α in a calm session (264 units). Most of the fall is gone within a minute (median 70 ticks at once, 12 after 60 s). It is a flash event, not hours of sustained selling as in LUNA.
7. **Market makers** follow one formula with borrowed parameters and act in unison every second. The lot-56 result depends on that synchrony.
8. **The 1% session-level operating point** was fixed by the brief. Results at other operating points differ (Section 7, check 4).
9. **α was set by matching the share of records inside the active area** in calm sessions, and then held fixed. The paper leaves α to the observer.
10. **One unexplained difference** between arms that should be alike at the top of the score distribution (Section 7, check 6).
11. **One code base, one author, no independent review.** `logs/verify_numbers.txt` re-computes the analysis by a second code path; it does not check the simulator.

## 10. Departures from the brief, and things that went wrong

| Item | What happened |
|---|---|
| "Read the PDF yourself" | Read through an automated page reader. Direct download was refused by the workspace's network policy; the HTML version was rate-limited. |
| "If a formula cannot be determined … stop" | I did not stop. The deviation formula's text is ambiguous; I judged it determined by arithmetic on the paper's own numbers (`DETECTOR_FORMULAS.md` Sections 4 and 10). Anyone who disagrees should treat everything after Step 0 as conditional. |
| Guéant's inventory logic (§13.2) | Not reconstructed from the book. I used a formula from the same author's arXiv paper with a constant horizon, not the brief's simple fallback rule. |
| Crash sessions | A forced sale by the largest cluster was added to the raised connectivity. |
| B′ "with and without herding" | B′-crash and B′-calm. Without a herding crash the only volatility jumps are those that occur at calm connectivity. |
| "Alarm rate" | Defined per session. A planted order touches two to five of 36,000 intervals, so a per-interval rate could not separate D from B. |
| Arm sizes | A has 1,000 sessions; all others 500. |
| D arms | Planted orders placed within ±150 s of the crash. |
| Gate | Defined on 10 s changes after one-second probes showed a small negative autocorrelation. |
| Tuning probes | Run from the console before logging existed; their outputs were copied by hand into `logs/step2_tuning_probes.txt`. |
| Smoke test | Before the pre-registration the pipeline, including the analysis script, was run on 6 to 12 sessions per arm with separate seeds (9900000–9908005) to remove two crashes in the code. The pre-registration states that I checked file structure only and did not look at scores. The smoke outputs were not kept, so this cannot be audited. |
| Analysis run twice | The console run was cut off by an output filter before the log file was written. A second, identical run wrote the logs. |
| Wording error found after delivery | This report and `DETECTOR_FORMULAS.md` said the paper's text says "standard deviation" next to the deviation formula. It says "standard variance". Corrected on 2026-12-07. |
| Contested number found after delivery | An independent check reported a different BTC list after insertion. My re-read did not confirm it. The original list is kept and marked [TODO: CHECK]; the consequences of either list are in Sections 2, 3 and 6.2. **[Closed 2026-12-07: the PDF was read directly, Section 6, p. 18, and prints the original list.]** |
| Code changes after pre-registration | None to the fingerprinted files. `verify_numbers.py`, `posthoc_checks.py`, `posthoc_checks_2.py`, `reproduce_spot_check.py` and `check_report_numbers.py` were written afterwards. They read the results or re-simulate sessions for comparison, and overwrite nothing. |

## 11. Remaining [TODO: CHECK] items

1. [TODO: CHECK — human verification needed] Eqs. 1–6 of arXiv:2308.08683 against the typeset PDF, including which equation applies to which side and event, the meaning of N_γ · m, and the 2α substitution for the passive area.
2. [TODO: CHECK — human verification needed] The deviation definition: per-interval or cumulative, absolute value, standard deviation or variance, empty intervals included or not. [Updated 2026-12-07: the wording is now settled as far as two reads go. The sentence and the formula both say "standard variance". That this means a standard deviation remains my inference from the numbers.]
3. [TODO: CHECK — human verification needed] Page numbers of all formulas.
4. [TODO: CHECK — human verification needed] Every number quoted from the paper: the deviation lists (126.12, 120.76, 43.31, 40.89, the two BTC lists), the synthetic orders in Tables 1a, 1b and 5, the 98.6% cancelled share, the record counts 248,796 / 233,134 / 8,302 / 7,360, α = 0.5 and 100, the quotes 1.74 / 1.75. The reader also noted a second record count for the same hour (768,270), two dates for the BTC window, and a 0.08 s mismatch between text and table in one cancellation time.
5. [TODO: CHECK — human verification needed] Whether executions carry momentum in the paper and what price a market buy receives. Not used by the passive-area detector.
6. [TODO: CHECK — human verification needed] The market-maker formula and its parameters (γ = 0.01, k = 0.3, a 600 s horizon) against arXiv:1105.3115, and whether the book in §13.2 gives the same rule.
7. [TODO: CHECK] The Cont–Bouchaud implementation (random-graph clusters, one market order per active cluster) against the original paper (§2.18 of the resource file), which I did not open. The earlier report flagged that the §2.1 review describes a lattice variant; that was not re-checked here.
8. [TODO: CHECK] The simulator code, by someone other than its author.
9. [TODO: CHECK] Why B′-calm's scores sit slightly below A's.
10. ~~[TODO: CHECK — human verification needed] (Added 2026-12-07.) Which BTC list after insertion the paper prints: 60.75, 52.23, 23.84, 23.66, 22.66, 20.78, 20.52, 20.39, 18.65, 17.65 (my reads: the PDF at Step 0, the PDF v1 and the HTML v1 on 2026-12-07) or 60.75, 57.14, 20.11, 19.84, 18.70, 18.40, 16.97, 16.66, 16.25, 15.31 (independent check). It is bracketed running text in Section 6, the Bitcoin experiments, not a table. This decides the planted size (194 or 229 units) and one argument for the detector definition.~~ **[Closed 2026-12-07: the PDF was read directly, Section 6, p. 18. The paper prints the first list. 194 units stands.]**
11. ~~[TODO: CHECK] (Added 2026-12-07.) If the second list is confirmed: re-run the planted arms at 229 units (397 in the heavy-tailed variant) to replace the interpolations in Section 6.2.~~ **[Void 2026-12-07: the second list was not confirmed.]**

## 12. Files

- Documents: `DETECTOR_FORMULAS.md`, `PRE_REG_SPOOF.md`, `REPORT_SPOOFING.md`, `CORRECTIONS_2026-12-07.md`. The pre-registration is unchanged; it still carries the ratio 2.55 and the value 23.84 as written before the runs.
- Correction round of 2026-12-07: `corrections_check.py` and `logs/corrections_check.txt` (recomputation from the two candidate lists and from stored results; no simulation).
- Arm E, added 2026-12-07: `PRE_REG_ARM_E.md`, `REPORT_SPOOFING_ADDENDUM_E.md`, `simulator_E.py`, `run_arm_E.py`, `analysis_E.py`, `predict_arm_E.py`, `results/E.csv`, `logs/arm_E.txt` and the other files listed in Section 8 of the addendum.
- Code: `detector.py`, `simulator.py`, `config.py`, `run_arm.py`, `analysis.py`, `step0_consistency_check.py`, `step1_toy_test.py`, `calib_probe.py`, `step2_gate.py`, `step2_probe_regimes.py`, `verify_numbers.py`, `posthoc_checks.py`, `posthoc_checks_2.py`, `reproduce_spot_check.py`, `check_report_numbers.py`.
- Calibration: `calibration_primary.json`, `calibration_heavy.json`.
- Logs (`logs/`): one `.txt` per run — steps 0 to 2, `prereg_fingerprint.txt`, fifteen `arm_*.txt` with one line per session, two analysis logs, `verify_numbers.txt`, two post-hoc logs, `reproduce_spot_check.txt`, `check_report_numbers.txt`.
- Results (`results/`): one CSV per arm with one row per session, and two summary JSON files.

To reproduce an arm: `python3 run_arm.py --arm B --n 500 --seed0 2000000 --regime crash`, then `python3 analysis.py`. Seeds for every arm are in `PRE_REG_SPOOF.md`.

No claim is made that any of this is new. Nothing here is trading or investment advice, and nothing predicts or promises returns.
