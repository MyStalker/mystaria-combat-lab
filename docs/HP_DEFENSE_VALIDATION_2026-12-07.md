# Combined defenses and physical areas — December 7, 2026

Review candidate **4.2-M2j**, `hp-defense-1` / `hp_defense_job_v1`, extends
[PR #38](https://github.com/MyStalker/mystaria-combat-lab/pull/38). It combines
qualified willing fields and their actual attachments with Hardlight equipment,
direct/typed hybrid packets and physical grenade/launcher bursts. It supplies one
explicit combined-order experiment, not approval of the remaining open rules.
See [scope and policies](HP_DEFENSE.md).

## Source identity

- Simulator main: `a4330e9cce02e94d0598693368e25ff0c629738e`.
- Previous published candidate: `92eb181a25974e6f69101f36b3cdf5e633fa0497`.
- Canon main rechecked: `a57b746bc108051b45ab2623d7d34b2eefcdc4cb`.
  The owning Orbcraft reference remains blob
  `24f6d37ca8080a39f96c1725501c36ca538a6ef9`; individual reference identities
  are retained in `hp-defense-canon-manifest.json`.
- Final executable-source SHA256:
  `0e7eacf6a3746dec8ed600929f5a14767ad005cdae08072351945249fe414c6a`.
- Focused controls before adding the staged-installer gate names used executable
  SHA256 `865eab16b9d42d6221812aefb1db005981fb36633cd49fbcdc1a27a9d86ce36d`.
  Only `combat_lab/deployment.py` changed between these executable fingerprints;
  simulation modules are identical. Final regression evidence uses the final hash.

The historical engines, standalone Hardlight code, old schemas/examples and
deterministic contracts remain frozen. Additive API/worker routes and staged
validation are shared infrastructure changes. The current staged installer runs
both new native validators before stopping services; releases without those
scripts retain their existing conditional checks.

## Portable verification

- All **35** focused combined-defense tests passed in **100.148 seconds** before
  the staged-gate addition. They exercise native armor/AP/critical/HP/Guard,
  finite shield overflow, hybrid buildup independence and one BR application,
  wrong types/misses, inside-body origin, full enhanced tariffs, unpayable fuel,
  launcher stock, actual grips, shared startup actions, pre-damage owner/Stonewall
  snapshots, multi-cell deduplication, upkeep exhaustion, atomic rollback,
  read-only API calls, immutable jobs and complete-batch checkpoint recovery.
- Three independent Draft 2020-12 schemas, eight complete outer/nested requests
  and all eleven generated files were independently checked on the final tree.
- All **22** CI routing/evidence tests passed during focused development.
- All **53** existing root/flame example JSON files and the exported outer MCP
  schema validated on the final tree, without a connected queue or smoke run.
- All **29** original full acceptance commands remain exactly once. The new
  Hardlight and combined-defense commands bring this to **31** commands: one
  unit suite and **30** integration gates. None was removed or weakened.
- The first complete portable regression attempt was interrupted when the coding
  environment reconnected. Its partial output is not counted as a completed run.
- The full portable regression runs separately on the final fingerprint. Its
  completed test counts, runtime and platform errors are recorded in PR #38;
  completion is not inferred from these focused results.

These Linux checks do not establish Windows process protection, native launcher
behavior, successful hosted acceptance, connected installation or balance.

## Isolated developer controls

Four controls each executed **8 actual encounters** (four cases, two trials per
case), seed **20261207**, for **32 encounters**. They are developer correctness
controls in disposable state, not experiments on the user's PC. The active case
records real field charges and finite shield absorption; the all-disabled case
has no Hardlight fuel spending.

| Control | Simulation SHA256 |
|---|---|
| Amplified physical burst | `68fc12e0a65bd1253b72e3fd58c0c2035e304ea841aff80a93c15b7f51b694e1` |
| Launcher burst | `0e2f93ce75faac8d50f5b09b8ca580580ae535280dfc68c3da544987b9d0ccf5` |
| Dual-field hybrid | `7d6188077bab699c8b4bccf90c7f24f1a13058af976a83ce94dc5833b4fb3180` |
| Direct weapon | `ebafe5ab1da2c9f0ae67172a5c6e6dcccc4cb57874330fc432723e2e4734b197` |

Removing two redundant full runtime-manifest copies preserved the exact digest
`7b006c2d3f0653153a954d822a71f1f60824c03bd32998439f59f760f18c9201`
for a separately executed one-case/two-encounter control at the same seed.
The single before/after timing sample is not a throughput or GPU benchmark.
Immutable plans retain the complete manifest; atomic rollback still covers the
actual ledger and every affected body, field, stock and shield state.

## Native acceptance and rollout hold

The existing PR candidate's GitHub run
[47888101983](https://github.com/MyStalker/mystaria-combat-lab/actions/runs/47888101983)
failed before a runner or test step started: plan job `146870595771`, runner ID
zero, empty steps. This is a prior-head observation, not a native test of the
current extension. The underlying startup cause is unconfirmed; the available
connector does not expose the required annotation details. No account, billing
or security settings were changed.

The final source must pass the full Windows regression and every protected-worker
gate before merge. `validate_hp_defense.py` is prepared to repeat all four native
controls and verify real source/process identity, observed existing protection,
cancel/resume, immutable source checks, stable four-tool transport and retained
results after adapter restart. These native checks have not run successfully.
Actual hosted-lane timings and observed main exact-tree reuse also remain open.

Publication remains separate from acceptance and installation. Main and the
user's PC remain unchanged; installation stays deferred to the final guarded
bundle. No database migration, canon update, resource-limit increase, GPU backend
or claim about live VRAM use is included. General spell/status areas, hostile/
Collimated combinations, conventional shields, full construction/anatomy,
collision/falling/partial structures, scenarios and tactics remain unfinished.
