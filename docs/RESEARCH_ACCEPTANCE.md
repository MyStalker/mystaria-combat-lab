# Upgrade 4.0 HP acceptance study

**Experimental. Connected Windows runtime verified November 24, 2026; no final numerical values adopted.**

The live study completed twice through ordinary ChatGPT: `8c4a8aab-e43b-4009-a997-8d02c1415795` and `4b2971cd-144e-4673-82b4-d7f391be25fa`, identical digest `27587c5915fc5ce05a1f0f05ce5ab5ab35df096e4e281916147d967696127cb9`. All ladders match the developmental report. The live plan used the server standard roster; the developmental plan supplied its equivalent explicit roster, so their complete-input digests differ.

Seed 42; 200 paired-seat encounters per matchup; 15 non-mirror pairs per level and candidate; 24,000 encounters total, repeated identically. The existing six archetype allocation shares use the new research builder and conventional equipment. Historical generator-3 percentages are not directly comparable.

Natural HP starts at 75. Purchased HP retains the existing level curve (10 at L1, 30 at L25, then 30) and cap of 150% of natural HP. Each configuration constructs fighters lawfully under its own caps. Full-price partially effective HP ranks are reported.

## Level 25

| Archetype | 4/END control | Flat 3.5 | Gentle | Moderate |
|---|---:|---:|---:|---:|
| Damage | 40.7% (+0.0 pp) | 35.8% (-4.9 pp) | 40.7% (+0.0 pp) | 40.7% (+0.0 pp) |
| Accuracy | 67.1% (+0.0 pp) | 70.1% (+3.0 pp) | 67.1% (+0.0 pp) | 67.1% (+0.0 pp) |
| Evasion | 42.6% (+0.0 pp) | 43.5% (+0.9 pp) | 42.6% (+0.0 pp) | 42.6% (+0.0 pp) |
| Health | 57.3% (+0.0 pp) | 53.1% (-4.2 pp) | 57.3% (+0.0 pp) | 57.3% (+0.0 pp) |
| Armor | 29.3% (+0.0 pp) | 34.5% (+5.2 pp) | 29.3% (+0.0 pp) | 29.3% (+0.0 pp) |
| Generalist | 63.0% (+0.0 pp) | 63.0% (+0.0 pp) | 63.0% (+0.0 pp) | 63.0% (+0.0 pp) |

Each entry averages the five opponent win rates. Each archetype has 1,000 encounters per candidate and level. Confidence intervals, counter matchups, draws, timeouts and durations are in `research-4-acceptance.json`. Shared random seeds are accounted for by averaging paired-seed results across opponents before estimating uncertainty.

## Level 100

| Archetype | 4/END control | Flat 3.5 | Gentle | Moderate |
|---|---:|---:|---:|---:|
| Damage | 28.7% (+0.0 pp) | 32.1% (+3.4 pp) | 32.1% (+3.4 pp) | 32.1% (+3.4 pp) |
| Accuracy | 49.4% (+0.0 pp) | 48.0% (-1.4 pp) | 48.0% (-1.4 pp) | 52.9% (+3.5 pp) |
| Evasion | 45.2% (+0.0 pp) | 48.5% (+3.3 pp) | 48.5% (+3.3 pp) | 48.5% (+3.3 pp) |
| Health | 64.7% (+0.0 pp) | 49.2% (-15.5 pp) | 49.2% (-15.5 pp) | 49.2% (-15.5 pp) |
| Armor | 51.1% (+0.0 pp) | 58.5% (+7.4 pp) | 58.5% (+7.4 pp) | 53.6% (+2.5 pp) |
| Generalist | 60.9% (+0.0 pp) | 63.7% (+2.8 pp) | 63.7% (+2.8 pp) | 63.7% (+2.8 pp) |

Each entry averages the five opponent win rates. Each archetype has 1,000 encounters per candidate and level. Confidence intervals, counter matchups, draws, timeouts and durations are in `research-4-acceptance.json`. Shared random seeds are accounted for by averaging paired-seed results across opponents before estimating uncertainty.

## Interpretation

This is an acceptance study, not a selection of final values. The candidates alter both natural HP and the proportional purchase allowance. Rebuilding may redirect TP when a cap is reached, so the experiment measures the complete lawful model rather than changing HP on frozen illegal purchases. Small differences require larger independent-seed studies. No candidate has been canonized.

Deflection is separately defined and tested as ordinary ruleset properties in `examples/research-4/deflection.json`: light/medium/heavy evasion bonuses 1/2/3 and mitigation retention 75%, 50%, 25%. These values are example candidates only. Actual MCP stdio protected-worker verification also defines Deflection without source edits.

Reproduce: `python scripts/research_acceptance_study.py`. The connected control checkpoint and job references are recorded in `research-4-connected-verification.json`.
