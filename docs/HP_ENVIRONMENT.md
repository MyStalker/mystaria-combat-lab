# Source-qualified environmental incidents

`hp-environment-1` / `hp_environment_job_v1` is an opt-in layer over the current
combined-defense encounter. Earlier engines and examples remain frozen. The
4.0.0/research-1 outer four-tool contract and installed resource limits are unchanged.

## Interface

Use `hp.environment.specification` (scene/plan/query), `hp.environment.query`,
`hp.environment.prepare` and `hp.environment.job.submit` inside the existing
submission envelope. Queries/preparation execute no trials and write no command
or job records. Existing status/results/cancel/resume retain exact source, plan,
case and complete-paired-batch checkpoint checks. The builder generates three
schemas and six complete requests in `examples/hp-environment-4.2/`.

## Incident scope

These are **already-qualified incidents**, not permissions to create a collapse
or cast a fall-prevention spell. A scheduled fall supplies sourced effective
uncontrolled distance and deep-water eligibility; impact occurs at the body's
existing map position, granting no displacement. Collapse supplies actual exposed
voxels, natural hazard DC, raw impact, trapping scale/density and cover voxels.
Natural impact/DC calibration and structural support failure remain unresolved.
Only independent biological incident recipients and clearing actors are supported.
Machine/shell/pilot impacts and automatic failed-flight landings reject.

## Falls and survival

Damage is `min(1500, 3 * max(0, distance_feet - 10))`, then eligible deep water
subtracts 100, minimum zero. No ordinary AR, ER, critical, generic evasion or
equipment-weight multiplier. The final HP packet is rounded down.

A still-dormant Hero Guard breaks at the ordinary emergency threshold or when
falling damage reaches maximum ordinary HP. This falling-specific Break sets HP
to zero, forfeits the reserve and records knockout. Active/broken Guards cannot
take a second Break. Other impacts retain native HP/Guard routing: a target struck
by debris does not receive the falling victim's special knockout rule. Incident
knockout counts persist; hourly awakening/healing/rest and older history migration
are not implemented. Specific prepared defenses need their own lawful paid engine;
a scenario label grants no free reaction or damage prevention.

## Collapse, Reflex and real escape routes

Exposure is snapshotted by actual body ID. Multi-voxel bodies receive one Reflex
roll and one incident. Conscious eligible participants compare d20 + actual Reflex
to natural hazard DC, with no additional attack roll. A successful check may use
a supplied destination only if a real ground route fits current movement speed,
including half-movement penalties. The whole destination footprint must lie
outside the incident to escape, or wholly within supplied actual cover voxels to
halve impact and buildup. Missing/blocked/impossible responses grant neither.
Sorted body-ID responses respect bodies already at a destination. No teleport,
inferred cover or automatic damage-negating save. Armor subtracts before cover
halves impact. Projected shields are not automatically sufficient environmental
cover; an environmental impact is not relabeled as a crossing weapon packet.

## Physical Buried and clearing

Trapping debris Minor/Substantial/Room/Building/Monumental contributes
100/300/750/1500/3000 buildup; Thin ×0.5, Medium ×1, Dense ×2. `none` explicitly
allows an impact without restraint. Cover halves buildup once. No spell Power,
critical multiplier, crushing tick or suffocation rule is inferred.

Status HP excludes Shimmer and retains the Hero's 25% maximum-HP floor. New buildup
checks 1×/2× thresholds; HP loss alone never escalates existing severity. I halves
movement and adds two Pressure Points under native capped pressure; ordinary
legal actions remain. II prevents ordinary actions/movement but permits conscious
self-struggle. Burial alone does not terminate the encounter as irreversible
incapacitation: future legal struggle turns remain schedulable.

Scheduled clearing follows native start-turn operations and spends the same
controller actions. Each nonoffensive struggle removes `max(1, 2 * effective STR)`
without MP or debris armor subtraction; both actions may be spent, including at
II. Knockout, Sleep, stun and other incapacitating conditions still prohibit it.
An allied rescue needs explicit actual material access and an unobstructed
five-foot path. Each action removes 0.5× status HP at standard or 0.25× at advanced,
recalculating after legitimate reductions. Failed access/budget checks spend nothing.
Debris attacks, physical destruction, magic/gadget clearance and Tractor capacity
are not compiled here.

The explicit scene choice can decline or use eligible dormant status Break:
advanced Burial becomes 1× status HP and the dormant Guard is forfeited. Impact
activation/Break prevents another use. Rubble incident geometry remains separately
recorded after restraint ends. No new solid terrain geometry is inferred from
unresolved rubble shapes, and generic magical dispel never removes physical rubble.

## Research policies, limits and acceptance

Once-per-round incidents before first movement, impact-before-new-Burial,
reduction-only downward checks, qualified cover overlays, sorted escape routes
and native pressure cap are named test policies, not new canon. No automatic
support/collapse solver, aimed/mutual collision, forced movement, extreme structural
sectioning, hourly recovery, conventional shields or tactical AI is supplied.

Retain prior request/map/entity/trial/trace/work ceilings; add at most 16 incidents,
128 cells each and 64 clearing records. Preparation budgets route/clearing work
before queueing. Run `scripts/validate_hp_environment.py --external-schemas` for
export/schema/regression and actual disposable protected Windows-worker checks.
It verifies repeated seeds, cancellation/resume, persistence, protection settings
and unchanged discovery. CI's delivery lane and guarded staging include this gate
before any installed service is stopped. Source publication is not deployment.

See [source manifest](hp-environment-canon-manifest.json) and
[validation](HP_ENVIRONMENT_VALIDATION_2026-12-07.md). This is a rebuild from current
approved sources: the prior chat's publication claim did not match GitHub's tree.
