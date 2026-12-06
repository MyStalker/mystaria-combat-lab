# Typed status, hybrid and physical-burst interception

`hp-interception-1` / `hp_interception_job_v1`, milestone 4.2-M2e, adds qualified
incoming condition packets and frozen physical grenade/launcher bursts to the
projected-field and programmable-cover layer. Earlier engines remain unchanged.
This is a bounded compatibility foundation, not general spell areas or a final
shield/barrier interaction model.

## Interface

| Action | Behavior |
|---|---|
| `hp.interception.specification` | Strict scene/plan/query contracts, limits and unsupported scope |
| `hp.interception.query` | Read-only field, projection, cover, typed packet, status-cover or blast preview |
| `hp.interception.prepare` | Validate full inventory, actual sources, geometry and combined work; zero trials |
| `hp.interception.job.submit` | Paired protected-worker typed interception encounters |
| Existing `job.status/results/cancel/resume` | Source/configuration-checked paging and recovery; `interception_encounters` progress |

Three schemas live in `schemas/hp-interception-v1-*`. Seven complete requests in
`examples/hp-interception-4.2/` include separate status/blast preparation and
control jobs, plus packet, status-cover and area previews. Replace example UUIDs
for new submissions. Previews and preparation spend no actions/fuel and create
no jobs or command history.

The scene wraps the previous projection contract and adds explicit `packets`
and policy records. Every condition strategy requires a qualified source binding;
missing bindings reject before queueing. The full launcher/encounter constructor
validates actual combat, inventory, permissions, resources, susceptibility and
geometry. The unchanged projector/cover constructor independently qualifies the
same hardware/body manifest through a delivery-free view. The complete validated
encounter is retained; omitted delivery validation is never substituted for it.
The inner frozen policies describe hardware qualification; the explicit outer
interception policy governs the added packet behavior in this engine only.

## Typed direct packets

| Native family | Eligible buildup component | Current qualification |
|---|---|---|
| Freeze | Energy | Native pure or hybrid spell; actual damage component retains its declared physical/energy type |
| Binding | Physical | Existing pure Frayed-funded Draped thread Binding only; synthetic hybrid Binding still rejects |
| Sonic | Physical | Actual qualified spell/projector, susceptibility and controller handling |
| Ordinary Burning | Energy | Existing ordinary red fire/Flame Projector; native pure or hybrid delivery |

Mounted Sonic retains native physical mitigation and mounted Flame Projectors
retain native energy mitigation; a generic weapon label does not change either.

Source bindings explicitly confirm eligible crossing and provenance. They do not
grant new learned abilities, medium, personal mana shaping, hardware, status
susceptibility or delivery permission. Native MP/Frayed costs, expiry, Channel
Limit, hardware discharge, actual operator/body requirements and action budgets
remain binding. Sleep, psychic/internal effects, other status families and
nonintercepted maneuvers are not mapped onto an eligible damage type.

A successful eligible hit pays the projector owner's full fixed interception
cost once, including when both hybrid components qualify. Damage and status are
then handled independently:

| Component | Reduction point |
|---|---|
| Matching damage | Subtract BR from raw HP damage, minimum zero, before ordinary armor/ER and critical multiplication |
| Matching buildup | Compute the native pure/hybrid and critical buildup, then subtract BR, minimum zero, before the existing threshold/application |
| Wrong-type component | Retain the complete native packet |

The status/critical ordering above is an explicit test policy, not a new canon
ruling. Existing pre-damage status-basis and shared-body policies remain. For
example, physical ice damage and energy Freeze buildup match different modes;
one ordinary field does not gain dual protection. The native source profile is
not weakened to approximate both components, which would incorrectly rescale
status Power.

Misses and ineligible components pay no interception charge. Insufficient full
field fuel/discharge passes the complete attack without partial protection or
debit. Native source payment still follows its ordinary hit/miss rules. A paid
zero-result interception remains full price. Fully blocked buildup creates no
new status or duration refresh; fully blocked Binding leaves no phantom source
window. Existing independent Binding-source conflicts remain unresolved and
retain their native rejection.

Condition receivers are rebound to the current Session after fresh trials and
atomic commits, including nested startup controls. A failed source transaction,
damage exception or status application rolls back source fuel, field fuel,
budgets, HP, buildup and metrics together. No extra random draw is introduced.

