# Canon and experimental simulation boundary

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
