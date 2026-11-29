# 4.1-M2: current character construction and commitment diagnostics

Completed milestone `character-1`, config version 1, originally reviewed on
`character-4.1-m2` above M1. PRs #14–#16 are now merged and the installed source
is independently [connected-verified](engineering-connected-verification.json).
No saved-sheet conversion or new canon is performed. The installed release label
remains 4.0.0.

## Scope and discovery

This implements Mode I numerical construction plus a reusable pure function for
action commitment and attack-check diagnostics. It does not run encounters or
apply damage/status/fuel effects. The existing `research-1` constructor and duel
engine remain unchanged; their historical terminology and saved digests retain
their meaning.

Use the existing four-tool envelope (`hp_d20_duel_v1`, outer seed 0/trials 1,
configuration schema 4/ruleset `research-1`, request API version 1):

| Nested action | Request payload | Result |
|---|---|---|
| `character.specification` | `{}` or `{"section":"construct"}` | Constructor schema, current 13-race table, experimental control policy and limitations |
| `character.specification` | `{"section":"actions"}` | Commitment/check-sequence schema |
| `character.construct` | `config_version`, `mode:numerical`, `build`, `policy` | Current attribute/HP/mana/training/equipment receipts and declared attack profiles |
| `actions.evaluate` | `config_version`, `mode:numerical`, `characters`, `actions` | Per-action commitment legality, actual modified checks, resulting action/channel budgets |

These are read-only calculations, not persisted experiment records. Results retain
complete input snapshots/hashes and executed source provenance. The compact outer
MCP envelope and its fingerprints do not change. Connected availability requires
a later authorized installation; GitHub publication is not installation.

## Current progression and provenance

The authority is pinned in `character-canon-manifest.json`, from Codex main
`4379a4d86f7837f02fd61eec6b5fb975fbb0e524`. Its latest economic additions do not
alter these character mechanics. The owning Combat, Races, World and Orbcraft
rules supersede the historical 4.0 controls for this new opt-in constructor.

| Quantity | Implemented current behavior |
|---|---|
| Hero attributes | Racial base + actually allocated points + floor(L/5) milestone, then racial multiplier, minimum 1; no historical universal +10 |
| Attribute budget | 2L including the initial two points, plus explicit exceptional grants |
| SP | 2L + 2S + explicit grants, separate from TP spending |
| TP | floor(2L + S × t(L)) + explicit grants |
| S | Actually allocated Skill points only; racial bases, multipliers, milestones and enhancements do not create income |
| t(L) | Linear interpolation through (1,.5), (10,.5), (25,1), (50,2), (75,2.5), (100,2.5) |
| Extra HP allowance k(L) | Linear interpolation through (1,0), (25,0), (50,1), (75,1), (100,1.5) |
| Natural HP | max(1,floor(115 + marginal END)), marginal rates 4 through 50, 3.5 through 100, 3 thereafter; first band extends to −10 for explicit non-Hero fixtures |
| Purchased HP allowance | floor(1.5 × declared HP basis + k(L) × S); HP still costs actual TP |
| STR / INT damage references | 10 + marginal attribute, rates 1/1.5/2 over the same bands; profile data determines its actual contribution |
| Accuracy attributes | Physical floor((STR+DEX)/20); magical floor((INT+DEX)/20) |
| Agility attributes | floor((DEX+END)/20); one purchased Agility bonus supplies defense, Reflex and initiative |
| Poise | Explicit Strength-only policy + purchased universal Accuracy bonus; no DEX, item Accuracy bonus or independent Poise purchase |
| Weight capacity | max(0,floor(20+effective STR+effective END)) plus explicitly scoped extra capacity |

The current thirteen racial profiles include Untouched Serpentari 5 STR / 10 DEX /
7 END / 5 INT / 8 Skill, DEX ×1.25, and the Centaur profile. No SPD conversion or
old +10 is performed again. Custom races require sourced bases, multipliers and
mana mode; missing racial data is not invented. Non-Heroes require their own
explicit budgets and milestones, can reach −10 effective attributes, and never
inherit automatic Hero progression or reserves.

