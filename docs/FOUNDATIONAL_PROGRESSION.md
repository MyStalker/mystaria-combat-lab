# Upgrade 3.3: foundational progression

Engine **0.12.0**, capability **foundational-progression-1**. Use the existing four
ChatGPT tools, `hp_d20_attack_study_v1` / `hp_d20_duel_v1`, schema **3**, ruleset
**training-1**. This is a configurable laboratory, not a final combat ruleset.
Operative canon, both frozen HP engines, all old examples/digests and generator
version 1 remain executable. No catalogue, construction rating, fixed AP, racial
ability, SP option, private state or deployment resource limit is migrated.

## Reference candidate and independent bases

`foundation_fixtures.candidate_parameters()` supplies these explicit candidates:

| Parameter | Reference candidate |
|---|---:|
| Neutral starting STR/DEX/END/INT/Skill | 5 each |
| Base ordinary HP | 75; also compare 50 and 100 |
| HP per effective END | 4 |
| Physical / magical attribute coefficient | 0.6 / 0.6 |
| Physical damage per purchased rank | min(24, 4 + level - 1) |
| HP per purchased rank | 10 at L1, linear to 40 at L25, then 40 |
| Purchased HP cap | 100% of untrained ordinary HP |
| Base physical / magical accuracy and evasion | 0 / 0 / 0 |
| Base carrying capacity; STR / END coefficients | 20; 1 / 1 |
| Base physical / magical damage | 0 / 0 |
| Physical / magical accuracy attribute rates | (STR+DEX)/20; (INT+DEX)/20 |
| Evasion attribute rate | (DEX+END)/20 |
| Runtime weapon-rating multiplier | 1.4 |

Every number in this table is **experimental**. The additional magic coefficient,
capacity base and retained proficiency rates complete a reproducible fixture;
they are not author-selected final values. Independent accuracy/evasion/HP prices
are retained from Upgrade 3.2. Natural 1/20 overrides are enabled in the reference.

Optional `parameters.base_stats` permits **partial independent overrides** of
`ordinary_hp`, `hp_per_end`, `physical_accuracy`, `magical_accuracy`, `evasion`,
`carrying_capacity`, `capacity_per_str`, `capacity_per_end`, `physical_damage`,
`magical_damage`, and three `*_coefficients` objects keyed by STR/DEX/END/INT/Skill
(lowercase JSON keys). Unspecified fields retain historical defaults. Historical
base HP is 50, carrying base 0; both capacity coefficients are 1. Each proficiency
is floored once after its base plus complete weighted attribute sum, then training
and temporary modifiers apply. HP is floored after base, END and training; capacity
is floored after all contributions. Attribute damage coefficients remain independent
top-level parameters. Base magical damage joins INT, rating and training **before**
the existing MP-cost multiplier. Agile reductions retain their existing scope.
Contributions and exact decimal strings are returned beside training/equipment.

## Benefit curves, caps and early purchases

Each statistic's existing price schedule optionally adds `benefit`, independent
of `cost_multiplier`, `unit` and `price_ladder`. Supported forms:

| kind | Fields and behavior |
|---|---|
| static | Optional `value`; otherwise the schedule's `unit` |
| linear_level | `per_level`; optional `initial`, otherwise `unit`; adds rate*(level-1) |
| linear_capped | `initial`, `per_level`, `maximum` |
| anchors | 2–100 strictly increasing `{level,value}` anchors; linear interpolation, endpoint clamping |
| bands | Contiguous `{first_level,last_level,value}` bands covering levels 1–100 |

Accuracy, magical accuracy and evasion retain exactly +1 per rank and reject custom
benefit curves. HP benefit belongs in `hp_training.benefit` when that policy is
present; duplicate HP benefit definitions reject. All purchased ranks use **current
level** benefits, independent of purchase timing. `docs/training-3.3-candidates.json`
provides slower/reference/faster damage curves, HP maximum levels 10/25/50, and
base HP candidates 50/75/100. No curve is a winner.

The existing arbitrary-percentage / uncapped HP policy and full-price partial rank
reporting remain. Cap allowance is `floor(untrained_ordinary_hp*percent/100)`, with
untrained HP derived from configured base/END, **excluding** training, Shimmer and
monster multipliers. Final ordinary HP creates reserve through existing Hero rules.
New zero-benefit purchases reject and the generator stops before them.

