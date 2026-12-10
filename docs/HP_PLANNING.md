# Bounded geometric action planning - 4.3-M2a

`hp-planning-1` compares an authored, bounded set of ground moves and physical
attack opportunities over `hp-awareness-1`. It can pursue a public objective,
move into firing range, spend Dash while retaining a Quick Attack, or keep a good
position for Full Attack. All choices execute through the same native combat.

This advances M2 reasoning using the existing biological observation interface;
it does not complete M1 machine sensors/communication or the remaining spatial
mechanics. Weights, candidate offsets, static-body horizon and goal preferences
are explicit research policies, not new game statistics or racial intelligence.

## Information boundary

The pure planner receives the existing restricted awareness value, its own
authored preferences and eligible anchors from a public named zone. It receives
no Session, RNG, enemy sheet/resources, actual hidden position, scripted intention,
counterfactual native resolver or callback into encounter state.

Current visible bodies remain at their observed positions during this limited
forecast. Only the observer's own candidate position and remaining action budget
change. It forecasts no enemy response, HP loss, hit probability, critical roll,
equipment preparation, status result or field/cover behavior. Native results are
never probed to select the best roll. Memory rows never become fake visible bodies.

With no current visible hostile and no public goal, movement delegates to the
previous awareness policy, including its qualified memory investigation. Offense
always requires current own vision. After a real move, fresh observations may
reveal another target; that fresh knowledge is available for the one lawful
offense phase, not an additional movement/failed-attack retry.

## Candidates and scores

Each declared planner must already be a qualified independent biological ground
actor with an `approach_visible` policy. Up to twelve unique nonzero horizontal
offsets and three movement modes are authored. Hold is always included, so the
maximum is **37 plans**: one hold plus twelve offsets times three modes.

For each candidate the pure geometry kernel checks the actual footprint against
the known static map and currently observed bodies, path allowance, terrain,
elevation, own movement restraint and shared actions. A possible physical attack
uses only currently visible targetable hostiles, sorted by the existing nearest-
footprint/ID rule or stable ID. Both hypothetical normal vision and weapon delivery
must remain legal from the destination. A target outside the observer's normal
vision there is not a promised attack merely because the weapon reaches it.

Commitment is explicit: fixed existing one/two actions, always Quick, or Full when
two actions remain and Quick when only one remains. This does not add attacks or
alter native Quick/Full accuracy, damage, throughput or source qualification.

All weights are nonnegative integers from zero to 1,000, measured in arbitrary
utility units. The score sums these terms:

| Term | Value |
|---|---|
| Attack | `attack` weight once if a perceived legal attack remains |
| Full bonus | `full_bonus` if that opportunity uses two actions |
| Goal | Minus `goal` times nearest eligible public anchor Manhattan distance |
| Closing | Minus `closing` times nearest currently visible hostile anchor Manhattan distance |
| Move actions | Minus `move_actions` times the movement's zero/one/two-action cost |
| Movement | Minus `movement` times the perceived terrain-weighted path distance divided by five feet |
| Smoke | Minus `smoke` times qualifying smoke tiles on the prospective attack ray |

These values express preferences. They are not expected damage, confidence of
victory, mental attributes, SP/TP prices or extra combat bonuses. A goal preference
can outweigh an attack opportunity; an action penalty can prefer conserving
actions. The distance heuristics do not certify shortest mission routes.

Public goal anchors contain the actor's **whole actual footprint** inside the
authored zone. A zone with no eligible anchor rejects. Goal distance grants no
capture, transport or victory permission: the actual scenario still adjudicates
its objectives after complete native rounds and owed effects.

Ties prefer lower movement action cost, shorter perceived path, stable position,
mode and target ID. Candidate input ordering and future seeds cannot change the
same decision. All-zero weights retain Hold. Diagnostics retain the best three
choices with term-by-term scores, candidate count, geometry work and knowledge
hash; they contain no secret sheet forecasts.

## Execution and timing

Movement is chosen after native body clocks and before native equipment/control
preparation. The selected destination/mode is submitted once to native movement.
Actual unseen bodies, links, terrain and current resources may block it. Failure
does not select the next scored move or disclose a hidden obstacle to the policy.

Offense takes a **fresh actual observation** after movement, native preparation
and any paid ally report. Only the actual current position is scored in this
phase. If a report or Dash used an action, the planner cannot retain an earlier
two-action promise. Native equipment, source, controller, HP/Shimmer, defenses,
hit/confirmation rolls and one-offense limits still decide the committed result.
No attack is retried after a miss or late native legality rejection.

Other participants remain their declared native scripts/policies. This is one
actor's geometric horizon, not coordinated team or adversarial search. Physical
source scope remains conventional owned qualified zero-MP weapons; movement-only
actors may retain their native preparation. Prior memory/report rules remain.

## Interface and limits

The four outer MCP tools, version 4.0.0 and schema-4 `research-1` envelope stay fixed.

| Research action | Result |
|---|---|
| `hp.planning.specification` | Strict scene/plan/query/template/observation schemas, limits and gaps |
| `hp.planning.templates` | Six conditional controls and optional complete scene |
| `hp.planning.query` | Read-only initial observation/decision; zero actions/trials |
| `hp.planning.prepare` | Bounded source-qualified plan receipts/work; zero trials |
| `hp.planning.job.submit` | Immutable paired protected-worker job; ordinary status/cancel/resume/results |

At most eight actors plan, twelve offsets and three modes each, with at most
1,024 public goal anchors. Construction rejects worst-case candidate/path/
normal-sight/weapon-ray work above the existing 250,000-step per-policy ceiling.
Preparation accounts for both planning phases under the unchanged total-work,
payload, encounter, construction, trace and result limits. Reduce the study when
its full declared workload is too large; no budget or trial reduction is hidden.

The existing 96-entry decision cap bounds diagnostics while real decisions
continue. Actual trial state and memory reset between seeded trials. Source-safe
batch/case checkpoints and persisted results remain. No new scheduler is forked;
an empty planner list reproduces the complete frozen awareness trial result.

Six controls cover objective pursuit, a firing position, Dash plus Quick Attack,
position conservation, hidden targets and an intervening paid report. Each has
two paired trials per case, four encounters per control run, seed 20261208.

Run `python scripts/build_hp_planning_examples.py` to reproduce five schemas and
ten complete requests. `python scripts/validate_hp_planning.py --external-schemas`
adds independent schema checks, focused tests and the actual disposable Windows
worker repetition/protection/recovery gate. CI and guarded staging keep every
earlier acceptance command. See [evidence](HP_PLANNING_VALIDATION_2026-12-09.md).

No machine sensors, powered/spell/area planning, damage/defense forecast, tactical
projected-cover prediction, enemy replies, multi-turn/team search, racial/Prismind
INT equivalence or mission sequence solver is supplied. Existing unresolved
mechanics remain research gaps. Source publication is distinct from full release
acceptance and installation; the final-bundle installation remains deferred.
Production services, PC resource limits, credentials, old records and canon remain
unchanged by this source upgrade.
