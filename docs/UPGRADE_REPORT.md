# Mystaria Combat Lab warrior upgrade — November 19, 2026

**A reusable full-encounter engine is implemented and tested locally.** It computes
actual turn-by-turn victory, draw, timeout and unresolved outcomes, rather than calling
individual successful attack rolls victories. The original attack comparison is preserved.

**Canonical weapon-duel win rates remain blocked by an unresolved canon rule:** the final
Slashing/Blunt/Piercing injury adjustment. Full duel results are explicitly conditional
experiments using declared policies; they are not finalized Mystaria balance findings.
The engine can report unresolved instead of using the diagnostic pre-form injury policy.

## Implementation

- Reusable combatant state, effective attributes and supplied/derived progression;
  wounds, five-stage Hero/Legend Shimmer Guard, Pressure, action availability, positions,
  defensive preparations, shield condition, finite Leywell MP and Fire magnitude.
- Two-action turns; Full, Quick, Power and Double Strike; Half/Full Parry and Dash;
  ordinary movement under declared cost/allowance; exact latest Naked-d20 pilot categories.
- 31 approved primary weapon F profiles, three supported weapon materials and five
  workmanship ranks. Supported armor AR ladders, five shield materials, three shield
  classes, condition loss, first-wound ceramic shatter and remaining-capacity overflow.
- Collinear discrete grid, five-foot tiles, five-tile starting benchmark, weapon reach,
  lunging and genuine movement-control checks when a declared Technique mapping exists.
- Seven deterministic baseline tactical styles, without access to future rolls.
- Independent enchantment modules for Berserker, Dash Edge, Mantis Blade and Burning Edge.
  Mixed/Full magical effects scale correctly. Blank/Mixed stat metadata can describe
  supplied effective sheets without inventing the unresolved attribute/slot economy.
- Streaming Monte Carlo aggregates, event-addressed reproducibility, side-pairing,
  common-random-number matchup comparisons, uncertainty estimates, exact length histograms,
  equipment/resource metrics, bounded optional combat traces and cancellation checkpoints.
- Versioned submission dispatch through the original four MCP tools and SQLite queue.
  An old-worker capability check prevents accidental submission to the prototype worker.

The complete approved/interpretive/experimental/missing-rule inventory is
[IMPLEMENTATION_INVENTORY.md](IMPLEMENTATION_INVENTORY.md).

## Validation

**53 automated tests passed**, including the original launcher/service tests plus new
mechanics, schema, numerical-boundary, deterministic golden-fixture, action legality,
Parry, shield, Fire, progression, resource, unsupported-rule and statistical tests.
Python compilation also passed. All ten canon snapshots match their GitHub blob hashes.

Final validation also exposed and fixed a first-start race: the launcher now waits when
a newly created SQLite file does not yet contain its schema, instead of failing startup.
A focused empty-database regression test covers that case. No launcher settings changed.

The launcher tests start/stop the real protected worker in disposable data and preserve
unrelated Python processes. Tunnel readiness is stubbed in those launcher tests; they
do not prove an authenticated restart of the normal desktop tunnel. No actual desktop
shortcut, tunnel profile, encrypted runtime key, old experiment or Battleboard was modified.

Original fixture, seed42, 20,000 trials:

| Result | Required | Verified locally and through live ChatGPT MCP |
|---|---:|---:|
| Full Attack hits | 12,948 | 12,948 |
| Quick Attack hits | 8,979 | 8,979 |
| Power Attack hits | 12,948 | 12,948 |

Digest: `be0f843ab4ea04fa116eafecc2d99c2442156e9fb2e1ee9bbfa47b8002442a0c`.
The saved original experiment was retrieved, and a fresh live run
`599ff3cb-4812-4cbd-91d5-3d6c2411591a` completed with the same digest.

Local MCP integration used the real newline-delimited adapter and a separate protected
Windows worker, with disposable data. It verified all four tool names, original inputs,
new duel submissions, monitoring, completion, deterministic repeats, cancellation without
partial results and persisted retrieval after restarting the adapter. Final seven-scenario
results were reproduced after the final engine changes.

**New duel submissions have not yet been verified through the live ChatGPT tunnel.**
The current chat exposes the cached legacy submission fields and the existing desktop
worker needs a restart. The local MCP end-to-end test is separate from that live connection.

## Million-encounter benchmark

Host CPU verified from Windows registry: **Intel Core i5-14600K**. Python **3.15.2**.
The protected CPU worker retains below-normal priority, one simulation thread, pacing,
the 4GiB target and Windows-enforced 6GiB worker commit ceiling. No GPU code was added.

| Measurement | Actual result |
|---|---:|
| Complete encounters | 1,000,000 |
| Independent side-paired seed clusters | 500,000 |
| Wall time including pacing | 365.82 seconds |
| Compute time | 164.55 seconds |
| Sustained throughput including pacing | 2,733.59 encounters/second |
| Compute throughput | 6,077.10 encounters/second |
| Worker peak private commit | 14.15 MiB |
| Worker peak working set | 23.73 MiB |
| Mean / median rounds | 3.224638 / 3 |
| Combatant A / B wins | 500,453 / 499,547 |
| A win rate | 50.0453% |
| A paired-cluster 95% interval | 49.9308%–50.1598% |
| Draws / timeouts / unresolved | 0 / 0 / 0 |

