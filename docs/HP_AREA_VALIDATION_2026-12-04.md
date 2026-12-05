# Grenade areas and Stonewall validation - December 4, 2026

4.2-M2a development review, following PR #28 merged at
`aa9c0102645f0dcd9ba2d8348be047e811d80676`. Installation remains deferred to
one final bundle. Installed source `e38a883fabae6a959c33a1da735dea9c00393e08`
and its runtime data/launcher/connection/resource limits remain untouched.

Latest Codex main retrieved: `8d4a09aa05f06c3cfb81a52536bdd216c5d907ea`.
Index, Changelog, owning subjects and repository instructions were consulted in
order. `hp-area-canon-manifest.json` pins the references and separates approved
behavior from conditional ratings and explicit experimental policies. No canon
edits, complete catalogue qualification, live deployment or balance study.

Local Windows acceptance: 30 focused tests passed; actual disposable protected
worker execution repeated the four-encounter open/Stonewall control with digest
`e57b881a533bd7508ee4139a80c722afacd13de520641e112e4e74c1e6857f5e`.
Queued cancel/resume matched fresh execution, paired-batch checkpoint recovery
passed, adapter-restart history matched and all four outer tools were unchanged.
The actual worker reported below-normal priority, one active process, the 4 GiB
application target and 6 GiB Job Object ceiling. No installed process was used.

Executed engine SHA256: `a3af340ca03ab238d3e42149d77d46f628cd39235f33ace2decf5509eaa7881f`.
Independent JSON Schema validation requires the jsonschema package absent from
the local development Python; it is included in the required GitHub CI gate.
Original full Windows CI push run [47380845535](https://github.com/MyStalker/mystaria-combat-lab/actions/runs/47380845535)
passed all 908 tests, historical/native gates and independent area schemas at
`0012195e0ab0d3874e979dee884dcbe3633e4b80`. Its PR run
[47380896215](https://github.com/MyStalker/mystaria-combat-lab/actions/runs/47380896215)
passed the unit suite but timed out after 60 seconds awaiting the resumed
body-interface study. It did not reach the area gate. That failure is retained
as evidence, not described as a successful PR check.

## Continuation: temporary grenade modifiers and bounded acceptance

The new review correction preserves the actual thrower's temporary d20 modifiers
when substituting printed grenade Accuracy. Three regressions first failed on
the original implementation, then passed: Drowsy throwing, Drowsy plus smoke and
Quick penalties, and Drowsy critical confirmation despite very high personal
Accuracy. Personal attribute/training ratings still do not improve the grenade.
No new numerical canon or schema field is introduced.

The interface and area developer waits now permit 180 seconds total with a
60-second real-progress stall bound, check the actual disposable worker's exit,
and report the last status on failure. Eight deterministic wait tests cover slow
progress beyond the old total timeout, stalls, repeating/regressing progress,
absolute expiry, worker exit, failed/cancelled jobs and invalid progress/unit.
No workload, batch size, production pacing or memory limit was reduced or raised.

Executed corrected engine SHA256:
`4e30886a6573127f69a8c9863f23d99eb254e5c85eed2912a772b8c0ba5da9f9`.
All 33 focused area tests and eight wait tests pass. Actual disposable Windows
area acceptance repeats four encounters at seed 42 with digest
`c350cc9367ac2c9bdceb087bcd5ef35fedbc3017a055311b914f69d501af689f`;
cancel/resume, history after adapter restart, four-tool identity and native
below-normal/one-process/4-GiB-target/6-GiB-ceiling protections pass.
The 51 interface tests and its actual protected acceptance also pass, preserving
digest `69eee978385d79d55d4c8c3640ce857837c275b84dece670ea3f1a6215df7fa4`.

The corrected full local Windows suite ran 919 tests: 916 passed and three
deployment-fixture setup operations failed. The isolated local bare-Git push
reproduces Windows MSYS `NtCreateDirectoryObject` access denial (`0xC0000022`),
before any deployment method runs. No test is skipped or weakened for this
environment restriction; unrestricted Windows CI remains the release gate.
The unrestricted Windows PR run
[47476683369](https://github.com/MyStalker/mystaria-combat-lab/actions/runs/47476683369)
is fully successful on corrected executable commit
`7c71aed23cda088b160a6708d9f705ebc6e046dc`: all 919 unit/regression tests
pass, including all three deployment fixtures blocked locally. Every required
historical/native gate passes, including the formerly timed-out body-interface
cancel/resume, independent Draft 2020-12 area schemas and all three requests.
CI repeats the exact corrected area digest above and verifies native protections,
history after adapter restart and cancellation/resume. Existing interface,
encounter and component-search digests also remain exact.

All ten changed files were retrieved from GitHub and matched the reviewed staged
contents and Git blob hashes; all 535 untouched blobs were preserved. The final
evidence-only follow-up changes this report, with no executable/schema/example
change. The code commit and engine SHA256 above identify the tested implementation.
The change remains on PR #29; main stays `aa9c010`, and merge approval and the
final guarded installation remain separate from this completed development gate.

Latest GitHub canon pins were retrieved again and are unchanged. Connected
read-only diagnostics confirm the installed adapter/worker still match `e38a883`,
queue idle with 476 completed records, and protections verified. No development
experiment or source change was sent to that installed worker.

Projector/shield, spell-area, formation, displacement/collision and broader
4.1/4.2/4.3 qualification gaps remain open; see `HP_AREA.md`.
