# Reusable scenario development evidence — December 7, 2026

Status: PR #38 review extension, unmerged and uninstalled. This advances 4.2-M3a
scenario authoring/objectives; it does not complete remaining M2 mechanics or the
full spatial/tactical release. Installation remains deferred.

## Source identity

- Parent review commit: `e3ebfad54c4977d77996cbd5e471ed0738facbc1`.
- Simulator main retrieved: `a4330e9cce02e94d0598693368e25ff0c629738e`.
- Canon main retrieved: `a57b746bc108051b45ab2623d7d34b2eefcdc4cb`.
- Executed engine SHA256:
  `b1437e6823d04d4fbe2df39d22216f4c08f765b7139bfe9f3cc3b09487784392`.
- The linked-worktree provenance reader reports null checkout commit; the engine
  digest identifies executed code. Publication is not retroactive test provenance.
- Exact authority and pinned native scheduler blob are in
  `hp-scenario-canon-manifest.json`. No canon file was modified.

## Completed checks

All **37 new scenario/API/recovery regressions** pass together in 49.003 seconds
under Python 3.15.2 on Windows. Coverage includes both paired seats for six real
templates, complete-footprint occupancy, unique controller credit, actual blocked
movement, incapacity, native HP/Shimmer survival, distinct escort proximity,
consecutive/contested Hold, simultaneous success/failure draws, required-subject
failure precedence, immutable requests, bounded work, source-safe recovery and
persisted result pages. A real ongoing Burning tick can defeat a protected subject
at its actual end phase before a seemingly completed goal is awarded.

Objective-empty controls reproduce native winner/reason/rounds, actual combat
metrics, complete event results, resources and final native state exactly. Earlier
engines are not patched. A direct source comparison verifies the isolated scheduler
fork differs only in round objective observation, terminal selection and goal
reporting. Native action scheduling and seeded roll addresses are retained.

The actual disposable protected Windows worker executed all six controls twice
under fresh UUIDs, four encounters per control run, seed **20261207**. Authored-goal
cases win for the intended team; stationary/elimination controls time out rather
than receiving a fabricated goal win. All per-goal completion totals are verified.

| Fixture | Encounters per run | Simulation SHA256 |
|---|---:|---|
| Open | 4 | `fb7283a8b5b30b923ec877157cbdf1a2916d442310135cfc0f45823f48d2e275` |
| Corridor | 4 | `6e49281bbf51933e78f35f3c6cb93125913f5d9373bee3de5830719723185269` |
| Urban | 4 | `c91ac11d1edcaa57a2d9a939a8f502d9026e7e60d1a8d7b2d07a0fc2ac3874cc` |
| Fort | 4 | `ca7149af75071af007e51be037aaebd96d2ba7542f785c6a095a0f2ee3537d21` |
| Escort | 4 | `fd97e856615c7b607bf9a8c8e775e0e196b78430d0753de2fb2ff920e7b02bf6` |
| Retreat | 4 | `4cd9228e40a1ef8541048e8129924a5b1505728f3fba06fce1ca6c41136ecaf2` |

The gate also verifies cancellation/resume against a fresh 32-trial one-case plan,
saved result/receipt/trace retrieval after adapter restart, source identity and
unchanged four-tool discovery. It observes actual below-normal priority, one
active process per protected worker, 6 GiB job ceiling and 4 GiB application target.
No live connection/queue or installed service was used or restarted.

All 14 new exports and ten complete outer/nested requests match their strict
executable contracts and builder output. Earlier environmental, combined-defense
and Hardlight exports also reproduce unchanged. The native CI/staging gate is
added to the delivery lane; every earlier acceptance command remains.

These are disposable development correctness fixtures, not PC balance experiments,
certified encounter statistics or tactical/AI performance evidence.

## Release boundaries

The final complete Windows run executed **1,390 tests in 412.898 seconds**:
**1,386 passed, four deployment-fixture setup errors, zero assertion failures**.
The four existing RealDeploymentClassTests fail at their disposable local git push
with exit 128, before installation/rollback code runs. The previous focused
reproduction identified Git for Windows sh.exe/MSYS named-object creation denied
by this session sandbox (NtCreateDirectoryObject, 0xC0000022). This run does not
establish successful full native/staged recovery acceptance. No test skip,
permission change or sandbox workaround was introduced.

Compatibility example smoke passes (53 existing examples and the exported outer
schema). Discovery inspection passes. Actual protected programmable-research
acceptance also passes, including retained history, adapter restart, repeatable
seeded output and unchanged schema; its tournament digest remains
`5cba86179e963648757237f3b92b4f97c2522701b03cc5ae2c979915bfa06185`.
The complete older protected-worker matrix was not all rerun for this extension.
Publication scan and staged whitespace checks pass.

Independent Draft 2020-12 validation remains blocked locally: the actual command
`scripts/validate_hp_scenario.py --external-schemas` fails at importing the absent
`jsonschema` dependency. Strict executable validation and exact exports are separate
checks, not a replacement independent validator. CI keeps `--external-schemas`.

The complete final protected-worker/staging recovery matrix and successful hosted
Windows acceptance are still required before merge/deployment. No skipped job,
runner-start failure or publication result is described as native CI acceptance.
