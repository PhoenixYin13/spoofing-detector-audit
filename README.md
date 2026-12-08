# Does the Physics-Based Spoofing Detector Separate Manipulation from Panic?

A simulation audit of the statistical-physics spoofing detector of Li, Polukarova & Ventre (arXiv:2308.08683).

**Short answer: no — not in this simulator. The detector behaves as a size threshold on orders placed or cancelled in the passive band, and it cannot distinguish planted spoofing from herding crashes or legitimate market-maker quote withdrawal.**

This repository contains the full experiment: code, pre-registration, raw per-session results, logs, and the report. Everything is reproducible with pure Python + NumPy/pandas on a laptop.

## What we did

We reimplemented the detector from Li et al. (2023) and tested it in a continuous double-auction simulator with Cont–Bouchaud herding, four market makers, and planted spoof/layer orders.

- **8,500 sessions** across 8 pre-registered arms (plus 1,000 maker-size and 3,000 heavy-tailed sessions)
- **Pre-registered** (`PRE_REG_SPOOF.md`, written before any arm ran; SHA-256 fingerprints verified)
- **Threshold** set so calm sessions alarm at 1% by construction

## Results

| Arm | Alarm rate |
|---|---|
| A — calm (baseline) | 10/1,000 = 1.00% |
| B — herding crash, nobody manipulating | 4/500 = 0.80% |
| B′ — market makers pulling/re-posting quotes, calm | 0/500 = 0.00% |
| B′ — makers + crash | 4/500 = 0.80% |
| C — planted spoof/layer, calm | 500/500 = 100% |
| D — planted spoof/layer, inside a crash | 900/1,000 = 90.00% |

By the pre-registered rule this is a **PASS** — but the report itself argues the PASS is hollow:

1. **The herding arm could hardly fail.** Simulated crashes work through market orders and never touch the band the detector watches.
2. **Maker size decides the quote-withdrawal arm.** Makers quoting 10× mean order size instead of 5× give 12.4% crash-session alarms, 55 of 62 from the makers' own quotes.
3. **Detection is knife-edge.** Halving planted orders drops detection from 100% to 0.8% (single order) and 36.8% (layered).
4. **Heavy-tailed order sizes flip the verdict to FAIL.** Planted orders are flagged in only 1.6% / 0.6% of sessions.

### Arm E (added 2026-12-07): legitimate large orders in a crash

1–3 rebalancing agents per session placed resting buys of 100–200 units in the passive band near the crash and cancelled them 60–180 s later — legitimate orders, no manipulative intent. The detector alarmed in **47.4% of 500 sessions** (95% interval 33.6–62.0), against 0.80% for the crash alone and 90.0% for planted spoofing. A rebalancing order produced the session's top interval in 491 of 500 sessions. By the reading fixed in advance, this strengthens the conclusion: only size separates a legitimate large order from a planted spoof order in this simulator. It is a confirmation, not new evidence — a prediction written down before the run said 47.2%. Full details: `REPORT_SPOOFING_ADDENDUM_E.md`, pre-registered in `PRE_REG_ARM_E.md`.

## What this means — and does not mean

- It does **not** prove the detector fails on real data. This is a simulation audit; the simulator is not the market.
- It **does** show that the detector, as specified, is effectively a size threshold in the α–2α band, and that its published LUNA-crash evidence does not separate manipulation from panic.
- Regulators and researchers using this detector should not treat an alarm as evidence of manipulation without an independent check.

## Repository layout

| Path | Contents |
|---|---|
| `REPORT_SPOOFING.md` | Full report: methods, results, tests, limitations |
| `DETECTOR_FORMULAS.md` | Step-0 formula extraction from arXiv:2308.08683, with corrections |
| `PRE_REG_SPOOF.md` | Pre-registration (frozen before any arm ran) |
| `PRE_REG_ARM_E.md` | Pre-registration of arm E (legitimate large orders in a crash) |
| `REPORT_SPOOFING_ADDENDUM_E.md` | Arm E addendum: 47.4% alarm rate, prediction 47.2% |
| `CORRECTIONS_2026-12-07.md` | Post-delivery correction round (wording + BTC list dispute, resolved) |
| `detector.py`, `simulator.py`, `run_arm.py`, `analysis.py`, `config.py` | Experiment code |
| `calibration_primary.json`, `calibration_heavy.json` | Calibrated parameters |
| `results/` | Per-session CSVs for all arms + summary JSONs |
| `logs/` | 29 logs, including pre-registration fingerprints and gate checks |

## Reproduce

```bash
python step0_consistency_check.py   # formula checks
python step1_toy_test.py            # detector toy test
python step2_gate.py                # simulator gate (stylised facts)
python run_arm.py                   # run one arm (see PRE_REG_SPOOF.md for seeds)
python analysis.py                  # primary analysis
```

Pure standard library + NumPy/pandas. No paid data, no API keys, no GPU.

## Limitations (read before citing)

- Simulation only; no real order-book data was used.
- Detector formulas were verified against the arXiv HTML and PDF (v1); the deviation denominator ("standard variance" in the paper) is implemented as a standard deviation, which is an inference from the reported numbers, not something the text states.
- The BTC deviation list dispute raised during verification was settled by direct PDF read (Section 6, p. 18): the original values stand. **[Closed 2026-12-07.]**
- Baselines (order-size Z-score, cancel-to-trade ratio, book imbalance) were compared at their own 1% thresholds; the comparison favours the momentum detector by design and is not evidence about real data.
- Arm E sizes (100–200 units) are assumptions from the brief, not data; that half of the gap stays open.

## Citation

Li, Polukarova & Ventre (2023), *Detecting Financial Market Manipulation with Statistical Physics Tools*, arXiv:2308.08683 — the detector under audit.
Guéant, Lehalle & Fernandez-Tapia (2013), arXiv:1105.3115 — market-maker quoting rule used in the simulator.

## License

MIT
