# Hostile projector anchoring and outgoing packets

`hp-hostile-1` / `hp_hostile_job_v1`, milestone 4.2-M2g, adds contested biological
anchors to the existing handheld projector. A successful hostile anchor provides
ordinary matching incoming protection and reduces matching outgoing direct
attacks from the anchored body. It does not grapple or restrict that body's
movement, attacks or controls. Earlier engines, examples and result meanings stay
frozen. This is a conditional direct-packet foundation, not full barrier stacking.

## Interface

| Action | Behavior |
|---|---|
| `hp.hostile.specification` | Strict scene/plan/query contracts, limits and unsupported scope |
| `hp.hostile.query` | Read-only field, projection link, numerical hostile-save, packet or programmable-cover preview |
| `hp.hostile.prepare` | Validate complete actual inventory, sources, controls and combined work; zero trials |
| `hp.hostile.job.submit` | Paired source-checked contested-anchor studies on the existing protected worker |
| Existing `job.status/results/cancel/resume` | `hostile_encounters`, bounded pages, checkpoints and unchanged historical records |

Three schemas are exported under `schemas/hp-hostile-v1-*`. Eight complete
requests in `examples/hp-hostile-4.2/` include status/weapon preparation, field,
save and status-cover previews, two direct-packet control jobs and an eight-trial
resistance control. Replace their UUIDs for new submissions. Queries and
preparation commit no actions, pay no fuel, run no trials and create no job or
command-history record. A save preview accepts two explicit illustrative rolls;
actual encounter orders do not accept handpicked rolls. The protected worker
samples both target rolls through the native event-addressed d20 sampler.

The outer scene wraps the complete typed-interception scene and adds one sourced
operator Attack-basis record, owner control orders and explicit test policies.
Full native character/body/source/resource/equipment/geometry constructors still
validate the actual inventory. Frozen inner policies describe the inherited
hardware and packet qualification; the outer policy governs the added hostile
contest and outgoing behavior in this extension only.

## Actual target and action qualification

Exactly one declared handheld projector is admitted. Its real owned/equipped
projector, Mount, dedicated Codex, Hex-Cell and filter retain their existing
Weight, discharge, costs and resource routes. No new ability, learned permission,
personal mana shaping, supply, attack or secondary action is granted. Projector
BR and fuel remain hardware-defined. Its owner's attributes do not amplify BR.

The existing willing path accepts a same-team self/ally or independent allied
unoccupied one-voxel machine with explicit willingness. The hostile path accepts
an opposing independent biological one-voxel body. Occupied pilots/shells,
hostile machines, larger targets, mixed fields and additional projectors reject
at this stage; their Reflex/controller/coverage qualification is not inferred.
An actual Collimator on the selected equipped projector rejects creature-anchor
operation. Use the separate Collimated wall mode for that device configuration.

A hostile attempt requires the actual open owner turn, available arm/hardware,
eligible living target, continuous actual 30-ft Line of Light, usable source and
shared action/offensive budget. Bound arms, incapacitation and blind hostile
selection reject. Guessed-tile hostile selection is outside this foundation.

One hostile attempt consumes one action and the turn's offensive attack even
when resisted. The common native commitment kernel calculates the one-action
Quick penalty once and prevents an extra weapon, spell or hostile attempt after
that commitment. It supplies commitment arithmetic only: no synthetic damage is
applied by the projector's temporary hardware-action record. Willing activation
retains its ordinary nonoffensive one-action behavior.

## Reflex procedure and declared test policies

The approved source procedure is a disadvantaged target Reflex save against
`10 + operator's applicable Attack`. The current explicit implementation uses:

| Step | Current behavior |
|---|---|
| Operator basis | Declared actual `physical_accuracy` or `magical_accuracy` from the qualified owner interface, with provenance |
| Modified Attack | Apply native one-action Quick -2 and actual projection-ray smoke penalty once; retain native applicable status modifiers |
| DC | 10 plus that modified Attack |
| Target modifier | Native `stats.reflex`, including legitimate Reflex-specific and current status/Pressure modifiers |
| Disadvantage | Lower of two actual raw d20 target rolls |
| Save | Selected roll plus native Reflex at least DC; ties save |
| Raw extremes | No additional automatic natural-1/20 save rule in this declared test |

