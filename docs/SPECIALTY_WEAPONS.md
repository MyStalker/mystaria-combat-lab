# Upgrade 3.4 — Specialty weapons and equipment identity

Engine **0.13.0**, worker capability **specialty-weapons-1**, existing HP experiment
names, schema **3**, ruleset **training-1**. These are experimental capabilities,
not final balance decisions. Older generators, frozen HP engines, stored results,
construction ratings and canonical equipment references remain intact.

## Source inventory and unresolved conversion

Consulted current Codex main `f6ed9c8f37d7919a412832a850091287736eabb0` and Lab main
`0ed2e0e76849a4841487250a10f73c637053ba2a`, including both AGENTS files, Canon Index,
Changelog, Combat, Equipment, melee/ranged catalogues, modular draft and existing
HP/d20, training, flexible-specialization and foundation documentation. Exact
source blob IDs are in `training-3.4-canon-manifest.json`.

| Source | Status and implementation consequence |
|---|---|
| Codex Combat, November 22 additive-HP equipment direction (original line 658) | Approved prototype names Hulking Speed caps and Precision restrictions and says to preserve them. No detailed historical benefit/restriction table or numerical conversion is present in retrieved current references. |
| Combat, November 22 Batch 1 / November 23 Both correction | Approved replacement prototype: independent WR, full STR+DEX for Both, lawful Either branches, fixed per-form construction AP and subtractive armor. |
| Melee Catalogue, November 13 Heavy minimums and roster | Approved historical effective-stat Heavy gates; Light/Medium gates retain provisional status. Real secondary heads, support STR and clearance matter. No automatic F-to-WR or catalogue conversion. |
| Equipment / melee catalogue historical construction | Historical `(A*F)^2`, form bypass and material/Quality requirements remain in their own engine. Their F values are not independent linear WR values. |
| Foundation 3.3 / latest user Upgrade 3.4 mission | Approved experimental direction and configurable candidates; original 3.3 control retained. |

**Outstanding author decisions:** recover/approve detailed Hulking and Precision
benefits, restrictions and numerical handling gates; choose any legacy SPD-cap
conversion to the separated Movement/Reflex/Evasion systems; ratify specialty WR,
Weight, material/Quality and prices; select final damage/HP benefits. No inferred
universal Hulking damage doubling, Precision accuracy advantage, armor prohibition,
extra action or movement conversion is installed. Labels alone confer no benefit.
The neutral example policies intentionally compare identities on identical numbers.
Change explicit policies to test candidates; do not interpret neutral controls as
complete specialty implementations. Archived Lab equipment snapshots were also
searched and do not resolve this source gap.

## Equipment interface

Ordinary old `equipment` remains valid. Optional `weapon.specialty` declares:

- `identity`: conventional, hulking or precision; `status: experimental_policy`;
  `source_label` documents the source or candidate assumption.
- Independent `requirements: {str,dex,support_str}`. All three are gates, in
  addition to the selected mode's historical STR/DEX/Either/Both requirements.
- Explicit `modifiers: {attribute_multiplier,weapon_multiplier,training_multiplier,
  flat_damage,attack_bonus,evasion_bonus}`. Bonuses apply only through these data;
  physical Attack is changed before both primary and confirmation rolls, and
  defensive Evasion applies while equipped. Weapons do not improve magic accuracy.
- `restrictions`: any of `required_hands`, `max_armor_rating`, `max_armor_weight`,
  `allowed_forms`, `allowed_scalings`. The selected mode must satisfy all declared
  restrictions. Weapon `hands: 1/2`, free hands, armor requirements and shared
  equipped Weight/capacity always apply. No automatic grip switching.
- Mandatory `omitted_mechanics` explicitly lists unmodeled policies. Supported
  labels: legacy_speed_cap, movement, clearance, reach, action_economy, reactions,
  pressure, dual_wield, shield_interaction, unknown_historical_restrictions.
  Optional `historical_speed_cap` is **reference metadata only** and requires
  legacy_speed_cap in omissions. It never becomes a new Movement/Evasion cap.

Each of 1–4 independent modes retains name, WR, form and requirements. Optional
`attribute_scaling: {str,dex}` weights the contribution inside that mode's existing
scaling identity. STR uses STR only; DEX uses DEX only; Both sums weighted STR+DEX;
Either chooses the highest weighted lawful branch, STR winning exact ties. DEX
branches retain support STR and existing agile policies. New mode coefficients
must be multiples of 0.25. Only the selected mode attacks; diagnostics inspect all
lawful declared alternatives without silently switching strategy.

