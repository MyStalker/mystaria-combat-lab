# Upgrade 3 — Training economy and asymmetric combat

**Upgrade 3.1 adds independent optional price ladders, the approved evasion
experiment and rounded specialist testing.** See [current prices and method](TRAINING_PRICES.md).
The original 0.10.0 description and reports below remain historical; the current
engine is 0.10.1. Omitted ladders preserve the original schedule exactly.

Engine **0.10.0**, worker capability **training-1**, configuration/output schema
**3**, opt-in ruleset **training-1**. Use the existing `hp_d20_attack_study_v1`
and `hp_d20_duel_v1` experiment names through the same four ChatGPT tools.
`hp-d20-1`, `hp-d20-2`, wound/magic/spatial engines and stored records remain
available. Their arithmetic and historical simulation digests are preserved.

## Authority and boundaries

The November 23 Upgrade 3 mission approves the experiment and redesign directions.
The exact consulted Codex commit/blobs and Lab source base are recorded in
[training-1-canon-manifest.json](training-1-canon-manifest.json). The new Codex
owner is the November 23 Training Economy entry in
`22_Combat_Endurance_and_Shimmer_Guard.md`. Do not treat earlier cached snapshots
as the current source of truth or promote test coefficients into operative canon.

Approved direction: linear attributes; SP for options; TP for derived stats;
2 allocated points per gained level; +1 all five every fifth level; Hero income
`2*L + 2*allocated_Skill` SP and the same TP; explicit non-Hero budgets; no flat
level accuracy/evasion or old permanent ceilings; primary Hero/ordinary testing;
separate one-hit, critical and Shimmer measures.

Candidate formulas: physical accuracy `floor((STR+DEX)/20)`, magical accuracy
`floor((INT+DEX)/20)`, evasion `floor((DEX+END)/20)`, plus purchased training.
The supplied accuracy/magical-accuracy/evasion ladder is 2/4/7/11/16 TP per
rank in four-rank bands. For band `b=floor((rank-1)/4)`, the explicit extension
`2 + b*(b+3)/2` continues 22/29/37/46/... after rank 20. This is not a game cap.
Technical transport limits are above all ranks affordable under legal budgets.

## Character and resource accounting

Each fixture supplies starting base attributes, racial multipliers, separate Hero
bonuses, allocated points, exceptional earned SP and an explicit source label.
The five fields are STR/DEX/END/INT/Skill; **no implicit SPD-to-Skill conversion**
or automatic racial grants occur. Fractions are retained as Decimal values until
actual formula floors. Resolved exports include exact decimal strings alongside
display numbers. The effective minimum remains 1.

Heroes have at most `2*(L-1)` allocated points and `floor(L/5)` all-stat increases.
Unused points are allowed and reported. Non-Hero budgets explicitly declare
attribute points, all-stat milestones, base SP, base TP and Skill-point income;
the engine never substitutes Hero progression. The diagnostic roster deliberately
supplies equal starts/budgets to isolate combat investment and Hero defenses.
This is **not** a claim that ordinary mortals level like Heroes. Hero status is
independent of the ordinary/hero/legend classification; a non-Hero Legend receives
no reserve from its classification.

SP purchases have an explicit cost and option category; their names confer no
hidden statistics. TP costs, ranks, effects, total spent and leftovers are checked
and returned. Every earned SP additionally grants TP, including declared earned
bonus SP. Allocated Skill generates income; racial multipliers and automatic
fifth-level increases do not generate allocated-Skill income.

## Configurable training and damage

`parameters.training_schedule` defines `cost_multiplier` and `unit` for each
specific derived statistic. Accuracy, magical accuracy and evasion require
multiplier/unit 1. Other prices and benefits are **candidates**, never a universal
approved price list. Total cost is the ceiling of the complete ladder cost times
the declared multiplier; training effects are ranks times unit. The initial
restrained/balanced/generous schedules keep ladder prices equal and vary units:

