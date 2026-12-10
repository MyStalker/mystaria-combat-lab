# Countersensor development evidence - December 10, 2026

Development evidence for `hp-countersensors-1` (4.3-M1d), built on `hp-sensors-1`
(PR #41). Not installation or connected verification.

## Portable checks (Linux, Python 3.13, jsonschema 4.26.0)

- `python scripts/validate_hp_countersensors.py --external-schemas`: five schemas
  pass Draft 2020-12, nine requests validate, export drift is zero and 19 focused
  tests pass (11 engine/validation, 8 job/API).
- Five controls, 2 paired trials each, seed 20261211 (`foe2` metrics):

| Control | Countersensor case | Exposed case |
|---|---|---|
| `mana_concealed` (tier 4 vs QIII) | 4 concealed, 0 moves | 2 contact moves |
| `mana_outmatched` (tier 2) | 0 concealed, 2 contact moves | 2 contact moves |
| `equal_tier` (tier 3, detected policy) | 0 concealed, 2 contact moves | 2 contact moves |
| `wrong_modality` (acoustic vs Mana) | 0 concealed, 2 contact moves | 2 contact moves |
| `echo_concealed` (tier 4 vs QIII) | 4 concealed, 0 moves | 2 contact moves |

No case made an attack. With `countersensors: []` the trial is byte-identical to
`hp-sensors-1` for both paired seats.

## Native acceptance

The protected Windows worker section runs in the CI `reasoning` lane on the pull
request; that run is the native evidence for this milestone.
