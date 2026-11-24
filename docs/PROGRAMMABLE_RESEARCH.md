# Programmable research engine — Upgrade 4.0

Engine 4.0.0, experimental `research-1`, configuration version 1, expression
language `expressions-1`. Operative canon and every historical engine remain
separate. The original four MCP tool names and 0.13.1 submission schema are
preserved byte-for-byte. A new mechanic does not require rediscovery.

## First ordinary ChatGPT call

Use the existing `submit_experiment` tool with a fresh UUID and these arguments:

```json
{
  "experiment_id": "00000000-0000-4000-8000-000000000001",
  "experiment_type": "hp_d20_duel_v1",
  "seed": 0,
  "trials": 1,
  "configuration": {
    "schema_version": 4,
    "ruleset": "research-1",
    "request": {"api_version": 1, "action": "capabilities", "payload": {}}
  }
}
```

The outer seed/trials are transport fields. A research plan declares its own
seed/trials; `job.submit` returns its actual planned encounter count. Reuse a UUID
only to retry the identical mutation. Read-only calls may be repeated. The action
`specification` returns action shapes, the full default ruleset and standard
builds. `specification` with `payload: {"section":"expression"}` (or `ruleset`,
`build`, `plan`) returns the versioned JSON Schema. Strict executable validation
adds domain, dependency, budget and operation-arity checks. Unknown fields reject
with paths. `expression.operations` returns supported operations and limits.

Complete ready requests live in `examples/research-4/`. Their fixed example UUIDs
must be replaced for new submissions. No refresh is needed between the examples.
The exported shape is `schemas/research-v1.schema.json`. Historical configurations
continue using their original schemas, experiment types and generators.

## Rules language

A numeric/Boolean literal is an expression. A variable is `{"ref":"attr.end"}`.
A named formula is `{"ref":"formula.natural_hp"}`. An operation is
`{"op":"add","args":[75,{"op":"mul","args":[4,{"ref":"attr.end"}]}]}`.

| Operation | Behavior |
|---|---|
| add, sub, mul, div, mod, pow | Bounded arithmetic; power exponent magnitude at most 16 |
| min, max, clamp | Bounds; clamp takes value/lower/upper |
| floor, ceil, trunc, round | Explicit rounding; round uses ties to even |
| abs, sqrt, log, exp | Checked real domains; exp argument at most 27 |
| lt, le, eq, ne, ge, gt | Comparisons |
| and, or, not, if | Boolean logic; if/and/or short circuit |
| marginal | Sum each band only over the input falling within that band |
| curve | Piecewise linear interpolation, endpoint clamping |
| lookup | Exact numeric-key lookup, explicit default |
| random | Seeded uniform draw between two bounds, event contexts only |

Marginal END example (the final null threshold is required):

```json
{"op":"marginal","value":{"ref":"attr.end"},
 "bands":[[50,4],[100,3.5],[null,3]]}
```

At END 150 this contributes 525, not 450. Add the independently configured base
HP. Rates may be formulas, thresholds are increasing numeric constants. A
level-dependent threshold can instead use min/max/if and level references.
Curve example: `{"op":"curve","value":{"ref":"level"},
"points":[[1,2],[25,3],[100,3]]}` front-loads armor training while preserving the
L100 endpoint. Lookup uses `points` and a mandatory `default` expression.

There are no strings containing executable code, loops, imports, object methods,
filesystem paths, shell commands or network calls. Each expression has at most
512 nodes, depth 32, and 4,096 evaluator steps. The complete derived-stat graph
has 32,768 steps and a shared two-million-step construction allowance. Numeric
magnitudes are bounded by 1e12; NaN, infinity, complex values, undefined variables,
circular dependencies and invalid evaluated domains reject. Random expressions
are forbidden in character construction and prices. Event rolls are addressed by
seed, paired encounter, turn, seat, event, trigger and use count.

## Variable scopes and calculation order