For historical purchases that later become inactive because benefits grew into
the cap, an explicit fighter may supply `hp_purchase_history`: one chronological
`{level,untrained_ordinary_hp}` receipt per purchased rank. Receipts attest prior
untrained ordinary HP under the same experimental policy, before monster factors.
Each rank must have improved HP at its purchase level, using retroactive rank
benefits at that level and the same cap. Prior untrained HP must not exceed current
untrained HP in this monotone fixture. Valid earlier ranks remain owned, with zero
current gains disclosed; no refund or repurchase penalty occurs. The ordinary TP
ledger still pays all ranks. These explicit receipts are replay fixtures, not a
campaign transaction/history system. Current-level zero-benefit purchases still
reject. Omitting this field preserves the strict Upgrade 3.2 behavior.

## Front-loaded weapon progression

`parameters.weapon_progression` declares `contribution` and `reference_rating`
anchor curves, `reference_multiplier`, and `preserve_endpoint`. Both curves require
explicit level 1 and 100 endpoints. Runtime contribution is:

`stored_WR * weapon_rating_multiplier * contribution(level) /
 (reference_rating(level) * reference_multiplier)`

The reference rating curve uses 4/8/12/26/45/61/77 at levels 1/5/10/25/50/75/100;
reference multiplier is 1.4. Contribution anchors are 14/24/30/47/68/86/107.8.
Thus those fixtures reproduce the requested table exactly, while other legal
weapons retain their relative rating identity. Between anchors the two declared
curves interpolate independently. Positive reference ratings are required. With
`preserve_endpoint: true`, final contribution must equal reference rating times
reference multiplier, preserving every weapon's ordinary endgame rating output.
False explicitly permits a different endpoint experiment. Stored ratings, lawful
mode requirements and construction-fixed AP are **never** recalibrated by a curve.

## Introductory monsters and early armor

`encounter_kind` distinguishes `player`, `npc` and `monster`; omitted non-Hero
fixtures are NPCs. `monster_modifiers` requires an explicit monster. Choose
`policy: introductory_guideline` or `custom` (explicit `hp_multiplier` and
`damage_multiplier`), plus `mode: none/hp_only/damage_only/combined`.

| Monster level | HP factor | Damage factor |
|---|---:|---:|
| 1 | 0.50 | 1.50 |
| 2 | 0.60 | 1.40 |
| 3 | 0.75 | 1.25 |
| 4 | 0.90 | 1.10 |
| 5–100 | 1.00 | 1.00 |

These are optional encounter-preparation fixtures keyed to **monster level**,
never automatic player-level or universal non-Hero scaling. HP is multiplied
**once after the ordinary-HP floor**, then floored/clamped to at least 1, before
reserve creation. Damage is multiplied **once after the existing raw-damage floor**,
then floored before armor subtraction and post-armor critical doubling. Natural
20 never bypasses mitigation. The damage factor also scales raw spell/status
Power in explicitly declared monster spell fixtures; it does not multiply buildup
again. Resolved output documents both stages.

Recommended DM order: reduce excessive durability; assess duration; raise damage
only if needed for threat; check survival and critical lethality. A level-1 Hero
is intended to advance after roughly one suitable monster defeat or quest.
Prioritize levels 5–100 balance. Levels 1–4 need functional builds, survival and
enjoyable encounters rather than exact symmetric duels.

There is **no minimum level** for generated light/medium/heavy armor. Explicit
Weight, requirements, hands and capacity remain mandatory. Version 2 interpolates
the already-declared diagnostic gear anchors at arbitrary levels; these are
fixtures, not catalogue conversions. Stationary duels do not invent armor mobility
penalties. Custom explicit gear is supported. Results inspect every lawful declared
equipped attack mode and report when all available damage routes are zero, without
inventing inventory or automatically switching tactics. Older operative Heavy-armor
acquisition guidance in Codex is preserved outside this experimental preference.

## Identity-first generator version 2

Supply either explicit `matchups`, or `build_generation` with `version: 2`, all-five
`starting_base`, `tp_budget_policy` (`natural_skill` / `equal_available`), and
1–16 matchup declarations. Existing version-1 fields remain: name, arbitrary legal
level, population, left/right build specs, intentional_counter, limit. Population
adds `hero_vs_monster`; its default generated monster uses **HP-only** introductory
adjustment. Explicit monster fixtures may choose other policies. Other populations
are unchanged. Generation version 1 remains the exact historical replay path.

Per-build optional fields: `starting_base`, `multipliers`, `hero_bonus`, explicit
`allocated`, `racial_rebase`, `specialty_tp_target`, `support_weights` (all statistic
keys), full explicit `equipment`, or `explicit_fighter`. The existing ordered
`specializations`, `primary_share`, `support_fraction`, `attribute_weights` and
`equipment_profile` still describe independent attribute and TP choices. An
explicit fighter must agree with declared level/Hero status and is not rebuilt.

