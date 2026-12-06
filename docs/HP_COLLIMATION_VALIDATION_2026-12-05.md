# Collimated wall validation - December 5, 2026

Development base is merged PR #33, main
`ceab3e81c102eb229283948a55f4bb09287d7535`, tree
`68c6f9baf007329d9df04aa9657e90a7aa775a3b`, matching the clean local snapshot.
Current Codex main, Index, Changelog, combat/media/Orbcraft subjects and repository
instructions were retrieved before implementation; the manifest pins their blobs.
No canon document, installed source, live queue/data, launcher or resource limit
is changed. Installation remains held for the final guarded bundle.

Engine version 4.0.0 / primary `research-1` / additive `hp-collimation-1`.
Engine SHA256:
`3b98e1cbaa5e533e4108450910c499f516561a06be27a1abc243cd526f6c61f9`.

Forty focused behavior tests pass. They cover rational closed rays; actual incoming,
outward and noncrossing packets; closed edges and rotated faces; real hardware
burden; raw-before-armor/critical and independent hybrid components; native Binding
and mounted Sonic; cover-induced misses; full fuel and atomic source/damage/status
failures; one wall upkeep; nested receiver rebinding; ordinary creature passage;
world-fixed placement; an intermediate-route light break despite clear endpoints;
45-ft range, all-face light and endpoint-body policies; deactivation/reactivation;
mode actions; upkeep/source defeat; invalid hardware/shapes; scope rejection;
ongoing Burning; inactive native parity; fresh trials and combined work bounds.

All 49 focused tests pass: the forty behavior checks above and nine
API/job/persistence checks. Actual disposable protected Windows acceptance repeats
separate status and weapon controls, each with two cases, two paired trials per
case, four encounters, seed `20261205` and maximum two rounds.

- Status digest: `830a94ba3359a3816321d575ff20560bac30d27962240e729173bdf195e01598`
- Weapon digest: `194a523ff8693fd31ccd9311d8c8869696f8d228f141901e500c55d3cb624982`

The complete native controls are constructed in `scripts/validate_hp_collimation.py`.
The status control enables the fixture's qualified partial-cover feature; it is
an explicit covered variant of the default uncovered JSON status request. The
weapon control uses `plan(status=False)` unchanged. Canonical-JSON SHA256 plan pins:

- Covered status plan: `8e9a0c52f0147e39603957a1118e33401b5d0e006b695d300fefa6271fe0c4bf`
- Weapon plan: `cbc5fb723d4216ee89550b62400aba2f388fec5811775c194f6129bd3640a3b7`

Both repeat exactly. Actual paid contacts, field spending and status reduction
are nonzero in guarded controls and absent with inactive walls; actual upkeep
is once per wall/round, and programmable status-cover metrics are nonzero.
Cancel/resume equals fresh execution and history survives adapter restart.
Observed native PID/source/Python, below-normal priority, single-process Job
Object, 4-GiB target, 6-GiB ceiling and unchanged four-tool transport pass.

All 53 existing JSON examples and the exported MCP schema validate. Both existing
20-trial caster smoke controls complete. Three new schemas and eight requests
are synchronized; independent Draft 2020-12 validation and all applicable
historical/native acceptance gates remain required in Windows CI. The full local
suite ran 1,135 tests in 407.541 seconds: 1,132 pass, with only the same three
known disposable deployment-fixture setup errors at local `git push` under the
Git/MSYS sandbox restriction. Those tests remain intact and required in Windows
CI; no deployment assertion or fixture is weakened. Exact publication and full
Windows CI evidence are recorded below.
No numerical balance result is inferred from these small implementation controls.

## Exact reviewed source

Executable review commit: `f394d54067e341cb46480e1bc90d28db6231a92b`.
Exact tree: `7456d6435b507fd4bb63931d92b2cb58512c10b6`.
All 31 published files were read back at that commit with exact blob and complete
content equality. Recursive tree comparison preserves all 610 untouched base
blobs, including archive `f7914e297929903c988c1e409cbe932a2d04f3ee`.
The local snapshot is clean and has the identical tree. Native Git networking is
unavailable in this environment; publication uses the repository's Git-data API
with the exact retrieved base tree and parent, without force or history rewrite.
This report's later evidence-only follow-up does not change executable source.

## Exact-source Windows CI

Both complete Windows runs passed at executable commit
`f394d54067e341cb46480e1bc90d28db6231a92b`:

- [Pull-request validation](https://github.com/MyStalker/mystaria-combat-lab/actions/runs/47583850446):
  all 1,135 regression tests pass in 267.163 seconds, followed by all applicable
  historical, numerical, schema, transport and protected-worker acceptance gates.
- [Push validation](https://github.com/MyStalker/mystaria-combat-lab/actions/runs/47583766682):
  all 1,135 regression tests pass in 355.585 seconds and the same complete gates pass.

Each run independently validates the three Draft 2020-12 Collimation contracts
and eight requests, passes all 49 focused checks, and repeats both native control
digests above exactly. Native protection, cancel/resume equality, restart history
and the unchanged four-tool transport pass. The exact engine fingerprint above
appears in both logs. The three local Git deployment-fixture setup errors do not
occur in either Windows run; their tests remain required and intact.

This follow-up changes only this report. Every executable file remains identical
to the fully tested source; automatic checks on the documentation head are
additional checks, not a replacement for the exact-source run links above.
Codex main was checked again and remains
`8d4a09aa05f06c3cfb81a52536bdd216c5d907ea`. Wall dimensions, area/multiwall/shield
ordering, further hardware/medical/spatial/tactical qualification and installation
remain open as described in HP_COLLIMATION.md. No balance or connected-runtime
certification is inferred from CI.
