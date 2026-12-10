# Handheld sensor development evidence - December 10, 2026

This note records the checks run while building `hp-sensors-1` (4.3-M1c). It is
development evidence, not installation or connected verification.

## Source identity

- Simulator parent: `main` at `bad06fb` (PR #40 merge; full CI green).
- Canon: Codex `main` at `6ffdb25`; blobs pinned in
  [hp-sensors-canon-manifest.json](hp-sensors-canon-manifest.json).
- The work began from an unreviewed local draft (schema, engine, policy and
  fixtures). Its fixed defects: the cancel/resume control exceeded `max_work`,
  the work estimate charged a flat 250,000 steps per device instead of a computed
  ceiling, fixture Weights ignored the approved handheld references, contact
  metrics counted rows beyond the 15-contact bound, and the policy and docs
  presented Echosounder wall blocking as canon rather than a conservative test.

## Portable checks (Linux, Python 3.13, jsonschema 4.26.0)

- `python scripts/validate_hp_sensors.py --external-schemas`: five schemas pass
  Draft 2020-12, all eight requests validate, export drift is zero, and 27 focused
  tests pass (19 engine/policy, 8 job/API).
- `python -m unittest discover -s tests -p test_ci_pipeline.py -q`: 22 pass.
- Four controls, 2 paired trials each, seed 20261210, both cases:

| Control | Sensor case | Sight-only case |
|---|---|---|
| `mana_contact` | 4 samples, 2 contact moves, 2 moves, 0 attacks | 0 moves, 0 attacks |
| `mana_wall` | 4 samples, 0 contact moves, 0 moves | 0 moves |
| `echo_contact` | 4 samples, 2 contact moves, 2 moves, 0 attacks | 0 moves, 0 attacks |
| `echo_low_quality` | 4 samples, 0 contacts, 0 moves | 0 moves |

- With `sensors: []` the trial is byte-identical to `hp-planning-1` for both
  paired seats; cancel at 16 of 32 trials then resume equals a fresh run.

## Native acceptance

The protected Windows worker section of `validate_hp_sensors.py` (repeated
digests, cancel/resume, restart history, observed Job Object protections) runs
only on Windows. It is the new command in the CI `delivery` lane and runs with
the full unit suite on the pull request. The run that gates the merge is the
native evidence for this milestone.

## Release boundaries

Not installed. Countersensors, Counterwave echo suppression, Echosounder through-
wall mapping, sensor fusion, machine feeds, communication and the final 4.3 release
review remain open. No canon, resource-limit or saved-record change.
