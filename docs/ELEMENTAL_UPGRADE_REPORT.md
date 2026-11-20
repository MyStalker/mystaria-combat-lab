# Elemental upgrade verification — November 19, 2026

Implementation: 0.4.0, opt-in schema 2, ruleset
`physical-magical-2026-11-19/elemental-2/conditional`.
Canon: `895b1729da172c7f60065f908a9b955e68c4846c`.
Mystaria Codex was read only. No rule proposal or coefficient was canonized.

## Result and scope

Fire, Ice/Freeze, Lightning/Static, Water/Erosion, Air, Hex and Acid resolve
through a shared event/state engine. Toxic tracks independently without invented
poison outcomes. Wakecraft has three attack modes, conversion, Shatter and
action-bound Cleanse. Elemental weapons use finite media/Leywells and the approved
Mixed/Full ladder. Sharpness is a simulation-only physical Power comparator.
The existing physical/magic engines, initiative, injury/Guard, armor/shields,
sampling, four MCP tools and historical records remain in place.

Detailed rules, every experimental policy, event ordering, tactical choices,
input structure and unsupported scope are in [ELEMENTAL_ENGINE.md](ELEMENTAL_ENGINE.md).
Core unresolved quantities remain typed SR, spell damage/accuracy, Air conversion,
Hex drain/injury, Acid curve/recovery, Cleanse scope and activated conditions,
Frozen magic/action details and Entombed expiry. The strict schema requires named
test interpretations or returns an explicit unresolved outcome.

## Automated verification

- **200 tests passed, 0 failed:** 135 existing tests plus 65 new tests, including
  parameterized boundaries and all eight pool lifecycles.
- **20 JSON examples validated:** eight existing plus twelve elemental examples;
  exported MCP schema matches executable discovery.
- Existing isolated example smoke: both caster types completed through MCP.
- Existing protected `validate_magic.py --trials 100` passed, including original
  seed-42 digest, old/new persistence and queued/running cancellation checks.
- Original seed-42 digest:
  `be0f843ab4ea04fa116eafecc2d99c2442156e9fb2e1ee9bbfa47b8002442a0c`.
- Added frozen schema-1 caster diagnostic digest:
  `8e713453fdcd91370f2f0c16cbfc6c6b0f71c6172a96880f5ec586944df2d209`.
- New protected worker: eight matchups x200 encounters, repeated with an identical
  digest; all twelve elemental example files additionally ran x20 encounters per
  matchup, **2,480 encounters** with **zero unresolved outcomes**.
- Verified Shatter, Cleanse, successful Lightning discharge and Air explosions
  actually occurred; parsing alone is not counted as feature verification.
- New schema-2 MCP idempotent retry, cancellation without partial results and
  persistence after adapter restart passed in disposable state.

The source and tests leave launchers, credentials, tunnel configuration, real
experiment databases and Battleboards untouched. The protected worker retains its
one below-normal thread, compute-time pacing, 4 GiB target and 6 GiB ceiling.

## Actual smoke results

These are **isolated Windows MCP/worker diagnostic results**, not completed
connected ChatGPT tunnel experiments. Each row used seed 42, 200 encounters,
side swapping and 100 independent seed clusters. Intervals are conservative
95% Hoeffding intervals. All rows had zero draws, timeouts and unresolved outcomes.
The rate is the caster's victory rate; Lightning/Air rows describe the opponent's
elemental strategy. The Shatter row deliberately changes the STR/DEX fixture to
ensure a real Shatter opportunity, and is not a controlled parity comparison.

| Fixture | Caster win rate | 95% CI |
|---|---:|---:|
| Wakecrafter / unenchanted warrior | 55.5% | 41.9–69.1% |
| Wakecrafter / two-slot Sharpness | 55.5% | 41.9–69.1% |
| Wakecrafter / Ice weapon | 17.0% | 3.4–30.6% |
| Water → Freeze → physical Shatter fixture | 68.0% | 54.4–81.6% |
| Cleanse defensive fixture / Fire weapon | 55.5% | 41.9–69.1% |
| Lightning accumulation/discharge opponent | 55.5% | 41.9–69.1% |
| Air + Fire dual-weapon opponent | 25.5% | 11.9–39.1% |
| Pyromancer / Fire weapon | 81.0% | 67.4–94.6% |

The same samples demonstrate mechanics; they do **not** establish equally
developed characters or approve any 60/70/80% coefficient. Example budgets audit
allocated attribute points where declared, not complete racial/SP/wealth costs.
Small sample intervals are broad. Sharpness's unchanged observed win count in
this fixture does not imply its Power modifier failed or has no value elsewhere.

Full duration, injuries, source/status events, conversions, resource usage,
MR/AR and shield outcomes, performance and confidence diagnostics are in
[ELEMENTAL_VALIDATION.json](ELEMENTAL_VALIDATION.json).
The reproducible eight-row smoke digest is
`b7972660394c04a2d16c0ca348cfc84bd6be3ee1eb9c09e12a0028b315620487`.

## Live service blocker and required action

A real submission through the connected Mystaria Combat Lab MCP was attempted
after validation. It returned:

`Object fields must match: name, combatants, starting_distance, max_rounds, swap_sides, assumptions, magic`

The running adapter therefore still exposes the pre-upgrade semantic schema. It
rejected the submission before queuing a job. No connected live schema-2 result
is claimed. The existing live worker/tunnel was not restarted or duplicated.

After wanted active experiments finish, use **Stop Mystaria Combat Lab**, then
the existing **Mystaria Combat Lab** shortcut, wait for ready, and refresh/reconnect
the existing ChatGPT plugin. The new worker must advertise `elemental-2`.
Then the eight connected live smoke checks remain to be completed. No new
connection, API key or launcher is required. Source is published on the review
branch because this is a major code change; main is not advanced without approval.

## Changed files

- `combat_lab/elemental_status.py`, `elemental_schema.py`, `elemental_engine.py`,
  `elemental_batch.py`: new shared status engine, strict configuration, encounter
  integration and reporting.
- `combat_lab/duel_engine.py`, `duel_batch.py`, `spellcasting.py`: backward-compatible
  physical hooks, optional named paired controls and exact utility MP accounting.
- `combat_lab/magic_schema.py`, `experiments.py`, `mcp.py`, `store.py`, `worker.py`,
  `__init__.py`: opt-in dispatch/schema, stale-worker gate and version.
- `tests/test_elemental.py`: 65 tests, including parameterized boundaries.
- `scripts/build_elemental_examples.py`, `validate_elemental.py`: reviewable input
  generation and protected disposable-worker MCP verification.
- `examples/elemental-{smoke,coefficients,defense,progression,tactics,pyromancer}.json`
  and `elemental-{water-only,ice-only,freeze-only,water-to-freeze,shatter,mixed}.json`.
- `schemas/submit_experiment.schema.json`, `schemas/README.md`.
- `docs/ELEMENTAL_ENGINE.md`, `ELEMENTAL_UPGRADE_REPORT.md`,
  `ELEMENTAL_VALIDATION.json`, `elemental-canon-manifest.json`,
  `CANON_BOUNDARY.md`, `MAGIC_EXPERIMENTS.md`.
- `README.md`, `CHANGELOG.md`, `AGENTS.md`.

Runtime state, raw experiment history/output and credentials are excluded.
