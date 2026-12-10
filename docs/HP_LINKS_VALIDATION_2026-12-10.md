# Cipherlight link development evidence - December 10, 2026

Development evidence for `hp-links-1` (4.3-M1e), built on `hp-countersensors-1`.
Not installation or connected verification.

## Portable checks (Linux, Python 3.13, jsonschema 4.26.0)

- `python scripts/validate_hp_links.py --external-schemas`: five schemas pass
  Draft 2020-12, eight requests validate, export drift is zero and 18 focused
  tests pass (10 engine/validation, 8 job/API).
- Four controls, 2 paired trials each, seed 20261214 (pilot sends, foe2 listens):

| Control | Linked case | Unlinked case |
|---|---|---|
| `linked_contact` | 4 deliveries, 12 contacts received, 2 contact moves | 0 moves |
| `blocked_link` (wall) | 0 deliveries, 0 moves | 0 moves |
| `out_of_range` (25 ft vs 30 ft) | 0 deliveries, 0 moves | 0 moves |
| `concealed_source` (tier 5 vs QIV) | 4 deliveries, 8 contacts, hidden body absent, 0 moves | 0 moves |

No case made an attack. With `shares: []` the trial is byte-identical to
`hp-countersensors-1` for both paired seats. Seed 20261214 was chosen so the
sender acts before the listener in both paired seats; under other seeds the
same-round policy yields no move when the listener acts first.

## Native acceptance

The protected Windows worker section runs in the CI `reasoning` lane on the pull
request; that run is the native evidence for this milestone.
