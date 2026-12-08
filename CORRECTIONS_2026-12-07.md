# CORRECTIONS_2026-12-07.md

Correction round for the C16/C31 spoofing experiment, requested after delivery. Written 2026-12-07. No simulation arm was re-run. Every number below comes from the two candidate lists or from the recomputation in `corrections_check.py` (log: `logs/corrections_check.txt`).

## 1. Outcome

| Issue | Outcome | Does it affect a conclusion? |
|---|---|---|
| B. "standard variance" wording | **Confirmed and corrected** in both files. | No number changes. One justification is now labelled as an inference from the numbers. |
| A. BTC list after insertion | **Not confirmed, so not adopted.** The original values are kept and marked contested, not superseded. | As it stands, no. If the reported list turns out to be right, see Section 4.3: both verdicts stand, one argument for the detector definition is lost. |

**This departs from the request**, which asked me to mark the old BTC values as superseded. I did not, because my check of the source contradicts the premise (Section 2). The request's own rule was "no fabricated numbers": I cannot write a list into the documents as the paper's when two reads of the paper do not contain it. Everything the request asked me to compute under that list is in Section 4, so nothing is lost if a human check sides with it.

## 2. What I checked before changing anything

Three queries through the page-reading tool on 2026-12-07. The tool returns an automated reader's answers about a stored copy of the page, not page images.

1. **Abstract page.** One version only, v1.
2. **PDF, v1.** Asked for every BTC deviation list, digit by digit.
3. **HTML version, v1** (reachable this time). Same question, plus where the paper writes "standard deviation" and "standard variance".

What came back:

- **Original BTC list:** 26.44, 26.24, 25.13, 23.05, 22.766, 22.62, 20.68, 19.57, 19.38, 19.04 in both reads. This agrees with the request.
- **BTC list after insertion:** 60.75, 52.23, 23.84, 23.66, 22.66, 20.78, 20.52, 20.39, 18.65, 17.65 in both reads. This agrees with `DETECTOR_FORMULAS.md`, not with the request.
- Both reads said the lists are bracketed running text in Section 6 (the Bitcoin experiments), not tables; that the paper gives one list after insertion for BTC; and that 57.14 and 20.11 appear nowhere in the paper.
- **Wording:** "standard variance" stands in the sentence before the deviation formula and in the formula. "Standard deviation" occurs twice, both times in the paragraph on the Z-score baseline.

How much weight this carries:

- The three reads use the same kind of tool as Step 0 and are not independent of one another. A human look at the PDF is still needed.
- Three things make me keep my list meanwhile. The reader returned eight of the ten values without my having supplied them, and they match the Step 0 log. The list's tail equals the original list times 0.9016 to within rounding, a regularity that a miscopied list would be unlikely to have. And the paper's Z-score lists for the same before/after pair, which I had not asked for, show the same kind of common factor (0.99493 to 0.99505). [TODO: CHECK — the Z-score lists are also from the reader.]

## 3. Issue B: changes made

| Where | Old | New | Affects a conclusion? |
|---|---|---|---|
| `DETECTOR_FORMULAS.md` Section 3, deviation row | Formula given with "standard deviation"; "The paper's printed formula says 'standard variance'; its surrounding text says standard deviation." | Formula given with "standard variance"; the sentence before it uses the same term; the standard deviation I implement is an inference. | No |
| `DETECTOR_FORMULAS.md` Section 4, opening paragraph | "the paper says the mean and standard deviation are taken on …" | "the paper says the mean and 'standard variance' are taken on …", with a dated note | No |
| `DETECTOR_FORMULAS.md` Section 4, point 5 | "Standard deviation, not variance. Values that sit just under sqrt(n/2) and rescale uniformly are z-scores; dividing by a variance would not produce that pattern." | Same arithmetic, relabelled: "an inference from the numbers, not something the text states". The old sentence is quoted there. | No |
| `REPORT_SPOOFING.md` Section 2, deviation row | "… 'standard variance'; the surrounding text says standard deviation" | "… 'standard variance'. The sentence before the formula uses the same term." | No |
| `REPORT_SPOOFING.md` Section 2, "As implemented" and the first decision point | Standard deviation presented as the paper's surrounding wording; series and absolute value presented as my reading | All three (series, absolute value, standard deviation) stated as inferences from the reported numbers | No |
| `REPORT_SPOOFING.md` Sections 10 and 11 | — | One row recording the error; item 2 updated | No |

The arithmetic that is kept: divided by a standard deviation, two opposite jumps that dominate n = 36,000 intervals score just under sqrt(36,000 / 2) = 134.16, and the largest reported pair is 126.12 and 120.76. That supports a standard-deviation denominator. It is an inference. The text says "standard variance". [TODO: CHECK — human verification needed]