Optional `mode.construction_ap: {value,source_label}` explicitly retains an independently
stored integer AP receipt. When absent, the unchanged hp-d20-2 minimum-stat formula
applies: `floor(floor(minimum_lawful_attribute + stored_WR)*form_rate)`, with
Slashing 0, Blunt .25 and Piercing .5. Runtime attribute, specialty, weapon and
training multipliers **never** recalculate that AP. An explicit AP receipt is a
policy fixture, not an automatically approved new item profile.

## Damage and arithmetic

Optional `parameters.damage_identity: {weapon_multiplier,training_multiplier}`
redistributes output independently from WR or TP rank prices. Existing
`physical_attribute_coefficient`, `weapon_rating_multiplier`, weapon progression,
training benefits and agile reduction scope remain independent.

Physical output before the existing agile whole-output policy, raw floor and
monster factor is:

`attribute * global_attribute_coefficient * specialty_attribute_multiplier`
`+ progression_WR_contribution * global_weapon_multiplier * specialty_weapon_multiplier`
`+ purchased_damage * global_training_multiplier * specialty_training_multiplier`
`+ base_physical_damage + specialty_flat_damage`.

Agile attribute-only reduction affects the attribute term; whole-output reduction
applies to the entire sum, as before. Flat subtractive armor follows, then confirmed
critical doubles the **post-armor** amount. Zero damage remains possible. Natural
1 misses and natural 20 hits/threatens under the existing explicit natural_1_20
policy; confirmation reuses the same temporary-modified Attack/defense. Shimmer is
unchanged. No minimum damage or percentage mitigation is introduced.

New physical attribute candidates must be quarter increments. Historical .3/.6
remain accepted for research/reproduction; old input behavior is untouched.
Other global contribution multipliers remain continuous experimental controls.

## Foundations and fixtures

`specialty_fixtures.improved_parameters(hp_maximum=30)` provides the promising
candidate: attribute coefficient 1.0; twice the 3.3 weapon contribution through
`damage_identity.weapon_multiplier: 2`; maximum damage benefit 12; HP cap 150%;
armor benefit anchors 1/2/3 at L1/25/100; independent prices unchanged. The damage
curve retains initial 4 and existing +1 per level, capped at 12. HP benefit retains
10 at L1 and interpolates to the requested maximum at L25. These interpolation
choices are explicit experimental fixtures, not new author-selected rules.
`HP_MAXIMA` exposes 25/30/35/40, and arbitrary legal maxima remain possible.
`foundation_fixtures.candidate_parameters()` is the unchanged original 3.3 control.

Recent findings are **author-reported experimental evidence**, not independently
repeated broad balance claims in this implementation: generalists initially won
above 90% on average; attribute-led builds spending roughly 80% TP on weaknesses
improved diversity and duration, with representative L100 generalist averages near
60%. Health/armor recovered through construction alone, reducing priority on broad
price changes. Improved-foundation research reported 106 matchup configurations
without mechanically unwinnable or timed-out encounters. HP maximum 40→30 raised
damage-vs-health wins 21.5%→42% in 200 trials. Lower proportional caps sometimes
strengthened high-END health builds. Original experiment IDs were not supplied;
these claims are recorded as supplied evidence, not newly measured results.

Generalists ideally average about 60%, with 75–80% acceptable if necessary; damage
should be attractive, accuracy can be weakest while viable, evasion should compete
at high levels, and health/armor should differ usefully. Intentional counters may
approach 90%. Hero advantage, ordinary-attack survival for damage Heroes and
functional L1–4 encounters remain preferences. None is enforced as an engine rule.

## Version 3 build generation

Version 1 and 2 retain exact historical behavior/digests. Version 3 extends the
version-2 interface with mandatory `philosophy`: reinforced, attribute_led,
training_led, hybrid or generalist. This label records the intended design;
independent `attribute_weights`/explicit allocation, `specializations`,
`specialty_tp_target`, `primary_share` and tailored `support_weights` determine
actual purchases. It does not infer opponent weaknesses. `TP_TARGETS` provides
.05/.20/.35/.50/.65/.80 without restricting other shares. For attribute-led
80%-complementary builds use **specialty_tp_target .20**, not .80.

