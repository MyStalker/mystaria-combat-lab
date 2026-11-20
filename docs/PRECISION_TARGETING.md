# Precision targeting v1 — conditional experiments

The optional targeting-v1 extension works with existing schema-1 warrior/magic
and schema-2 elemental encounters. A **precision-1** worker is required. Old
untargeted inputs, result records and deterministic regression digests remain
compatible. The four MCP tool names and resource limits are unchanged.

## Authority and scope

Consult latest main of MyStalker/mystaria-codex: Canon Index, Canon Changelog,
22_Combat_Endurance_and_Shimmer_Guard.md, 35_Magical_Media_and_Contests.md,
09_Equipment_and_Economy.md and AGENTS.md. The implementation preserves the
existing conditional Power, typed-SR, accuracy, medium, MP and channel formulas;
it does not complete the newer Craft-Mastery/Channel-Limit migration.

Approved physical targeting: exposed region +1 category / AR0; real structural
gap +2 / AR25; real protected head gap +2 / AR25 and physical weapon Power
times 1.25. Two-action Power Attack remains times 1.25, with one self-PP until
next own turn and no innate hit penalty. One total offense is preserved.
Weapon head-gap multipliers never apply to spells, including physical Water
and Ice Stab. Independently calculated elemental weapon riders do not acquire
the physical head multiplier. Gap hits do not damage a bypassed ceramic panel.
Shield interceptions remain valid; breaking-blow overflow goes to the ordinary
covered body, without a head-gap multiplier.

## Fixture contract

Each configured matchup requires `targeting` with version 1 and these policies:

| Field | Supported values |
|---|---|
| accuracy | add_categories_once |
| ar | declared_location_test |
| mr | coverage_localized_test (A), whole_body_test (B) |
| status_mr | whole_body_after_contact_test |
| evaluation | expected_injury_then_status_test |
| knowledge | public_effective_sheet_test |

Both combatants then declare `targeting.strategy` (`ordinary` or `precision`),
`spell_delivery` (`focused` or `broad`) and zero to eight `locations`. These
locations describe **the wearer's own actual targetable regions**. Empty means
no declared opening. A location has an id, kind (`exposed`, `armor_gap`,
`head_gap`), explicit visibility/accessibility booleans, minimum/maximum grid
distance, compatible trajectories (`physical`, `fire`, `water`, `ice_stab`,
`freeze`), separate `fixture_ar` and `fixture_armor_mr`. The executable validator
rejects unsupported values; the JSON Schema describes the same extension.

No armor material automatically supplies a gap, exposed skin or vulnerable
anatomy. Location fixtures must be justified by the encounter's equipment and
geometry. Hidden, inaccessible, out-of-range and trajectory-incompatible
locations are unavailable. Ordinary weapon reach and spell reach still apply.
Broad spell delivery cannot choose precise locations. This open-collinear
simulator does not infer complex terrain, rear access, grapples or visor motion.
Extremely tiny exposed openings' separate +3 procedure is not implemented.

Policy A uses the declared armor MR at the chosen location, plus independent
`magic_defense.fixture_extra_mr`. Policy B retains ordinary armor MR everywhere.
AR25 never implies MR25. Existing Water erosion continues under its old rules;
targeting itself never removes innate MR or independent prepared defenses.
The declared gap AR is capped at the suit's current effective AR in this test
policy, so a gap never makes AR0 or already destroyed armor more protective.
This is an explicit simulator treatment of degraded/AR0 armor, not new canon.

**Important unresolved limitation:** Ongoing elemental pools retain existing
whole-body typed SR under both policies. Raw delivered magnitude, coefficients,
duration, refresh and reactions are unchanged. Policy A here tests localized
**direct impact**, not a newly invented per-location Burning/Freeze threshold.
A fully localized ongoing-status model needs a separately declared and reviewed
policy; these results cannot settle that question.

## Tactical policy

The precision heuristic enumerates legal choices and the existing twenty-face
outcome distribution without calling the random sampler. It scores expected
remaining injury stages plus a small bounded marginal-status utility term. It
considers current protection, actual shields/prepared defenses, wounds, Power
and accuracy. Ordinary wins exact ties. Full versus Power Attack is compared
when the existing physical action plan permits both; equal injury avoids an
unnecessary self-PP. Existing defensive, dual, movement and spell resource
strategies remain separately selected.

All relevant effective sheets and fixtures are explicitly public test knowledge.
This is a greedy diagnostic heuristic, not a claim of optimal play, hidden-stat
inference or complete expected retaliatory-risk planning. No future rolls are
read. Actor targeting strategy is independent from its existing combat strategy.

## Diagnostics and validation

Results retain all previous metrics and add `combatants[].targeting.totals`:
attempts, intended-location hits, misses/interceptions and resolved-location
wounds by ordinary/exposed/armor-gap/head-gap; no-legal-opening attempts; Power
Attack precision combinations; and conditional-on-body-contact AR/MR prevented
injury-stage counterfactuals. These counterfactuals are not actual extra wounds
or counts of whole attacks. Elemental ticking wounds remain separately in the
existing elemental metrics; no arbitrary location is attributed to a later tick.
MP, medium, Power Attack count, duration, outcomes and seed-cluster intervals
remain available. Traces name intended and resolved locations and protections.

Primary fixture: `examples/precision-pyromancer-nullporcelain.json` — level 25,
Quality II implement, ordinary 1-MP Pyromancy, unenchanted arming-sword soldier
with Heavy Quality II Nullporcelain. All four cases retain the same builds,
resources, seed 42, five-tile start, action rules and ordinary-targeting warrior.
The soldier's **declared hypothetical joint/head openings** are varied only in
the no-opening control. These are not a claim that all Nullporcelain has gaps.
The caster has Light Quality II Boughsteel, finite MP and medium, no free wards
and no weapon fallback in this basic-spell test. Equal allocated points do not
establish equal race, SP, wealth or equipment investment.

`precision-materials-and-wakecraft.json` compares Nullporcelain, Glassweave and
Boughsteel with Pyromancy/Water, including both sides' precision. It changes
both sides' strategies deliberately and is not a caster-only treatment effect.
`precision-progression.json` adds level 50/Quality IV and level 100/Quality V
Pyromancy/Ice Stab comparisons. Enchantments are absent to isolate targeting.

Run `python -m unittest discover -s tests -q`,
`python scripts/validate_examples.py --smoke` and
`python scripts/validate_precision.py --trials 10000 --secondary-trials 1000`.
The existing elemental regression script also accepts `--output` so a new
verification report can be saved without overwriting historical validation.
The last command uses the real resource-limited Windows worker and stdio MCP
in disposable development state; it is **not** the connected live queue or a
deployment restart. `docs/PRECISION_VALIDATION.json` identifies its transport.

The existing elemental upgrade is still review PR #1. This precision review
branch integrates that source and the newer main documentation without merging
either review into main. Install/restart through the existing launcher only
after selecting the intended tested build; no second tunnel is required. A
stale worker rejects targeting safely instead of silently ignoring the fields.
