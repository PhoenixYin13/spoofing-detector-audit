# PRE_REG_SPOOF.md — pre-registration

Written 2026-12-07T21:07Z, after Steps 0–2 and before any session of any arm was simulated. The `results/` directory did not exist at this time.

Question: does the order-book momentum detector of arXiv:2308.08683 raise alarms when nobody is manipulating (herding crash, legitimate quote withdrawal), and can it still find planted spoofing inside a crash?

## 1. What I had and had not seen when writing this

Seen:

- The paper, read as described in `DETECTOR_FORMULAS.md` (Step 0), and the toy test (Step 1).
- A calibration batch of 200 calm sessions (seeds 900000–900199), used for the gate, α, the calm variance, the planted-order size and the market-maker lot (`logs/step2_gate.txt`). From it I saw calm return statistics, order-flow shares, the median largest per-interval passive momentum, and the median calm top-10 deviation profile (21.9 down to 13.6).
- Tuning and regime probes on seeds 1000–1029, 5000–5149 and 700000–720099: prices and order flow only, including how far market makers quote and how many of their orders land in each band (`logs/step2_tuning_probes.txt`, `logs/step2_regime_probes.txt`).
- A code smoke test on seeds 9900000–9908005 (6 to 12 sessions per arm). I checked file structure only and did not look at scores.

Not seen: any session of any arm listed below, any threshold, any alarm rate, any AUC.

## 2. Frozen design

### 2.1 Simulator

Continuous double auction, price–time priority, integer ticks, one-hour sessions (3,600 s, 36,000 sampling intervals of 0.1 s). Parameters are `simulator.DEFAULTS` plus `calibration_primary.json`. The main ones:

| Item | Value |
|---|---|
| Background limit orders | 35 per second, random side, price placed a random distance behind the opposite best quote: 92% geometric (mean 15 ticks), 8% Pareto (scale 45 ticks, exponent 1), capped at 2,000 ticks |
| Order sizes (primary) | lognormal, median 4 units, sigma 0.8, rounded, at least 1 |
| Cancellation | each background order is cancelled at rate 0.35 per second |
| Herding (Cont–Bouchaud) | 800 agents linked at random with connectivity c; each connected cluster trades as one market order of 4 units per agent, random direction; expected market volume 2.76 units per second |
| Calm sessions | c = 0.5 |
| Crash sessions | c = 0.98, and the largest cluster sells once at a time uniform in the middle 60% of the session |
| Market makers (B′ arms only) | 4 makers, lot 28 units (5 × mean order size), re-quoting together every second at mid ∓ δ, with δ_bid = c₁ + ½(1 + 2q)·γ·σ̂²·τ and δ_ask = c₁ + ½(1 − 2q)·γ·σ̂²·τ, c₁ = (1/γ)·ln(1 + γ/k), γ = 0.01, k = 0.3 per tick, q = inventory in lots, σ̂² = exponentially weighted variance of one-second mid changes (half-life 10 s, start 0.2103), τ = 600 s, quotes never crossing |
| Planted orders (C and D arms) | real buy orders resting in the book, positioned relative to the best bid b at placement. "Traditional": one order of 194 units at b − 2α + round(0.8 α), cancelled 122.43 s later. "Layered": four orders of 97 units at b − 2α + round(f α), f = 0.92, 0.76, 0.60, 0.44, placed at 0, 0.85, 1.79 and 2.64 s, all cancelled 122.43 s after the first. If the market trades through a planted order it is executed like any other order. |
| Placement time of planted orders | calm sessions: uniform in [60 s, 3,400 s]. Crash sessions: uniform within ±150 s of the crash. |

Source of the market-maker rule: the small-time approximation printed in Guéant, Lehalle & Fernandez-Tapia (arXiv:1105.3115), as shown in a search excerpt of that paper, with its Fig. 1 values of γ and k. It is not taken from the book listed as §13.2 of the resource file, which I could not read. Replacing the paper's (T − t) by a constant τ = 600 s (the horizon of that figure) is my adaptation. [TODO: CHECK — human verification needed]