Exceptional grants have separate attribute/SP/TP fields and source provenance.
An exceptional racial entitlement can be declared there. This does not silently
reclassify racial starting Skill as allocated investment. A caller's source label
is not independent verification of that entitlement.

## Enhancements, equipment and mana

Enchantment and cybernetic attribute sources share the approved ceiling of 15
active attribute-enhancing systems, counted once per declared system, not per
attribute point. Non-stat systems do not consume that ceiling. Duplicate IDs
reject. These are sourced numerical systems; M2 does not certify anatomical
allocation, component-derived Quality, installation, biological displacement,
chronic rejection, equipment slots or material legality.

Natural, enchanted and cybernetic attributes remain separate. Cybernetic END
contributes to applicable mana, Agility and carrying capacity, but not HP. Enchanted
END contributes to applicable HP and physical statistics, but not mana. Augmented
Skill never creates SP/TP or additional Skill-based HP allowance.

`hp_allowance_basis` is an explicit experimental reconciliation choice:
`natural_only` uses unenhanced natural HP; `hp_eligible_end` uses HP including
eligible enchanted END. Both exclude cybernetic END. The control uses
`natural_only`, preserving the natural-attribute Health reference. This branch does
not silently settle the remaining enchanted-END/Health-cap interpretation.

Qualification-only STR/DEX/etc are distinct from actual attributes. They can
satisfy expressly declared requirements but do not add damage, HP, mana, Poise or
progression. Extra carrying capacity is a distinct field. Handling uses the higher
of DEX qualification and actual DEX plus explicit Handling allowance; it does not
sum two descriptions of the same allowance automatically. This is disclosed
numerical qualification policy, not new stacking canon.

Weight gear spends its finished burden from one shared capacity; Handling gear
compares its burden to Handling and spends no duplicate Weight. Genuine recoil,
magical, structural and compatibility requirements remain separate Boolean safe
expressions, with referenced values in receipts. Current material/Quality ratings
must be supplied. No universal extra STR/DEX gate or automatic Mastercraft waiver
is invented.

Equipment `accuracy_bonus`/`agility_bonus` are general stat modifiers. The separate
`defense_bonus` affects evasive defense only, preserving Reflex/initiative; a
selected attack profile's `accuracy_bonus` affects that profile only. This permits
declaring a Junk weapon's −2 without penalizing unrelated spells, and Junk armor's
−2 direct defense without turning it into an initiative penalty. No Junk catalogue
or specialty profile is automatically inferred. Poise includes purchased Accuracy,
not general item Accuracy. Contextual implant initiative/reflex bonuses remain
separate as well.

Mana uses natural + cybernetic END, excluding enchanted END. Ordinary capacity
includes the +10 compensation; Thornguard retain twice the floored capacity before
adding trained capacity. Mana Capacity costs 2/3/4/5 TP per rank in five-rank bands,
adds 5 MP per rank, and caps at 20 ranks/+100. Moontouched retain zero usable
natural MP while keeping strain capacity; Thornguard retain their personal shaping
restriction; a custom Drakyn fixture retains feeding-only recovery. Capacity is one
reservoir supporting Soul Strain, not two pools. Actual strain deductions, racial
equipment-strain ceilings and external/Warlock fuel binding remain unsupported.

## Explicit experimental training and profiles

Every request includes its whole policy. The supplied control labels unresolved
prices and benefits experimental: equal Accuracy/Agility prices, a simple escalating
rank price, HP benefit 10 at L1 to 30 at L25, selected physical/magical damage
benefits and a Strength/20 Poise conversion. None is final canon. Mana Capacity's
approved ladder is separate and cannot be overwritten through this training menu.

