Status: this workflow, originally PR #37, merged with the Hardlight/combined-defense
bundle in PR #38 (`b93fa7e`). Main pushes after a fully validated PR now reuse its
exact-tree evidence (for example `bad06fb`).

For local acceptance on the author's PC, run `scripts/local_acceptance.py` with the
base interpreter (`C:\Python315\python.exe`) and `--site-packages` pointing at a
folder that provides jsonschema. It runs the same manifest (`--lane` selects
lanes, `--list` prints them) in order with a fresh disposable LOCALAPPDATA per
command and prints one JSON summary with the source commit/tree and interpreter.
It refuses a venv `python.exe` by default, because that redirector runs the real
interpreter under another PID and the protected-worker identity gates reject it.

# Bundled development and bounded parallel validation

The author approved improving development throughput on December 6, 2026.
Build related capabilities as a coherent, reviewable milestone rather than
running a complete release process for every small extension. This changes the
development workflow; it does not raise the installed worker's resource limits.

## Development and publication

1. Read latest main and applicable instructions. Reuse the complete verified
   checkout when its tracked tree matches upstream. Fetch changed files rather
   than reconstructing an unchanged repository. Preserve unrelated edits/history.
2. Define a useful milestone with explicit supported/unsupported scope. Implement
   related source, schemas, examples, meaningful tests and documentation together.
3. Use focused tests while editing. Run one complete native acceptance cycle on
   the finished candidate. A source change after that cycle requires new evidence;
   a prose-only change does not require rerunning combat simulations.
4. Publish major changes as one reviewed PR. Avoid separate PRs for each tiny
   internal layer and avoid a succession of evidence-only PR commits. Put final
   evidence in the PR description, then consolidate final status prose after merge.
5. Verify actual uploaded content, source tree, final main and evidence. Continue
   to distinguish published source, CI acceptance and connected installation.
   Installation stays deferred to the final guarded bundle unless the user directs
   otherwise. The guarded installer retains its full native acceptance gates.

## CI routing

The stable required check remains `windows-validation`. It verifies every
applicable dependency rather than treating skipped jobs as test success.

| Mode | When | Checks |
|---|---|---|
| full | Executable/schema/example/data/workflow/test changes; unknown history; explicit dispatch; missing valid evidence | Full Windows unit suite plus all 40 integration acceptance commands (the 28 original commands plus Hardlight, combined defenses, environmental incidents, objective scenarios, observer-local physical tactics, sight memory/reports, geometric action planning, handheld sensor contacts, countersensor concealment, Cipherlight contact links, linked team coordination and mission sequences) |
| docs | Only explicitly reviewed prose paths changed | CI-routing tests and full publication scan; no combat simulation claim |
| reused | Main push has successful full PR evidence for the exact complete source tree and validation definitions | Validate server run status, repository, artifact, tested commit/tree and definition hashes; publication scan and routing tests |
| bounded | Historical `magical-shields-area-v1` branch | Retain the author's two limited shield commands and publication scan |

Feature-branch pushes no longer duplicate PR runs. New commits cancel superseded
PR validation. Main pushes and manual dispatch still have checks; a manual full
run never reuses old evidence. Unknown paths, failed APIs, expired/malformed
artifacts, incomplete/failed runs, changed trees, changed validation definitions
and fork evidence all select full validation. No branch protection is bypassed.

## Parallel hosted validation

Every job checks out the same pinned event commit. The full unit suite runs in
one Windows VM. Seven bounded acceptance lanes run in separate Windows VMs:
compatibility, engineering, delivery (spatial, area, launcher, barrier and
environment), reasoning (scenario, tactics, awareness, planning and sensors),
coordination (countersensors, links, team and mission), projected fields and
hostile attachments. The reasoning lane was split from delivery on December 10,
2026, when delivery reached ten commands, and coordination was split from
reasoning the same day when reasoning ran 27 of its 30 minutes and then timed
out on a slower runner; no command changed. Commands within each lane remain sequential. Every job uses CPython 3.15,
matching the author's local Windows installation (3.15.2). The manifest preserves every
preexisting acceptance command, arguments and trial count; no correctness gate
is removed or replaced with an easier fixture.

Each disposable VM retains the existing single protected worker, below-normal
priority, pacing and memory controls. Parallel cloud VMs do not create extra
workers on the user's PC. This reduces the serial CI critical path; actual run
times must be measured rather than promised from a theoretical speedup.

## Evidence and reuse

After every full group succeeds, the aggregate writes a small JSON evidence
artifact with repository/run identity, tested commit, complete Git tree, and
workflow/check-manifest hashes. It contains no runtime database, credentials or
experiment history. Artifacts expire after 30 days.

A main push may reuse only a successful same-repository full PR run from the
same workflow. Its artifact must match the current complete tree and validation
hashes, and GitHub's tested commit must independently confirm that tree. The
artifact is bounded, parsed without extraction and accepted only under its
strict schema. API authorization is never forwarded to artifact storage.
Any uncertainty falls back to the complete suite. Reused/documentation checks
report their mode explicitly and never pretend to have run new simulations.

Runtime performance work is tracked separately in [the hardware audit](PERFORMANCE_AUDIT.md).

Primary references: [GitHub workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax),
[workflow artifacts](https://docs.github.com/en/actions/tutorials/store-and-share-data),
[artifact API](https://docs.github.com/en/rest/actions/artifacts).
