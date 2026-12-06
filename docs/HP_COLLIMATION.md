# Collimated fixed one-way walls

`hp-collimation-1` / `hp_collimation_job_v1`, milestone 4.2-M2f, adds a fixed
world wall to the merged typed direct-packet resolver. It is a permeable field
with BR and real operating costs, without structural HP or terrain collision.
This is a direct-attack foundation. Wall area packets and combined shield order
remain unsupported. Earlier engines, saved jobs and output meanings are frozen.

## Interface

| Action | Behavior |
|---|---|
| `hp.collimation.specification` | Strict scene, plan or query contract, limits and unsupported scope |
| `hp.collimation.query` | Read-only hardware/state, full-face light link, actual crossing, cover or packet preview |
| `hp.collimation.prepare` | Full source/inventory/geometry qualification and combined worst-case budget; zero trials |
| `hp.collimation.job.submit` | Paired direct-packet encounters on the existing protected worker |
| Existing `job.status/results/cancel/resume` | `collimation_encounters`, bounded pages and source/configuration-checked recovery |

The three contracts are exported under `schemas/hp-collimation-v1-*`. Eight
complete requests in `examples/hp-collimation-4.2/` include separate status and
weapon controls/preparation, wall/link/crossing and programmable status-cover
previews. Replace their example UUIDs for new submissions. A preview never pays
fuel, commits actions, runs trials, or creates a job/command-history record.

The scene wraps the complete `hp-interception-1` scene, adds one wall binding,
a bounded placement catalogue, actual owner control orders and explicit policies.
The unchanged constructors validate the complete character, source, equipment,
resource and spatial inventory. No missing damage/status source is fabricated.
The outer wall policy replaces personal-anchor behavior in this extension only;
inner frozen contracts retain the historical hardware and packet qualifications.

## Actual hardware and one-way behavior

One qualified handheld projector remains one Gadget and one Mount. Its complete
projector/Mount/Codex/Hex-Cell/filter assembly is retained. An additional actual
same-Quality handheld Collimator must have positive declared hardware Weight and
the sourced range multiplier 1.5. The passive attachment is separately accounted
in an owned assembly bound to the same actually equipped item. The item pays the
combined unique projector and attachment burden. This attachment representation
is a conditional manifest test, not a final recipe or Weight/price catalogue.

The Collimator replaces the creature-anchored field. This mode rejects personal
projection controls and admits exactly one wall/projector in the scene. It does
not silently combine walls, personal fields or physical shields. Other hardware
sizes, shared supplies, enhancements and complete recipe/anatomy certification
remain separate work.

Activation selects a declared world placement and the Kinetic or Energy mode,
spending the owner's one action and first upkeep. There is no extra activation
tariff. Later upkeep is paid once per wall on the owner's turn, regardless of how
many creatures stand behind it. Matching BR and operating cost use the unchanged
Quality ladder. Dedicated actual Codex/Hex routes, full payment, discharge limits,
ordinary Hex, source defeat and the existing free/paid own-turn mode rules remain.

The field intercepts a qualified direct attack only when its actual selected
delivery ray crosses toward the protected side and through the declared face.
Same-side fire, outward fire, attacks around an edge or above/below the face get
no interception. Orientation is geometric, not team-based: another eligible
creature on that side can also benefit. A wall grants no personal omnidirectional
protection to its owner. Turning or moving the owner does not move the face.

| Incoming packet | Behavior |
|---|---|
| Matching direct weapon HP | One full interception cost; raw damage loses BR before native armor/ER and critical arithmetic |
| Qualified Freeze, pure Binding, Sonic or ordinary Burning | Native source/fuel/medium/permission and susceptibility retained; matching buildup reduced by BR |
| Hybrid | Damage and buildup matched independently, one field payment for that eligible attack |
| Miss, outward/noncrossing or wrong type | No interception cost or reduction |
| Insufficient full field payment | Complete native packet passes, without partial debit/protection |
| Counter or ongoing tick | No retrospective interception or free status removal |
| Grenade/launcher/area packet or personal anchor control | Explicit scope rejection |

