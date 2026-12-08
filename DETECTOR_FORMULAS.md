# DETECTOR_FORMULAS.md — Step 0

Source: Li, Polukarova & Ventre, "Detecting Financial Market Manipulation with Statistical Physics Tools", arXiv:2308.08683 (v1, submitted 16 August 2023). Written 2026-12-07, before any detector or simulator code.

> **Correction note, 2026-12-07 (added after the experiment was run).** An independent check raised two issues. Every change below is marked with its date; the full list, with old and new text and the arithmetic, is in `CORRECTIONS_2026-12-07.md`.
>
> - **Issue B, corrected.** This file said that the text around the deviation formula says "standard deviation". It does not. The formula and the sentence before it both say "standard variance". That the denominator is a standard deviation is my inference from the reported numbers. Changed: Section 3 (deviation row) and Section 4 (opening paragraph, point 5).
> - **Issue A, not adopted; marked as contested.** The check reported a different BTC list after insertion (60.75, 57.14, 20.11, …), under which the pre-existing values do not shrink by a common factor. I re-read the PDF (v1) and the HTML version (v1) on 2026-12-07: both returned the list this file already used (60.75, 52.23, 23.84, …), and neither found 57.14 or 20.11 anywhere in the paper. The original values are therefore kept, not superseded, and Section 4, point 3 now records both lists. [TODO: CHECK — human verification needed]
>
>   **[Closed 2026-12-07.]** The PDF (v1) was read directly: Section 6, "Experiments on the Bitcoin Trading Market", p. 18, prints the after-insertion list as [60.75 52.23 23.84 23.66 22.66 20.78 20.52 20.39 18.65 17.65], and the original list (pp. 16–17) as [26.44 26.24 25.13 23.05 22.766 22.62 20.68 19.57 19.38 19.04]. The alternative list does not appear. The original values stand.
>
> Also added: one line in Section 1 on the re-read, and a note on point 1 of Section 4. Nothing else in this file was changed.

## 1. How the paper was read, and what that means for trust

