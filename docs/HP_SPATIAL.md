# Current-HP spatial foundation

`hp-spatial-1` / `hp_spatial_job_v1` is the 4.2-M1 map/movement/direct-delivery
substage over unchanged `encounter-1` combat. It adds actual positions,
footprints, shortest legal routes, elevation, range, sightlines and smoke.
The existing resolver still pays all attack/operation/utility costs and applies
HP, Shimmer, armor, conditions, controller budgets and real inventory.

Historical `spatial_resolution_v1` remains separate and unchanged. Its wound/
shield formulas are not converted into this HP model. Outer version `4.0.0`,
`research-1` and the exact four MCP tool schemas remain unchanged.

## Interface

| Action | Result |
|---|---|
| `hp.spatial.specification` | Strict scene/plan/query schema, limits and unsupported mechanics |
| `hp.spatial.query` | Read-only path, delivery or visibility preview; zero trials/actions |
| `hp.spatial.prepare` | Read-only case qualification, map/footprint/delivery receipts and complete work estimate |
| `hp.spatial.job.submit` | Queue paired current-HP map encounters on the protected worker |
| Existing `job.status/results/cancel/resume` | Actual progress, paged receipts/traces and source-checked recovery |

Three contracts are exported to `schemas/hp-spatial-v1-*.schema.json`.
Four complete requests in `examples/hp-spatial-4.2/` demonstrate preparation,
path preview, open-versus-blocked maps and paid flight. Replace sample UUIDs for
new submissions. Preview does not verify that a future action will still have
fuel, activation, an open turn or the same geometry; it commits nothing.

## Maps, footprints and pathfinding

Maps use explicit five-foot orthogonal voxels. Columns declare ground elevation,
wall height, opacity, smoke and terrain movement cost. Bodies occupy qualified
rectangular voxel volumes. Every real entity has exactly one footprint; initial
overlap, unsupported positions and out-of-map dimensions reject.
Partial terrain-cover bonuses and anatomical hit locations are not modeled by
these visibility rays; use this stage as a geometry/control fixture, not a
complete cover-balance engine.

Ground footprints require flat support. Under the named step policy, a route
may change one elevation cell on a ground step and pays vertical distance as
well as ground cost. This is a geometry test convention, not an Athletics or
climbing qualification certificate. Difficult ground increases path cost.
Flight uses actual clear six-direction space and respects ceilings.

Bounded Dijkstra search finds a shortest route within the actual declared
movement allowance. It tests the whole footprint, bodies and solid terrain.
Friendly and defeated bodies remain physical obstacles under the required
policy; no free pass-through, corpse removal, jumping or displacement is inferred.
Long routes and geometry queries have explicit operation cutoffs.

Character speed, flight eligibility, footprint dimensions and direct delivery
ranges are sourced conditional inputs. Current character construction does not
yet provide a finalized proficiency-to-speed/racial-flight conversion, so this
stage does not invent one. Machines instead use their actual constructed
propulsion Speed, burden and flight capability. A rotary ground engine cannot
claim flight or override its speed through a character input.

## Movement, controllers and fuel

The required research policy grants one movement commitment per actual controller
per round: ordinary allowance costs zero actions; Dash costs one action and
doubles distance; Double Dash costs two actions and quadruples distance. This
exposes the HP-prototype timing assumption rather than finalizing unresolved
base-movement action economy. Movement adds no attack, initiative bonus or free
Agility. It occurs at turn start after condition clocks and before utilities.

A pilot and controlled machine share the same action and movement budgets.
After a Dash, a two-action Full Attack fails if only one action remains; an
otherwise legal Quick Attack uses the existing commitment rules. Orders are
scripted destinations, not tactical choices. This stage does not split movement
around an attack or change spatial control modes mid-encounter.

An occupied pilot follows the shell and cannot independently walk away. Actual
shell/pilot HP, shared Guard, status routing and cockpit cover stay with the
existing resolver. Endpoint rays use qualified footprint voxels, not certified
anatomical aim points or detailed component/muzzle geometry.

Machine motion requires real paid operation, structural eligibility, bandwidth,
fuel and Hex. Payment made for movement is reused for that round's operation;
the later attack does not pay operating upkeep a second time. Weapon-function
MP remains distinct from propulsion upkeep.

