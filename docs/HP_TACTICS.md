# Observer-local physical tactics - 4.3-M1a

`hp-tactics-1` is an additive review candidate over `hp-scenario-1`. It adds
qualified biological normal vision, a restricted observation value and bounded
reactive ground movement/physical targeting. It is the first part of M1; machine
sensors, communication and the broader reasoning/mission engine remain open.
Current additive HP/d20 canon is authoritative. Fixture knowledge, vision range
and decision rules are explicit research inputs, not new canon or racial INT.

## Knowledge boundary

The pure selector accepts only a validated observation and authored policy. It
receives no encounter Session, random generator or callback to inspect state.

| Input | Permitted contents |
|---|---|
| Observer | Own identity/team/position/shape, readiness, speed, movement restraint, remaining actions, offensive commitment and actual owned source availability/delivery |
| Visible bodies | Identity, faction, position/shape and a declared public targetable flag; no exact enemy HP, armor, damage, resources or intentions |
| Map | Authored public static columns, dimensions, elevation, terrain costs, solid/opaque barriers and smoke |
| Memory | Own authored waypoint cursor and current round; no hidden target tracking or team sharing |

Actual normal vision uses native closed voxel rays, body obstruction, opaque
terrain, qualified range, the five-smoke-tile cutoff and bound eyes. Consciousness
is required. An intact closed cockpit hides its occupant; an exposed, already
observed shell/occupant pair uses the native shared-anchor geometry. Neither
field coverage nor visibility grants damage permission.

Knowing the static map and visible faction/targetable state is a stated test
assumption. Temporary structures and unseen bodies are not added to the policy
map. Actual native geometry still checks them. Authoring an omniscient script
for another participant does not make that script observation-limited: the
boundary applies to the declared actors' movement and physical target choices.

## Decisions and native execution

Each declared actor must be an independent biological ground body, explicitly
qualified for this normal-vision test. A weapon, when supplied, must be its actual
qualified conventional zero-MP physical weapon body. Reactive powered, Hardlight,
spell and status sources reject. Movement-only actors may retain native equipment
preparation; targeted native utilities and concurrent offense on another
controlled body are outside this layer and reject.

Movement chooses hold, an authored waypoint, or a single orthogonal approach/
retreat step relative to the nearest visible targetable hostile. Waypoints use
the known map and observed bodies for a bounded native path search. Reactive
steps try the largest horizontal separation axis first, then the other axis.
These are deterministic local rules, with no strategic optimality claim.

Offense sorts visible hostile candidates by footprint distance then stable ID,
or by stable ID for `first_visible`. It selects the first perceived legal physical
delivery. Both phases use only the restricted value and check own actual action
availability. No rolls or projected damage outcomes inform selection.

Movement runs after native body clocks, before native controls. Offense takes a
fresh observation after movement and native startup/control preparation. Walk,
Dash and Double Dash retain native distance and shared action costs. A double
dash can leave no actions for offense; one/two-action attacks retain native
Quick/Full commitment and one-offense limits. Native clearing/preparation and
other scenario participants remain their explicit existing scripts.

The chosen action is passed once to the actual resolver, which rechecks current
positions, hidden obstacles, source qualification, conditions, controllers,
defenses and action budgets. Failure supplies no alternative hidden-data retry.
If the native resolver finds a different legal route to the same destination,
that is execution of the selected move, not policy knowledge of the obstacle.
Actual HP/Shimmer, armor, shields, conditions, resources and completed-round
objectives remain native. RNG is addressed and consumed only during resolution.

An empty actors list delegates to the previous scenario scheduler. Earlier
engines, schemas, requests and seeded roll addresses are unchanged. The isolated
scheduler fork replaces only declared strategy selection and preserves native
turn/end-phase order and scenario outcome timing.

## Interface and bounds

The existing schema-4 `research-1` envelope and four outer MCP tools remain.

| Action | Result |
|---|---|
| `hp.tactics.specification` | Strict scene/plan/query/template/observation schema, limits and unsupported scope |
| `hp.tactics.templates` | Five conditional fixtures, optionally one complete scene |
| `hp.tactics.query` | Read-only observation or movement/offense decision, zero actions/trials |
| `hp.tactics.prepare` | Bounded plan/receipts and work estimate, zero trials |
| `hp.tactics.job.submit` | Immutable paired protected-worker job; normal status/cancel/resume/results |

The layer allows at most eight reactive actors and sixteen waypoints each. Each
decision's geometry is bounded by the existing 250,000-step ceiling. Preparation
includes a conservative two-policy-phase allowance per actor/round/trial. Native
map, body, construction, encounter, trace, payload, result and total-work limits
remain. Diagnostics retain at most 96 decisions per trial, with observation
SHA256, candidate/geometry counts and truncation; real decisions continue after
the diagnostic cap. Metrics distinguish decisions, selected moves/attacks and
native-blocked moves. Complete traces are developer diagnostics, not observations
fed back to policies. Fresh trials reset all policy memory.

Five explicit controls cover visible versus opaque-hidden targets, waypoint
movement to a Reach goal, local approach into physical range and retreat into a
safe zone. Each compares the reactive actor against scripted hold using paired
seats and seed 20261207. They demonstrate correctness, not encounter balance.

Run `python scripts/build_hp_tactics_examples.py` to reproduce five schemas and
nine complete requests. Run `python scripts/validate_hp_tactics.py
--external-schemas` for independent schemas, focused regressions and actual
disposable Windows worker controls, protection checks, repetition, recovery and
history. The gate is additive in CI and staging; no previous gate is removed.

## Remaining scope

No machine/autonomous/remote sensors, sensor fusion, communication, stealth,
illusions, hearing, racial special-sense conversion, reactive flight, spell or
powered-source planning, dynamic map discovery, target memory, utility scoring,
lookahead, adversarial/team search or Prismind/racial intelligence equivalence.
No claim that remaining M2 area/shield/structure mechanics or mission sequences
are complete. Existing prior-engine unsupported restrictions remain.

Source publication is separate from native acceptance and installation. See
[development evidence](HP_TACTICS_VALIDATION_2026-12-07.md). Final-bundle
installation stays deferred; live queues, PC resource limits, saved records and
the canon repository are unchanged.
