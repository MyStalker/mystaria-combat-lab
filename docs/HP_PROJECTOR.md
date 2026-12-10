# Qualified Barrier Projector attachments

`hp-projector-1` / `hp_projector_job_v1`, milestone **4.2-M2h**, extends the
qualified willing/hostile direct-packet engine with actual attachment inventory.
This is a separate engine mode. Existing barrier, projection, interception,
Collimated and hostile engines retain their original behavior and contracts.

| Attachment | BR | Upkeep and each intercepted attack | Qualification |
|---|---|---|---|
| Amplifier | 150% of native BR | 150% of native cost | Actual equipped Amplifier |
| Economizer | 90% of native BR | 75% of native cost | Actual equipped Economizer |
| Dual-Field Emitter | Native BR for both physical and energy | 200% of native cost, once per attack | Actual second matching Emitter |
| Field Shaper | Unchanged | No extra operating charge | Actual equipped shaping hardware for free mode changes |

These output/cost rules are approved in the current Orbcraft reference. The
implementation admits **one** Amplifier, Economizer or second dual Emitter,
plus an optional Field Shaper, under the default stacking policy.

**Amplifier with Economizer (author decision, December 10, 2026).** Stalker ruled
that the approved Fabricator rule, "Economizer and Amplifier combine
multiplicatively for applicable equipment Power and MP", also applies to Barrier
Projectors and Hardlight. The stacking policy
`amplifier_times_economizer_multiplicative_author_approved_2026_12_10` admits one
Amplifier together with one Economizer (plus an optional Field Shaper): BR
1.5 × 0.9 = 1.35 and operating cost 1.5 × 0.75 = 1.125 of native, kept as exact
fractions. Two modules of the same kind, and a dual Emitter combined with either
module, still reject because no rule covers them. The default policy is unchanged,
so earlier scenes and results replay exactly. The ruling is recorded in the codex
(`40_Kobold_Technology_and_Orbcraft.md`, December 10, 2026 section; codex merge
`29dbdec`). Stabilizer disruption checks, Collimated enhancement
combinations, areas, multiple fields and physical-shield ordering remain outside
this mode. A dual Emitter does not provide a half-price single-type fallback.

## Interface

| Action | Behavior |
|---|---|
| `hp.projector.specification` | Strict scene/plan/query contracts, limits and unsupported scope |
| `hp.projector.query` | Read-only field, link, hostile Reflex, native packet or cover preview |
| `hp.projector.prepare` | Complete numerical inventory/source/control validation; zero trials |
| `hp.projector.job.submit` | Paired studies on the existing protected worker |
| Existing `job.status/results/cancel/resume` | Source/configuration checks, bounded pages and `projector_encounters` progress |

The scene contains the complete `hostile` scene, explicit `devices` and named
enhancement test policies. Three exported contracts and ten complete requests
live under `schemas/hp-projector-v1-*` and `examples/hp-projector-4.2/`.
Examples include independent Amplifier, Economizer, mixed-component dual-field,
Field Shaper and resisted-attempt controls. Replace UUIDs for new submissions.
Queries and preparation commit no actions, consume no resources, create no jobs
and leave no mutation-history records. The four outer MCP tools are unchanged.

## Actual hardware and Weight

Each attachment must be a distinct, owned, positive-Weight handheld component,
in its own accounted attachment assembly on the same actually equipped item.
The inherited numerical constructors validate complete inventory, unique burden,
handling, controller/body capability, source permission and real supplies.
Missing, duplicate, unbound, reused, unequipped, wrong-class and fabricated-rating
attachments reject. A `dual_field` label without a second real Emitter rejects.
The second Emitter shares the one projector's existing Mount and dedicated
Codex/filter/Hex-Cell; no extra field, resource pool or offensive action is created.

Approved working QI handheld module Weight is Amplifier **0.50**, Economizer
**0.25**, Field Shaper **0.50**. The existing Junk–VI multipliers are
**0.5 / 1 / 1.5 / 2 / 2.5 / 3 / 3**. These three attachment ladders are checked,
and the complete actual equipment burden must include them. The base projector
and second Emitter retain explicit conditional construction Weight; the fixture
uses **0.75** each at QI and does not claim a completed manufacturing recipe.
Same-size/Quality, separate passive attachment assemblies and physical attachment
qualification remain explicit construction tests. Prices and full recipes are open.

## Resolution and transactions

BR and tariff factors are applied once to the immutable native projector
ratings. Fractions are retained until the existing native damage floor. The
operator's attributes do not amplify BR or create fuel. Upkeep and interception
use the same complete enhanced tariff, actual Codex discharge and ordinary Hex
accounting. If first upkeep is unavailable, activation cannot commit. Unpayable
later upkeep ends the field; an unpayable interception passes the complete attack
without partial debit or protection.

The direct weapon and status entrypoints preserve the common native HP/Guard,
armor/AP/ER, critical, source fuel, susceptibility, body clock and rollback
resolvers. Matching raw HP loses enhanced BR before armor and critical
multiplication. Matching buildup retains the inherited explicit native
delivery/critical-then-BR ordering. Dual-Field matches physical HP and energy
status independently, or the converse, but pays the doubled tariff only once
for the one eligible attack. Misses and ineligible packets pay no interception.
Ongoing status ticks and counters gain no retroactive interception or removal.

Hostile anchoring retains the actual disadvantaged target Reflex procedure and
shared one-action offensive commitment. A successful hostile field both protects
the enemy from matching incoming attacks and reduces its matching outgoing
attacks. The real anchor does not change when an outgoing attack has a different
recipient. Willing targets' outgoing attacks pass freely. Movement remains free
of any new restraint; every actual route cell retains the native range/light
cutoff and no automatic reattachment. Programmable direct cover is preserved.

Source-payment failures and HP/status exceptions roll back candidate field fuel,
source fuel, HP, buildup, budgets and metrics together. New trials retain actual
attachment definitions while restoring initial supplies, empty targets and proper
condition receivers. No mutable module-global rating table is patched.

## Mode controls, policy boundaries and rollout

This mode requires actual Field Shaper hardware for the inherited free mode
switch. The current explicit timing policy allows one free switch before paid
actions on the owner's turn. It preserves actual arm/control requirements and
does not grant a second attack. The native paid one-action mode change remains
available under its existing test policy. A dual Emitter already covers both
types and rejects mode changes that would imply a cheaper single-mode fallback.
Further free-switch cadence, combined modules, resisted-attempt fuel, applicable
Attack/DC and raw-save extremes remain explicitly bounded tests where unresolved.

Preparation includes inherited geometry and combat work plus conservative
enhancement work and stored-result estimates. Payload, trials, rounds, map,
trace/page, queue, storage, cancellation and immutable source/configuration limits
remain bounded. No database migration or resource-limit increase is introduced.
Worker version remains **4.0.0**, primary capability **research-1**, additive
extension **hp-projector-1**. Native Windows regression and protected acceptance
passed for the exact executable source; PR #36 is merged at
`86e5ae9f28924992b0fe3fed032d3ff8e4a5fcd8`. See [validation](HP_PROJECTOR_VALIDATION_2026-12-05.md)
and `hp-projector-canon-manifest.json` for exact evidence and source pins.

Installation remains deferred to one final guarded bundle. This stage does not
complete Hardlight, all engineering recipes, medical/chronic status, general
spell areas, displacement/collision, partial structures, spatial sequences or
tactical reasoning. No canon or final balance value is changed.
