# Fire versus Cleanse — live-verified Schema 2 example

Use [the complete JSON fixture](../examples/schema2/fire-vs-cleanse.json).
It includes every required `elemental_policies` field, caster resource fixture,
typed resistance and existing magic/combat policy. Do not submit a reduced object
containing only the four Cleanse fields: the strict schema validates all policies.

This is a **0.4.0 / elemental-2** runtime example. The implementation is currently
in [PR #1](https://github.com/MyStalker/mystaria-combat-lab/pull/1), commit
`5cea8615b75420134059bc29f2dcbe8df2d0fc0e`, rather than merged into main.
Its [complete policy reference](https://github.com/MyStalker/mystaria-combat-lab/blob/5cea8615b75420134059bc29f2dcbe8df2d0fc0e/docs/ELEMENTAL_ENGINE.md)
and [strict schema](https://github.com/MyStalker/mystaria-combat-lab/blob/5cea8615b75420134059bc29f2dcbe8df2d0fc0e/combat_lab/elemental_schema.py)
match this fixture. Documentation publication does not merge the engine or change
canon. The deployed 0.4.0 adapter/worker accepted and executed this exact input.

## Submit through the existing Combat Lab MCP

- Generate a fresh UUID for `experiment_id` (reuse only for an identical retry).
- Copy `experiment_type`, `seed` and `trials` to the tool argument level.
- Put `schema_version`, `trace_trials` and `matchups` inside `configuration`.
- Call `submit_experiment`, monitor `experiment_status`, then retrieve
  `experiment_results`. Do not include legacy attack difficulty/Power fields.

The connected worker must support `elemental-2`. No new tunnel or plugin is
required. This fixture lives in `examples/schema2/` because main's historical
0.3.0 root-example validator supports schema 1 only; validate this versioned
fixture with the linked schema-2 implementation or the deployed MCP. It was
strictly validated locally and then verified on the actual connected service.

## Precisely declared test interpretation

| Setting | Explicit input |
|---|---|
| Schema | 2; existing `caster_duel_v1` experiment type |
| Seed/trials | 42; two encounters per matchup; side swapping |
| Starting separation | Five tiles |
| Stop condition | Two rounds, deliberately returning `timeout` rather than competitive win/loss |
| Accuracy | `fixed_category_test`, `certain`, to ensure the diagnostic observes delivery |
| Direct injury | `status_only_test` for Fire; Wakecrafter's reply is zero-direct-damage Freeze |
| Spell magnitude coefficient | 0.70, explicitly experimental |
| Cleanse scope | `selected_pool_test` |
| Active condition | `recompute_test`: lowering magnitude can remove active Burning, for this experiment only |
| Cleanse magnitude | `ordinary_offense_pre_defense_test`; ordinary attack equivalent, without Freeze's double-status bonus |
| Cleanse medium | `one_level_one_aliquot_test` |
| Control | Identical configuration with Cleanse disabled |

Both casters have effective INT 40, a neutral Quality-II implement with rating 30,
and 28 initial usable MP. The declared Power policy gives 40 squared + 30 squared
= 2,500 Power. The experimental coefficient gives 1,750 ordinary magnitude.
The Wakecrafter's Fire SR is 32 squared = 1,024 (MR zero, resistance multiplier 1).
Thus the first Fire application is already Burning, not merely a trace state.

Whether approved Cleanse must remove an already-active condition remains an
author decision. `recompute_test` makes this case testable without declaring that
interpretation canon. The fixture tests plumbing and resource/action accounting;
it is not a balance study or a verified equal-development character comparison.

## Actual connected MCP verification — November 19, 2026

The real connected `submit_experiment` queued the input; `experiment_status`
confirmed completion and `experiment_results` returned the following traces.
Two conditions x two side-swapped encounters = four encounters. An independent
submission with a new UUID reproduced the same digest, for eight total executed
encounters across the original and repeat runs.

| Per encounter, after two rounds | Cleanse disabled | Cleanse enabled |
|---|---:|---:|
| Fire applications | 2 | 2 |
| Cleanse uses | 0 | 2 |
| Fire magnitude at end | 3,500 | 0 |
| Wakecrafter injury stages received | 1 | 0 |
| Wakecrafter MP at end | 26 | 24 |
| Wakecrafter MP spent | 2 | 4 |

Every enabled Cleanse event recorded `ordinary_attack_magnitude: 1750`,
`removed: 1750`, `mp_cost: 1`, and `action_cost: 1`. The paired reduction event
recorded remaining Fire magnitude zero. The status transitioned Burning -> none.
There were four such verified Cleanse events in the original run, repeated in
the reproduction run. After Cleanse, one action remained for the Wakecrafter's
1-MP Freeze reply: first-round total MP 28 -> 26; second-round total 26 -> 24.
Each turn ended with zero remaining actions. The disabled control used only the
Freeze reply, ending each turn with one unused action and losing one MP/turn.

All encounters intentionally ended at the two-round limit; there were **zero
unresolved outcomes or worker failures**. No win-rate confidence claim is made
from this deterministic functional check.

Ruleset: `physical-magical-2026-11-19/elemental-2/conditional`.
Original and repeat digest:
`48a69708ea489663af34867ba8f02f18862a653413f96adbdf614e20e0937eac`.

The earlier missing-policy rejection was caused by incomplete submission input
and an older main-branch documentation view. The test passed without an engine
change. Only this example, this guide and the README link were added to main.

## Subsequent connected rollout smoke checks

After the focused test, the same connected MCP completed all eight upgrade smoke
matchups at 200 encounters each (1,600 total), seed 42 and side swapping. There
were zero unresolved encounters, draws or timeouts in this full-encounter batch.

| Fixture | Caster win rate | 95% interval |
|---|---:|---:|
| wake_unenchanted | 55.5% | 41.9%–69.1% |
| wake_sharpness | 55.5% | 41.9%–69.1% |
| wake_ice_weapon | 17.0% | 3.4%–30.6% |
| freeze_shatter | 68.0% | 54.4%–81.6% |
| cleanse_defense | 55.5% | 41.9%–69.1% |
| lightning_discharge | 55.5% | 41.9%–69.1% |
| air_multi_element | 25.5% | 11.9%–39.1% |
| pyro_fire_control | 81.0% | 67.4%–94.6% |

The intervals are conservative Hoeffding bounds on independent side-paired seed
clusters. These are conditional effective-sheet diagnostics, not verified
SP/wealth parity. Actual connected results exactly reproduced the isolated-worker
smoke digest `b7972660394c04a2d16c0ca348cfc84bd6be3ee1eb9c09e12a0028b315620487`. The running schema-2 interface can now execute these fixtures; the earlier
restart/live-check blocker is resolved. The engine PR still requires merge approval.
