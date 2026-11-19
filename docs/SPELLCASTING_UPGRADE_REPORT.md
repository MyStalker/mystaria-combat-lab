# Mystaria Combat Lab — physical and magical engine upgrade

Implemented locally on `warrior-duel-engine`; nothing pushed to GitHub canon.

- Separate initiative commit: **723205a**.
- Spellcasting implementation: **bee0636b6666b1c11c551f5fc584bd9d1c263c5d**.
- Adapter version: **0.3.0**.
- Magic ruleset: **physical-magical-2026-11-19/magic-1/conditional**.
- Canon retrieved from observed latest main: **bb7d5b84027820f4a8b88dad16c73d88471b02da**.

This is a working **conditional encounter simulator**, not a claim that Mystaria
already has a complete approved numerical spell catalogue. It can test declared
1-MP Pyromancy/Wakecraft candidates against enchanted warriors and other casters.
It does not approve a coefficient or establish verified equal-development parity.

## Implemented systems

The original warrior encounter loop remains the lifecycle for both physical and
magical combat. Spell actions use its turns, positioning, wounds, Shimmer Guard,
Pressure, defenses, reach control, outcomes, seeded rolls and cancellation pulses.
Shared hooks provide typed resistance, magical mitigation and ceramic equipment
without replacing warrior attack resolution or the original attack model.

Ordinary Combat Speed now determines initiative, including DEX/4, armor, wounds
and equipment shortfall. Existing Hero/Legend and player priorities survive.
Temporary Dash is excluded even when an experiment chooses round-start refresh.
The refresh timing itself remains experimental. The change has its own commit.

Magic supports finite personal MP; nominal Channel Limit; one- and two-action
instant casts; one offensive action total; prepared defenses; resource exhaustion;
backup weapon switching; compatible finite medium pooling; all seven implement
tuning properties with nonzero Reach rejected; and independent equipment Power
from IR **26/30/35/40/48**. Efficiency changes actual expenditure, not nominal
channeling. Dual implements never combine Power/tuning for a single spell.

Fire and Water share accumulating, refreshing three-turn conditions. Fire preserves
the original Burning Edge behavior and its strict Burning threshold/cadence.
Spells and weapons can feed the same Fire pool without duplicate delivery. Water
erodes MR by **15% at >=1 SR** and **30% total at >=4 SR**, never physical AR,
and supplies no Fire-style half-SR Pressure. Independent elements coexist.

Full Light/Medium/Heavy Quality I–V Boughsteel, Adamantite, Glassweave and
Nullporcelain armor use approved tables. Ceramic physical breakage preserves
burden and removes shattered protection; energy spells do not shatter it.
Qualified ceramic shields use their separate magical Rating multipliers.
Both encounter paths retain the approved Candidate-A physical shield pilot.

Eight deterministic caster strategies cover aggression, defense, mobility,
conservation, status accumulation, anti-warrior spacing, spellblade decisions and
compatible counter-casting. All read current information. Strategies are baseline
policies, not proven optimal opponents.

## Canon boundaries and experimental assumptions

The full row-by-row classification, including superseded rules, is in
[SPELLCASTING_INVENTORY.md](SPELLCASTING_INVENTORY.md). Exact source bytes and Git
blobs are in `canon-magic/manifest.json`; original physical snapshots remain intact.

| Approved and implemented | Open dependency / declared test handling |
|---|---|
| IR ladder, squared independent equipment contribution, tuning and resource pooling | Complete INT² plus implement spell formula, attribute multiplier and actual nominal-1-MP attack profiles are experimental |
| Natural MP and migrated Channel Limit; shared channel and action ceilings | Ordinary mana-generating effective-sheet fixtures only; racial/external source exceptions rejected; fixed initial MP-capacity timing |
| Real flame/liquid-water prerequisites; finite reservoirs | Finite Level-I aliquots and strictly increasing declared reservoir capacity ladders; no invented cup/waterskin conversion or free replenishment |
| Wakecraft migrated Hydrokinesis range | Pyromancy reach fixture; no unsupported Longwake extension; no numerical Reach tuning |
| Approved Fire and Water status thresholds | Configurable positive-MR typed-SR equation; explicit tick boundary; Water locks its un-eroded SR snapshot until expiry, with fractional erosion and restoration |
| Prepared declaration, expiry and shared throughput; approved compatible seizure odds | Ward subtraction and deny-only seizure scheduling; no complete takeover, free spell or acquired medium |
| Ceramic magic shield interception and rating factors | Absorption subtracts magical Shield Defense; no magic wear under the declared test policy |
| No blanket bonus damage for energy | Direct spell injury against END²+MR² or status-only output is explicitly a test pipeline |
| General physical/elemental defense restrictions | Final physical form injury uses existing base_impact_test or halts unresolved |