Derived formulas can reference level, hero, is_monster, is_npc; attr.str/dex/end/int/skill;
raw_attr.*; allocated.*; rank.*; unit.*; legacy.*; equipment.weight/cost/weapon_rating/
armor_rating/armor_weight/weapon_weight; and formula.*. `legacy.*` is the zero-TP
foundation after existing equipment qualification. The complete allowed set is
exported from `research_rules.BASE_REFS`; validation rejects other references.

Attribute formulas run before equipment qualification and use raw_attr.*, allocated.*,
level and hero. They cannot depend on final attributes. Progression attribute_budget
uses level, hero and legacy.attribute_budget. TP/SP budget expressions use the
completed attribute context and explicit neutral fixture income. Non-Hero default
budgets are equal research controls, not a canon claim about ordinary advancement;
use a conditional on hero to change them.

Price formulas use `rank` (one-based prospective rank), `default_price`, level,
attributes and the fixed construction context. Cross-stat rank-dependent prices
are rejected so a build's cost does not silently depend on purchase order. Prices
must be positive integers. Increasing prices and diminishing benefits are independent.

Order: attribute allocation → effective attributes → conventional gear qualification
→ property requirements/cost/weight → training purchases → named derived-stat graph
→ property modifiers in declared property/list order → final capacity/domain checks.
Modifier values may reference `stat.*` for the current ordered totals. Named formulas
are evaluated before property modifiers; to make a downstream formula depend on a
modified quantity, author that dependency in the formula graph rather than expecting
post-graph modifiers to retroactively recompute other outputs. Traces show formulas,
values and ordered property changes.

## HP, damage, specialties and Deflection

`natural_hp`, `hp_nominal`, `hp_allowance`, `hp_purchased`, `max_hp` and `max_reserve`
are independent named formulas. The supplied control uses 75 + 4×END, the existing
10→30 current-level purchased benefit curve, and a 150% natural-HP purchase allowance.
Flat 3.5, gentle 4/3.5/3 and moderate 4/3/2 candidates are explicit experimental
variants. Change any band, threshold, price, cap ordering or level dependence through
formulas. Uncapped HP is expressed by hp_purchased = hp_nominal. A capped result may
retain a full-price partially effective rank; generators do not buy another rank
whose effective output is zero.

Physical/magical raw damage, accuracy, evasion, armor, MR, resistance, AP, capacity,
HP, MP, actions, movement, reflex and Shimmer reserve are graph outputs. Defense base,
natural miss/hit, critical threat, confirmation, critical multiplier, damage bounds
and Break ratio are explicit combat controls. Hits and confirmations use the same
snapshotted modified attack/defense. Damage events can replace mitigation arithmetic.
Default mitigation is subtractive armor minus fixed AP, then fractional resistance,
then confirmed critical multiplication. Natural hits can still deal zero damage.

The new control gives DEX-derived damage 50% of equivalent STR-derived damage,
including its share of Both and lawful Either branches. DEX accuracy/evasion remain.
`specialty_damage_ratios.precision: 0.5` halves the damage-enhancing portion of declared
specialty multipliers and flat bonuses; conventional/Hulking use 1. Accuracy and
evasion specialty bonuses are unaffected. Ratios remain configurable. Historical
3.4 neutral controls and frozen Both calculations are untouched. Identity labels
continue to confer no missing historical restriction or bonus.

A property has weight, labeled construction cost, requirements expression,
excludes (property names), and ordered modifiers. Each modifier has stat, mode
(add/mul/set/min/max), value and when. Properties can be combined or made mutually
exclusive. Additional costs are abstract experimental equipment-budget units, not
new Gem prices. Ordinary weapon modes, fixed AP, weighted scaling, hands, armor
requirements and shared carrying capacity are preserved. Formulas can provide
arbitrary multi-attribute scaling beyond the older mode defaults.

`examples/research-4/deflection.json` defines light/medium/heavy Deflection with
increasing evasion, unchanged declared gear weight/requirements, and 50% mitigation;
variants test 75% and 25%. All are data, not dedicated armor implementations. To
front-load armor training, replace the armor formula's per-rank coefficient with
a level curve ending at the original L100 coefficient. No final armor values are
selected.