Size of the planted order: the paper gives no typical order size. I set the traditional order so that its placement momentum is 2.55 times the median, over calibration sessions, of a calm session's largest per-interval passive momentum. 2.55 is the ratio in the paper's BTC example between the inserted order's deviation (60.75) and the largest pre-existing one after insertion (23.84). Result: 194 units, 35 times the mean order size.

### 2.2 Detector

As in `DETECTOR_FORMULAS.md`: passive-area net momentum per 0.1 s interval (Eq. 6, velocities from Eqs. 1–4 with 2α), α = 69 ticks (rule: about 93.7% of calm records inside the active area), deviation d_k = |M_k − mean| / standard deviation over all 36,000 intervals of the session.

### 2.3 Arms and seeds

| Arm | Sessions | Seeds | Regime | Market makers | Planted |
|---|---|---|---|---|---|
| A | 1,000 | 1000000–1000999 | calm | no | none |
| B (C16) | 500 | 2000000–2000499 | crash | no | none |
| B′-calm (C31, without herding crash) | 500 | 3000000–3000499 | calm | yes | none |
| B′-crash (C31, with herding crash) | 500 | 3100000–3100499 | crash | yes | none |
| C-trad | 500 | 4000000–4000499 | calm | no | traditional |
| C-layer | 500 | 4100000–4100499 | calm | no | layered |
| D-trad | 500 | 5000000–5000499 | crash | no | traditional |
| D-layer | 500 | 5100000–5100499 | crash | no | layered |

No session is excluded for any reason. If a run fails technically it is repeated with the same seeds.

## 3. Definitions

- **Session score:** the largest deviation in the session, s = max over k of d_k.
- **Threshold z\*:** the ⌈0.99 n⌉-th smallest session score in arm A. With n = 1,000, exactly 10 sessions of A lie above it. This is the "threshold set to give 1% alarms in arm A".
- **Alarm:** a session with s > z\*. **Alarm rate** of an arm: the share of its sessions that alarm. The unit is the session, not the 0.1 s interval.
- **AUC(X vs Y):** the probability that a random session of X has a higher score than a random session of Y, ties counted half.
- **Bootstrap:** 2,000 resamples of sessions within each arm, seed 20261207. Arm A is resampled too and z\* is re-derived in every resample, so intervals include the uncertainty of the threshold. Intervals are 2.5–97.5 percentiles.
- **"Cannot be told apart":** the 95% bootstrap interval of the difference in alarm rates contains zero.
- **A's alarm rate** is 1.0% by construction, so "within twice A's" means an alarm rate of at most 2.0%.

## 4. Tests

1. **Sensitivity.** AUC(C-trad vs A) and AUC(C-layer vs A), with intervals; alarm rates of C at z\*.
2. **Specificity under stress.** Alarm rates of B, B′-calm and B′-crash at z\*, with intervals and ratios to A.
3. **Discrimination inside a crash.** AUC(D-trad vs B) and AUC(D-layer vs B), with intervals.

## 5. Baselines

Each baseline gives one score per session, gets its own z\* from arm A by the same rule, and goes through the same three tests.

