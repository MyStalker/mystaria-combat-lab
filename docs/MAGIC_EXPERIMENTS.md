# ChatGPT-controlled magic experiments — adapter 0.3.0

**0.4.0 extension:** This document describes historical schema 1. Opt-in
`schema_version: 2` uses the same experiment names/tools with the full
[elemental engine and mandatory policies](ELEMENTAL_ENGINE.md).
Use [elemental-smoke.json](../examples/elemental-smoke.json) for its eight initial
checks. A new worker advertises `elemental-2`, accepts old schema 1, and safely
rejects schema 2 when the running worker is stale. Existing Stop/Start and plugin
refresh are required; wait for active jobs to finish. No new connection is needed.

The same four operations control everything: `submit_experiment`,
`experiment_status`, `experiment_results`, `cancel_experiment`. No GUI, new plugin,
tunnel, account, credential, network listener, or database replacement is needed.

## Restart and refresh the existing installation

1. Let any wanted running experiment finish. Open **Stop Mystaria Combat Lab** and
   use its existing confirmation. Running jobs would otherwise be marked failed;
   completed records and queued jobs are preserved. Never stop Battleboard processes.
2. Open the existing **Mystaria Combat Lab** shortcut and wait for **ready**.
3. Refresh/reconnect the existing plugin, then open a new ChatGPT chat with that
   plugin enabled. Confirm `submit_experiment.experiment_type` now includes the
   four caster experiment names below. If it still lists only attack and warrior,
   discovery is cached; refresh the same plugin again. Do not create another tunnel.
4. Start with the 2,000-encounter symmetric caster fixture before larger studies.

Versioned submissions require a `magic-1` worker heartbeat, including the revised
warrior initiative. An old worker is rejected instead of misreading a new payload.
Legacy attack submissions and completed historical results remain accessible.

## Experiment types and ready configurations

| Type | Composition | Example file |
|---|---|---|
| `caster_duel_v1` | Exactly two casters; same or opposing disciplines | `examples/mage-symmetric.json` |
| `caster_vs_warrior_v1` | Exactly one caster, either side | `examples/mage-pyromancer.json`, `mage-wakecrafter.json` |
| `elemental_coefficient_study_v1` | Declared matchups sharing event-addressed random samples | `examples/mage-coefficients.json` |
| `spellcasting_resource_study_v1` | At least one caster; resource, tactic, equipment or progression sweeps | `examples/mage-scenarios.json`, `mage-progression-and-defense.json` |
| `warrior_duel_v1` | Existing physical pilot, revised Combat Speed initiative | Existing warrior examples |
| `attack_comparison_v1` | Frozen original attack model | Existing six legacy fields |

The JSON examples are **worker specifications**, not a second user interface. To
submit one, keep `seed`, `trials`, `experiment_type` at the MCP argument level;
put `schema_version`, `trace_trials` and `matchups` inside `configuration`; add a
fresh UUID as `experiment_id`. ChatGPT reads the file and submits those arguments.

There are 1–16 matchups per submission. `trials` means encounters **per matchup**.
Side swapping requires even trials. Total work remains bounded by two million
encounters and 200 million requested rounds. Messages are capped at 256 KiB;
split large sweep grids into multiple submissions. Each uses the same seed for
common random numbers. Per-comparison intervals do not imply family-wise coverage.

## Combatant sheets

All physical equipment, progression, finite enchantment resources and seven warrior
styles remain supported in their existing scope. Magic configurations additionally
require `build_label` and `magic_defense` for **both** combatants. The label must
identify the effective-sheet fixture and must not assert development parity without
separate verification. `magic_defense` explicitly supplies `fixture_extra_mr` and
`fixture_element_resistance: {fire, water}`. Armor's innate MR is added once.

Full-coverage Boughsteel, Adamantite, Glassweave and Nullporcelain Light/Medium/Heavy
Quality I–V use approved AR, MR, STR and mobility tables. Magic armor declarations
contain only `class`, `quality`, `material`; no hand-entered AR overrides.
Glassweave/Nullporcelain physical Solid advances Intact→Cracked→Shattered;
Devastating/Overwhelming shatters immediately. Burden survives shattering. Energy
spells alone do not shatter armor. Other specialty materials and composites are
rejected until their associated powers/hazards are implemented.

Each caster declares `discipline: pyromancy|wakecraft`, ordinary mana-generating
source profile and effective-sheet qualification; natural END, other equipment
Soul Strain, actual initial MP; held implements and finite loose Level-I medium;
spell reach; strategy; prepared response; exhaustion fallback; MP reserve and
training metadata. Pyromancy training prices are not invented. Only innate
Hydrokinesis is active for Wakecraft; trained techniques are rejected rather than
given made-up Power/range bonuses. Natural MP is floor(natural END), not gear END.

The primary physical weapon is a sheathed backup for ordinary casters. Spellblade
holds its one-handed weapon and at most one implement. Other casters can hold two
implements or one implement plus shield. A one-action experimental equipment switch
stows implements and draws the backup on exhaustion. Sheathed weapon enchantments
do not auto-activate; the existing start-turn schedule begins when actually wielded.

## Required numerical policies

Every matchup's `magic` object names all policies. Examples are complete and strict.
These are **experimental spells and procedures**, not approved additions to canon.