## Events and conditional effects

Supported events: combat_init, turn_start, turn_end, attack_declared, hit, miss,
critical, damage_calculation, damage_received, resource_spent, shimmer_break,
hp_threshold, defeat. hp_threshold is evaluated after received damage; an author
can test arbitrary HP boundaries. Combat is nonrecursive: effects do not emit more
hooks. Trigger/list order is deterministic.

A trigger has name, event, when, effects and max_per_combat (1–1,000). Each effect
has target (self/target), field, mode, value and duration. Duration zero is immediate;
a positive duration (at most 100 rounds) applies only to a stat, recording its
additive delta and subtracting that delta at the affected fighter's turn start
on the expiry round. Status counters use declared status_names and explicit turn
hooks for decay. Limits: 32 triggers, 16 effects each, 32,768 firings per encounter.

Event expressions add self.* and target.* resource/stat fields, self.status.NAME,
target.status.NAME, event.round/roll/confirmation/hit/critical/damage/attack/defense/
mp_cost/medium_cost. Damage-received hooks see self as receiver. Other attack hooks
see self as attacker. Mutable event.damage/attack/defense affect their documented
remaining stage; modifying attack on a hit cannot retroactively reroll that hit.
Random expressions use the deterministic event stream. HP, resources and actions
remain bounded. There is no arbitrary Python callback.

`conditional.json` defines low-HP armor at turn start, diminishing purchased HP,
and an increasing HP price curve. Race/monster identities can be named properties
and conditional expressions. Builds may supply physical/magic_damage attack,
resources and explicit SP purchases. Magic consumes declared finite MP/medium and
action cost, including misses. Named legacy Sleep is not approximated by damage:
use the preserved training-1 Sleep engine or author status effects as hooks.

## Character construction and optimization

Standard Damage/Accuracy/Evasion/Health/Armor/Generalist presets use the existing
attribute weights and TP share intentions. The research builder is a new policy;
its percentages are not historical generator-3 replays. Existing generators 1–3
remain available via historical training-1 inputs.

A build declares a name, archetype, classification (representative/optimized/counter/
unrestricted), hero, attribute_weights, training_weights, equipment_profile and
properties. Optional allocated, ranks, min/max ranks, min/max attributes, starting
bases/multipliers/Hero bonuses, tp_limit, equipment budget, explicit gear/loadout
candidates, effective_targets, substitution and final-spending priorities are
validated against actual budgets. Explicit rank purchases occur first. Weighted
purchases follow, then effective targets, then final-spending priorities. Omitted
final spending preserves leftovers. Equipment candidates can use a weighted derived
stat objective; first declared wins ties. No claim of exhaustive equipment search.

`substitute: ["accuracy"]` removes whole purchased accuracy ranks only while the
gear-enhanced result still meets the original property-free build's exact total.
It refunds the actual removed ranks' prices, then the declared spending policy
uses that TP. It does not infer a refund from weights. +4 accuracy removes up to
four +1 ranks, subject to minimum ranks; costs may differ from four early ranks.
Inspect the full substitution receipt. `substitution.json` demonstrates this.

Receipts report attribute/SP/TP budgets and spending, ranks, marginal costs,
nominal/effective HP gains, partial/ineffective ranks, properties, rejected gear,
unused resources, strategy and full formula traces. SP purchases remain separate.

Optimization accepts a base build, explicit candidates and/or seeded sampling of
bounded parameter choices; up to 32 candidates. It evaluates all candidates against
an opponent roster, then selects by training-seed objective score and reports an
independent validation seed. Default opponents are the six standard archetypes.
Single-opponent optimization requires allow_single_opponent true. No global-optimality
claim is made. Classification labels distinguish representative identity, optimized,
adversarial counter and unrestricted builds; constraints and search bounds determine
what was actually explored. The selected build remains inspectable.

## Research jobs and universal reporting

