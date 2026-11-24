# Upgrade 3.4 validation record

Target: engine 0.13.0 / specialty-weapons-1. This is a capability release; no broad
balance campaign or final numerical selection was performed.

- New specialty contract tests: 16 passed on Linux.
- Full Linux discovery exposed the same two native Windows launcher import failures
  as the unchanged baseline; six native Windows deployment cases are skipped.
  Windows Actions must pass the full suite and protected-worker scripts before merge.
- Six new seed-42 examples (22 matchup configurations, 20 trials each) ran twice
  with identical simulation digests. Exact hashes are in training-3.4-regression.json.
- Every original Upgrade 3.2 and 3.3 example digest remains exact. Both frozen HP
  engines retain their regression tests; their source/schema/example files are unchanged.
- 53 published example JSON files and exported MCP schema validate.
- Historical baseline/calibration manifests (144/108 conditions) retain their hashes
  and representative seeded outputs; all 252 historical roster fixtures remain exact.
- Repository publication scan and staged whitespace checks are required before upload.

Windows CI results and publication status are available from the associated PR.
Windows protected-worker validation includes all six new examples twice, worker
0.13.0 / specialty-weapons-1 provenance, four-tool discovery, legacy seed-42 digest,
adapter-restart history, cancellation, below-normal priority and existing memory/pacing.

## Local installation boundary

The session has a Linux executor and the existing Combat Lab's four experiment
operations. Those operations submit/read/cancel experiments; they cannot install
source or invoke the Windows launcher. No remote command endpoint is added.
The user's Windows PC is therefore a separate deployment step when no authorized
Windows executor is exposed. Existing runtime records are not modified by the
source upgrade or disposable CI checks.

From the existing Windows checkout, fetch reviewed main, then run
`scripts/deploy_training_1.ps1 -ExpectedMainCommit <exact-main-sha>` through Windows
PowerShell. The script discovers the existing installation, preserves its branches,
checks active jobs/dirty state/divergence, validates and restarts the existing worker.
Refresh the existing plugin and execute the six new examples twice through ChatGPT.
Do not equate CI success with this connected runtime verification.
