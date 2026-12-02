# Combat Lab engineering progress and verification — December 1, 2026

**Status: partial implementation; the requested complete engineering/spatial/tactical upgrade is not complete. No new release was deployed.**

This report distinguishes executable development changes, installed functionality and remaining work. The new work is on three review branches. It does not establish that the Lab is ready for comprehensive Orbcraft balance research.

## Retrieved authority and source identity

| Reference | Retrieved revision |
|---|---|
| Simulator main at start | 943641e37d539c4fb39a88615289af37c6c65e51 |
| Codex main at start | 34b95fb1f219d1a4feb18ea4de9810a943b23896 |
| Current installed adapter/worker | fc018e79036a966ead692796c94a7136c6559e1c |
| Installed executed source SHA256, independently returned by MCP | f28e3f858a35efa2b6b50afefd49cd40f274ae14113d0bfdc5cdfb257d282434 |
| Installed version / primary capability / extension | 4.0.0 / research-1 / powered-1 |
| Corrected development executable source SHA256 | 11292a3914a7a5002d242625c374024a71f162222092eb8aef23d9f15d0e97b1 |

Current source trees were retrieved through GitHub. Cached bytes were reused only after matching the current Git blob SHA; changed Index, Changelog and combat references were retrieved afresh. The current Canon Index, Changelog, AGENTS.md, engineering roadmap, development/deployment documents and relevant equipment/engineering/combat references were consulted. The authoritative Orbcraft subject blob is 24f6d37ca8080a39f96c1725501c36ca538a6ef9. No Codex file was changed.

An older disconnected workspace's unfinished compiler was preserved and recovered into a separate checkout. Its relationship to main and the recovery checkpoint in PR #17 was verified. Local import commits are not presented as upstream commits.

## Published review units