Airborne machines pay actual propulsion each controlled body turn, including
holds. No move or operation is granted by a disabled actuator or empty tank.
Hardware defeat/disablement or failed operation while airborne **rejects as
unsupported** because falling, collision and emergency landing are not yet
implemented. Flight acceptance is a locomotion/upkeep fixture with holding
opponents, not certification of full aerial combat.

## Remote control, delivery and smoke

Remote operation uses the actual transmitter's sourced Quality/range and current
positions. The mandatory endpoint policy requires a clear solid/body path;
moving a controller or shell cannot finish by silently breaking its link.
Third-party interposition can block later commands. Smoke is not treated as
transmission attenuation under this test policy. Continuous link behavior along
an entire movement path and radio/material exceptions are not certified.
Existing Guard-expiry rules remain unchanged; link checks do not invent a new
Shimmer termination rule.

Every executable weapon, condition source, counter, wake or support action needs
an actual owned source and an explicit qualified range/sight profile. Direct
delivery uses the first clear nearest footprint-cell ray. Closed supercover rays
include edge/corner contact, preventing diagonal cracks from granting access.
Other bodies block rays. Transparent solids permit sight but block delivery;
barrier/terrain contact damage is deferred rather than ignored.
Visual profiles also require actual visual access from the body/controller;
bound eyes do not silently satisfy it. Explicit nonvisual profiles are limited
to actual self/nearby utilities within five feet. Blind ranged targeting and
alternate sensory targeting remain unsupported.

Smoke applies the approved -2 Accuracy per intersected tile, including endpoints,
and blocks sight/direct delivery at -10 from smoke alone. Qualified Smoke Sense
ignores only the two occupied endpoint tiles. It requires an actual learned/
innate utility permission plus a declared qualification profile; no ability is
inferred from a name or granted for free. The modifier changes Accuracy inside
the action resolver, preserves the actual d20/natural-critical roll and does not
permanently modify the character.

Geometry rejects an illegal delivery before its attack/utility transaction.
Already paid readiness/propulsion can still have a real cost. Legal misses keep
their existing payment rules. Ongoing conditions and owed end phases continue;
an unreachable opponent does not automatically count as defeated.

## Reproduction and limits

Spatial trials use the same semantic entity/event sampler and actual controller
initiative as `encounter-1`. Unrestricted stationary maps with no orders reproduce
the old winners, HP, resources, budgets and combat metrics exactly. Spatial output
has its own digest/schema and adds movement/geometry diagnostics.

| Bound | Maximum |
|---|---|
| Map width / height / elevation levels | 32 / 32 / 8 |
| Occupied voxels per physical body | 16 |
| Bodies / machines / orders | 16 / 4 / 96 |
| Cases / paired trials / rounds | 4 / 1,000 even / 100 |
| Encounters per job | 4,000 |
| Geometry operations per sequence/query | 250,000 |
| Construction / total declared work | 2,000,000 / 50,000,000 |
| Request / stored result | 240,000 bytes / 8 MiB |
| Traces per case / events / trace bytes | 1 / 96 / 65,536 |

Conservative preflight includes path/ray work, remote checks, actual combat,
receipts and final snapshots. Large footprints/maps/round counts may require
smaller studies even when each individual shape is within its maximum.
Failed transactions still consume geometry work; resource rollback cannot reset
the operation budget. Checkpoints require identical source, scene, case, seed
and complete paired batches.

The existing one below-normal worker, pacing, 4-GiB target and 6-GiB Job Object
ceiling remain. Development checks use disposable state only.

## Remaining scope and deployment

M1 supports one active spatial encounter. Spatial reinforcement placement,
waves/intermissions, area shapes, terrain/shield durability, interception damage,
forced movement, falling/collision, reach-control procedures and mission events
remain for later spatial stages. Observation-limited tactics remain 4.3 work.
Broader component/discipline and status/medical qualification gaps are still open;
moving into 4.2 does not certify the entire 4.1 release.

PR #27's component optimizer is merged at
`46502a5e3ff0bb2f0479b535d04c72ac1d80fcb8`. Burning, encounter, optimizer and new
spatial source accumulate for one final guarded installation. Installed source
remains `e38a883`; no per-stage PowerShell step is needed.
See [validation](HP_SPATIAL_VALIDATION_2026-12-04.md).