| Input | Meaning and practical consequence |
|---|---|
| `spell_power: int_squared_plus_implement_test` | Attribute Power = INT² × declared `attribute_power_multiplier`; add exactly one implement's independent contribution. Complete spell law is unapproved |
| `elemental_coefficient` | Delivered residual spell Power × coefficient; test .60/.70/.80 or another declared value |
| `spell_accuracy` | `fixed_category_test` uses declared final `base_accuracy`; `combat_speed_test` explicitly borrows the combat speed ratio. No automatic physical Parry or weapon accuracy modifiers |
| `direct_damage` | `end_squared_plus_mr_squared_test` uses strict base Impact stages against END²+MR²; `status_only_test` adds no direct wounds. Neither is a completed canonical spell-damage pipeline |
| `typed_sr` | Explicit `(END+w*MR)²*resistance` or `(END²+w*MR²)*resistance`, positive configurable `mr_weight`; no claim that .65 is canon |
| `mana_rounding` | Fractional tenths are retained or each cast's actual cost is ceiled; nominal Channel Limit cost always remains one |
| `medium_accounting` | Finite, declared concentrated Level-I aliquots. `fixture_capacity_by_level` declares 0–V cast-unit capacities and must strictly increase. Tuned capacity must match its actual level, preventing no-op reservoir downgrades |
| `water_erosion` | Snapshot un-eroded typed SR on first Water application, keep that snapshot through refresh; restore MR at three-turn expiry; fractional percentages, no recursive erosion |
| `defense` | Prepared ward subtracts its defensive Power. Spell/medium denial uses approved ratio odds under `prepared_deny_only_test` scheduling; no full takeover/free medium |
| `shield_absorption` | Glassweave ×1.75 and Nullporcelain ×3 physical Rating, then square; subtract that Power without magical shield wear under the declared test policy |
| `mixed_actions` | Halve ordinary Channel Limit, then apply the one-action half-cap; one shared turn budget including reserved defense |
| `mp_capacity` | Initial usable reserve capacity fixed for the encounter; no MP regeneration from wounds, turns or equipment switching |
| `line_of_sight` | Open collinear arena; no smoke, obstruction, guessed unseen tiles or invented targeting rights |
| `elemental_tick` | End-target-turn Fire and Water expiry, preserving Fire cadence across refresh |
| `equipment_switch` | One-action stow/draw fixture; no free hands or free physical backup attacks |

Implements use approved IR 26/30/35/40/48. Offense/Defense/Utility modify only IR² by
25% per notch. Efficiency changes actual expenditure by 20% per notch. Reservoir
level is Quality plus tuning within 0–V. Zero budget, real downgrades, +1/+2/+3
costs 1/3/9 apply. Nonzero Reach and Control are rejected. Two compatible implements
pool finite medium and Soul Strain/capacity effects; never rating, tuning or cost
discounts for one spell. Capacity is not free initial MP.

Channel Limit is **ceil(max(1, effective INT−10)/5)**, with one-action casts limited
to floor(applicable CL/2). Low-channel casters may need both actions for a 1-MP spell.
Wakecraft's migrated base range is **2+max(1, effective INT−10) meters**, capped by
the requested fixture reach and rounded down to whole 1.524 m tiles. Longwake and
Pyromancy's missing base range are not secretly inferred from this formula.

## Strategies and results

Caster styles: aggressive, defensive, mobile, conserving, status, anti_warrior,
spellblade, counter_caster. They choose from public current state, never future
rolls. Defensive preparation reserves one nominal channel and sufficient future
resources; its next-enemy-attempt trigger is declared before hit outcome and
expires at the beginning of the next own turn. No more than one defense is
prepared per turn. Wards are explicitly experimental spell fixtures. A failed
or successful compatible seizure consumes real MP and medium; it grants no new
spell, stolen stock or extra action.

Read win rates against **all** encounters along with draw/timeout/unresolved rates.
Primary 95% intervals use distribution-free Hoeffding bounds over independent
seed-cluster means, respecting side-pairs even at 0% or 100% observed wins.
Normal intervals are retained as diagnostics, not treated as exact small-sample
certainty. Paired deltas compare each matchup's combatant 0 against the first
matchup. Resource summaries are descriptive means, with no invalid independence CI.

Results also include mean/median length, first/second initiative rates, wounds,
finite MP and medium, final and peak magnitude histograms, status activations and
severity turns on the **receiver**, erosion turns/rating reduction, armor state,
bounded traces, exact input/resolved fixtures, ruleset, pinned canon, sampler,
reproduction digest and paced performance/memory. `defense_wounds_prevented` is a
raw body-stage counterfactual before shields/penetration, explicitly diagnostic.

## First live checks after refresh

Ask Quill to submit the symmetric caster example with seed42, 2,000 encounters,
side swaps, and two traces. Repeat with a fresh UUID; compare digests and cluster
counts. Then run the six-matchup 60/70/80 coefficient smoke file, keeping all
assumptions visible, followed by the 12-scenario tactics/resource file. Run a
large job and cancel it; verify cancelled state with no published partial result.

Before an actual 50% parity conclusion, settle/approve the missing spell pipeline
and verify real race, SP, wealth, medium supply, armor and enchantment budgets.
These diagnostic examples establish engine behavior, not a balanced coefficient.
