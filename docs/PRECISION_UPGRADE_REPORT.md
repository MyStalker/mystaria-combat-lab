# Precision Targeting Upgrade — Development Validation

**Status:** implemented on the precision review branch; not merged into main. The connected Lab is reachable, but its existing adapter rejects the new targeting fields. These balance results come from the real protected Windows worker through stdio MCP with disposable development state, not the connected live queue.

Engine **0.5.0**; ruleset **physical-magical-2026-11-19/elemental-2/conditional/targeting-1**; seed **42**. No Mystaria Codex files were edited. Spell Power, coefficients, 1 MP prices, raw elemental magnitude and resource limits are unchanged.

## Capabilities

Optional ordinary/precision targeting on schemas 1 and 2; explicit visible/accessibility/range/trajectory fixtures; exposed/structural/head-gap defenses; independent MR preservation; separately selected coverage-localized or whole-body armor MR; physical head-gap and Power Attack combinations; no physical bonus on spells; shields and ordinary overflow routing; per-location diagnostics and stale-worker rejection.

**Limit:** ongoing elemental pools retain whole-body typed SR. Policy A tests local direct impact; it does not establish a local Burning/Freeze model. Fixtures declare hypothetical openings and public effective-sheet knowledge. Equal allocation does not establish equal race, SP, wealth or equipment investment. The legacy Channel Limit formula is retained as an existing simulator assumption pending the separate Mastery migration.

## Primary controlled comparison

Level 25, Quality II implement, 1 MP Pyromancy against an unenchanted arming-sword warrior in Heavy Quality II Nullporcelain. Caster wears Light Quality II Boughsteel. Both have 49 in their principal offensive attribute and END, 25 in the other attributes, finite caster MP/medium 49, five-tile separation. Warrior ordinary targeting and Power Attack remain fixed in all four cases. No caster weapon fallback or free wards.

| Configuration | Encounters | Caster wins | Win rate | Conservative 95% interval | Mean rounds |
|---|---:|---:|---:|---:|---:|
| ordinary | 10,000 | 0 | 0.00% | 0.00–1.92% | 7.6600 |
| precision_policy_A | 10,000 | 158 | 1.58% | 0.00–3.50% | 7.6398 |
| precision_policy_B | 10,000 | 0 | 0.00% | 0.00–1.92% | 7.6600 |
| precision_no_opening | 10,000 | 0 | 0.00% | 0.00–1.92% | 7.6600 |

Intervals are distribution-free Hoeffding bounds on independent side-paired seed-cluster means (5,000 clusters per primary row). They are conservative and per comparison. Normal diagnostic intervals and paired differences are retained in PRECISION_VALIDATION.json. Zero observed wins does not prove zero underlying probability.

The direct-gap option improves observed wins but does not approach the 50% balance objective. Policy B correctly chooses ordinary targeting; the no-opening control reproduces ordinary wins and duration exactly.

| Caster configuration | Ordinary attempts | Gap attempts | Gap hits | Direct wounds | Elemental tick wounds | Mean MP / medium spent |
|---|---:|---:|---:|---:|---:|---:|
| ordinary | 76,600 | 0 | 0 | 0 | 738 | 7.6600 |
| precision_policy_A | 0 | 76,398 | 15,338 | 15,338 | 0 | 7.6398 |
| precision_policy_B | 76,600 | 0 | 0 | 0 | 738 | 7.6600 |
| precision_no_opening | 76,600 | 0 | 0 | 0 | 738 | 7.6600 |

Wounds here mean injury-stage advances. Later elemental wounds are not attributed to a fabricated body location. The warrior retains its actual Power Attack counts and self-Pressure; all totals are in the JSON report.

## Secondary diagnostics

Each row uses 1,000 encounters. Both sides gain precision in the treatment rows, so these differences do not isolate caster targeting alone. Enchantments are absent.

| Matchup | Caster win rate | Conservative 95% interval | Mean rounds |
|---|---:|---:|---:|
| nullporcelain_pyromancy_ordinary | 0.00% | 0.00–6.07% | 7.676 |
| nullporcelain_pyromancy_both_precision | 0.60% | 0.00–6.67% | 7.050 |
| nullporcelain_wakecraft_ordinary | 59.80% | 53.73–65.87% | 6.626 |
| nullporcelain_wakecraft_both_precision | 59.20% | 53.13–65.27% | 6.586 |
| glassweave_pyromancy_ordinary | 0.00% | 0.00–6.07% | 7.676 |
| glassweave_pyromancy_both_precision | 0.80% | 0.00–6.87% | 7.074 |
| glassweave_wakecraft_ordinary | 0.00% | 0.00–6.07% | 7.676 |
| glassweave_wakecraft_both_precision | 0.80% | 0.00–6.87% | 7.074 |
| boughsteel_pyromancy_ordinary | 88.80% | 82.73–94.87% | 5.068 |
| boughsteel_pyromancy_both_precision | 88.40% | 82.33–94.47% | 5.036 |
| boughsteel_wakecraft_ordinary | 0.00% | 0.00–6.07% | 7.676 |
| boughsteel_wakecraft_both_precision | 1.00% | 0.00–7.07% | 7.224 |
| L50_Q4_pyromancy_ordinary | 0.00% | 0.00–6.07% | 7.676 |
| L50_Q4_pyromancy_precision | 0.60% | 0.00–6.67% | 7.050 |
| L50_Q4_wakecraft_ordinary | 76.00% | 69.93–82.07% | 6.942 |
| L50_Q4_wakecraft_precision | 75.40% | 69.33–81.47% | 6.898 |
| L100_Q5_pyromancy_ordinary | 0.00% | 0.00–6.07% | 4.628 |
| L100_Q5_pyromancy_precision | 1.40% | 0.00–7.47% | 5.718 |
| L100_Q5_wakecraft_ordinary | 73.80% | 67.73–79.87% | 6.816 |
| L100_Q5_wakecraft_precision | 67.20% | 61.13–73.27% | 6.326 |