## Physical grenade and launcher bursts

Existing prepared grenade inventory, actual equipped launcher hardware, ready
slots and one-action shared offensive commitment remain. One burst uses the same
shared attack/confirmation dice and immutable exposure/cover snapshot, with one
check/application per real recipient. Native armor/AP, friendly exposure,
cockpit protection and shared Stonewall durability are preserved. A launcher
routes through the same typed burst resolver and consumes one ready slot and one
existing item, without creating ammunition or another attack.

For an eligible successful physical burst check, each protected target's Kinetic
field pays once and reduces that recipient's raw damage before ordinary burst
armor and critical arithmetic. Energy fields do not gain physical protection.
All recipient fields and their payments are resolved before any blast damage;
defeating a projector owner later in that same blast cannot retroactively undo
the already qualified defense. This simultaneity snapshot is an explicit test.

The burst center is the incoming packet origin. A center inside the target's
occupied footprint does not cross its field and grants no automatic mitigation.
This is a declared voxel-origin test; interception of an inert thrown carrier
before detonation, precise sub-voxel placement and other blast shapes remain
outside this stage.

**Half-damage compatibility boundary:** the frozen anti-armor prototype can deal
half damage when its recipient hit check fails. This stage retains that native
half packet unchanged and pays no interception charge for that miss. It does not
silently reinterpret the failed check as successful interception. The final
area/save-versus-barrier rule remains open. Anti-infantry misses retain zero
damage. These are explicit frozen HP-prototype compatibility tests, not a general
current-game area-save conversion or a final balance result.

## Cover and timing

The existing bounded programmable cover expressions also apply to explicitly
qualified direct ranged status sources. Direction, actual exposed ray and
best-bonus-only rules remain, including hit and critical-confirmation checks.
A cover-induced miss spends no field interception fuel. Cover changes no stored
Agility, initiative, Pressure, armor or damage and grants no automatic area/Reflex
bonus. Actual full obstruction still rejects delivery.

Owner turn startup now completes actual body start and movement, field link
checks/upkeep and scripted field controls, then scripted ordnance. Ordinary
encounter utilities/offense follow. Each action still uses the same controller
budget. This exact phase is a test policy; it prevents ordnance from silently
preceding the field activation/upkeep it is meant to use.

Existing ongoing Burning ticks and lawful counters are not incoming crossing
attacks. They receive no retroactive BR, status removal or interception charge.
An active field does not extinguish an already burning body or supply a free
counter. Existing proper-body clocks, native immunity and actual resources remain.

## Limits and rollout

Existing map/entity/round/trial, payload, trace, result/page and queue limits remain.
There are at most 32 qualified packet sources. Preparation admits one combined
base/projection/status/cover/burst geometry budget plus conservative validation,
expression and packet work. Per-recipient transaction IDs are bounded digests.
Snapshots retain immutable source/configuration/seed identity, typed policies,
packet provenance, source/field spending and actual HP/status results.

The frozen hardware adapter currently qualifies one declared projector per owner;
different owners may each supply a field. This is an implementation restriction,
not a new equipment rule or a prohibition on future multi-projector builds.

The same version 4.0.0, primary `research-1`, four outer tools, below-normal single
worker, 4-GiB target and 6-GiB ceiling remain. See
[validation evidence](HP_INTERCEPTION_VALIDATION_2026-12-05.md) and
`hp-interception-canon-manifest.json`. PR #32 is merged at
`621818ea675b76e4a98f6453d9f14b8223fbade4`. This major extension is a separate
review unit; installation remains held for the final guarded bundle.

General spell areas, status grenades, hostile/outgoing anchors, other sizes,
Collimated walls, Hardlight, physical-shield ordering, complete recipes/anatomy,
medical/chronic Hex, finer collisions/structures, spatial waves and tactical
reasoning remain incomplete. No canon update or full Orbcraft balance claim is made.

## Merged status and next review unit

PR #33 is merged at `ceab3e81c102eb229283948a55f4bb09287d7535`.
The [Collimated continuation](HP_COLLIMATION.md) adds a separate fixed-world,
one-way direct-packet wall mode without changing this engine. Installation
remains deferred; area/shield ordering is still open.