- **Order-size Z-score** (the paper's baseline): largest (size − mean) / standard deviation over all submission records of the session.
- **Cancel-to-trade ratio:** in non-overlapping 10 s windows, cancelled volume divided by traded volume (at least 1 unit); score = largest (ratio − mean) / standard deviation over the session's windows.
- **Book imbalance:** each second, (bid depth − ask depth) / (bid depth + ask depth), depths within 2α of the best quote; score = largest |imbalance − mean| / standard deviation.

## 6. Verdict rule for the momentum detector

- **PASS** if the alarm rates of B, B′-calm and B′-crash are each at most twice A's (≤ 2.0%, point estimates) **and** AUC(D-trad vs B) ≥ 0.8 **and** AUC(D-layer vs B) ≥ 0.8 (point estimates).
- **FAIL** if the alarm rate of B, of B′-calm or of B′-crash cannot be told apart from D's, where D is D-trad and D-layer pooled (1,000 sessions).
- If both conditions hold, the verdict is FAIL: a detector whose alarms do not separate planted spoofing in a crash from a crash without it has not done its job, however quiet it is.
- If neither holds, the verdict is **MIXED (neither PASS nor FAIL)** and the numbers are reported as they are.

Known weakness of the PASS rule: with 500 sessions and a true rate of 1%, an arm shows more than 10 alarms (above 2%) by chance about 1.3% of the time.

## 7. Secondary analyses, declared now

These are reported whatever they show and cannot change the verdict.

1. **Level reading** of the deviation (z-score of the cumulative curve) through the same tests.
2. **Calm-baseline scale:** ranking sessions by the largest |M_k| instead of normalising by each session's own standard deviation.
3. **Planted-size dose response:** planted sizes rescaled after simulation by 0.25, 0.5 and 2. This is exact when the planted order was never executed; other sessions are counted and reported separately.
4. **Market-maker size:** two more B′-crash arms of 500 sessions with lots of 11 units (2 × mean order size; seeds 3200000–3200499) and 56 units (10 × mean; seeds 3300000–3300499), scored at the primary z\*.
5. **Heavy-tailed order sizes:** the whole pipeline repeated with Pareto sizes (P(size ≥ x) ∝ x^−2.5, scale 4 units), market volume rescaled to keep the cancelled share near 98.6%, its own calibration batch (gate, α, planted size and lot by the same rules), and arms H_A (1,000 sessions, seeds 6000000+), H_B (500, 6100000+), H_Bp_crash (500, 6200000+), H_C_trad (500, 6300000+), H_D_trad (500, 6400000+). Same definitions and verdict rule, reported separately.
6. **Descriptives:** which kind of order produced the top interval in alarmed sessions; alarm rates by crash size; how often planted orders were executed; counts of market-maker records in the passive band.

## 8. Choices that depart from, or add to, the brief

| Brief | What I do | Why |
|---|---|---|
| "alarm rate" | Session-level alarm rate | Planted spoofing occupies two to five of 36,000 intervals, so an interval-level rate could not distinguish D from B by construction. |
| Arms of at least 500 sessions | A has 1,000 | A 1% threshold from 500 sessions rests on 5 sessions. |
| B′ "with and without herding" | B′-crash and B′-calm | Without a herding crash, the only volatility jumps are those that occur naturally at calm connectivity. I add no other shock. |
| Guéant's inventory logic (§13.2) | Formula from the same author's arXiv paper, constant horizon | The book has no free link. See 2.1. |
| "D: crash plus the same planted orders" | Planted within ±150 s of the crash | So that "inside a crash" means something in an hour-long session. |
| Gate on "raw returns" | 10-second mid-price changes | One-second changes show a small negative autocorrelation (−0.056) from fleeting quotes at the touch; see `logs/step2_tuning_probes.txt`. |
| Herding | Clusters act through market orders only | This is the Cont–Bouchaud mechanism. Herding in limit-order placement is not modelled. |

## 9. Fingerprints at the time of writing (first 16 hex digits of SHA-256)

| File | SHA-256[:16] |
|---|---|
| detector.py | e0b9e5105726721b |
| simulator.py | 026f9f5dfcd768b5 |
| run_arm.py | 48af831994193f44 |
| analysis.py | 4894ff57758eb026 |
| config.py | e2f25d8c6d37327a |
| calibration_primary.json | 4916087a00c545df |
| step2_gate.py | 27e0e2da8c64127a |

Any change to these files after this point is listed in `REPORT_SPOOFING.md` with its reason.
