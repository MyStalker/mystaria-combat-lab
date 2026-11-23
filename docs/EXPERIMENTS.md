# ChatGPT-controlled experiments, adapter 0.3.0

## HP/d20 experiment extension — adapter 0.8.0

Use `hp_d20_attack_study_v1` or `hp_d20_duel_v1` with configuration schema 1,
`ruleset: "hp-d20-1"`, and the explicit fixtures in [HP_D20.md](HP_D20.md).
These modes require hp-d20-1 and preserve the legacy experiment formats below.
They add ordinary-HP exhaustion metrics without changing legacy wound results.
Status now exposes `worker_capability` when online. New submissions fail safely
against an older worker; identical historical submission retries remain readable.
No connected worker restart is implied. After review/merge, refresh the existing
installation source before using its Stop/Start shortcuts and refreshing the same
plugin. Do not pull across the installation's unrelated local import history.

For the new caster types, strict magic fixtures and ready examples, see
[MAGIC_EXPERIMENTS.md](MAGIC_EXPERIMENTS.md). Physical pilot inputs below remain
valid; initiative now uses ordinary Combat Speed under the separate duel-2 revision.

The existing four tool names and SQLite records are preserved. No new interface, tunnel,
profile, credential, plugin, network listener, or database replacement is installed.

## Compatibility and refresh

Legacy clients can continue sending the original `seed`, `trials`, `difficulty`,
`attack_power`, `power_threshold`, `experiment_id`. An optional
`experiment_type: attack_comparison_v1` selects that same frozen model. The original
digest and old stored experiments are unchanged.

The currently running worker must be restarted to import the upgrade:

1. Wait for any wanted running experiment to finish. Use the existing **Stop Mystaria
   Combat Lab** shortcut. Its normal confirmation explains that running jobs would fail;
   completed experiments and queued jobs are retained. If it identifies a manually
   started old process, use Ctrl+C only in that Combat Lab process's original window.
2. Double-click the existing **Mystaria Combat Lab** shortcut and wait for “ready.”
   This restarts the existing worker and dedicated tunnel adapter using the same profile
   and encrypted credential. Do not create a new tunnel or plugin.
3. Refresh the existing Mystaria Combat Lab plugin's tool discovery: reopen its plugin
   entry and reconnect/refresh it if that control is available, then open a new ChatGPT
   chat with the existing plugin enabled. Tool caches vary by client; confirm the
   discovered `submit_experiment` includes `experiment_type` and `configuration`.
   If it still exposes only six legacy arguments, the tool list is still cached: reload
   ChatGPT and reconnect the same plugin. Old tools continue working meanwhile.
4. Ask Quill to run the small conditional smoke suite before a balance study.

The adapter refuses to queue a duel to an old worker that lacks the `magic-1` capability
heartbeat. This prevents a new configuration from being misread as an attack comparison.
Starting old and new workers together is still prevented by the original worker lock.

## Versioned submission

For `warrior_duel_v1`, send:

```json
{
  "experiment_id": "a-fresh-client-created-UUID",
  "experiment_type": "warrior_duel_v1",
  "seed": 42,
  "trials": 100000,
  "configuration": {
    "schema_version": 1,
    "trace_trials": 0,
    "matchups": []
  }
}
```

Populate `matchups` from `examples/symmetric-warriors.json` or
`examples/warrior-scenarios.json`. Those files contain a complete worker specification;
move their `schema_version`, `trace_trials` and `matchups` into `configuration` and keep
their `seed`, `trials`, `experiment_type` at the tool argument level.

Each matchup contains a name, two combatants, integer `starting_distance`, `max_rounds`,
`swap_sides` and `assumptions`. Each combatant declares a name, level, effective attributes
(`str/dex/end/int/spd`), Hero/Legend injury track (`hero`), primary weapon, strategy and
experimental ordinary movement tiles. Optional equipment is `offhand`, `shield`, `armor`.
See the examples and `IMPLEMENTATION_INVENTORY.md` for exact supported values and limits.

Instead of effective attributes, supply `progression` with all five-stat maps:
`starting_base`, `allocated`, `racial_multipliers`, `equipment_bonus`. Allocations must
sum to `2*(level-1)`. The engine adds `floor(level/5)` to each base stat, applies the supplied
racial multipliers, then the supplied gear bonuses. The starting racial sheet is an input,
not an invented race build or proof of SP/equipment affordability.

