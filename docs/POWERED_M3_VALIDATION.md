# 4.1-M3a validation and review handoff

This records development checks, distinct from the installed Windows worker.
No deployment, service restart, merge or live queue submission is performed.

| Check | Development result |
|---|---|
| Powered focused suite | 36 deterministic unit/integration tests pass on Linux |
| M1 / M2 validators | All 28 engineering and 35 current-character tests pass; old schemas/examples synchronized |
| Full Linux suite | 470 entries: 462 pass, six skip, two existing Windows-native `ctypes.WinDLL` import errors |
| Historical examples | All 53 original example JSON files and MCP schema validate |
| Training exports | All 252 roster/purchase fixtures, manifest hashes and exact sampled replays pass |
| Specialty replay | All six examples repeat exactly; 3.2/3.3 frozen digests preserved |
| Actual stdio discovery | Four tools, 5,842 bytes; unchanged submission/tool-list fingerprints |
| New exported schemas | Three contracts and two envelopes synchronized; independent Draft 2020-12 verification required before publication |
| Canon sources | Exact current source blob pins in `powered-canon-manifest.json`; no Codex changes |
| Windows native acceptance | Run by CI on the published review branch; inspect its native result before review readiness |

Coverage includes real hardware burden and pool ratings, shared structural parts,
actual profile/fallback qualification, first-contact/zero-damage/miss attunement,
target replacement and physical controller identity, nonexponential AP and
1.5/1.75/2 alternatives, exact fuel/Hex atomicity, exhaustion/fallback and
miss payment, prepayment formula failures, personal reservoir identity,
one-offense budgets across profiles, Laser Sunder with trained AR retained,
Plasma ER/HP/critical/Guard behavior, hardware-only Overcharge, Full-only
Burst/concentrated auto, actual output restrictions, mandatory template modules,
capacitor transfer/rates/action/expiry/recharge cycles, paired seeds/intervals,
16-trial saved-batch resume equality, strict input/work/trace/result bounds,
MCP admission/idempotency, matching worker extensions/source, historical records,
checkpoint preservation, bounded result pages and exact exports.

The real deployment transaction's disposable Git/worktree fixture verifies the
new conditional milestone gates and retains stage-failure/health-failure rollback
coverage. No deployment helper is invoked against the installed system.

`scripts/validate_powered.py` additionally runs an actual disposable Windows
protected worker and stdio MCP adapter. It exercises scripted AP 28/56/56/56,
identical repeated worker studies, actual result paging, cancel/resume equality,
adapter-restart retrieval, unchanged four-tool discovery and a six-case ×
16-trial QI prototype screen. CI's bounded screen is infrastructure validation;
it is not a balance verdict or the full requested Vibro experiment matrix.

The two Linux errors match the preexisting launcher-only platform limitation:
`test_launcher` import and `test_duel.MCPTests.test_launcher_waits_for_new_sqlite_schema`.
Windows CI must establish full native regression and protected-worker success.

Unresolved mechanics and experimental policies are detailed in
[POWERED_M3.md](POWERED_M3.md). This submilestone leaves the technology catalogue,
all required full balance matrices, machine/controller/implant legality,
automatically scheduled groups and persistent missions incomplete. Review M3a
independently; do not call it a release or installed capability.