This preserves universal Accuracy/Agility without copying unrelated weapon-profile
bonuses, direct-defense cover, Evasion-only bonuses, Poise or initiative-only
bonuses into the save. The applicable Attack-basis selection, exact Quick/smoke
DC integration and raw-extreme save policy remain declared tests where further
projector-specific calibration is needed. No new opposed attack roll, critical,
Poise contest or separate Reflex training is introduced.

**Resisted-attempt fuel boundary:** the full first upkeep must be available for
a legal attempt. On a failed target save it is actually spent once and starts
the field; on a successful target save, only the offensive action is spent and
no MP or Hex is committed. This is an explicit test policy pending a final ruling
on resisted activation fuel. A copied native payment transaction checks complete
availability; its exact resource/metric objects commit only when the field
anchors. There is no spend/refund cycle, fractional protection, free activation
without fuel or duplicate waste. Ordinary successful activation has no additional
activation tariff beyond first upkeep.

## Incoming and outgoing resolution

An active hostile field keeps its actual target independently of the recipient
of any outgoing attack. Link checks always refer to that anchored body. Moving
or aiming at another receiver never retargets the field. Incoming attacks can
therefore protect an enemy from the projector owner's own allies: that is an
actual tradeoff of the approved hostile field, not selective team immunity.

| Packet | Behavior |
|---|---|
| Incoming matching direct attack on anchored body | Ordinary typed BR reduction and one full fixed owner interception charge |
| Outgoing matching direct attack from hostile anchored body | Same independent HP/buildup BR and one full fixed owner charge |
| Outgoing attack from willing protected body | Passes freely |
| Hybrid | Damage and eligible buildup matched independently for one field charge |
| Miss, wrong type, counter or ongoing tick | No inferred interception charge or retroactive removal |
| Insufficient full field fuel/discharge | Complete native packet passes without partial debit or protection |
| Source body outside the anchor | Not suppressed merely because a controller is related to the anchor |

Raw HP BR remains before ordinary mitigation/critical arithmetic; status BR stays
after native delivery/critical buildup under the inherited explicit test. Native
Freeze, pure Frayed-funded Binding, Sonic and ordinary Burning retain actual
source permissions, medium, fuel, Channel Limit, susceptibility, HP/Guard and
body clocks. Outgoing suppression does not globally weaken a source profile or
alter another attack. Fully blocked Binding leaves no phantom source window.

The adapter temporarily associates one actual direct packet with the field,
delegates unchanged native packet math, and restores its real anchor even on
failure. Source-payment failure and damage/status exceptions roll back source
fuel, field fuel, HP, status, budgets and metrics together. Receivers rebind after
nested control and ordinary atomic commits. Save attempts, anchors, resists, and
paid incoming/outgoing interceptions have separate metrics.

## Continuity, limits and rollout

The same actual range/light link is checked at each committed movement route
cell and event. Owner or target movement can break it; restored range/light does
not reattach automatically. The target remains free to move out of range and
perform otherwise legal actions. Retarget by deactivation and a new activation
or actual hostile contest. Normal owner upkeep and free/paid own-turn mode
controls remain. Owner/target defeat and startup phases retain explicit tests.

Startup completes actual body/movement and field upkeep, then these control
orders before native utilities/offense. Every control uses the actual shared
budget. Preparation combines combat, controls, stable links, movement and cover
under the existing 250,000-step geometry and 50-million work limits. Existing
trial/round/entity, payload, trace, result/page, queue, storage, cancellation,
source/configuration and seed limits remain. No database migration is required.

The same version 4.0.0 / `research-1`, four outer tools, single below-normal
worker, 4-GiB target and 6-GiB ceiling remain. See
[validation](HP_HOSTILE_VALIDATION_2026-12-05.md) and
`hp-hostile-canon-manifest.json`. [PR #35](https://github.com/MyStalker/mystaria-combat-lab/pull/35)
is merged at `2cc2e08d0ff8f929574104d38b7584cd0c601a57`. This reviewed stage is published on
main; installation remains held for the final guarded bundle.

Area/grenade/launcher packets reject in this new mode because outgoing origins,
multi-target charges and combined field/shield order remain unresolved. The older
physical-burst engine remains separately available. Multiple fields, Collimated
coexistence, Hardlight, other projector sizes, hostile machines/occupied bodies,
general spell areas, medical/chronic status, collisions/structures, spatial waves
and tactical reasoning remain incomplete. No canon or full balance result is
established by this implementation.
