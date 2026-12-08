# Paper outline — ICAIF workshop short paper (6–8 pages)

**Working title:** Does the Physics-Based Spoofing Detector Separate Manipulation from Panic? A Simulation Audit

**Target:** ICAIF workshop (short paper / poster). Backup: arXiv preprint + any finance-ML workshop accepting audit/critique papers.

## Page budget (8 pages max, double-column)

| Section | Pages | Content |
|---|---|---|
| Abstract | 0.5 | One paragraph: detector audited in simulation; PASS by pre-registered rule but hollow; effectively a size threshold; heavy tails flip it to FAIL |
| 1. Introduction | 1 | Li et al. (2023) claim: physics detector flagged spoofing in the LUNA crash. Question: does it separate manipulation from panic? Our answer: in simulation, no. Contributions: (i) first independent reimplementation + audit, (ii) pre-registered stress arms, (iii) honest negative result |
| 2. Detector | 1 | Eqs. 1–6 in one table; active vs passive band; deviation score; top-ten flagging. State the "standard variance" ambiguity plainly + our inference (std-dev denominator) and the PDF verification |
| 3. Simulator | 1 | Continuous double auction, 36,000 × 0.1 s intervals; background flow (lognormal sizes, 0.35/s cancels); Cont–Bouchaud herding (c = 0.5 calm / 0.98 crash); 4 makers, Guéant–Lehalle–Fernandez-Tapia rule, lot 28; planted orders (194 / 4×97, from the paper's 2.55 ratio). Gate: kurtosis 3.32, lag-1 autocorr −0.019, 98.6% cancels, 250k records/hour |
| 4. Pre-registered design | 0.5 | Arms A/B/B′/C/D, seeds, threshold from A at 1%, verdict rule (B/B′ ≤ 2% AND both D-vs-B AUCs ≥ 0.8), baselines at own 1% thresholds |
| 5. Results | 2 | Primary table (alarm rates + AUCs 0.9993/1.0000/0.9977/0.9830). Then the four caveats, each a short paragraph + one number: (i) herding arm weak by construction, (ii) maker lot 56 → 12.4%, (iii) dose response knife-edge, (iv) heavy tails → FAIL (1.6%/0.6%). Baselines paragraph (all FAIL/MIXED, comparison favours detector by design). **Arm E (added 2026-12-07):** legitimate large orders alarm in 47.4% of crash sessions (vs 0.80% crash alone, 90.0% planted); a rebalancing order heads the top-ten ranking in 491/500 sessions — one paragraph + one number, framed as confirmation, not new evidence (prediction was 47.2%) |
| 6. Discussion | 1 | What the PASS does and does not establish. Why a size threshold is the wrong shape for a manipulation detector. What a regulator should do instead (independent corroboration). What would change our mind (real LOB data test) |
| 7. Limitations | 0.5 | Simulation only; no real data; detector denominator is an inference; maker rule synchronised; single simulator |
| 8. Conclusion | 0.5 | One paragraph restating the honest negative result + repo link |
| References | — | Li et al. 2023; Guéant et al. 2013; Cont–Bouchaud; standard spoofing-detection literature (2–3 more) |

## Figures (2 max)

1. **Alarm-rate bar chart** — arms A/B/B′/C/D (+ heavy-tailed C/D in faded bars). The visual argument: B and B′ sit at baseline while D sits at 90%, but the heavy-tailed bars collapse.
2. **Dose-response curves** — alarm rate vs planted-size multiplier for C-trad/C-layer/D-trad/D-layer. The visual argument: the cliff between ×0.5 and ×1.

## What still needs doing before writing

1. ~~**Arm E (optional but valuable):** legitimate large orders in a crash — if it alarms >10%, the paper's claim strengthens a lot. Run Prompt 2 first if time allows.~~ **Done 2026-12-07: 47.4% (237/500), prediction was 47.2%. See `REPORT_SPOOFING_ADDENDUM_E.md`.**
2. **2–3 more references:** standard spoofing-detection literature to cite in Related Work — one search session.
3. **Anonymisation:** if the workshop is double-blind, remove author name/GitHub link from the submitted PDF and use "code after acceptance".
4. **LaTeX template:** use the workshop's official template; current report is Markdown, needs conversion.
