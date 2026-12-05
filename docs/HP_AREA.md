# Current-HP grenade bursts and shared Stonewall

`hp-area-1` / `hp_area_job_v1` is the independently reviewable 4.2-M2a
substage over frozen `hp-spatial-1`. It adds actual consumable physical grenade
bursts, friendly exposure and destructible pre-existing Stonewall cover. It uses
the common HP, Guard, armor, condition, Stability and controller budget resolver.
This is conditional numerical coverage, not a complete 4.2 release or a new
grenade catalogue. Version 4.0.0, research-1 and the four outer tools are unchanged.

## Interface

| Nested action | Result |
|---|---|
| `hp.area.specification` | Strict scene/plan/query contracts, bounds and unsupported mechanics |
| `hp.area.query` | Read-only grenade/center delivery and blast exposure preview; no actions or trials |
| `hp.area.prepare` | Read-only case validation, provenance receipts and conservative combined work |
| `hp.area.job.submit` | Paired seeded encounters on the existing protected worker |
| Existing `job.status/results/cancel/resume` | `area_encounters` progress, paged receipts/traces and exact source/config recovery |

The three schemas are exported under `schemas/hp-area-v1-*`. Three complete
four-tool requests in `examples/hp-area-4.2/` show preparation, preview and a small
open-versus-Stonewall control. Replace example UUIDs before new submissions.
Preparation and preview create neither jobs nor command history. A preview
describes current geometry, not future stock, action availability or success.

## One consumable attack

The scene declares a finite stock of independently qualified, self-contained
physical grenades. Each item has its own printed Accuracy, Power, AP and radius;
the thrower's attributes and training do not increase its output. Numeric
ratings, equivalent-level benchmarks, price, equipment burden and complete
assembly legality remain conditional inputs. No personal mana is spent. Only
independent biological throwers are supported; machine hands, occupied-cockpit
throwing, launcher equipment, mines and colored/status payloads reject by scope.

Drawing spends one actual action and permits one held grenade per body.
Throwing the held item spends one action and the controller's one offensive
commitment, then consumes one item even if all targets defend or the area is
empty. No recipient spends an additional thrower action or item. The common
commitment kernel applies Quick's -2 Accuracy once. Hand delivery is bounded
to the approved 30-ft reference without STR scaling. Real arm Binding, Sleep,
stun/incapacitation, sight, solid terrain/body obstruction and smoke apply.
Drawing alone does not require visual detection.

Fixed item Accuracy replaces the personal attribute/training rating, while actual
temporary d20 modifiers (including Sleep I), sightline smoke and the one-action
penalty still apply once. The same modified bonus applies to critical confirmation.
One attack die is compared separately against each actual recipient's
10 + current Agility. The frozen current-HP natural-1/20 and confirmation kernel
is reused; sharing the confirmation die across recipients is an explicit test
policy. Anti-armor defense success retains half damage; anti-infantry success
negates damage. Anti-armor subtracts AP from actual armor; anti-infantry doubles
actual armor and cannot carry an unused AP override. This implementation floors
after armor and the half/critical multiplier under named rounding policies.
No universal spell Reflex save or arbitrary grenade status effect is inferred.

Scripted orders execute after paid movement/upkeep and before utilities, on the
actual owner's turn. They share the same budget as machine control, attacks and
all other actions. Failed placement leaves the held item and offensive budget
unspent; a successful prior draw remains spent. Attack state commits atomically,
so an unsupported airborne failure or actual damage-resolver exception cannot
partly consume stock, HP or wall durability.

## Area and obstruction

The named geometry policy uses five-foot voxel-center spheres, clipped to the
declared map. Actual 3-D footprint intersection and closed supercover rays
determine exposure. Each physical entity is applied once, independent of its
footprint size, team or whether it is the thrower. Bodies do not shield other
bodies from the blast under this explicit test policy. Solid terrain and actual
Stonewall cells do. There is no diagonal corner leak or propagation around walls.

All recipients and wall coverage are determined before any blast damage.
An intact closed cockpit protects its real occupant; the existing breached-shell
cover bonus applies after the real integrity threshold. A wall or shell destroyed
by this blast cannot expose a previously covered body to the same blast. Corpses
remain movement/delivery obstacles as in M1, but do not acquire a new blast shield.
Smoke affects aimed hand delivery, including endpoint tiles and the -10 cutoff;
it does not become physical blast armor or grant new blind targeting permission.

## Shared Stonewall durability

Only pre-existing, supported, nonbearing Stonewall profiles are included. Each
has disjoint physical cells, one HP pool and material-tier Armor supplied with
provenance. Overlap with real bodies, terrain or other walls and floating wall
columns reject. Walls immediately affect paths, direct delivery and remote links;
an invalid initial remote-control link rejects before queueing.

One qualifying blast damages a wall once, never once per occupied cell.
After material armor/AP, a blast encompassing every wall cell deals full wall
damage; lesser coverage deals half, with the explicit floor-after-half policy.
Wall objects have no invented Agility roll. Partial damage persists. At zero,
the entire nonbearing wall stops blocking under a named destruction test;
partial breaches, load-bearing collapse, debris and damage through ordinary
direct-attack wall targeting are not implemented. This is not a new rule for all
ordinary buildings. Stonewall formation, forced displacement, Burial and Arcane
Disruption are not silently simulated.

## Bounds and reproducibility

The old map/entity/round limits remain. Added limits: 16 grenade stock entries,
32 scripted orders, eight walls, 128 total wall cells and six-cell blast radii.
Preparation accounts combined paths, delivery, volume and exposure rays within
one 250,000-step geometry ceiling and the existing total work/result limits.
Traces stay bounded to 96 outer events/64 KiB; stored results stay at 8 MiB and
pages at 1 MiB. Each trial owns fresh inventory, wall durability and board state.

Entity-addressed paired rolls use separate grenade attack, confirmation and
per-body Stability addresses. Immutable configuration/source pins, complete
paired checkpoints, cancellation and adapter-restart history use existing storage.
Metrics distinguish thrown items, per-body exposures and wall damage; multiple
recipient hits can exceed attack attempts for a single blast.

## Validation and rollout

`scripts/validate_hp_area.py` runs the focused contracts and one actual disposable
Windows worker acceptance. CI additionally independently validates Draft 2020-12
contracts and runs the full required Windows regression/native gates. Read the
dated validation report for exact executed source and evidence. Small acceptance
fixtures are not a balance experiment or a completed equipment qualification.
Disposable interface/area acceptance waits allow up to 180 seconds total while
requiring real completed-encounter progress within 60 seconds. Repeated status or
heartbeats cannot extend either bound; worker exits and failures surface directly.
This only changes developer waits, preserving trial counts and worker protections.

PR #28 is merged. All new stages remain held for one final guarded installation.
No live source, records, launcher, connection, credentials or resource ceilings
are changed by this development. Next M2 work remains source-specific spell and
weapon areas, shields/projectors, displacement/collision and partial structures;
spatial groups/waves, objectives and observer-limited tactics follow separately.

## Reviewed continuation

PR #29 is merged at `25a4b541812300f1917013d2db62b2126f581f27`.
The frozen hp-area-1 interface remains unchanged. Separately opt into
[hp-launcher-1](HP_LAUNCHER.md) for qualified QI mechanical launcher delivery.
Installation stays deferred; this is not a complete spatial release.
