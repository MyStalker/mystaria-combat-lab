# Countersensor concealment - 4.3-M1d

`hp-countersensors-1` adds actual owner-worn countersensor modules over
`hp-sensors-1`. A module conceals its owner from a matching mechanical sensor
sample when its effective concealment tier beats the sensor's Quality. Concealed
bodies produce no contact, so no investigation step follows. Normal vision,
memory, reports and unrelated sensors are unchanged.

## Canon applied

Source: Codex `40_Kobold_Technology_and_Orbcraft.md` at `6ffdb25`, "countersensor
resolution" (November 26, 2026); see [the manifest](hp-countersensors-canon-manifest.json).

| Rule | Use here |
|---|---|
| Effective concealment tier = max(0, Countersensor Quality + equipment size category - target size category), sizes miniature/handheld/personal/vehicle/industrial = 0-4 | Computed per owner and modality from the actual module's Quality and size |
| Compare with the opposing Sensor Quality; higher tier automatically defeats that mechanical sensing mode | Higher tier removes the body from that sample |
| Equal tier is an even contest; lower tier favors detection; exact check formula open | See policies below |
| Applies only to the relevant covered phenomenon | Mana countersensors face Mana Sensors; acoustic countersensors face Echosounders |
| Natural perception is not automatically defeated | Normal vision is unchanged |

## Research policies (not canon)

- **Equal tier:** no check formula is approved, so the scene declares the result:
  `..._treated_as_detected_test` (default) or `..._treated_as_concealed_test`.
- **Lower tier:** always detected; no favored check is rolled.
- **Coverage:** the owner body only; several matching modules do not stack (the
  highest tier applies). Projected concealment fields are not modeled.
- **Target size:** every owner declares a size category. Footprints are never
  converted to size categories.
- **Tariff:** zero actions and zero in-encounter MP while equipped.
- **Hardware:** one module with classification `countersensor`, Quality Junk-VI,
  in an owned, equipped assembly of its own. Its Weight in the fixture borrows the
  .25 QI handheld supporting-module reference and is conditional.

## Information boundary

The comparison happens inside the actual sample. The observer receives the same
identity-free rows as before, minus concealed bodies, and never learns a tier,
owner or that a countersensor exists. `sensor_concealed` is a diagnostic metric
only. With `countersensors: []` the trial is byte-identical to `hp-sensors-1`.

## Interface and limits

Actions: `hp.countersensors.specification`, `.templates`, `.query`, `.prepare` and
`.job.submit`. Five templates: `mana_concealed` (QV handheld on a personal body,
tier 4 vs QIII), `mana_outmatched` (tier 2), `equal_tier` (tier 3), `wrong_modality`
and `echo_concealed`. Five schemas in `schemas/hp-countersensors-v1-*`, nine
complete requests in `examples/hp-countersensors-4.3/`. At most 8 modules and 16
size declarations. The comparison is a constant-time lookup on already charged
sensor rays, so the work estimate is unchanged.

Not supported: holograms and optical invisibility, spoofing or false signals,
Counterwave Stealth bonuses and echo suppression fields, natural-perception check
bonuses, Magic Mirror and Physical Sensors, color specialization, machine feeds.
No installation, resource, saved-record or canon changes.