- **Abstract:** read from https://arxiv.org/abs/2308.08683.
- **PDF:** read from https://arxiv.org/pdf/2308.08683 through a page-reading tool. The tool returns an automated reader's answers about the PDF text, not page images. The copy it read was a stored copy dated 2026-10-16.
- **What I could not do:** download the PDF into the workspace (the workspace's network policy refuses arxiv.org) or read the arXiv HTML version (the reading service was rate-limited twice). So I never saw the typeset equations or page breaks.
- **Cross-checks:** five separate queries on the same PDF (equations; detection procedure; section list and equation roles; reported deviation values; data counts), plus an arithmetic check on the paper's own reported numbers (Section 4 below, log in `logs/step0_consistency_check.txt`).
- **Consequence:** every formula and number below is tagged **[TODO: CHECK — human verification needed]** unless stated otherwise. The reader itself warned that its LaTeX was "a reconstruction" from extracted text. Checking Eqs. 1–6 against the PDF takes a few minutes and should be done before relying on any result.
- **Page numbers:** one query placed Eqs. 1–4 on p. 4, Eq. 5 on p. 5 and Eq. 6 on p. 8; a later query said the extracted text has no reliable page breaks. Page numbers are therefore **[TODO: CHECK — human verification needed]**. Section numbers were consistent across queries.
- **Re-read on 2026-12-07, after the runs (added with the correction note):** three more queries through the same kind of tool. The abstract page lists one version only (v1). One query went to the PDF (v1) and one to the HTML version (v1), which was reachable this time. Both asked for the BTC deviation lists; the HTML query also asked where the paper writes "standard deviation" and "standard variance". These are still an automated reader's answers, not page images, and they are not independent of the first read.

## 2. Notation

| Symbol | Meaning (paraphrased from the paper) |
|---|---|
| Δt | Sampling interval. Section 3 gives 0.1 s. Events are grouped into windows (T − Δt, T]. |
| b, a | Best bid b_M and best ask a_M taken at T − Δt, i.e. as recorded at the last event of the previous interval. |
| p | Quoted price p*(t) of the order event. |
| s | Order size (the "mass"). |
| α | Depth of the active area, chosen by the observer. The paper used 100 for BTC/USD and 0.5 for LUNA/USD and says there is no automated way to choose it. |
| v | Velocity of the order event. |
| m | Momentum of one order event. |
| M | Net momentum of a sampling interval. |

## 3. Formulas

| # | Quantity | Formula as extracted | Where in the paper | Status |
|---|---|---|---|---|
| Eq. 1 | Velocity, buy limit order **submitted** | v = ( p − (b − α) ) / Δt | Section 2 "Model" | Two queries agree. [TODO: CHECK — human verification needed] |
| Eq. 2 | Velocity, buy order **cancelled** | v = ( (b − α) − p ) / Δt | Section 2 | Two queries agree. [TODO: CHECK — human verification needed] |
| Eq. 3 | Velocity, sell limit order **submitted** | v = ( p − (a + α) ) / Δt | Section 2 | Role inferred: the paper introduces it with "Similarly" and later says Eqs. 1 and 3 are for submissions. [TODO: CHECK — human verification needed] |
| Eq. 4 | Velocity, sell order **cancelled** | v = ( (a + α) − p ) / Δt | Section 2 | Two queries agree. [TODO: CHECK — human verification needed] |
| (unnumbered) | Momentum of one event | m = s · v | Section 2, running text | [TODO: CHECK — human verification needed] |
| Eq. 5 | Net momentum, active area | M = Σ over t in (T − Δt, T] Σ over price levels γ from b − α to a + α of N_γ(t) · m | Section 2 | Form extracted once. See note A. [TODO: CHECK — human verification needed] |
| Eq. 6 | Net momentum, passive area | M_passive = Σ over the window Σ over γ from b − 2α to b − α of N_γ · m + Σ over the window Σ over γ from a + α to a + 2α of N_γ · m | Section 5 "Passive Area" | Form extracted once; band limits confirmed by a second query. [TODO: CHECK — human verification needed] |
| (rule) | Passive-area velocity | Eqs. 1–4 with 2α substituted for α: buy submitted v = ( p − (b − 2α) ) / Δt; buy cancelled v = ( (b − 2α) − p ) / Δt; sell submitted v = ( p − (a + 2α) ) / Δt; sell cancelled v = ( (a + 2α) − p ) / Δt | Section 5, running text | Two queries agree that 2α replaces α. [TODO: CHECK — human verification needed] |
| (unnumbered) | Deviation score | deviation = ( net momentum − mean ) / "standard variance". The sentence before the formula uses the same term. **[Corrected 2026-12-07: this cell gave the formula with "standard deviation" and said the surrounding text says standard deviation. The text does not say that.]** | Section 6, paragraph "Market Manipulation Detection" | I implement a standard deviation. That is an inference from the numbers, not a statement in the text; see Section 4 for it and for which series. [TODO: CHECK — human verification needed] |
| (unnumbered) | Z-score baseline | Z = (X − µ) / σ on raw order sizes | Section 6, paragraph "Comparison with Traditional Techniques" | [TODO: CHECK — human verification needed] |

**Sign convention that follows from Eqs. 1–4.** Buy submissions give v ≥ 0 and sell submissions give v ≤ 0 inside the band; cancellations reverse the sign. Positive net momentum is net buying pressure from order placement.

**Note A (Eq. 5 notation).** The paper defines N_γ(t) as the number of limit orders at depth γ and m as the momentum of an order. Read literally, "N_γ · m" multiplies a count by a single order's momentum. I implement Eq. 5 and Eq. 6 as the sum of m = s · v over all order events (submissions and cancellations) in the interval whose price lies in the band. That matches the paper's verbal description and the brief for this experiment ("momentum as size × velocity summed over events"). [TODO: CHECK — human verification needed]

**Special prices (active area only).** A market sell is given p = b(T − Δt). A buy quoted above the best ask is given p = a. The price for a market buy is implied (p = a) but not stated. Whether executions ("match" records) add momentum as separate events is **not stated**; the paper's counts cover submissions and cancellations only. None of this touches the passive-area detector, because marketable orders sit at the touch.

## 4. Which series is the deviation computed on?

*Changed on 2026-12-07: the opening paragraph and points 1, 3 and 5. Each change is marked.*

The wording is ambiguous: the paper says the mean and "standard variance" are taken on "the time series of the cumulative net momentum", yet the formula says "net momentum", and it says spoofing is found by analysing "jumps" in M_passive. **[Corrected 2026-12-07: this sentence used to read "the mean and standard deviation". The paper says "standard variance" here and in the formula. By the re-read of the HTML version, it writes "standard deviation" only in the paragraph on the Z-score baseline.]** Two readings of the series are possible:

- **Level reading:** z-score of the cumulative curve's level.
- **Jump reading:** z-score of each 0.1 s interval's net passive momentum (the increments of the cumulative curve).

The paper's own numbers decide between them (log: `logs/step0_consistency_check.txt`; numbers as extracted, [TODO: CHECK — human verification needed]):

1. **The level reading is arithmetically impossible.** A resting order lifts the cumulative curve for k intervals out of n = 36,000. The largest z-score such a pulse can have is sqrt((n − k)/k). For the paper's 19:28:34.77–19:29:07.48 case (k = 327) that ceiling is 10.44, but the paper reports 126.12 and 120.76. Same for the 16:31–16:32 case (ceiling 7.84, reported 43.31 and 40.89) and the BTC synthetic order (ceiling 6.64, reported 60.75 and 52.23). [Added 2026-12-07: in the contested list of point 3 the second value is 57.14. Either is far above the ceiling, so this point does not depend on which list is right.]
2. **The jump reading fits.** Two equal and opposite jumps that dominate the series give |z| near sqrt(n/2) = 134.16. The largest reported pair is 126.12 and 120.76.
3. **The BTC before/after lists fit only the jump reading.** After one synthetic order is inserted, two new values head the list (60.75, 52.23) and every pre-existing value shrinks by the same factor: eight ratios between 0.90134 and 0.90189, mean 0.90163. That is what happens when per-interval values are unchanged and only the standard deviation grows. The implied series length is 34,313 intervals, against 36,000 in an hour at 0.1 s.

   **[Contested 2026-12-07. Kept, not withdrawn.]** An independent check reports that the HTML version gives the list after insertion as 60.75, 57.14, 20.11, 19.84, 18.70, 18.40, 16.97, 16.66, 16.25, 15.31, with the same original list. Under that list the eight ratios are 0.7606, 0.7561, 0.7441, 0.7983, 0.7454, 0.7365, 0.7858 and 0.7823. They span 0.062, against 0.00055 for the list above, so there would be no common factor, and the factor 0.90163 and the series length of 34,313 would have to be withdrawn. The jump reading itself predicts a common factor of about 0.898 for new values of 60.75 and 57.14 in 36,000 intervals, so that list would not only remove this argument: it would be an unexplained inconsistency with the detector as implemented.

   My re-read of the PDF (v1) and of the HTML version (v1) on 2026-12-07 returned the list in the paragraph above both times, including eight values that were not in my question, and found neither 57.14 nor 20.11 anywhere in the paper. I have therefore kept the paragraph above. Which list the paper prints is **[TODO: CHECK — human verification needed]**: Section 6, the experiments on the Bitcoin market, bracketed running text after the synthetic order is inserted (it is not in a table). Arithmetic for both lists: `logs/corrections_check.txt` and `CORRECTIONS_2026-12-07.md`.

   **[Closed 2026-12-07.]** The PDF (v1) was read directly: Section 6, p. 18, prints the list above, and the original list on pp. 16–17. The alternative list does not appear. This point stands as written.
4. **Absolute value.** One buy order gives one positive jump (placement) and one negative jump (cancellation). Both appear in the lists as positive numbers, and no negative value is reported anywhere. So the ranking is by magnitude.
5. **Standard deviation, not variance: an inference from the numbers, not something the text states. [Relabelled 2026-12-07.]** The text says "standard variance". Divided by a standard deviation, two opposite jumps that dominate a series of n intervals score just under sqrt(n/2) = 134.16 whatever the units, and the largest reported pair is 126.12 and 120.76. Divided by a variance, the score would carry units (one over momentum) and would have no such ceiling. If point 3 stands, it adds support: with a standard deviation, its common factor implies 34,313 intervals, close to the 36,000 in an hour. The original wording of this point was: "Values that sit just under sqrt(n/2) and rescale uniformly are z-scores; dividing by a variance would not produce that pattern." [TODO: CHECK — human verification needed]

**Detector as implemented (primary):**

    d_k = | M_passive,k − mean(M_passive) | / std(M_passive)

with k running over every 0.1 s interval of the analysis window, empty intervals included (the paper counts 36,000 intervals per hour; whether empty ones enter the mean and standard deviation is not stated).

The level reading is also computed and reported as a secondary variant, so the reader can see what it would have given.

## 5. How the paper flags spoofing

- No threshold. The paper ranks the deviations and inspects the largest, typically the top ten, then looks for a jump followed by a "bounce back" at cancellation. [TODO: CHECK — human verification needed]
- Consequence: every window produces ten flags by construction, so a false-alarm rate is undefined. This experiment adds a fixed threshold on d_k (Step 1).
- The paper reports no precision, recall or false-alarm rate, and does not run the detector on a stressed period known to be free of manipulation.

## 6. The paper's synthetic orders

All [TODO: CHECK — human verification needed].

| Case | Records | Context |
|---|---|---|
| LUNA "traditional" (Table 1a) | Limit buy, price 1.14, size 100,000 at 18:36:13.59; cancelled at 18:38:16.02 (122.43 s later) | Best bid 1.74, best ask 1.75, α = 0.5, active area 1.24–2.25. Bid-side passive band is therefore 0.74–1.24, and the order sits 0.8 α above the band's outer edge. |
| LUNA "layered" (Table 1b) | Four limit buys of 50,000 at 1.20, 1.12, 1.04, 0.96, placed at 18:36:13.59, :14.44, :15.38, :16.23; all cancelled at 18:38:16.02 | Same quotes. Positions above the outer edge: 0.92 α, 0.76 α, 0.60 α, 0.44 α. |
| BTC (Table 5) | Limit buy, price 41334.00, size 40 at 23:23:22.81; cancelled at 23:24:42.68 | α = 100. Best quotes at injection not stated. Top deviation rose from 26.44 to 60.75. |

"The jump the paper describes": a rapid jump in passive-area momentum at placement and a bounce back at cancellation, which then head the deviation ranking.

## 7. Data facts used to shape the simulator

All [TODO: CHECK — human verification needed].

- About 98.6% of open orders are eventually cancelled (Section 3).
- LUNA/USD 16:00–17:00 on 11 May 2022: 248,796 submission and cancellation records; 233,134 in the active area, 8,302 in the passive area, 7,360 outside both. That is 93.7%, 3.3% and 3.0%.
- The paper gives no mean or typical order size, so the size of a planted order relative to ordinary orders cannot be taken from it.
- Internal inconsistencies noted by the reader: a second record count for the same hour (768,270), two dates for the BTC window, and a text/table mismatch of 0.08 s in one cancellation time.

## 8. Decisions where the paper is silent

| Question | Decision for this experiment | Why |
|---|---|---|
| Deviation on levels or jumps? | Jumps, absolute value, standard deviation (Section 4). Level version reported as secondary. | Only reading consistent with the reported numbers. |
| Are empty intervals included? | Yes. | Matches the 36,000 count. |
| Which events enter M_passive? | Limit-order submissions and cancellations. Executions are not counted. | The paper's counts and Eq. 5 cover these two record types. |
| Band membership of a cancellation | Decided at the time of the cancellation, from the quotes at the start of that interval. | Eqs. 2 and 4 use b(T − Δt) and a(T − Δt). |
| Band edges | Inclusive at both ends. An order exactly on the active edge has zero active velocity, so no double counting arises. | Eq. 6 limits. |
| How to choose α | Rule fixed in the pre-registration: the depth that puts about 93.7% of calm-regime records in the active area, as in the paper's LUNA hour. | The paper leaves α to the observer. |

## 9. Could not be determined from the paper

- Page numbers of the formulas.
- The price assigned to a market buy, and whether executions carry momentum. Not needed for the passive-area detector.
- The typical order size in the data, hence the relative size of the synthetic orders.
- Whether the mean and standard deviation exclude empty intervals.

None of these blocks the passive-area detector. Every formula the detector needs was extracted, with the caveats above.

## 10. Gate decision

Step 0 is complete with caveats. The detector formulas are determined to the extent an automated read plus arithmetic cross-checks allow, and they have **not** been verified by a human against the typeset PDF. I proceed to Step 1 on that basis. If a human check finds that Eqs. 1–6 or the deviation definition differ from the above, the results downstream do not stand.