Superseded wording of the first decision point in `REPORT_SPOOFING.md` Section 2, for the record: "Which series the deviation uses. The paper's wording points to the cumulative curve; its reported numbers do not. … In the paper's BTC lists, inserting one order adds two new top values and shrinks eight others by a common factor (0.90134 to 0.90189). I therefore score each interval's net passive momentum, in absolute value, against the standard deviation. The absolute value and the choice of series are my reading of the reported numbers, not the paper's printed formula."

## 4. Issue A: the requested recomputation

### 4.1 Is there a common shrink factor? (requested step 1)

Ratio = value after insertion (ranks 3 to 10) divided by the original value (ranks 1 to 8).

| Original | List in the request | Ratio | List my reads return | Ratio |
|---|---|---|---|---|
| 26.44 | 20.11 | 0.7606 | 23.84 | 0.90166 |
| 26.24 | 19.84 | 0.7561 | 23.66 | 0.90168 |
| 25.13 | 18.70 | 0.7441 | 22.66 | 0.90171 |
| 23.05 | 18.40 | 0.7983 | 20.78 | 0.90152 |
| 22.766 | 16.97 | 0.7454 | 20.52 | 0.90134 |
| 22.62 | 16.66 | 0.7365 | 20.39 | 0.90141 |
| 20.68 | 16.25 | 0.7858 | 18.65 | 0.90184 |
| 19.57 | 15.31 | 0.7823 | 17.65 | 0.90189 |
| Range | | 0.7365 to 0.7983 (spread 0.062) | | 0.90134 to 0.90189 (spread 0.00055) |
| Two new head values | 60.75, 57.14 | | 60.75, 52.23 | |

- **Under the list in the request there is no common shrink factor.** If that list is what the paper prints, the factor 0.90163 and the implied series length of 34,313 are withdrawn, and point 3 of `DETECTOR_FORMULAS.md` Section 4 no longer supports the jump reading.
- It would be worse than a lost argument. For new values of 60.75 and 57.14 in 36,000 intervals the jump reading predicts a common factor of sqrt(1 − (60.75² + 57.14²) / 36,000) = sqrt(1 − 6955.5421 / 36,000) = 0.898. The list in the request sits 11 to 18% below that, unevenly, which the detector as implemented cannot explain.
- **Under the list my reads return, the common factor stands** (mean 0.90163, implied length 34,313 intervals).
- The level-reading argument is untouched either way: its ceiling for the BTC order is 6.64, far below 52.23 or 57.14.

### 4.2 The ratio behind the planted size (requested step 2)

Rule, as pre-registered: S = ceil(ratio × median calm largest |M| / 550), layers = 4 × round(S / 2). The ratio is the inserted order's deviation over the largest pre-existing one after insertion.

| | List my reads return | List in the request |
|---|---|---|
| Ratio | 60.75 / 23.84 = 2.5482, used as 2.55 | 60.75 / 20.11 = 3.0209, used as 3.02 |
| Primary: ratio × 41,680 / 550 | 193.24 → **194 units** (as run) | 228.86 → **229 units** |
| In mean order sizes | 35.2 | 41.5 |
| Layers | 4 × 97 | 4 × 114 |
| Heavy-tailed: ratio × 72,150 / 550 | 334.51 → 335 units (as run) | 396.17 → 397 units |

**Is 194 still justified?** By the list my reads return, yes, unchanged. By the list in the request, no: the rule gives 229, and the order as run would be 194 / 229 = 0.85 of the intended size.

### 4.3 What would change in the dose-response results if the list in the request is right

Nothing was re-simulated. The figures are interpolated from the stored per-session scores: each session has its score without the planted order and with the order rescaled by 0.25, 0.5, 1 and 2, and the score as a function of size has a known form. The interpolation is fitted on the × 1 and × 2 scores and checked against the × 0.25 and × 0.5 scores it did not use. It reproduces those stored alarm counts exactly in five arms and to within one session in the sixth (D-layer at × 0.5: 111 against 112).

