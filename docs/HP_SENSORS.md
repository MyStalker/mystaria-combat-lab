# Handheld sensor contacts - 4.3-M1c

`hp-sensors-1` lets an observer operate actual handheld Mana Sensor or Echosounder
hardware over `hp-planning-1`. Each own-phase sample returns identity-free contacts
(position and footprint only). A declared investigator with nothing better to do
may take one ground step toward an unexplained contact. Contacts never permit an
attack: physical offense still needs the actor's own current normal vision and an
actual native delivery.

This adds the first machine sensors to M1. It does not complete M1 communication,
countersensors, sensor fusion, machine/remote feeds or any later reasoning work.

## Canon applied

Source: Codex `40_Kobold_Technology_and_Orbcraft.md` at `6ffdb25` (see
[the manifest](hp-sensors-canon-manifest.json)).

| Rule | Use here |
|---|---|
| Mana Sensor handheld working range QI-V 10/20/40/80/160 ft, QVI 320 ft | Exact range by matched Quality; Junk has no sourced range and rejects |
| Mana Sensors do not penetrate walls | Any closed wall cell on every voxel ray blocks a Mana sample |
| Mana Sensors detect mana stored in a Leywell, Codex or creature | Only bodies owning an actual MP pool are Mana contacts |
| Echosounder = Acoustic Sensor + Sonic Projector + suitable Orb | All three must be actual, distinct, owned, equipped hardware in one assembly |
| Echosounder handheld working range QI-V 30/60/120/240/480 ft, QVI 960 ft | Exact range by matched Quality |
| Echosounder detail: III detailed mapping and hidden creatures | QI-II samples run (and count) but report no body contacts |
| Darkness, smoke or stillness do not stop active echo detection | Smoke never blocks an Echosounder sample |
| Sonic buildup at or above 0.5x effective status HP scrambles Acoustic Sensors | An Echosounder sample is skipped and counted as `sensor_disrupted`; the Mana Sensor is unaffected |
| QI handheld Orb .25, Acoustic Sensor .25, Sonic Projector .75; Quality multiplier I-VI 1/1.5/2/2.5/3/3 | Fixture Weights. Mana Sensor Weight is unsourced and borrows .25 conditionally |

## Research policies (not canon)

The `policy` object names each choice so it appears in every receipt:

- **Hardware:** sensor, Orb and (Echosounder) Sonic Projector must share one
  handheld Quality. Canon says only "suitable Orb".
- **Tariff:** samples cost zero actions and zero in-encounter MP. The Codex
  operating reference is 1 MP per 30 minutes for ordinary sensors (2 MP per
  minute for advanced analysis). Whether activation inside an encounter charges a
  first interval, and the Echosounding action cost, are open.
- **Obstruction:** closed rays from any actor voxel; every wall cell and every
  other body blocks. Echosounder through-wall mapping (wood good, stone moderate,
  reinforced poor, insulation blocked) is not modeled, so this can only
  under-detect for the Echosounder. Smoke is also transparent to the Mana Sensor,
  and bodies sealed in an intact closed cockpit are not sensed (as for vision).
- **Mana targets:** owning an actual MP pool; natural creature mana strength and
  absolute sensitivity are open.
- **Identity:** contacts carry no identity, team, targetable state, HP or sheet.
- **Use:** an idle approach actor with no current visible hostile and no memory
  target may take one step toward the nearest unexplained contact.

A contact is unexplained if no currently visible body is anchored at that cell
and it is not the observer itself. Because contacts carry no identity, a hidden
ally can be investigated just like a hidden enemy. That is intended.

## Information boundary

The pure selector (`hp_sensors_policy.decide`) receives the planning observation,
the contacts, the actor's own policy and the prior decision. It receives no
Session, RNG, hidden sheet, intention, team of a contact or callback. It returns
the prior decision unchanged unless the investigation rule applies, so the prior
planning, memory and current-sight rules all remain in force.

An unconscious operator takes no sample.

## Execution

Each operator samples during its movement and offense decisions. A contact step
uses the same native move order, recheck and no-retry rule as earlier layers.
Offense is never changed by contacts. With `sensors: []` and `investigate: []`
the session follows the exact `hp-planning-1` path and the trial is byte-identical.

## Interface and limits

Actions: `hp.sensors.specification`, `.templates`, `.query`, `.prepare` and
`.job.submit`. Four templates: `mana_contact`, `mana_wall`, `echo_contact` and
`echo_low_quality`. Five exported schemas live in `schemas/hp-sensors-v1-*`;
eight complete requests live in `examples/hp-sensors-4.3/`.

At most 8 devices, 15 contacts per sample and 96 recorded samples per trace.
Every operator's worst-case extra geometry for one decision (one extra restricted
observation, each device's rays, and one investigation route) must fit the
existing 250,000-step policy ceiling, and is charged for both phases in the
conservative work estimate. New metrics are `sensor_samples`, `sensor_contacts`,
`sensor_disrupted` and `sensor_contact_moves`.

Not supported: countersensors and concealment contests, Counterwave echo
suppression, ping noise revealing the operator, Magic Mirror and Physical Sensors,
sensor fusion, machine or remote feeds, relays, larger equipment, color
specialization and racial or Prismind intelligence equivalence. No installation,
resource, saved-record or canon changes.
