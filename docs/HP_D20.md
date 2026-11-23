# HP/d20 Upgrade 1 — experimental physical foundation

**Historical version boundary:** This document specifies frozen schema 1 /
hp-d20-1. Upgrade 2, engine 0.9.0, uses schema 2 / hp-d20-2 with corrected
Both-stat damage, confirmed criticals and experimental Coordination; see
[HP_D20_2.md](HP_D20_2.md). Both versions remain executable.

Version 0.8.0 adds `hp_d20_attack_study_v1` and `hp_d20_duel_v1`, configuration
schema **1**, output schema **1**, ruleset and required worker capability
**hp-d20-1**. This is an approved experimental replacement foundation. The
operative wound engine and every legacy experiment type remain available.
There is no live deployment implied by this document or by publishing source.

## Authority and arithmetic

The independent Codex documentation approval commit is
[`b6a192a23d81562d1379d78c739b66f6beee4f15`](https://github.com/MyStalker/mystaria-codex/commit/b6a192a23d81562d1379d78c739b66f6beee4f15).
The exact eight reference blob IDs and previous Lab main are in
[hp-d20-canon-manifest.json](hp-d20-canon-manifest.json). The owning reference is
the November 22 Batch 1 section of `22_Combat_Endurance_and_Shimmer_Guard.md`.
Historical canon manifests and legacy engine provenance are unchanged.

- HP = `max(1,floor(50+4*END))`.
- Normal raw damage = `floor(A+WR)`. A is STR, DEX, max(STR,DEX), or
  0.65*(STR+DEX), according to the explicit mode.
- Fixed AP = `floor(floor(A_at_lowest_legal_baseline+WR)*rate)`, with
  Slashing 0, Blunt .25 and Piercing .50. Each mode has independent requirements,
  WR, form and AP. Either considers its lawful STR-only and DEX+support-STR
  branches; Both requires both gates. STR-only has no inferred DEX gate.
- Effective armor = `max(0,armor-AP)`; normal damage =
  `max(0,raw-effective_armor)`. A critical doubles this final damage.
  There is no chip damage or excess-AP damage bonus.
- Capacity = `floor(STR+END)`; equipped Weight = floor of the complete sum of
  declared weapon, armor and other equipped-item weights. Reject excess Weight.
- Existing effective-attribute minimum 1 applies, including negative inputs.
  Resolved attributes and that convention are returned explicitly. Decimal
  arithmetic preserves the supplied JSON numbers' decimal fractions through
  complete calculations. No intermediate contribution/racial rounding occurs.
- Attack = min(10,floor((STR+DEX/2)/20)) plus legal purchased ranks;
  Evasion substitutes END for STR. Purchased ranks are explicitly declared,
  0..10; attribute+ranks exceeding min(20,10+floor(level/10)) are rejected.
  Temporary Attack/Evasion modifiers are separate and may exceed the ceiling.
- A hit needs d20+Attack >= 10+Evasion; critical success margin >=10;
  critical failure <=-10. Natural 1/20 have no special rule.
  Equal bonuses give **55% total hits, including 5% critical successes**:
  noncritical hits alone are 50%.

Optional `temporary_modifiers` declares all three fields: `attack`, `evasion`,
and `raw_damage_bonus`. The latter is an explicit flat additive test fixture
before the final raw floor/zero clamp. It is not a Power Attack, Double Strike,
enchantment or other unapproved conversion. It never changes AP. Actual supplied
construction/WR/requirements changes recalculate profile AP; no legacy material
or Quality factor is imported.

## Input and fixture boundaries

Use the same four MCP operations. Send a fresh UUID, experiment_type, seed,
trials, and configuration. Configuration requires `schema_version: 1`,
`ruleset: "hp-d20-1"`, and `matchups`; optional `trace_trials` is 0..2.
The [ready-to-submit MCP payload](../examples/hp-d20-submit.json) already has
the correct nesting; use a fresh experiment_id for a new run. Other examples
contain worker specifications: move all fields except experiment_type/seed/trials
inside configuration and add experiment_id.

- [Minimal attack study](../examples/hp-d20-attack.json): 20 independent
  one-way attack sequences against a stationary target, without retaliation.
- [Minimal side-swapped duel](../examples/hp-d20-duel.json): 20 duels, 10
  independent side-paired seed clusters.
- [Explicit parameter comparisons](../examples/hp-d20-comparisons.json):
  WR, armor, AP forms, scaling categories and Attack/Evasion sensitivity.
  Every comparison is supplied explicitly; no catalogue or interpolation is inferred.
- [Complete strict worker JSON schema](../schemas/hp-d20-v1.schema.json);
  [transport/discovery schema](../schemas/submit_experiment.schema.json).

Each combatant declares a name, level, effective STR/DEX/END, purchased
Attack/Evasion ranks, armor rating/Weight, weapon name/construction label/Weight,
one to four explicit modes, and the selected attack_mode. Optional other items
contribute **Weight only**; their names grant no effects. Zero Weight must be
explicit, never inferred from a missing catalogue value. Only the selected mode
must be usable by the supplied wielder; other described modes expose their own
AP but cannot be silently selected. Unknown fields and mechanics are rejected.

All supplied WR values, weights and requirements are diagnostic construction
fixtures. They are not approvals of final equipment values. In particular,
the test warhammer STR11/WR77/Weight5 is not a converted catalogue item.
At STR136 its raw damage213, fixed AP22 and normal damage120 against armor115
give five normal landed hits to exhaust HP594.

The reference helper preserves neutral Untouched Serpentari STR17/DEX16/END17,
+1STR/+1END per gained level, and +1 all every fifth level. It assigns no SKILL
modifier and purchases no ranks. HP at L1/10/25/50/75/100 is
118/162/234/354/474/594, capacity34/56/92/152/212/272. Armor anchors exist only
at reference10/50/100, with light/medium/heavy values and weights
10/6,20/12,35/22; 40/20,75/35,110/55; 65/35,115/55,165/85.
Missing anchors reject; these are not item level gates.

## Turn model and endpoints

Both models represent two-action turns with one ordinary offensive attack;
other actions are unused. No additional attack is gained from an unused action.
The attack study takes `max_attempts: 1..1000` per sequence and counts one
attempt as one test round. It never simulates defender turns or retaliation.

Duels take `max_rounds: 1..1000`, `swap_sides`, and an explicit experimental
`turn_order_policy`: `seeded_coin_fixed_test` or
`combatant_0_first_test`. The latter names combatant0 in the unswapped seat
assignment; a paired swapped encounter exchanges seat assignments, first actor,
and seat-addressed rolls. These are test policies, **not permanent initiative
canon**. The order stays fixed throughout that encounter. The first HP exhaustion
ends the duel immediately, including in the middle of a round.

Zero ordinary HP is **HP exhaustion only**. It asserts nothing about wounds,
incapacitation, death, Shimmer activation or injury. Mutual analytically
impossible damage/hit prospects produce a declared zero-round draw.
Other unresolved endings at the requested bound are timeouts, without an invented
winner. Unsupported configurations reject at submission; supported result
aggregates expose unsupported=0, rather than treating rejected jobs as losses.

## Statistics, reproducibility and resource limits

Each matchup reports exact normal/critical damage, analytic probabilities and
the 20-face damage probability mass/mean per attempt. It reports the number of
**all-normal landed hits** and **all-critical landed hits** needed separately.
These analytic hit counts are not attempts or round estimates.

Sampled metrics include raw potential damage on each attempt, delivered damage
per attempt (misses zero), damage per landed hit (armor-negated hits remain zero),
attempt/hit/critical counts, remaining HP, and round distributions. HP damage is
the full post-mitigation attack amount, including overkill; remaining HP clamps
to zero. Endpoint attempt/hit/round distributions condition on actual exhaustion
and exclude timeouts; inspect endpoint counts and timeout rates alongside means.
The study's trials count **sequences**, not individual attacks. Duel trials count
encounters. hp_exhaustion is the sum of the two win counts, not another disjoint
outcome; per-combatant losses are opponent wins. Draw/timeout/unsupported counts
are explicit.

The existing SHA256 semantic-event rejection sampler provides paired common
random draws across configurations. Side swaps require even trials and consistent
pairing across a batch. Win/exhaustion-rate intervals and comparisons to the first
matchup use independent seed-cluster means (normal 95% intervals, descriptive for
small samples); unpaired all-trial rates also have Wilson95 intervals.
Comparisons include paired rate differences, exact normal-damage differences
and analytic hit-probability differences. Sweeps use up to 16 declared matchups.

Every result includes seed, complete original/resolved inputs, ruleset, schema,
sampler, engine version, canon commit/blob manifest, executed source SHA256, and
checkout source commit when available. The checkout ref can include local edits,
so the source hash identifies executed code. Exported source archives without Git
metadata report a null checkout commit. Stable simulation digests include rules,
canon/input/resolved configuration/statistics/traces, and exclude timing, Python
runtime and checkout metadata. Polling, pacing and restarts do not alter rolls.

Existing ceilings remain: 2,000,000 total sequences/encounters, 16 matchups,
sum(trials*max_rounds_or_attempts) <=200,000,000; 8 pending jobs, 1,000 records;
262,144-byte MCP line bound. Streaming histograms and at most 128 trace events
for each of at most 2 encounters per matchup keep output bounded. Checkpoints
occur at startup, within about 100ms compute, and completion, including inside
long encounters. The existing worker retains one simulation thread, below-normal
priority, pacing, 4GiB target and 6GiB enforced Job Object ceiling.
No SQLite migration or experiment-history rewrite is needed.

## Unsupported in Upgrade 1

Final materials/Quality conversion and the complete 31-weapon WR catalogue;
shields, Guard, Parry and overflow; Shimmer/emergency Break/healing/death/Legend;
magic, MP, MR, elemental/status effects; ranged propulsion/reloads; movement,
Pressure, positioning/hazards; structures/walls/objects/enchantments; undefined
Power Attack/Double Strike/maneuvers; complete equipment/wealth/SP affordability.
These remain available where previously implemented **in legacy experiment types**,
and are rejected by the HP schema. The 4–6 normal-hit objective is a provisional
balance goal, not a guarantee or a measured broad-balance result.

## Validation and deployment

Small local checks precede broad validation:

```powershell
python -m unittest discover -s tests -p test_hp_d20.py -q
python scripts/validate_hp_d20.py
python -m unittest discover -s tests -q
python scripts/validate_examples.py --smoke
```

The HP integration script uses disposable SQLite state and the actual protected
Windows worker through MCP stdio. It verifies the existing seed-42 legacy digest,
the two HP models, repeatability, status/progress, adapter-restart persistence,
four-tool compatibility, cancellation, and below-normal priority. It creates no
tunnel/plugin or service and does not access the live queue or credentials.

This substantial extension requires an exceptional review PR. After author
approval/merge, update **source only** in the existing installation (preserving
local edits/configuration and avoiding the unrelated pre-GitHub local history).
Wait for active wanted jobs to finish; use the existing Stop shortcut then the
existing Start shortcut. Keep the original data/tunnel/credentials and Battleboards.
Refresh tool discovery on the **existing** plugin. Confirm hp-d20-1 and both new
experiment names are exposed, then submit the 20-trial example twice through
ChatGPT and retrieve equal simulation digests. Source publication, local protected
checks, installation refresh and a successful connected ChatGPT test are separate
verification stages. No live worker restart is part of this development task.