| Statistic | Restrained | Balanced | Generous |
|---|---:|---:|---:|
| HP / status-resistance HP | 20 | 40 | 80 |
| Physical / magical damage | 4 | 8 | 16 |
| Technique / Athletics / Reflex | 0.5 | 1 | 2 |
| Armor / MR | 1 | 2 | 4 |

Candidate physical raw damage is
`floor(coefficient*governing_attribute + WR + physical_damage_training)`.
STR, DEX and Both use their lawful identities (Both uses the full sum before the
common candidate coefficient). Either selects only a qualifying STR or
DEX/support-STR branch. The linear coefficient is tested at .25/.5/.75/1.0.
WR is explicit and is never silently rewritten in a catalogue.

For the DEX branch, agile ratios .50/.60/.75/1.0 apply either to the attribute
contribution alone or to the complete ordinary raw output including WR/training.
Fixed construction AP is calculated by frozen HP/d20-2 minimum-stat construction,
independent of wielder, damage training and the coefficient sweep. That declared
policy preserves equipment identity for this comparison; recalibrated AP is not
silently inferred. Damage is `max(0,raw-max(0,armor-AP))`, with no chip floor.
Confirmed criticals double final post-armor damage, using snapshotted totals.
Natural 20 does not automatically hit an otherwise unreachable defense.

Candidate magic is explicitly `floor((coefficient*INT + rating + trained_magic_damage)*MP_cost)`
against subtractive independent MR. Finite MP and, when required, medium units
are paid per attempted cast, including misses. The engine requires explicit
SP Craft access. The example 2-SP access, spell rating, linear MP scaling and
channel/implement handling are diagnostic candidates, not converted named Crafts.
No natural MP is inferred from race or class: a Warlock/Moontouched needs a
declared lawful external resource fixture. Each declared attack consumes one
offensive opportunity within its explicitly supplied one/two-action turn cost.

Maximum HP is `max(1,floor(50+4*END+trained_HP))`. Equipped Weight is the floor
of the complete sum and must fit `floor(STR+END)`; selected mode requirements,
armor requirements and available hands are validated. Only ordinary explicitly
declared handling fixtures are supported. No universal Hulking/Precision, item
wealth, material, quality, shield or racial anatomy conversion is assumed.

## Hero routing and status diagnostics

Hero reserve equals maximum ordinary HP, including HP training. A full Hero
starts with dormant reserve. Ordinary HP absorbs first; exhaustion activates
reserve, with the **declared carry-overflow test policy** for excess damage.
Before any deduction, a dormant Guard negates a hit of at least
`ceil(.51*(ordinary_max+reserve_max))`, breaks and forfeits reserve. Ordinary
HP is retained. Active reserve cannot emergency-Break. No healing/rest or
24-hour expiry is simulated during the bounded duel.

Pure Sleep is an isolated status fixture: offensive raw Power has ×.5 for an
advanced incapacitating effect and ×3 for pure buildup, with ×2 confirmed critical
buildup. Standard threshold uses current ordinary HP; Hero threshold HP is at
least .25 maximum ordinary HP. Optional trained status resistance is an explicitly
labeled additive candidate to that effective HP. MR does not reduce this buildup.
Standard Sleep applies −2 Attack/AC; advanced Sleep is an incapacitation endpoint,
distinct from HP exhaustion. The explicit automatic status-Break test policy
reduces defeating buildup to 1× effective status HP while Guard is dormant, then
breaks/forfeits reserve. Its precise action timing remains open in canon.

Buildup expires at the start of an affected own turn three round numbers after
the last application; each new application refreshes the window. Expiry resets
standard Sleep. Severity is checked on application, not spontaneously when HP
falls. These stationary duels do not model allied awakening, active rescue,
named ice/Binding sources, full status durations or simultaneous damage/status
ordering. Such inputs reject instead of silently using Sleep rules.

