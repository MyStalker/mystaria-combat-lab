# Coordinated Hardlight loadouts

`hp-hardlight-1`, milestone **4.2-M2i**, adds qualified Armor, Shield and Weapon
Projectors to actual current-HP spatial encounters. Each remains a separate
positive-Weight Gadget, Mount and Focuser. One assembly control action can change
any or all installed outputs. Existing combat engines and their arithmetic are
unchanged. This is a new research mode, not final balance or recipe certification.

## Approved behavior and real transactions

The owning reference is the November 27 Hardlight approval/correction sequence in
`40_Kobold_Technology_and_Orbcraft.md` at the source revision recorded in
`hp-hardlight-canon-manifest.json`. Later corrections supersede the single-projector
loadout proposal. No canon files were changed.

Each actual projector pays one-third of the matched three-Medium-projector rate,
multiplied independently by Light **0.75**, Medium **1**, or Heavy **1.5**. A QV
personal Codex has **45 MP**: all three Medium outputs cost **1.5 MP/round**;
two cost **1**, one **0.5**. Output class changes fuel only. This mode validates
actual matched handheld/personal Codex capacity and hardware provenance. The
published rates include the complete approved size/Quality table; other wielder
and size qualifications are not silently admitted.

The shared ledger performs one complete loadout transaction with actual stored
color, discharge and Hex containment. Competing draws consume the same limits.
Exact rational values are retained internally, including recurring costs such as
**1/12 MP**; receipts include `mp_exact` numerator/denominator pairs. Display and
aggregate metrics use ordinary JSON numbers. A failed activation spends no action,
fuel or partial equipment. Failed subsequent full upkeep ends all active outputs.
Actual hardware burden, ordinary eligibility and one shared offensive commitment
remain in force. One control action grants no additional attack.

Armor uses the stronger equivalent fitted worn/projected physical AR, preserving
the existing training contribution. Standard armor adds no ER. Weapon forms use
actual resolved conventional physical reference profiles, native training,
ordinary AP and damage, and real melee reach capped by projection range. A Weapon
Projector can become a shield, with no simultaneous weapon output. The dedicated
Shield Projector is independent. Grip sums are checked; duplicate shields reject.
There is no detached arrow/bullet platform, free fallback weapon or inherited
material enchantment. Ordinary manual use has no blanket INT Integration gate.

## Explicit research boundaries

Qualified users are independent one-voxel biological bodies. Every rig has actual
equipped hardware, separate Mount/Focuser routes, power/waste connections and
positive accounted Weight. Multiple supported forms require actual Field Shaper
hardware. The declared Fabrication allowance and handheld/worn-suit Mount cap both
apply. Form thresholds, remaining hands, fitted coverage, conventional profiles,
generalist HP, projection range and hardware recipes remain sourced conditional
inputs. This is not an anatomical/manufacturing certificate. Magic Handling and
mounted/occupied or other-size users explicitly reject.

Hardlight shield maximum HP is the integer floor of generalist reference HP/6 for
Light/Medium and /3 for Heavy: one-third the corresponding conventional HP. The
floor and exact refresh phase are **experimental policies**. The current direct
physical test absorbs post-armor, post-critical HP damage before the unchanged
native HP/Shimmer resolver. Overflow uses that resolver, including existing Guard
break behavior. This order is not claimed as approved combined shield sequencing.
No status, energy, area, facing, shield bash, conventional shield or Barrier
Projector ordering is certified. Incoming statuses and ongoing effects gain no
retroactive removal through this shield.

Paid owner-start upkeep renews active shield HP once. Changing shape, deactivating
or reactivating cannot grant additional shield HP during that same owner turn.
Changing several outputs costs one action; the current explicit tariff test pays
positive increases in active round cost, gives no refunds, and pays full upkeep
on later owner starts. Current automatic upkeep follows native body start/movement,
then controls run before utilities/offense. These timing/adjustment tests remain
open for author calibration; numerical candidates are not made canon here.

## Interface and verification

| Action | Behavior |
|---|---|
| `hp.hardlight.specification` | Strict scene/plan/query contracts, limits and unsupported scope |
| `hp.hardlight.query` | Read-only selected loadout/cost/maximum-shield preview |
| `hp.hardlight.prepare` | Complete hardware, native combat and work validation; zero trials |
| `hp.hardlight.job.submit` | Paired `hp_hardlight_job_v1` studies through the existing protected worker |
| Existing `job.status/results/cancel/resume` | Immutable plan/source checks, paired batch checkpoints and bounded pages |

Three synchronized exported schemas and five complete requests are in
`schemas/hp-hardlight-v1-*` and `examples/hp-hardlight-4.2/`. The four outer MCP
tools remain unchanged. Queries/preparation create no jobs or mutation history.
Trials reset actual fuel, HP, shield state, conditions and metrics. New API/worker
dispatch does not migrate the database or alter historical engine modules.

`scripts/validate_hp_hardlight.py --external-schemas` checks exports, independent
Draft 2020-12 validation and focused regressions. On Windows it additionally
starts a disposable real protected worker, verifies observed limits/source,
repeats three controls, exercises cancellation/resume and reloads retained result
pages after adapter restart. Portable verification is not native acceptance.
See [validation](HP_HARDLIGHT_VALIDATION_2026-12-07.md) for observed results.

Worker version remains **4.0.0**, primary capability **research-1**, extension
**hp-hardlight-1**. All CPU/RAM/pacing/queue limits remain. No GPU backend or live
installation is included; installation stays deferred to one final guarded bundle.
Full native acceptance is required before merge. Complete Hardlight, displacement,
partial structures, source-specific areas, spatial sequences and tactics remain open.

## Combined-defense continuation

The standalone contract above remains unchanged. Separately opt into
[hp-defense-1](HP_DEFENSE.md) for enhanced willing fields, physical grenade/launcher
bursts and qualified hybrid HP/buildup over the same actual Hardlight loadout.
Its combined ordering and expanded coverage are explicit research policies.
