# Team coordination development evidence - December 10, 2026

Development evidence for `hp-team-1` (4.3-M2b), built on `hp-links-1`. Not
installation or connected verification.

## Portable checks (Linux, Python 3.13, jsonschema 4.26.0)

- `python scripts/validate_hp_team.py --external-schemas`: five schemas pass
  Draft 2020-12, eight requests validate, export drift is zero and 19 focused
  tests pass (11 engine/validation, 8 job/API).
- Four controls, 2 paired trials each, seed 20261227 (`foe` signals, `foe2`
  coordinates; each attacker made 2 attacks in every case):

| Control | Coordinated case (`foe2`) | Independent case |
|---|---|---|
| `focus` | 4 marks, 4 coordinated decisions, 2 attacks on the marked pilot | default targets |
| `spread` | 4 marks, 4 coordinated decisions, 0 attacks on the marked target | default targets |
| `silent` | 0 marks, default targets | default targets |
| `blocked_signal` | 4 signals, 0 deliveries, default targets | default targets |

No case made an extra attack. With no coordinators the trial is byte-identical to
`hp-links-1` for both paired seats. Seed 20261227 was chosen so `foe` acts before
`foe2` in both paired seats.

## Native acceptance

The protected Windows worker section runs in the CI `reasoning` lane on the pull
request; that run is the native evidence for this milestone.