| Review | Executable source commits | Result |
|---|---|---|
| [PR #18](https://github.com/MyStalker/mystaria-combat-lab/pull/18) | a5d501c023e27a63ca0b577d890b6d76c41eb1ea | Recovered source-pinned M3b compiler substage |
| [PR #19](https://github.com/MyStalker/mystaria-combat-lab/pull/19) | fd2e0289e6986de53c95fb8f2b7b2ccd0398aae6; correction ca0a101e64b33f71a6832c78b740d2059a78205d | Numerical M4 construction substage |
| [PR #20](https://github.com/MyStalker/mystaria-combat-lab/pull/20) | 955f626a14508207f9b0e20a3d96b192b983c0da; integration 6b5887d22d5a0dfb4836c8cd2891685422da3091 | Read-only runtime evidence and protected deployment gates |

PR #19 is stacked on #18; #20 is stacked on #19. Merge targets must be retargeted appropriately after each preceding PR merges. No force push or history rewrite was used. All 17/16/14 published file versions were retrieved again and compared exactly; the three corrected Frame files were also retrieved and verified. The documentation-only report commit may follow the executable commits above.

### Recovered M3b compiler

Three read-only nested actions compile actual conventional, Honed, Hulking and Vibro construction controls. The compiler preserves real attribute/SP/TP budgets, actual shared component burden, governing Weight or Handling, fixed construction AP, qualified armor and optional lawful reinvestment. It constructs the 390-case declared comparison matrix in bounded pages. Tests construct that matrix; **this task did not queue or run a new balance matrix**.

The compiler is not the complete technology catalogue. It retains explicit experimental controls and rejects unsupported shapes/identities. The existing four-tool MCP transport and protected worker dispatcher remain unchanged.

### Numerical M4 construction

Three nested actions expose sourced Structure, Frame, plating, mechanical manipulation, propulsion, Integration and flat Structure Check calculations. Components retain independent material, Quality and Weight. Known Boughsteel, Springsteel, Adamantite, Reprise Bronze and Nullporcelain family profiles are used where their owning tables apply; missing material/family conversions reject. VI uses its actual approved tables and matching Mastercraft qualification declarations.

The receipt reports Frame HP separately from Load and plating. Task-specialized articulation supplies no whole-machine DEX. Pilot attributes are not added to mechanical attributes. Integration, the separate active-piloting multiplier and autonomous computation are independently accounted. Individual peak demands replace their own sustained demands under an explicitly labeled experimental aggregation policy.

An independent exact-arithmetic audit found a floating-point flooring error at three handheld Frame boundaries. The correction uses rational multiplication before the single final floor. All 360 supported size/material/Quality/design HP combinations matched an independent rational check. Regression examples include QII reinforced Boughsteel 50 HP, Adamantite 100 HP and standard Reprise Bronze 25 HP.

These are numerical receipts and hypothetical Structure Check diagnostics. They do not actually schedule machines, spend operating resources, route linked Shimmer or mutate structural combat state. No complete recipe, geometry, cost or anatomical legality is certified.

### Runtime evidence and preservation gates

A new read-only runtime.status action reports actual adapter/worker executable, source directory, PID, source agreement and queue counts. New worker heartbeats observe the actual Windows Job Object and priority. Missing old-worker evidence stays unknown; paths and resource protection are not inferred from a release label.

New guarded deployments require matching executable/source/version and observed existing protections. Old rollback sources retain their original gates. No restart, shell execution, source execution, credential access or cancellation endpoint was added. Queue status is a point-in-time observation; the installer must still recheck before cutover.

## Validation

| Check | Evidence |
|---|---|
| Recovered compiler | 15 deterministic/integration tests; all 390 constructions, bounded pages and actual disposable stdio execution pass |
| Machine numerical substage | 12 focused tests and three actual disposable stdio recipes pass |
| Exact Frame HP audit | 360 supported combinations match independent rational arithmetic |
| Runtime diagnostics | Five focused tests and actual disposable stdio execution pass |
| External schemas | Independent Draft 2020-12 validation of compiler and machine schemas/examples passes |
| Portable regressions | Historical 53 examples, 252 training fixtures/ledgers, six specialty digests, M1/M2/powered validators and unchanged actual four-tool discovery pass |
| Disposable deployment class | Existing real Git/worktree/staging/rollback integration tests pass with new conditional validator hooks |
| Full Linux suite before the final Frame correction | 501 entries: 493 pass, six skips, two known Windows-native ctypes.WinDLL import errors; final arithmetic correction passes its focused suite |
| PR #18 native Windows | Both runs 46810063717 and 46810069628 pass; 496 full-suite tests plus protected regressions |
| Initial PR #19 native Windows | Both runs 46810629236 and 46810635258 pass; 507 full-suite tests plus protected regressions |
| Initial PR #20 native Windows | Both runs 46811166855 and 46811172046 pass; actual native executable/PID/source/Job Object assertions pass |
| Corrected revision native Windows | Corrected M4 run 46811676325 passes; corrected combined executable commit 6b5887d22d5a0dfb4836c8cd2891685422da3091 passes run 46811674800 with 513 full-suite tests and all protected/native runtime assertions. Duplicate PR-triggered runs were still finishing at report capture. |

Native Windows workflows cover historical HP/training replay, legacy seed 42, protected-worker research/powered execution, source/checkpoint cancellation and resume, adapter restart/history, launcher unit tests, discovery and deployment recovery checks. They use temporary databases and bounded fixtures, not the production queue.

The new native protection assertions observe below-normal priority, one active process, a 6-GiB Job Object ceiling and the separately labeled 4-GiB application threshold. Existing worker pacing and admission code are unchanged. These are disposable Windows execution results, not measurements from the installed user's process.

## Fresh connected MCP checks

The existing live connection returned adapter/worker 4.0.0, installed commit fc018e7…, the unchanged executed hash and powered-1. A fresh **read-only scripted** contact trace genuinely executed existing M3a: AP 28/56/56/56, a paid miss, 6.5 MP remaining and 1 Hex stored. This is adapter numerical execution, not a new queued worker study or proof that the new branches are installed.

Historical experiment af207adc-cc40-4fce-8f72-5a9b70cf4102 still reports completed with 6,000 trials. Historical experiment 22d2ce17-b62a-4e8b-a97b-57e27647f385 was read again and retains exact legacy digest be0f843ab4ea04fa116eafecc2d99c2442156e9fb2e1ee9bbfa47b8002442a0c.

The installed worker does not yet expose the new executable-path/queue/protection evidence. Those installed details and global queue idleness are therefore **not newly verified**. This workspace has no direct Windows host filesystem/process access. No attempt was made to work around that limitation.

## Deployment and data preservation

- No PR was automatically merged and no installed source, launcher, tunnel or credential was changed.
- No production experiment was queued, cancelled or interrupted. No production database was opened directly, replaced, copied over, migrated or deleted.
- Historical result reads above confirm retained records; this is not a byte-for-byte audit of the complete production database.
- Existing schemas, generators, numerical historical engines and historical result semantics remain intact. Identical-source resume rules remain in force; incompatible source changes still require replay under a new experiment identity.
- The original upstream history archive retains blob f7914e297929903c988c1e409cbe932a2d04f3ee. It was neither regenerated nor removed.
- Worker priority, pacing, memory limits, single-worker architecture, cancellation and recovery functionality remain intact. No GPU dependency or experiment parallelism was added.
- Disposable native checks verify recovery and database/history retention; actual cutover/rollback of the installed service was not attempted.

## Remaining unsupported mechanics and canon decisions

Full M3b remains incomplete: complete powered weapon/gadget manifests, Sonic and other status lifecycles, Disruptor barrier execution, special ammunition/payload combat, complete Overcharge/Capacitor/fuel interactions, eligible VI weapon comparisons and martial-spell/enchantment reserve integration.

M4 still needs structural combat damage and failure, real mechanical action qualification, operating transactions, mounted weapons, independent pilot/machine state, controller allocation/transitions, Prismind control, linked Shimmer and actual cybernetic installation constraints. M2's existing generic enhancement receipts are not a completed implant catalogue.

M5 group scheduling, shared control networks, objectives, capture/retreat, persistent encounter scheduling, repair/refueling/servicing and constrained component optimization remain unimplemented. The integrated HP spatial engine and observation-limited tactical/expedition engine remain unimplemented. Legacy wound-based spatial modes are not substitutes.

Unresolved numerical or qualification decisions remain explicit: full component recipes and material vulnerabilities, unknown material/size profiles, functional composite membership/rounding, simultaneous Load/check cadence, structural failure/Stability interfaces, Hardening upkeep and qualification, Shimmer linked-target routing/rounding, controller assistance selection, implant anatomy/displacement/chronic Hex and missing active cybernetic profiles.

Experimental inputs retained rather than canonized include higher-tier body Weight interpolation, Honed fractional treatment, intermediate Hulking caps, training prices/benefits, abstract costs/stock placeholders, memory replacement, Guard activation overflow, containment-rejection and shared-round resource-clock policies, capacitor expiry routing, simultaneous peak aggregation and Structure Check whole-HP rounding. The new receipt does not approve any of these choices.

## Capability matrix for comprehensive balance research

| System | Actual current readiness |
|---|---|
| Existing HP/d20 and programmable stationary duels | Executable and regression-tested within their declared historical/experimental rules; not universal current-canon qualification |
| Current character construction | Installed M2 numerical receipts; no automatic full build legality |
| Conventional/Honed/Hulking/Vibro comparison compiler | PR #18 executable development code, QI–V working controls; not installed or complete research certification |
| Vibro target memory / miss fuel / direct powered attacks | Installed M3a execution verified; complete equipment/structural research qualification pending |
| Laser / Plasma / Accelerator | Existing limited direct stationary templates; full range, payload and spatial behaviors incomplete |
| Sonic / Disruptor / special ammunition / remaining gadgets | Not ready |
| Material-specific machine construction | PR #19 numerical subset; no complete machine combat or recipe certification |
| Piloted / remote / autonomous / Prismind machines | Operating-cost diagnostics only; combat/control/Shimmer integration not ready |
| Cybernetic versus enchanted/mixed builds | Existing M2 generic enhancement arithmetic; complete installation and active combat not ready |
| Cogmarshal squads / mixed parties / armies / persistent encounters | Not ready |
| Integrated HP spatial combat and area delivery | Not ready |
| Observation-limited tactics / exploration / persistent expeditions | Not ready |
| Full level-1–100 comprehensive Orbcraft research programme | **Not ready; the requested upgrade remains unfinished** |

## Required author actions and remaining work

The explicit author-review requirement prevents automatic merging of these major changes. PR #18 merge approval has been requested separately. PRs #19 and #20 also require author review before any merge. These approvals do not authorize deployment.

No production deployment approval is requested: the overall release is incomplete. Further isolated implementation remains necessary in the roadmap's dependency order, followed by complete native gates and a reviewed exact main commit. An eventual Windows owner-account guarded deployment must independently confirm an idle queue, preserve data, verify actual installed runtime evidence and exercise genuinely new capabilities through the existing MCP connection.

## Changed executable/documentation paths

The 34 unique published paths below include all source, schema, example, test and release-hook changes across these review units. This report itself is an additional documentation file.

- .github/workflows/validate.yml
- CHANGELOG.md
- README.md
- combat_lab/deployment.py
- combat_lab/machine_construction.py
- combat_lab/research_api.py
- combat_lab/runtime_diagnostics.py
- combat_lab/technology_research.py
- combat_lab/windows.py
- combat_lab/worker.py
- docs/ENGINEERING_ROADMAP.md
- docs/MACHINE_CONSTRUCTION.md
- docs/RUNTIME_DIAGNOSTICS.md
- docs/TECHNOLOGY_M3B.md
- docs/technology-canon-manifest.json
- examples/machine-4.1-m4/adamantite_structure.json
- examples/machine-4.1-m4/boughsteel_frame.json
- examples/machine-4.1-m4/mastercraft_frame.json
- examples/runtime-4/runtime_status.json
- examples/technology-4.1-m3b/qualified_case.json
- examples/technology-4.1-m3b/vibro_matrix.json
- schemas/machine-construction-v1.schema.json
- schemas/technology-research-v1-case.schema.json
- schemas/technology-research-v1-matrix.schema.json
- scripts/build_machine_examples.py
- scripts/build_technology_examples.py
- scripts/validate_machines.py
- scripts/validate_powered.py
- scripts/validate_runtime.py
- scripts/validate_technology.py
- tests/test_machine_construction.py
- tests/test_research_deployment.py
- tests/test_runtime_diagnostics.py
- tests/test_technology_research.py