Technique is reported as the candidate proficiency
`floor((STR+DEX)/20)+training`; an independent d20-vs-d20 diagnostic gives defender
ties. This is not the old raw Technique contest and does not implement maneuvers.
Athletics/Reflex use candidate `floor(DEX/20)+training`; movement reports
`30+5*floor(Athletics/2)` feet, without an invented new cap. Default duels are
stationary; optional Reflex initiative rolls once, with an explicit mirrored-seat
tie convention. Legacy initiative, movement and maneuvers retain their rules.

## Results, uncertainty and reproduction

See the [initial balance report](training-diagnostics/BALANCE_REPORT.md),
[full legal roster](training-diagnostics/roster.json),
[baseline inputs/results](training-diagnostics/baseline.json),
[calibration inputs/results](training-diagnostics/calibration.json), and
[restricted diagnostic frontier](training-diagnostics/frontier.json).
The report distinguishes Hero/ordinary, ordinary/ordinary and Hero/Hero results,
and exposes individual opponents and stalled/zero-hit interactions. No tested
coefficient is a canon winner.

Runtime results contain complete raw/resolved inputs, budgets, candidate policies,
seed, canonical sampler, source hash, source ref, exact canon manifest, digest,
bounded traces and per-opponent/population/build summaries. Directional analytics
give hit probabilities, armor/damage and normal/critical one-hit potential.
Sampled metrics separate hits from victories, potential post-armor damage from
actual absorbed damage, ordinary HP from reserve, activation/depletion from
Break, normal from critical one-hits, post-Break damage, status thresholds and
resource exhaustion. Successful-hit endpoint distributions condition on actual
exhaustion/defeat; timeouts are separate. `status_resisted` counts successful
applications below a severity threshold, not a separate resistance roll.

Mirrored sides share a semantic seed cluster; intervals use independent pair
means, not falsely independent mirrored trials. Normal 95% intervals are
descriptive; observed 0/100% use a conservative exact boundary bound, not a
zero-width certainty claim. Other draws/timeouts are not losses. Static impossible
routes, zero observed wins and an empirical <1% upper-bound flag are separate.
Pool summaries are descriptive and do not infer campaign opponent frequencies.
The one-way attack study measures target-defeat probability, not a duel victory.

Run `python scripts/training_diagnostics.py` to reproduce the complete curated
study, and `python scripts/validate_hp_d20.py` for protected Windows MCP/worker
checks including both new examples twice, cancellation and legacy digests.
Full unit suite and `scripts/validate_examples.py --smoke` remain required.
Only 16 matchups, bounded work/trials, 128 events per trace and two traces are
allowed. Single worker, pacing, below-normal priority, memory ceilings, four MCP
tools, cancellation and persistent records remain intact.

## Publication and local deployment

Major engine changes use a reviewed branch/PR, with successful checks before
authorized merge. The Upgrade 3 mission explicitly authorizes publication and
deployment; repository protections still apply. After merge, run
`scripts/deploy_training_1.ps1 -ExpectedMainCommit <reviewed-main-sha>` on Windows.
It discovers the existing installation from its own launcher shortcut (or accepts
`-InstallPath`), refuses dirty/divergent source and active jobs, fetches/pins main,
preserves the previous branch, validates before Stop/Start, and checks the new
worker capability/source. It never reads keys into output, replaces a tunnel,
changes resource limits, deletes runtime state or touches Battleboards.

Refresh discovery on the **existing** Combat Lab plugin, then invoke the small
seed-42 schema-3 [duel](../examples/training-1-duel.json) and
[attack study](../examples/training-1-attack.json) twice with fresh UUIDs.
Check running worker **training-1**, engine **0.10.0**, output schema **3**, source
SHA256 and equal simulation digests. A protected local check is not a connected
ChatGPT deployment check. If sandbox permissions block the installed directory,
report that precise blocker and use the single deployment command in a normal
PowerShell window; never claim that GitHub publication installed the worker.
