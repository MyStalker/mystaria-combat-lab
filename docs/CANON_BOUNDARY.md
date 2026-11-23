# Canon and experimental simulation boundary

## HP/d20 experimental replacement foundation / 0.8.0

The author-approved Batch 1 foundation was independently documented in Codex
commit `b6a192a23d81562d1379d78c739b66f6beee4f15`. See
[the exact manifest](hp-d20-canon-manifest.json) and [HP scope](HP_D20.md).
It is approved experimental replacement-prototype canon, preserving operative
wound rules and all prior legacy provenance. WR, weights, construction and
requirements supplied by experiments are explicit fixtures, not finalized
catalogue conversions. Initiative/turn order and flat temporary raw-damage
fixtures are declared experimental policies. HP exhaustion is not death,
incapacitation or Shimmer resolution. This simulator publication does not
authorize additional canon changes or establish deployment.

## Three-flame Pyromancy / 0.6.0 (review build)

Current canon reference is Mystaria Codex main
`ab443757a496062aa2f101b814eff49d406ff1ec`; individual retrieved blobs are in
flame-canon-manifest.json. Blue Flame's half Burning buildup is author-approved.
Blue/White armor-MR bypass, White's no-Burning mode, typed-SR MR weights and
public-sheet forecast are conditional experiments, not canonical spell rules.
Glassweave's approximately 40% caster-victory design goal is not universal parity.
Existing Ice Stab still delivers Freeze. No Codex file was modified.

## Precision targeting v1 / 0.5.0 (review branch)

Latest main canon was retrieved for this task in index/changelog/subject order.
Physical exposed/gap/head-gap rules and Power Attack retain their approved
distinctions. Localized versus whole-body armor MR, public-sheet AI and declared
location/trajectory fixtures are explicitly conditional. Ongoing elemental SR
is unchanged, so this does not resolve localized Burning/Freeze resistance.
See [precision scope and limits](PRECISION_TARGETING.md). No Codex rules changed.

## Elemental schema 2 / 0.4.0

The latest retrieved canon for this upgrade is main
`895b1729da172c7f60065f908a9b955e68c4846c`, including the author-approved
Wakecraft offensive modes, incoming-Power Shatter and Cleanse. The
[elemental manifest](elemental-canon-manifest.json) pins each retrieved file.
Earlier magic provenance below remains historical rather than being rewritten.

[ELEMENTAL_ENGINE.md](ELEMENTAL_ENGINE.md) distinguishes approved status behavior
from every required experimental timing, defense, rounding and quantitative
policy. Hex drain numbers, Acid fractions, Air damage conversion, typed SR,
Cleanse active-condition scope, Entombed expiry and shield breakthrough are not
canonized. Sharpness is exclusively a simulation comparator. Toxic is tracking
only. Effective-sheet examples cannot certify equal SP/wealth development.
No Mystaria Codex file was modified by the engine upgrade.

## Historical schema-1 provenance

This simulator does not approve Mystaria rules. The current authority is
[Mystaria Codex main](https://github.com/MyStalker/mystaria-codex), beginning with
its Canon Index and Changelog. The original engine audits used commit
`bb7d5b84027820f4a8b88dad16c73d88471b02da` for magic; docs/canon-magic/manifest.json
records individual blobs. On 2026-11-19 the latest main Index and Changelog were
retrieved again and matched the archived blobs `d81f52d8c64c0471cdefc132ac3c4266ed69d8da`
and `0da4a146eb9ab4336b2abc4729431439bf879825`. This is provenance, not a promise
that future main remains unchanged. This publication changes no Codex files.

Detailed implementation classifications and omissions are in
[SPELLCASTING_INVENTORY.md](SPELLCASTING_INVENTORY.md) and
[IMPLEMENTATION_INVENTORY.md](IMPLEMENTATION_INVENTORY.md).

| Approved rules represented by the engine | Experimental or unresolved procedure |
|---|---|
| Combat Speed initiative and existing tie priorities | Refresh timing after genuine mid-combat changes |
| Two actions and at most one offensive action; nominal channel ceilings | Mixed-action accounting and equipment-switch fixture |
| Implement IR 26/30/35/40/48 and independent squared equipment Power; seven tuning properties | Complete spell Power equation and attribute multiplier; numerical Reach tuning rejected |
| Finite MP and real compatible medium, finite reservoirs | Level-I aliquot conversions, capacity fixtures, MP rounding and initial capacity timing |
| Fire thresholds and matching-element accumulation | Explicit tick boundary and typed SR/MR equation |
| Water erodes MR by 15% at >=1 SR, 30% total at >=4 SR | Un-eroded SR snapshot, expiry restoration and fractional rounding |
| Approved armor tables and qualified ceramic shield factors | Subtractive spell injury/ward/shield pipeline and magic shield wear handling |
| Prepared defense constraints and compatible seizure odds | Deny-only seizure scheduling; full takeover unsupported |
| Physical combat and approved supported enchantments | Physical form injury base_impact_test; movement and other declared assumptions |

The complete INT-squared-plus-implement spell equation, fixed-category or
Combat-Speed targeting, END-squared-plus-MR-squared spell defense, positive MR
weight (including .65), and elemental coefficients .60/.70/.80 are **test policies**.
No coefficient has been selected as balanced or made canon by publication.
See [MAGIC_EXPERIMENTS.md](MAGIC_EXPERIMENTS.md) for every required policy.

Examples are diagnostic effective-sheet fixtures, not verified equal-SP,
equal-wealth or campaign-legal progression builds. Their results cannot establish
the requested definitive 50% caster/warrior parity. Unsupported spells, trained
techniques and missing mechanics remain rejected or explicitly unresolved.
# Upgrade 2 version boundary (November 23, 2026)

hp-d20-2 implements the approved experimental full Both-stat damage and
natural-20 confirmation rules using exact original Attack/defense totals.
Coordination strengths 1..4, initial stance, cap treatment and adaptive utility
are explicit experiments, not final canon. hp-d20-1 remains historically
executable. Natural-20 auto-hit remains unresolved and is not added. Status
delivery remains outside these physical HP experiments; the confirmed multiplier
is diagnostic only. All operative wound/equipment/material/Craft/SP/MP/pricing
identities remain preserved. See HP_D20_2.md for precise supported scope.