Fixture: supplied equal level10 effective sheets, QII Boughsteel arming swords, no armor,
aggressive policy, five-tile start, explicit zero-action five-tile movement,
`base_impact_test`, fixed initial initiative and paired remaining ties. This checks
symmetry and reproducibility under that diagnostic; it does not validate missing canon.

Across the symmetric fixture, the combatant acting first won **62.1873%**. The overall
side-paired rate is near50% because both receive equal starting opportunities; a naive
fixed-order comparison would hide a substantial initiative effect.

Raw benchmark: [validation-results.json](validation-results.json).
Its digest is `81439f1e8853706089d35c5e1d80e545dcbb372f6f2ceb99dd834bd5b9e8e6b5`.
Final build smoke/repetition results: [validation-final-smoke.json](validation-final-smoke.json).
The final seven-scenario suite took approximately8.64 seconds per14,000 encounters
(1,620 encounters/second with pacing), reflecting longer, equipment-heavy scenarios.
Throughput varies with tactics, encounter duration and machine load; a million long
stalemates takes much longer than this short symmetric fixture.

The measured profile in [profile-summary.txt](profile-summary.txt) identifies effective
attribute recomputation, turn/attack resolution and equipment/speed calculations as the
largest costs. SHA256 d20 generation is a smaller component. Aggregation uses bounded
histograms rather than retaining a million duel records. CPU execution is adequate;
there is no measured justification for GPU work. YouTube playback responsiveness was
not directly observed during validation.

## Final smoke scenarios

Each used seed42 and2,000 encounters, with all required experimental policies explicit.
These are correctness fixtures with deliberately different equipment/tactics, not
equal-development balance claims or enchantment recommendations.

| Scenario | A wins | B wins | Timeout/unresolved |
|---|---:|---:|---:|
| Enchanted sword vs shield | 150 | 1,850 | 0 / 0 |
| Sword vs heavy | 197 | 1,803 | 0 / 0 |
| Sword vs reach | 83 | 1,917 | 0 / 0 |
| Dual vs shield | 18 | 1,982 | 0 / 0 |
| Fire vs sword | 923 | 1,077 | 0 / 0 |
| Armored generalists | 45 | 1,955 | 0 / 0 |
| Mobile vs defensive | 39 | 1,961 | 0 / 0 |

The fixtures cover all seven baseline styles. Their shared-stat inputs are not verified
race/SP/economy-valid builds. No suggested coefficient or study result was approved as canon.

## Supported configurations and remaining decisions

One to2,000,000 encounters total, up to16 matchups, up to1,000 rounds each, bounded by
200,000,000 potential rounds. Side-swapped runs require even trial counts. The existing
32KiB MCP request bound, queue/storage caps and resource protections remain.

The essential remaining canon decisions are final form-specific injury resolution,
ordinary movement allowance/cost, Technique contest conversion and timing, initiative
refresh, full armor support/mobility profiles, slot/resource remapping and per-effect
activation logistics. Typed SR/MR and elemental timing must be resolved before testing
protected elemental matchups. Grapples, other Techniques, ranged combat, special material
powers, other enchantments and other elements are explicitly unsupported in this version.
No unapproved numerical formula was presented as canon.

## Files and Git status

Changes are committed **locally on `warrior-duel-engine`**. Use `git log -1 --oneline`
for the exact commit (also supplied in the final chat reply). Nothing was pushed; neither
GitHub `main` nor Mystaria canon was edited. The prior working build is retained at
`7e01742`. Pre-existing untracked `DesktopShortCutsBackup.cmd` and `stdout` were left alone.

Modified: `README.md`, `combat_lab/__init__.py`, `engine.py`, `launcher.py`, `mcp.py`, `store.py`,
`windows.py`, `worker.py`. The legacy engine change freezes its version metadata;
its sampler, calculations and digest are unchanged. Windows adds memory reporting only;
its worker resource-limit configuration is unchanged. The store adds a capability table
without replacing or migrating existing experiment rows.

Created: `.gitattributes`; `combat_lab/experiments.py`; `duel_rules.py`, `duel_equipment.py`,
`duel_schema.py`, `duel_random.py`, `duel_strategy.py`, `duel_enchantments.py`,
`duel_engine.py`, `duel_batch.py`; `combat_lab/effects/{__init__,berserker,dash_edge,
mantis_blade,burning_edge}.py`; `tests/duel_fixtures.py`, `tests/test_duel.py`;
`scripts/validate_duels.py`; two example JSON specifications; this report, schema/inventory
documentation, validation JSON and profile summary; ten exact canon snapshots and manifest.

## Required next action

Use the existing **Stop Mystaria Combat Lab**, then **Mystaria Combat Lab** shortcut
after any wanted running experiment finishes. Refresh/reconnect the **existing** ChatGPT
plugin and open a new chat so `submit_experiment` exposes `experiment_type` and
`configuration`. Exact sequence and cached-schema troubleshooting are in
[EXPERIMENTS.md](EXPERIMENTS.md). No new tunnel, plugin, API key or launcher is needed.

Then ask:

> Quill, run the warrior_duel_v1 smoke suite from the warrior-scenarios example,
> seed42, 2,000 encounters per matchup. Keep the experimental policies explicit and
> report wins, unresolved/timeouts, confidence intervals, ruleset and digest.

Once that succeeds through the refreshed live plugin, larger conditional comparisons
can be controlled entirely from ChatGPT. Fully canonical duel balance conclusions wait
for the missing author decisions listed above.
