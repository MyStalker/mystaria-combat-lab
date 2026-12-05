# Self-anchored Barrier Projectors for direct weapon damage

`hp-barrier-1` / `hp_barrier_job_v1` is the 4.2-M2c self-field foundation over
frozen `hp-launcher-1`. It executes handheld Kinetic/Energy Barrier Projectors
on independent one-voxel biological bodies, using actual equipped hardware,
Codex fuel, Hex accounting and the existing HP/armor/Guard resolver.

This is conditional numerical coverage, not complete shield or projector
qualification. Ranged ally/hostile anchors, Collimated walls, status/hybrid
buildup, area/grenade/launcher interception, Hardlight and physical-shield
ordering remain unsupported. They are rejected or excluded before execution.

## Source-approved handheld outputs

| Quality | BR | MP per active owner turn and per eligible hit |
|---|---:|---:|
| Junk | 25 | 0.5 |
| I | 50 | 0.75 |
| II | 80 | 1.25 |
| III | 120 | 1.75 |
| IV | 160 | 2 |
| V | 200 | 2.5 |
| VI | 240 | 3 |

BR and native cost come from actual projector Quality, independent of the
operator's INT, END, training or spell Power. This stage does not derive a
complete hardware Weight, recipe, racial size or anatomy catalogue.

## Interface

| Nested action | Result |
|---|---|
| `hp.barrier.specification` | Strict scene/plan/query contracts, limits and unsupported scope |
| `hp.barrier.query` | Read-only actual hardware, BR, native cost, stored fuel and state preview |
| `hp.barrier.prepare` | Qualify the manifest, direct-weapon scenario and bounded work; zero trials |
| `hp.barrier.job.submit` | Paired protected-worker encounters with real field controls and fuel |
| Existing `job.status/results/cancel/resume` | Progress in `barrier_encounters`, pages and source/config-checked recovery |

Three contracts live in `schemas/hp-barrier-v1-*`; three complete requests in
`examples/hp-barrier-4.2/` demonstrate preparation, preview and paid/inactive
controls. Replace sample UUIDs before new submissions. Previews/preparation
create no jobs or command history and spend no actions or resources.

## Real hardware and controls

Each field binds a real owned handheld projector, one distinct capacity-one
Gadget Mount, dedicated Codex, Hex-Cell and filter in one equipped assembly.
The ordinary loadout constructor charges every actual component's Weight.
Distinct modules and declared mount/power/filter/Cell routes are required by
this test manifest. Their precise recipe and module weights remain conditional
inputs, not new canon. Missing hardware, fake output, uncharged equipment,
personal/enchantment funding and multiple equivalent self fields reject.

Initial fields are off. Activation costs one actual action and the full first
upkeep, with no separate activation charge. Voluntary deactivation costs one
action and no extra fuel. Automatic upkeep occurs once on each subsequent
owner turn, after the common body-start phase and before utilities. This exact
phase is an explicit timing test. Failed upkeep ends the field; failed initial
payment leaves activation actions unspent.

Select Kinetic or Energy at activation. An active field may switch once free
at the beginning of its owner's turn, before any paid action, or for one action
later on that turn. The exact beginning-turn boundary is named policy. Switching
never retroactively protects an earlier hit and does not refresh free actions.
Field Shaper and Dual-Field hardware are not silently granted.

Controls use the actual available operator/arm and shared action budget. An
already active field needs no active block action and continues to protect a
living unconscious, prone or Trapped body. Automatic upkeep does not require a
new conscious command. Ending a self-body field when its body is defeated is
an explicit test policy, not a ruling for projected fields on dead objects.

## One paid interception

For an actual committed successful direct weapon hit, Kinetic matches physical
damage and Energy matches energy damage. The field subtracts BR from raw
damage, minimum zero, before ordinary armor/ER and the existing post-mitigation
critical multiplier. Ordinary AP does not bypass separate BR. Accuracy,
confirmation, armor/AP and Guard routing otherwise retain the common resolver.
The field has no shield HP pool and does not change Agility or Poise.

Each eligible hit pays one full interception charge, independent of damage or
amount prevented. Misses, wrong-type packets, blocked geometry and uncommitted
attacks pay none. If full stored fuel or discharge is unavailable, the entire
attack passes through; no partial debit or partial BR. The field remains active
until a later failed upkeep or another valid ending condition.

Protected friendly outgoing attacks pass freely. Incoming eligible friendly fire
still meets the field. Current independent nonoverlapping one-voxel source/target
geometry supplies the direct crossing; no field traversal is inferred for
internal damage, ongoing ticks, structural Anchors, maneuvers or status packets.

Only the selected incoming raw profile is adapted, inside the outer atomic
combat transaction. Actual damage is still applied by the unchanged common
resolver. If attack legality, source payment or damage resolution fails, the
candidate interception is rolled back with the attack. No source weapon is
permanently weakened, no extra roll is made and no prior hit is re-evaluated.

## Fuel, limits and persistence

Upkeep and interceptions share the real Codex discharge clock. This first
substage requires dedicated field supply; mixed-consumer payment ordering is
not silently decided. Existing fractional filter capture, Cell room/recharge
and escaped environment-only Hex accounting are reused as explicit policy.
No new medical/chronic Hex model or rate rounding is introduced.

Existing map/entity/round/trial limits remain. New bounds are eight self fields,
32 control-turn scripts and two control attempts per script. Preparation adds
field upkeep, controls and potential intercept work to the existing geometry
and combat estimates, within the same total work, trace, stored-result and page
ceilings. Fresh trials start with independent fuel and inactive fields.

Snapshots retain exact source, configuration, scene, seed and complete paired
checkpoint identity. Changed source/configuration rejects resume; cancellation,
paging and adapter restart use existing storage. The actual below-normal single
worker, 4-GiB target and 6-GiB Job Object ceiling are preserved.

## Validation and rollout

`scripts/validate_hp_barrier.py` checks synchronized contracts/examples, focused
behavior and actual disposable Windows worker execution. CI independently
validates Draft 2020-12 contracts and runs the full historical/native gates.
See [validation evidence](HP_BARRIER_VALIDATION_2026-12-05.md).

PR #30 is merged at `3c044b74de60f39e29ddf8a55f23473984749e87`. This major
combat extension is a separate review unit. Installation stays deferred to one
final guarded bundle. Version 4.0.0, primary `research-1` and the exact four outer
MCP tools remain unchanged. No new canon or balance verdict is established.

## Reviewed continuation

PR #31 is merged at `00a0a97c343bfc9bf59c791b21cba43e45369308`.
The separate [projected-field/programmable-cover stage](HP_PROJECTION.md) adds
explicit targets and qualified cover without changing this frozen self-only interface.
Area/status interception, hostile anchors, Collimated walls and shield ordering remain open.
