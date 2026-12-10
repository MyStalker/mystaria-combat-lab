# Cipherlight contact links - 4.3-M1e

`hp-links-1` lets a sensor operator share its current identity-free contacts over
actual Cipherlight hardware. A sender carrying a Transmitter or Transceiver and
operating an actual handheld sensor broadcasts each recorded sample to declared
same-team recipients carrying a Receiver or Transceiver. A delivery needs the
sender's approved broadcast Range and an uninterrupted Line of Light. A
receive-only recipient can use a relayed contact for one investigation step; it
never grants attack permission. Countersensors act before the relay, so a
concealed body is never sent.

## Canon applied

Source: Codex `40_Kobold_Technology_and_Orbcraft.md` at `6ffdb25` (Transmitter,
Receiver and Transceiver; working broadcast Range; Line of Light; Transmission VI);
see [the manifest](hp-links-canon-manifest.json).

| Rule | Use here |
|---|---|
| Transmitter sends, Receiver receives, Transceiver does both | Module classification decides the roles |
| Handheld broadcast Range QI-V 100/300/1,000/3,000/10,000 ft; QVI 30,000 ft | Exact `range_feet` rating required on every sending module |
| Module size factors miniature/handheld/personal/vehicle/industrial 0.25/1/3/10/30 | Multiplied into the rating (a QI miniature Transmitter reaches 25 ft) |
| Range belongs to the sender | Only the sender's Range is checked; receive-only modules carry no rating |
| A completely obstructed path without a relay cannot connect; Line of Light does not pass a solid wall | Walls on the path block delivery |
| Simple commands and text have negligible Throughput | Throughput is not charged |

## Research policies (not canon)

- **Path:** the existing closed delivery ray. Any wall or body on it blocks. Line
  of Light curvature, alternative routes and relays are not modeled.
- **Environment:** clear air at 100% Range; smoke does not block Cipherlight.
  Weather factors 75/50/25% are approved but no weather is modeled.
- **Content:** the sender's own current contacts after countersensors, in the
  same identity-free form. Contacts at the recipient's own position are dropped.
- **Timing:** each recorded sender sample is broadcast at once. Relayed rows are
  usable only in the same round and are never stored or forwarded, so the result
  depends on initiative order.
- **Tariff:** zero actions and zero in-encounter MP. Operating rates are open.
- **Use:** a declared approach recipient that has no sensor of its own uses the
  same sensor selector over relayed rows: one investigation step, no attack.
- **Hardware:** one module per owned, equipped assembly. Fixture Weight borrows the
  .25 QI handheld supporting-module reference times Quality and size factor and is
  conditional. Junk Range is unsourced and rejected.

## Information boundary

Recipients receive positions, profiles, family, sensor label and round only. They
never learn who sent a row, its identity, team or tier. With `shares: []` the trial
is byte-identical to `hp-countersensors-1`.

## Interface and limits

Actions: `hp.links.specification`, `.templates`, `.query`, `.prepare` and
`.job.submit`. Four templates: `linked_contact`, `blocked_link` (wall between
sender and receiver), `out_of_range` (QI miniature Transmitter, 25 ft, receiver
30 ft away) and `concealed_source` (QVI countersensor, tier 5, beats the QIV Mana
Sensor). Five schemas in `schemas/hp-links-v1-*`, eight complete requests in
`examples/hp-links-4.3/`. At most 16 devices, 8 shares and 7 recipients per share.
Each sender adds one ray per recipient and each receive-only listener adds the
observation and route ceiling of an investigator; every per-decision ceiling stays
within the existing 250,000-step geometry limit and is charged in the work estimate.
With two reactive actors, the resume control fits 8 paired trials per case.

Not supported: relays and lighthouse networks, directional ×20 beams, weather,
encryption, interception, jamming, magic-resistant insulation, guided reflective
or fiber-optic routes, Prismind transit and hopping, Magic Mirror feeds, machine
sensor feeds and data fusion beyond simple de-duplication. No installation,
resource, saved-record or canon changes.