Plans support duel, tournament, sweep, optimize and balance. The engine creates all
round-robin pairings, selected levels and Cartesian parameter combinations; the
researcher supplies no manual matchup list. Arbitrary simultaneous formula/parameter
changes use variants with labeled set/remove patches. Patch paths are JSON object
keys/array indices, never filesystem paths. Sweeps have at most eight dimensions,
31 combinations plus baseline; plans have at most 32 variants, 16 builds, 16 levels,
512 constructed fighters, 2,000,000 encounters and explicit worst-case work bounds.
Trials must be even for paired seats. Max rounds is 1–1,000. Resource budgets are
checked before queueing; split larger studies into bounded jobs.

Every job uses the existing single below-normal Windows worker, pacing and memory
ceilings. Sixteen-encounter batches persist between adapter/worker interruptions.
Cancellation stops at bounded checkpoints. `job.resume` continues cancelled/failed
jobs only under the identical engine version and source hash; an engine change
requires a new job from the immutable snapshot. No result meaning is silently
rewritten. Interrupted research jobs can resume after worker restart; legacy restart
semantics remain unchanged.

`job.results` defaults to compact ladders/objective summaries. Views builds and
matchups are paginated by offset/limit; full is opt-in. Standard
experiment_status/results/cancel_experiment can still address queued job UUIDs.
`job.compare` compares a completed job with a saved baseline and discloses roster/
seed differences. Within-job variants report percentage-point changes automatically.

Each ladder is the average of the archetype's win rates against each other included
build. Mirrors are excluded unless requested. Draws/timeouts are not wins; report
them separately. Per-level output includes sample size, paired-seed descriptive
95% uncertainty, average rounds, counter matchups, baseline deltas and build policy
receipts. Selected-level aggregation uses equal explicit level weights and does
not claim a pooled CI. Raw matchup totals and complete round-robin ladder totals
are checked. These summaries are ready for ordinary ChatGPT horizontal bars.

Weighted objectives can target/bound win_rate, duration, timeout_rate, survivability,
damage_output, resource_efficiency, equipment_efficiency, robustness or identity.
Survivability is the static HP+reserve pool; it is not a claim of simulated healing
or tactical survival. Robustness uses worst opponent win rate. Identity is the
fraction of actual TP spent on the archetype statistic. No-bound objectives are
maximized. Metric expression accepts the safe expression language over metric.*
values, allowing new objective arithmetic without source edits. Balance jobs rank
configuration candidates by weighted objective score and retain per-level tradeoffs. Bounded objectives penalize shortfalls/excesses; target adds absolute
deviation. Results show each penalty and tradeoff. User preferences are research
objectives only; the engine never applies promising values to operative canon.

## Persistent rulesets and checkpoints

ruleset.create/clone/patch/validate/get/compare/export/import/history maintain
immutable SHA256-addressed complete configurations in additive SQLite tables.
Checkpoints have names, tags and optimistic expected_revision guards. Restoring
an earlier checkpoint appends a new revision; it does not rewrite history.
Every job saves its complete plan and effective ruleset snapshots, engine version,
source hash, expression/config versions and seeds. Runtime records stay outside
Git. No old tables/records are deleted or migrated destructively.

## Deployment, remote access and limits

See [remote access and recovery](REMOTE_AND_DEPLOYMENT.md),
[development acceptance](RESEARCH_ACCEPTANCE.md), and
[fresh-chat handoff](RESEARCH_HANDOFF.md). Publication and CI do not establish
local deployment. Connected capabilities must return 4.0.0 from both adapter and
worker, then a research tournament must actually complete through ChatGPT.

The research engine remains stationary two-fighter combat. Movement/action resources
are programmable, but it has no pathfinding, facing, reach, group AI, area collision,
shield geometry, hidden-state tactical planning, full named Craft catalogue or
automatic economics conversion. Those simulation infrastructures are extension
boundaries. Existing spatial/wound/elemental engines remain available independently.
Ordinary arithmetic, scaling, conditional effects, derived stats, equipment and
price curves are data changes inside the supported infrastructure.