Blank or Mixed stat metadata may be declared on a weapon as `stat_enchantment` with
`mode`, `fixture_bonuses` (five-stat map), `fixture_soul_strain`, `included_in_sheet: true`.
Bonuses must already be included in effective attributes or `progression.equipment_bonus`.
Blank cannot have a powered effect; Full has no permanent stat bonus. The engine does not
invent the unresolved attribute-per-slot economy or subtract a guessed reserve cost.

Strategies: `aggressive`, `defensive`, `balanced`, `mobile`, `reach`, `heavy`, `dual`.
These are reproducible baseline policies, not proven optimal play. They read current public
state only. Mobile attempts paid Half Dash spacing then a legal Quick Attack. Reach uses a
Long weapon's two-tile distance. Dual chooses legal Double Strike; Heavy uses Power Attack.
Balanced/Defensive prepare Parry when legal. No policy sees future d20 values.

## Sampling, statistics and limits

- SHA256 event-addressed rejection sampling, addressed by seed cluster, round, actor,
  event and hand. Chunk sizes, polling and wall-clock timing do not change rolls.
- One to 2,000,000 encounters total, up to 16 matchups, up to 1,000 rounds each, and
  `sum(trials * max_rounds) <= 200,000,000`. Eight pending jobs and 1,000 retained records
  remain the existing store limits. MCP input retains the current 262,144-byte message bound.
- `trials` is encounters **per matchup**. Status progress is total completed encounters
  across matchups, so multiple-matchup experiments have a larger `trials` status total.
- `swap_sides: true` requires an even encounter count. Each independent seed cluster runs
  two encounters with mirrored positions and reversed remaining initiative tie decisions.
  Actual faster-SPD/priority rules still control; side swapping never overrides initiative.
  All matchups in one comparison use the same side-swap mode.
- Paired experiments share event addresses across configurations. Results include paired
  combatant0 win-rate differences versus the first matchup. Confidence intervals use
  independent seed-cluster means, rather than treating correlated paired encounters as
  independent trials. Normal intervals are descriptive with small cluster counts;
  non-paired decisive-only results also include a Wilson interval.
- Win rates use **all encounters** as the main denominator. Decisive-only win rates,
  unresolved/timeout/draw rates, reason counts and first/second-start performance are separate.
  A high unresolved fraction makes a balance conclusion inappropriate.
- Exact mean/median round counts from histograms; wound/remaining-stage, shield-loss and MP
  distributions; per-combatant attack, Parry, movement, pressure and elemental metrics.
  No fictitious HP damage pool is introduced.
- `trace_trials: 0..2` saves at most 256 events per traced encounter, with a truncation flag.
  Ordinary runs aggregate directly and do not retain individual turns or encounter lists.
- Stable digest includes inputs, resolved configuration, ruleset, sampler, canon commit,
  aggregates and requested traces. Performance/memory and job IDs are outside the digest.
- Checkpoints occur within roughly 100ms of compute, including during long encounters.
  The existing worker sleeps at least that long, keeps its heartbeat/cancellation checks,
  below-normal priority, 4GiB target and Windows-enforced 6GiB worker commit ceiling.

Monitor with `experiment_status`, retrieve with `experiment_results`, cancel with
`cancel_experiment`. Reuse a UUID only for an identical retry. Cancelled jobs publish no
partial results. Unsupported mechanics are rejected or recorded as unresolved explicitly.

## Next request

> Quill, run the warrior_duel_v1 smoke suite using the checked-in warrior-scenarios
> example, seed42, 2,000 encounters per matchup. Keep its experimental policies explicit.
> Report wins, unresolved/timeout rates, ruleset, digest and confidence intervals.

After that succeeds through the refreshed live plugin, a 100,000-encounter comparison is
ready. It remains a conditional mechanics experiment until the missing injury, movement,
Technique and applicable timing decisions are approved. A level and weapon name alone
do not specify a lawful build: retrieve latest GitHub canon and declare the resolved sheets.
# Upgrade 3 training experiment

Use existing `hp_d20_attack_study_v1` or `hp_d20_duel_v1` with configuration
`schema_version: 3`, `ruleset: "training-1"`, explicit `parameters` and `matchups`.
The worker must advertise training-1. See [the full reference](TRAINING_ECONOMY.md)
and `examples/training-1-duel.json`; supply a fresh experiment UUID and move
fields other than experiment_type/seed/trials into configuration. Preserve
existing UUIDs for identical retries. Older versions remain available.
