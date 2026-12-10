# 4.3 release review - interim, December 10, 2026

Scope: what is merged on main at `f274a7d` (PRs #41-#45). PR #46 (Barrier Projector
Amplifier x Economizer stacking) merged at `fd5a84a` while this review ran; it had its
own full native CI, was not re-reviewed here, and this PR's full CI ran on top of it.
4.3-M3 mission sequences are open in parallel work and are not covered. The 4.3 release gate itself (optional reasoning *and
mission* engine, reviewed deployment, connected smoke) cannot close until M3 lands;
this review clears what can be checked now and records what remains.

## Verdict

No engine release blocker found in hp-sensors-1, hp-countersensors-1, hp-links-1 or
hp-team-1. Two non-engine defects were fixed in this PR:

1. **Guarded installer gate drift.** `combat_lab/deployment.py` stage validation ran
   every CI lane script except `scripts/inspect_mcp_discovery.py`. It now runs it
   (disposable LOCALAPPDATA, read-only stdio `tools/list`), and a new test in
   `tests/test_ci_pipeline.py` fails if any `scripts/ci_checks.json` lane script is
   ever missing from the installer stage again. The installer still runs validators
   without `--external-schemas`, because the base interpreter it uses
   (`C:\Python315\python.exe`) is not guaranteed to provide jsonschema; CI and
   `local_acceptance.py --site-packages` keep the independent-schema checks.
2. **Stale status prose.** README, CHANGELOG and the roadmap still called 4.3-M2b a
   review candidate; they now record PR #45 merged at `f274a7d`.

## Wiring checks (read, not executed)

- Every new job type (`hp_sensors_job_v1`, `hp_countersensors_job_v1`,
  `hp_links_job_v1`, `hp_team_job_v1`) is present in the worker's recovery requeue,
  execution dispatch and runtime extension list, and in the research API's
  cancel/resume allow-list, resume snapshot validation, status and results routes.
- `inspect_mcp_discovery.py` locally: four tools, 5,842-byte `tools/list`, server
  version 4.0.0. The installer's post-start check (`< 32768` bytes) has wide margin.
- Engine VERSION stays 4.0.0 for all 4.3 layers; jobs pin `engine_source_sha256`, so
  resume after installation correctly rejects jobs submitted under older source.

## Leakage tests (new: `tests/test_hp_reasoning_leakage.py`)

hp-sensors-1 already proved invariance to hidden state. The later layers only tested
identity-free output. The new tests perturb everything the observer may not read
(hostile HP and sheets, future rolls, strategy order) and require identical
observations, decisions, relays and marks:

- countersensors: three controls, both phases; plus two different defeating
  concealment tiers produce identical observation and decision (tier not observable).
- links: four controls from the receiver's side, and sender-side hidden state.
- team: four controls including marks, signal log and coordinator observation; marks
  contain exactly `position` and `observed_round`.

## Cross-policy study (new: `scripts/reasoning_policy_study.py`)

Each published control ran 40 seeded trial indexes (seed 20261210, 20-round cap)
with its layer enabled and emptied. Reproduce with
`python scripts/reasoning_policy_study.py --trials 40 --rounds 20 --processes 3`.
Winner `None` means the round cap was reached.

| Engine | Control | Enabled winner / mean rounds | Emptied winner / mean rounds | Changed |
|---|---|---|---|---|
| sensors | mana_contact | 0 x40 / 5.375 | None x40 / 20 | 40 |
| sensors | echo_contact | 0 x40 / 5.375 | None x40 / 20 | 40 |
| sensors | mana_wall | None x40 / 20 | None x40 / 20 | 0 |
| sensors | echo_low_quality | None x40 / 20 | None x40 / 20 | 0 |
| countersensors | mana_concealed | None x40 / 20 | 0 x40 / 5.375 | 40 |
| countersensors | echo_concealed | None x40 / 20 | 0 x40 / 5.375 | 40 |
| countersensors | mana_outmatched | 0 x40 / 5.375 | 0 x40 / 5.375 | 0 |
| countersensors | equal_tier | 0 x40 / 5.375 | 0 x40 / 5.375 | 0 |
| countersensors | wrong_modality | 0 x40 / 5.375 | 0 x40 / 5.375 | 0 |
| links | linked_contact | 0 x40 / 7 | None x40 / 20 | 40 |
| links | blocked_link | None x40 / 20 | None x40 / 20 | 0 |
| links | out_of_range | None x40 / 20 | None x40 / 20 | 0 |
| links | concealed_source | None x40 / 20 | None x40 / 20 | 0 |
| team | focus | 1 x40 / 2.4 | 1 x40 / 3.025 | 20 |
| team | spread | 1 x40 / 2.575 | 1 x40 / 1.95 | 21 |
| team | silent | 1 x40 / 3.025 | 1 x40 / 3.025 | 0 |
| team | blocked_signal | 1 x40 / 3.025 | 1 x40 / 3.025 | 0 |

Every control moves the way its design says: contacts let an idle approach actor
find a hidden hostile, defeating concealment and broken links remove that, and
blocked or silent controls equal their emptied layer exactly. Focus shortens the
team fixture and spread lengthens it.

Finding: these controls are deliberately small and nearly deterministic (one winner
in all 40 indexes), so they show mechanism, not balance. Meaningful cross-policy
studies for the final 4.3 gate need larger mixed scenarios, ideally the M3 mission
sequences, run through the protected worker.

## Remaining before the 4.3 release gate

- 4.3-M2 remainder (bounded lookahead/adversarial policies) and 4.3-M3 missions.
- PR #46 merge.
- Cross-policy studies on realistic scenarios through the protected worker.
- Guarded installation on the author's PC (`scripts/deploy_research_4.ps1
  -ExpectedMainCommit <reviewed main SHA>`, `-PreflightOnly` first) and a connected
  ChatGPT smoke test. Installation needs the author's go-ahead.
