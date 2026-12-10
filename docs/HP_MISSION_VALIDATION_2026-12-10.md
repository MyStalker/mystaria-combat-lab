# Mission sequence development evidence - December 10, 2026

Development evidence for `hp-mission-1` (4.3-M3a), built on `hp-team-1`. Not
installation or connected verification.

## Portable checks (Linux, Python 3.13, jsonschema 4.26.0)

- `python scripts/validate_hp_mission.py --external-schemas`: four schemas pass
  Draft 2020-12, seven requests validate, export drift is zero and 23 focused
  tests pass (16 engine/validation, 7 job/API).
- A mission's first encounter is byte-identical to the `hp-team-1` trial for
  both paired seats; later encounters start from the carried party state.
- Four controls, 2 paired trials per case, seed 20261210, at most 4 rounds per
  encounter. Party: `pilot` and `scout` (Heroes) with a remote `mech`, against
  one `raider` per encounter.

| Control | Mission case | Comparison case |
|---|---|---|
| `patrol` | 1 of 2 complete; one scout knockout (1 hour), one night of sleep restores the scout to 123 HP and full Shimmer; 1.5 travel days on average | `no_recovery`: 0 of 2; the knocked-out scout enters the second ambush at 23 HP |
| `service_stop` | 0 of 2; field repair restores 120 HP on average (60 per application, 1 MP each) and refuelling uses 75.6 red MP (0.0038 t of frozen Vital Essence) | `no_recovery`: 0 of 2, no repair or fuel used |
| `hard_road` | 0 of 2; 24 miles of very difficult ground take 4 travel days | `first_encounter_only`: 2 of 2 |
| `forced_march` | 0 of 2; two ambushes back to back | `first_encounter_only`: 2 of 2 |

Failures in these controls are second-encounter round limits after the scout's
first knockout. The fixture party's personal MP is spent only on field repair, so
daytime MP recovery is covered by the unit tests rather than these controls.
These small paired studies show the mechanics work; they are not balance or
logistics findings.

## Native acceptance

The protected Windows worker section runs in the CI `reasoning` lane on the pull
request; that run is the native evidence for this milestone.
