# Environmental incident rebuild — December 7, 2026

Status: source review candidate in PR #38; unmerged and uninstalled. The previous
chat claimed an environmental publication, but GitHub's branch/head/tree contained
no environmental modules, examples or schemas. This is a new implementation from
the current approved references, not a claim to have recovered that missing code.

## Identity and scope

- Parent review candidate: `d4ff6ea78547d14f719e397c99e87e4e69d58184`.
- Main retrieved at `a4330e9cce02e94d0598693368e25ff0c629738e`.
- Canon main: `a57b746bc108051b45ab2623d7d34b2eefcdc4cb`; exact file blobs and
  approvals/test boundaries in `hp-environment-canon-manifest.json`.
- Executed engine SHA256:
  `8365d407f322e39f0b976860fd1c8134d0c31dceaf634f607577d96dc5e50a09`.
- Development checkout's ref parser reports null source_commit for this linked
  worktree; executable source SHA256 identifies the actual tested code. A final
  publication commit does not retroactively change a test's recorded provenance.

## Completed native checks

- All 38 focused environmental/worker-API regressions passed together in
  40.583 seconds under Python 3.15.2 on Windows. Earlier 31-test and seven-test
  runs were also successful; they are not added again to the final count.
- Actual disposable protected Windows worker gate completed: two controls, each
  four encounters, seed 20261207, each repeated under a fresh UUID. Both controls
  matched exactly; cancellation/resume matched a fresh 32-trial recovery control;
  results survived adapter restart; four-tool discovery was unchanged.
- The gate observed below-normal priority, single active-process job limit,
  6 GiB job memory ceiling and 4 GiB application target. No installed worker or
  service was restarted; no connected queue experiment was submitted.
- Native paired control digests:

| Control | Encounters per run | Simulation SHA256 |
|---|---:|---|
| Collapse/struggle and inactive control | 4 | `d69f6f6f72b4e96d700dd9c7a09762a194de91c4bbb6211bf86f67fd544239a4` |
| Falling Break and inactive control | 4 | `7de8172ec710448c2a4cb99ea4af9e1bd815d59b26e6ef1a2828df0444558d0c` |

The incident control produces one actual 750-buildup application per encounter
and up to four paid struggles across two rounds; inactive cases receive no
environmental exposure or clearing expenditure. These are correctness fixtures,
not encounter balance evidence or a large-scale Combat Lab experiment.

All nine new exports reproduce exactly from the builder. The preceding projector,
Hardlight and combined-defense exports also reproduce unchanged. CI routing's
22 tests pass with the new gate in the delivery lane; every prior command remains.

## Remaining acceptance

The complete Windows unit run executed 1,353 tests in 607.609 seconds: 1,348
passed, four deployment-fixture setup errors and one transient CI-lane assertion
failure. The assertion read the intermediate five-command hostile lane; the
final configuration places the new gate in delivery and all 22 CI-routing tests
pass in a subsequent run. No remaining engine/test assertion failure is known,
but this was not an all-green full-suite run.

The four deployment fixtures fail while pushing to a disposable local bare
repository, before installation or rollback code runs. A focused reproduction
shows Git for Windows sh.exe failing NtCreateDirectoryObject for its MSYS named
object namespace with 0xC0000022 (access denied), then git push exits 128. This is
a session sandbox restriction, not a remote GitHub authentication diagnosis.
No permission, test skip or transport workaround was introduced.

Compatibility example smoke and the actual protected programmable-research gate
passed. Native standalone Hardlight validation passed 33 regressions and its
repeated-worker/recovery checks. Combined-defense validation also passed its 35 regressions and actual repeated
protected-worker/recovery controls (209.191 seconds for that complete gate). Other full-bundle protected gates have not all been rerun;
full native release acceptance remains required before merge.

Independent Draft 2020-12 validation could not start locally:
`jsonschema` is absent from the available Python installations and the restricted
package resolver returned no available distribution. No independent-schema success
is claimed. Executable strict validation and exact generated exports are separate
checks. CI retains `--external-schemas`; its dependency/gate is not weakened.

No full-bundle merge/deployment acceptance, automatic collapse/flight solver,
hourly recovery, new canon, speedup or GPU-backend claim is made. Installation
remains deferred to the final guarded bundle. Source publication is distinct from
reviewed merge and from connected runtime verification.