An affordable first primary rank precedes support, even when discrete cost exceeds
its fractional target. Remaining primary/secondary/support spending respects
independent target shares; **unspent TP is permitted**. Caps and actual effects
are checked before purchase. No hidden offensive floor consumes the specialty's
budget. Requested and achieved identities, per-specialty success, actual cost
shares, dominant investments, leftovers and warnings are exported. Equivalent
effective combat builds are grouped by a deterministic hash, ignoring display
names/bookkeeping. Such duplicates are not independent matchup evidence.

Equal-available mode caps both sides at the smaller naturally earned TP budget,
or an explicit `equal_tp_budget` no larger than that budget. Natural income, withheld
TP and available TP remain separate; no bonus SP is invented. Natural-Skill mode
retains actual differences. Use identical explicit starts/gear/allocation to isolate
TP allocation. No generator optimizes toward preferred win rates or a counter cycle.

## Racial and attribute diagnostics

`racial_diagnostics.CURRENT`, `profile`, `racial_batches` retain the established
thirteen-race diagnostic roster, including Kobolds, Kharak and Centaurs. Current
source tables and their SPD values/modifiers are in `training-3.3-racial-sources.json`.
This is an **attribute-only** racial audit: anatomy, Crafts, MP and item affinity
are not silently converted. Races without approved playable statistics are not
invented as replacements for the established roster.

`progression.racial_rebase` explicitly declares whether starting bases include
the historical increase, the applicable attribute names, source status, and a
provisional Skill label. Subtract 10 **only once from marked starting bases**,
then add allocation/milestones/Hero bonuses, apply racial multipliers, and clamp
effective attributes to minimum 1. Historical examples already excluding +10
mark that fact and receive no subtraction. Current numeric identities retain
their latest source precedence (including Drider and Kharak corrections).
Every racial diagnostic requires explicit per-race `skill_base` and
`skill_multiplier`. The example uses 5 and 1 for all thirteen as a disclosed
experimental control. **SPD never becomes Skill.** No operative racial table changes.

Optional `attribute_comparisons` names baseline/variant matchups, side, attribute,
label and scope (`direct_only`, `natural_income`, `equipment_eligibility`). Opponent,
level, progression policy and unrelated attributes must remain identical. Direct
comparisons also hold training fixed; non-equipment scopes hold gear fixed. Legal
budgets still apply. Results separate direct HP/accuracy/capacity/damage effects,
extra earned SP/TP, actual training deltas, equipment changes and paired observed
win-rate differences. Direct counterfactual limitations are explicit. Use explicit
fixtures to study natural-income spending or new equipment eligibility.
`foundation_fixtures.attribute_experiment()` provides 1/10/48-point investments
across all five attributes at L25 in one legal 16-matchup batch, keeping training
fixed. Other levels and investment sizes are configurable; split larger batches.

## Examples, validation and installation

`examples/training-3.3-{attack,duel,generated,races,attributes}.json` are small seed-42
worker specifications. Move experiment_type/seed/trials to the outer tool call,
put the remaining fields inside `configuration`, and use a fresh UUID each run.
All coefficients and curves are supplied as data; ordinary balance exploration
does not require another software release. `schemas/training-v1.schema.json`
describes the complete strict input; `scripts/export_training_schema.py`
synchronizes executable/transport exports.

Run full unit tests, `scripts/validate_examples.py --smoke`,
`scripts/validate_hp_d20.py`, and `scripts/verify_training_exports.py` on Windows.
The protected disposable worker repeats all five new examples and historical
examples, checks real capabilities/source, adapter restart persistence, cancellation,
below-normal priority, pacing and existing memory protections. It is not the live
ChatGPT queue. See `FOUNDATIONAL_VALIDATION.md` for actual results.

After reviewed PR checks and authorized merge, use the existing guarded
`scripts/deploy_training_1.ps1 -ExpectedMainCommit <verified-main-sha>` against the
existing Windows installation. Dirty/divergent source, moved main or active jobs
stop deployment. Validation precedes Stop/Start; private state/tunnel/limits remain.
Refresh the **existing** plugin, repeat all five examples with fresh UUIDs, and
compare worker-produced engine **0.12.0**, capability **foundational-progression-1**,
source commit/hash and simulation digests. GitHub publication and disposable
checks alone do not establish successful local installation or live access.