Version 3 keeps the disclosed affordable-first-primary whole-rank exception.
Remaining purchases respect per-statistic cost-share targets; leftovers are legal.
Prices and current-level effectiveness are checked on each purchase. Mandatory
spending receipts report each rank, price and phase, next-rank price and blocking
reason: insufficient available TP, intended-share limit, HP cap or no current effect.
Actual shares of spent and available TP, unmet identities, partial HP ranks and
nominal/effective HP gains are visible alongside natural income and withheld TP.
A philosophy label is never a claim that a requested specialty survived purchases.

`equipment_candidates` gives an ordered list of complete explicit loadouts;
selection takes the first lawful choice for the actual attributes/capacity,
recording rejected choices and reasons. It is exclusive with `equipment` and
`explicit_fighter`. No hidden stat reassignment or equipment downgrade occurs.
With no candidates, illegal explicit gear rejects. Optional `equipment_budget`
requires `equipment_budget_label` and explicit `equipment.budget_cost` on each
candidate. These are labeled experimental construction-budget units, not a Gem
pricing simulation. Examples compare cost 100 against budget 100, identical WR
progression, Weight and armor. Canonical monetary prices remain unresolved.

Optional per-build `final_spending` requires `enabled`, ordered
`allowed_statistics`, and bounded `max_purchases`. Only explicitly permitted
supporting stats are eligible; primary specialties cannot appear in this list.
Enabled passes repeatedly buy the first affordable effective rank in declared
priority order. This can skew actual shares and is separately reported with TP
spent, per-purchase phase and purchase-limit termination. Omitted or disabled
preserves leftovers. Explicit fighters are never rebuilt. No specific opponent,
future roll or hidden state is consulted; counter-building is not implemented.

## Diagnostics and limitations

Results preserve uncertainty intervals, hit/confirmed-critical probabilities,
raw/net damage, duration distributions, separate ordinary exhaustion/Shimmer
endpoints, normal/critical one-hit potentials, contribution breakdowns, actual
investments and duplicate effective-build groups. New output adds `specialty_weapons`,
applied/omitted policies, AP source, equipment rejection receipts, final spending
provenance and `damage_hero_survivability` (ordinary-HP survival of one normal
ordinary attack, independent of Shimmer). Full expanded fixtures remain inspectable.

This is a **stationary** model. Legacy SPD caps, meaningful movement, Sweep
clearance, reach, facing, action/reaction costs, Pressure, shields and dual wield
are not simulated. Two-handed eligibility is implemented; two-handed tactical
opportunity costs are not. A mode's form is supported; its spatial coverage is not.
No universal specialty stat gate or benefit is asserted from an identity label.
Results explicitly call this an incomplete experimental approximation.

## Reproduce, publish and deploy

`examples/training-3.4-{weapons,attack,builds,progression,scaling,restrictions}.json`
are six bounded seed-42 requests. Weapons covers all three pairings on matched
foundations; builds covers six TP targets/archetypes and optional support spending;
scaling covers STR/DEX/Both/Either and all four populations; progression covers
L1/5/10/25/50/75/100; restrictions demonstrates illegal-candidate rejection, armor,
hand and form restrictions, and multiple lawful modes. Arbitrary L1–100 work.

Move experiment_type/seed/trials to the outer submit_experiment call, remaining
fields into configuration, and use a fresh UUID per run. Run each twice and compare
simulation_sha256 (source/performance provenance is outside this hash).

Run full unit suite; `scripts/validate_examples.py --smoke` and
`scripts/validate_hp_d20.py` on Windows; `scripts/verify_training_exports.py`;
`scripts/validate_specialty_weapons.py`; `scripts/export_training_schema.py` after
schema changes. Linux cannot verify native Windows launcher/protected workers;
Windows GitHub Actions executes those checks. Review a branch/PR for this major
extension and merge only after passing checks under the authorized mission.

After publication use existing guarded `scripts/deploy_training_1.ps1
-ExpectedMainCommit <exact-reviewed-main-sha>` on the **existing Windows installation**.
It rejects dirty/divergent/moved source and active jobs, validates before launcher
Stop/Start and compares fresh worker source/version. Private state, limits and tunnel
are untouched. A GitHub CI pass is not installation on the user's PC. No remote
command/update endpoint is provided by the four Combat Lab tools. If the session
cannot reach the Windows host, the user must run that guarded command once, then
refresh the existing plugin. Connected 0.13.0 / specialty-weapons-1 runs and repeated
digests are the final deployment verification; do not claim it from CI alone.