Price expressions can use `rank`, `level`, and `natural.ATTRIBUTE`; paid prices
must be nondecreasing positive integers. Benefits use the same natural-attribute
scope and current level, so enhanced END/Skill cannot self-finance Health training.
Receipts enumerate paid ranks, actual prices, nominal/effective benefits, partial
HP benefit, totals and leftovers. Useless newly purchased HP ranks reject. Existing
historical ranks are not migrated/refunded by this new-construction API.

Profiles supply inherent damage, fixed construction AP, physical/magical Accuracy
basis, profile-only Accuracy, an explicit attribute-damage expression and permitted
capabilities. Expressions may use level, effective attributes, `stat.str_damage`
and `stat.int_damage`. Raw damage is `max(0, floor(inherent + attribute contribution
+ trained damage))`. Mechanism-only, Both-stat, DEX or specialty
contributions require explicit sourced formulas; no name automatically supplies
missing Honed/Hulking, bow, firearm or spell scaling. This milestone reports raw
damage and protection separately; it does not apply mitigation or effects.

## Shared action commitment and checks

`commit_action` is a pure reusable kernel. It returns a candidate next action/channel
state, leaving the caller's state unchanged. The future operational resolver must
first verify/pay actual resources before committing that state. M2's numerical
diagnostic commits only declared action/channel budgets and sets
`resource_resolution_supported:false` and `effects_applied:false`.

Each declared actor turn starts with two actions, at most one offensive commitment,
and shared personal throughput. A hit, miss or zero-damage offensive attempt uses
that commitment. Damage, control and feints count as offensive. Quick uses one
action and −2 Attack; Full uses two and zero commitment penalty. Ordinary raw
weapon damage is unchanged. Utility uses actions without an attack penalty or an
offensive commitment; arbitrary utility d20 checks are unsupported.

Personal investment is restricted by half/full applicable CL, shared turn cap,
explicit minimum-one-MP eligibility and racial shaping rules. No universal CL
formula is invented: supply the applicable integer full limit. Switching full CL
within one turn rejects pending an explicit shared-channel-group policy. External
investment bypasses personal CL, but actual storage, discharge, color, power and
tariff legality remain for M3. A commitment result is not proof that fuel exists.

Capabilities explicitly enumerate allowed effects and bind to actual declared
equipment, SP Craft/ability purchase or sourced innate means. A spell requires a
spell capability. A damage-only fire spell does not thereby authorize physical
control. Geometry/reach must be explicitly confirmed; no stationary geometric
substitute is invented. The simulator verifies these bindings, not the truth of
arbitrary caller-declared canon labels or a complete spell catalogue.

Direct attacks and feints check against 10 + evasive Agility. Physical control uses
10 + max(evasive Agility, Poise), with one actual appropriate Attack check. Poise
does not become ordinary damage defense, Reflex or initiative. Natural 1 misses;
natural 20 hits/threatens; confirmation uses the same actual modified Attack and
defense, with natural 1/20 confirmation behavior. A missing confirmation is reported
pending. No random rolls are generated; optional supplied rolls are deterministic
fixtures, and no damage/buildup is applied.

## Bounds, examples and validation

Bounds: 32 characters, 256 actions, 32 equipment/profiles, 64 purchases/permissions,
32 enhancement records, 15 attribute-enhancing sources, at most 2,048 purchased-rank
receipts across an evaluation, 500,000 shared expression steps, 240,000 payload
bytes and 1 MiB result bytes. No new worker parallelism or resource ceilings.

Examples in `examples/character-4.1-m2/` demonstrate level-one Skill bookkeeping,
separate enhanced-END routes, and Quick/Full/miss/duplicate-offense checks.
Run `python scripts/validate_character.py`; regenerate only these exports with
`python scripts/build_character_examples.py`. Windows CI must also run the full
historical/protected-worker checks. Actual powered equipment, legal mecha and
cybernetic catalogues, stationary teams, sequences, spatial execution and tactical
reasoning remain subsequent milestones. No corrected Vibro balance study is
claimed by these numerical tests.