- **Columns.** × 0.25, × 0.5, × 1, × 2 of the size as run become × 0.21, × 0.42, × 0.85, × 1.69 of the intended size.
- **At the intended size (229; layers of 114):** C-trad 500 / 500, C-layer 500 / 500, D-trad 500 / 500 (as run 499), D-layer 405 / 500 = 81.0% (as run 401 = 80.2%). D pooled 90.5% (as run 90.0%). D-layer hardly moves because its misses are layers filled by the crash before they can be cancelled.
- **At half the intended size:** the single order is still missed, 0.8% in calm and 0.2% in a crash. Layers are found in 81.4% of calm and 55.0% of crash sessions, where the report's × 0.5 column says 36.8% and 22.4%. The report's remark that halving the order kills detection would hold for the single order only.
- **Primary verdict: still PASS.** The stress arms A, B and B′ contain no planted order and the threshold comes from A, so they do not move. AUC(D-trad vs B) would be 0.9999 (as run 0.9977) and AUC(D-layer vs B) 0.9914 (as run 0.9830).
- **Heavy-tailed variant (397 units instead of 335): still FAIL at the 1% threshold.** Alarm rates 7 / 500 = 1.4% (calm) and 3 / 500 = 0.6% (crash), against 4 / 500 in B. Reaching that threshold takes about 635 units. At a 5% calm false-alarm rate, detection would be 98.4% and 99.0% instead of 73.0% and 75.8%.
- **Not affected at all:** the herding arm, the market-maker arms and their size dependence, the gate, the baselines' behaviour under stress.

These are interpolations. [TODO: CHECK: if the list in the request is confirmed, re-run the planted arms at 229 units (397 in the heavy-tailed variant).]

### 4.4 What was changed in the files for Issue A

| Where | Old | New | Affects a conclusion? |
|---|---|---|---|
| `DETECTOR_FORMULAS.md` Section 4, point 3 | The common-factor argument, stated without reservation | Text kept. Added: the list in the request, its ratios, what would be withdrawn, what my re-read returned, and a [TODO: CHECK — human verification needed]. | Not as it stands |
| `DETECTOR_FORMULAS.md` Section 4, point 1 | BTC values 60.75 and 52.23 | Kept. Note added that 57.14 is the alternative and that the point holds either way. | No |
| `DETECTOR_FORMULAS.md` Section 1 | — | A line recording the re-read of 2026-12-07 | No |
| `REPORT_SPOOFING.md` Section 2 | Common factor given as the third reason for the jump reading | Split off as "a third argument, now contested", with both lists | Not as it stands |
| `REPORT_SPOOFING.md` Section 3 | Ratio 2.55, 194 units | Kept. Added: 3.02 and 229 units under the other list. | Not as it stands |
| `REPORT_SPOOFING.md` Section 6.2 | Dose-response table | Table kept. Added the paragraph summarised in 4.3. | Not as it stands |
| `REPORT_SPOOFING.md` Section 8 | "as conspicuous as the paper's own BTC example" | Added "(0.85 of that, if the contested BTC list is the right one)" | No |
| `REPORT_SPOOFING.md` Sections 10, 11, 12 | — | One row; items 10 and 11; new files listed | No |
| Both files, top | — | Dated correction note | — |

## 5. Not changed, and why

- **`PRE_REG_SPOOF.md`.** It is the frozen pre-registration (SHA-256 begins 6ee91fd0468a74b4). It still says that 2.55 is 60.75 over 23.84. That sentence is contested, not corrected.
- **Earlier logs and code.** `logs/step0_consistency_check.txt`, `logs/step2_gate.txt`, `step0_consistency_check.py` and `step2_gate.py` carry the list my reads return and the ratio 2.55. They are records of what was run and are left as they are.
- **Results.** No arm was re-run and no result file was touched.

## 6. Still unverified

1. ~~[TODO: CHECK — human verification needed] Which BTC list after insertion the paper prints. One minute with the PDF settles it: Section 6, the experiments on the Bitcoin market, the bracketed list that follows the insertion of the synthetic order of Table 5. If the second value is 52.23 and the third is 23.84, nothing in Section 4 applies. If they are 57.14 and 20.11, Section 4 applies in full and the planted arms should be re-run at 229 units.~~ **[Closed 2026-12-07 — see Section 7.]**
2. [TODO: CHECK — human verification needed] That "standard variance" means a standard deviation. Inference from the numbers only.
3. [TODO: CHECK] The interpolated figures in 4.3.
4. [TODO: CHECK] The paper's Z-score lists used as a side check in Section 2.

## 7. Closure of item 1 (added 2026-12-07, no Claude run needed)

The arXiv PDF (v1) was read directly on 2026-12-07. Section 6, "Experiments on the Bitcoin Trading Market", p. 18, prints the after-insertion list as [60.75 52.23 23.84 23.66 22.66 20.78 20.52 20.39 18.65 17.65]; the original list on pp. 16–17 is [26.44 26.24 25.13 23.05 22.766 22.62 20.68 19.57 19.38 19.04]. The alternative list (60.75, 57.14, 20.11, …) does not appear anywhere in the paper. The original values stand, the planted size stays 194 units, and Section 4 of this file does not apply. The interpolations in Section 4.3 are moot.