Unsupported: higher-MP spell curves, charged or sustained spells, universal damage
interruption, offensive/defensive cantrip numbers, complete Pyromancy skill tree,
trained Wakecraft active techniques, area collateral, environmental fire damage,
spreading smoke/fire, medium gathering/recovery actions, cleansing action costs,
Trufula armor/shield fire hazards, other specialty armor powers/composites,
Lightning/Ice/Hex active mechanics, additional enchantment families and multiple
powered effects per weapon. Unsupported fields are rejected; a required missing
physical procedure yields an unresolved outcome rather than a substituted rule.

The 60/70/80% coefficients and .65 typed-MR weight remain hypotheses. Both complete
spell-damage/defense rules and legal race/SP/wealth/gear/resource parity must be
settled before treating any output as the requested definitive 50% benchmark.

## Validation

**135 automated tests passed** on the local Windows CPython 3.15 installation.
All original tests remain, with the warrior golden intentionally revised for
Combat Speed/provenance and the worker guard updated for the new capability.

Coverage includes initiative/ties/Dash exclusion, additive implement Power,
tuning budgets and real reservoir downgrades, MP/medium conservation, nominal
channel accounting, mixed actions, reserve expiry, one defense/one offense,
Fire cadence and shared sources, Water thresholds/recovery/feedback prevention,
magic shields, ceramic shatter, migrated range, tactical determinism, symmetry,
side-pairs, conservative confidence intervals and unsupported input rejection.

Protected-worker integration used the actual four MCP operations over the local
stdio adapter with isolated temporary data. It verified:

- Frozen 20,000-trial seed42 attack digest and counts.
- Seven warrior scenarios, **1,400 encounters**.
- Twelve magic/tactic/material scenarios, **2,400 encounters**, repeated exactly.
- Six coefficient configurations, **600 encounters**, as a dispatch smoke check.
- Sixteen progression/defense configurations, **320 encounters**, spanning levels
  1/25/50/100 and Quality I/II/IV/V.
- All four new experiment names dispatched successfully alongside older types.
- Running cancellation after **258** completed encounters; no partial result;
  next tiny queued job completed **0.421 seconds** after cancellation.
- Separate queued cancellation, invalid-rule rejection, and exact old/new result
  retrieval after restarting only the adapter.

The progression matrix deliberately reports **20 timeouts** for its level-1
Pyromancy-versus-Glassweave fixture. They are not draws or manufactured wins;
the declared diagnostic builds can fail to provide a viable wound route. The
other 15 cases produced decisive outcomes. These are not vetted campaign builds.

Primary magic win/delta intervals are distribution-free 95% Hoeffding bounds on
independent seed-cluster means; they respect paired encounters and do not become
zero-width certainty at 0% or 100% observed wins. Normal intervals remain marked
diagnostics. Per-comparison coverage is not a simultaneous balance guarantee.

The original attack digest remains:
`be0f843ab4ea04fa116eafecc2d99c2442156e9fb2e1ee9bbfa47b8002442a0c`.
Counts remain Full **12,948**, Quick **8,979**, Power **12,948**.
The magic scenario reproduction digest is:
`80ac51714f2fcd03f0a8f65b0b3ae2de3c37be044cb4678508041b03e9023fce`.

Detailed inputs, outcomes, metrics, hashes and timings are in
[magic-validation.json](magic-validation.json). These diagnostics did not select
a balanced coefficient or approve any experimental mechanic.

## Protected-worker performance

Seed42, **10,000 complete encounters per row**, side-paired, including existing
worker pacing. These are representative short diagnostic sheets; round counts
differ, so throughput differences are not a pure per-operation cost measurement.