Status BR remains after native delivery/critical buildup under the inherited
declared test policy; this is not new critical-order canon. Pure Frayed-funded
Binding remains pure-only. Mounted Sonic retains native physical typing even if
its generic weapon label says energy. Actual source costs, one offensive attack,
controller budgets, body/Guard/status clocks and source/configuration identity
are conserved. No new source, maneuver, free attack or mana shaping is granted.

The wall adapter delegates actual packet math to the unchanged typed resolver.
Its temporary receiver association exists only during that packet, is cleared
even on failure, and is never a stored personal anchor. Source payment failure,
damage/status exceptions and nested startup commits retain atomic rollback and
correct receiver rebinding. Fully blocked Binding leaves no phantom source window.

## Explicit geometry and continuity tests

Each placement is a finite axis-aligned face on an internal voxel boundary.
`axis` selects x/y/z; `boundary` lies between cells `boundary-1` and `boundary`;
`low` and `span` select its two in-plane dimensions. A sign selects the protected
direction. At most eight placements and sixteen tiles per placement are admitted.
These are computational experiment limits, not approved wall-size statistics.

Crossing uses exact rational segment/plane arithmetic and closed rectangle edges
on the same actual ray chosen by the native delivery resolver. It does not infer
full-body coverage from a visual rectangle. Diagonal/rounded walls, apertures,
fine anatomy and area distributions remain unavailable. Placement tiles must fit
the actual map without solid-terrain intrusion.

The approved handheld Collimated range is 45 feet. The declared link test checks
every face-tile center against the actual emitter position, with exact squared
range comparison and closed rational-endpoint voxel light rays. Opaque terrain
and intervening bodies can interrupt the link; transparent solids transmit light.
The inherited five-smoke-cell link cutoff is an explicit test. The emitter and
bodies touching the face are excluded from endpoint body occlusion, allowing
ordinary passage through the permeable face. That voxel endpoint convention is
a declared test, not new transparency/anatomy canon.

Every committed movement route cell is checked. If the owner temporarily loses
range or light, the wall ends even when both movement endpoints have valid links.
Restored range/light never reattaches it automatically. Reactivation pays an
actual action and first upkeep. Active reorientation/relocation rejects; use
deactivation and a new activation to select another prepared placement.

Nothing is inserted into the solid map, pathfinding obstacles or shield HP.
Creatures can cross the field normally. It does not trap, grapple, push, clear
rubble or provide collision damage. Actual full obstructions still block attacks.
Existing programmable directional cover continues to affect explicitly qualified
direct weapon/status hit and confirmation checks. A cover-induced miss pays no
interception cost. No area/save, armor, Pressure or stored Agility bonus is inferred.

Owner startup completes actual body and movement, link checks/upkeep, then wall
control orders, before existing utilities/offense. All controls use the same
actual action budget. This phase and source-defeat behavior remain explicit tests.

## Work, recovery and rollout

Preparation combines base combat, movement, all-face continuous light checks,
cover and direct packets under the existing 250,000-step geometry and 50-million
work ceilings. Payload, trial/round/entity, trace, result/page, queue, cancellation
and storage limits remain. Larger shapes/studies may require smaller batches or
shorter encounters; the worker still enforces its runtime geometry budget.

The unchanged four outer tools, version 4.0.0 / primary `research-1`, single
below-normal worker, 4-GiB target and 6-GiB ceiling remain. No runtime data,
credentials, launcher or service is changed. Installation stays deferred to the
final guarded bundle. See [validation](HP_COLLIMATION_VALIDATION_2026-12-05.md)
and `hp-collimation-canon-manifest.json` for exact source/evidence.

PR #33 is merged at `ceab3e81c102eb229283948a55f4bb09287d7535`.
This extension is another major engine review unit. General spell/status areas,
Collimated multi-target packet accounting, multiple walls/fields, physical shield
ordering, other projector sizes, Hardlight, hostile anchors, medical calibration,
collision/structure detail and tactics remain incomplete. No canon update or
full Orbcraft balance result is claimed.

## Merged status and next review unit

PR #34 is merged at `4c39481b524e91b20d598759df8d090eff336d1c`.
The [hostile-anchor continuation](HP_HOSTILE.md) is a separate creature-anchor
mode; it does not combine Collimator walls with hostile fields or change this
engine. Installation remains deferred to the final bundle.