Nullporcelain has physical AR0 in the existing armor tables, which helps explain why physical Wakecraft behaves differently from Pyromancy. Treat these as conditional equipment/trajectory findings, not universal equal-development balance conclusions.

## Verification and deployment

228 automated tests pass (200 existing plus 28 new), including schema-1 weapon/magic support, geometry/visibility, MR separation, physical-versus-magical head bonuses, shields/overflow, Shatter qualification, Power Attack/self-PP, no extra offense, no future-roll reads and deterministic reproduction. All 23 top-level example files and exported MCP schema validate; both old caster examples complete through an isolated protected worker.

The protected suite completes 60,000 comparative encounters (40,000 primary and 20,000 secondary), plus reproduction smoke checks and the frozen 20,000-attempt seed-42 regression. All comparative outcomes are decisive, with zero unresolved/draw/timeout outcomes. Adapter restart persistence, exact submission retries and cancellation are verified in the JSON report. The final verification records a SHA-256 of the actual combat_lab source files, checked against the finished source. The existing elemental protected-worker regression also passes all eight smoke matchups and all twelve elemental example files; its historical report is preserved and the new output is PRECISION_ELEMENTAL_REGRESSION.json.

The connected existing elemental worker separately completed the Fire/Cleanse connection check: two encounters per control/treatment, seed 42, ruleset physical-magical-2026-11-19/elemental-2/conditional. Four Cleanse uses removed 7,000 total Fire magnitude for 1 MP and one action each. The intentional two-round fixture timed out by design; it is a connection/trace check, not a win-rate experiment.

Attempting the new primary configuration through the connected MCP is rejected before queueing because that adapter does not yet recognize targeting. Its launch succeeded; installation of the new code remains necessary. The development sandbox has a separate runtime directory, so it cannot safely substitute its launcher state for the connected installation. Existing live services, tunnel, credentials, settings and history were preserved.

This shared-engine change uses the major-code-review exception. It integrates the already-open elemental PR #1 with current main documentation on a separate precision branch. Main remains unchanged. Review approval is required before merging to main. The chosen precision build must be loaded by the existing installation on restart before repeating the primary comparison through the connected MCP. No automatic merge or service restart was performed.

Native Git networking is unavailable in this development session; publication uses the connected GitHub API and verifies the remote branch/tree. This does not establish that native Git networking works on the user installation.

## Next balance work

1. Select the intended armor-MR coverage interpretation; neither A nor B is canonized here.
2. Define a separately reviewed ongoing-status localization policy before claiming these tests settle Burning/Freeze through gaps.
3. Repeat connected primary and 10,000-per-row secondary comparisons after deployment; increase secondary samples before interpreting small differences.
4. Calibrate spell Power only after MR coverage, full development/equipment parity and the relevant accuracy/Channel assumptions are settled.

## Changed files

The precision implementation changes the engine, strict validators, worker capability guard, MCP schema, examples, tests and documentation. The complete review diff also includes the existing elemental PR dependency. Precision-specific paths are listed below.

- `AGENTS.md`
- `CHANGELOG.md`
- `README.md`
- `combat_lab/__init__.py`
- `combat_lab/duel_batch.py`
- `combat_lab/duel_engine.py`
- `combat_lab/duel_schema.py`
- `combat_lab/elemental_engine.py`
- `combat_lab/elemental_schema.py`
- `combat_lab/experiments.py`
- `combat_lab/magic_engine.py`
- `combat_lab/magic_schema.py`
- `combat_lab/mcp.py`
- `combat_lab/store.py`
- `combat_lab/targeting.py`
- `combat_lab/targeting_schema.py`
- `combat_lab/worker.py`
- `docs/CANON_BOUNDARY.md`
- `docs/PRECISION_TARGETING.md`
- `docs/PRECISION_UPGRADE_REPORT.md`
- `docs/PRECISION_VALIDATION.json`
- `docs/precision-canon-manifest.json`
- `examples/precision-materials-and-wakecraft.json`
- `examples/precision-progression.json`
- `examples/precision-pyromancer-nullporcelain.json`
- `schemas/README.md`
- `schemas/submit_experiment.schema.json`
- `schemas/targeting-v1.schema.json`
- `scripts/build_precision_examples.py`
- `scripts/validate_precision.py`
- `tests/test_targeting.py`
- `scripts/validate_elemental.py`
- `docs/PRECISION_ELEMENTAL_REGRESSION.json`