| Encounter | Wall seconds | Encounters/second | Compute-only encounters/second | Mean rounds |
|---|---:|---:|---:|---:|
| Warrior vs warrior | 3.677 | 2,719 | 5,708 | 3.214 |
| Pyromancer vs warrior | 5.752 | 1,739 | 3,631 | 3.106 |
| Wakecrafter vs warrior | 6.307 | 1,585 | 3,314 | 3.752 |
| Symmetric Pyromancers | 4.653 | 2,149 | 4,471 | 2.715 |
| Spellblade vs warrior | 6.657 | 1,502 | 3,364 | 3.106 |

Warrior throughput is close to the prior approximately 2,734/sec reference.
Mage paths run about 36–45% fewer encounters/sec in these particular fixtures,
including extra resources/statuses/metrics and differing encounter lengths.
Peak worker private commit was **15,978,496 bytes (15.24 MiB)**; peak working set
was **26,677,248 bytes (25.44 MiB)**. No GPU was used or required.

The existing single below-normal-priority worker, wait-at-least-compute pacing,
4 GiB target, enforced 6 GiB Windows Job Object ceiling, low-memory pause,
queue limits and approximately 100ms compute cancellation checkpoints remain.
Interactive browsing/YouTube comfort was not directly observed during validation.

## Files and experiment configurations

New implementation modules: `elemental.py`, `spellcasting.py`, `magic_schema.py`,
`magic_equipment.py`, `magic_engine.py`, `magic_batch.py` under `combat_lab/`.
Existing physical engine hooks, batch dispatch, MCP, store capability checks,
worker heartbeat and adapter version were extended; launcher/tunnel/credential
code was not changed. Tests, examples, provenance snapshots and developer
validation scripts were added. A complete path list is in
[SPELLCASTING_CHANGED_FILES.txt](SPELLCASTING_CHANGED_FILES.txt).

Supported new types: `caster_duel_v1`, `caster_vs_warrior_v1`,
`elemental_coefficient_study_v1`, `spellcasting_resource_study_v1`. Existing
`warrior_duel_v1` and original attack comparison coexist. Each supports 1–16
declared matchups within original encounter/work limits; the bounded request
limit is now 256 KiB to fit complete magic fixtures. Attributes, progression,
equipment, defenses, MP, discipline, tactics, coefficients and starting distances
can vary per matchup. Unsupported skill benefits are not numerically invented.

Ready worker specifications:

- `examples/mage-symmetric.json`: 2,000 symmetric caster encounters.
- `examples/mage-pyromancer.json` and `mage-wakecrafter.json`: 2,000 encounters each.
- `examples/mage-coefficients.json`: six 60/70/80% conditional configurations.
- `examples/mage-scenarios.json`: twelve strategy, resource and equipment cases.
- `examples/mage-progression-and-defense.json`: sixteen declared progression cases.

## Live MCP compatibility and required next action

The **existing live ChatGPT plugin was reachable**. Historical experiment
`22d2ce17-b62a-4e8b-a97b-57e27647f385` returned its original digest and counts with
the worker online; evidence is in [live-mcp-preservation.json](live-mcp-preservation.json).
Its observed discovery still listed only attack and warrior types. New mage
dispatch was verified locally through the same adapter/worker architecture;
**a new mage run through the live tunnel has not yet been verified**.

Use the existing Stop shortcut after any wanted job finishes, then the existing
Start shortcut, and refresh/reconnect the **same** ChatGPT plugin. No new
integration or tunnel is required. Detailed steps and full configuration guidance
are in [MAGIC_EXPERIMENTS.md](MAGIC_EXPERIMENTS.md).

First live sequence: submit the symmetric caster fixture with seed42 and a fresh
UUID; repeat and compare digests; run the six-coefficient smoke configuration;
then run the tactic/resource scenarios and cancel a large caster job. Once those
pass, design verified matched development sheets and settle the remaining
experimental spell policies before conducting the full balance benchmark.

No canon, Fantasia Battleboard or Mystaria Local Test files were changed. Original
SQLite history, credential/profile files and desktop shortcuts were not modified.
The pre-existing untracked DesktopShortCutsBackup.cmd and stdout were preserved.
