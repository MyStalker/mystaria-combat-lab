# Powered-effects continuation and recovery record — December 2, 2026

**Blocked development checkpoint. The new powered-effects implementation is local, unfinished and unpublished. It is not installed, reviewed, or ready for balance research.**

The development executor disconnected during regression validation and subsequently reported that no usable execution environment was available. The working directory could no longer be read. This document preserves a sanitized implementation inventory, known validation results and the next required correction. It does not back up or establish recoverability of the inaccessible source bytes.

## Source and deployment boundary

| Reference | Revision / state |
|---|---|
| Simulator main, re-read after disconnection | 943641e37d539c4fb39a88615289af37c6c65e51 |
| Last published combined review head before this documentation change | 58b39ed9266d6b6aeee2f87d8a52e6765dba7d64 |
| Parent review tree | 4ae307004ae46f3b6196539c917233b57b571357 |
| Current canon retrieved for this continuation | bbe44b4492779923beee6ee5aeecad4e835b842e |
| Orbcraft subject blob | 24f6d37ca8080a39f96c1725501c36ca538a6ef9 |
| Combat subject blob | c8dfa6b6aae5bd045ce7fc0bf487dece35c85a06 |
| Magical media subject blob | f3a5f2a4e405d1632d8b09c1d4b4e53446dd86ee |
| Last connected installed source | fc018e79036a966ead692796c94a7136c6559e1c |
| Last connected adapter / worker / primary capability | 4.0.0 / 4.0.0 / research-1 |
| Last connected installed extension | powered-1; technology-combat-1 is not installed |

The latest Canon Index and Changelog were retrieved. Relevant subject files were checked against current Git blob identities; the newer Biochemistry changes did not replace the consulted Orbcraft/status tables. No Codex file was modified.

The connected capability read during this continuation confirmed the existing M1–M3a surface and existing installed source. No new development job was submitted to the live queue. No production job was cancelled or interrupted. No service, database, launcher, credential, tunnel, or resource-limit mutation was performed. The installed global queue's idleness has not been established by this record.

PRs #18–#20 remain separate reviewed-development units. PR #20 was still open and unmerged when this record was prepared. This documentation-only continuation changes no executable source and grants no merge or deployment authorization.

## Local implementation inventory

The intended focused substage adds an opt-in technology-combat-1 extension and technology_job_v1 studies, wrapping the existing powered resolver in transactional state copies. Historical engines and their numerical policies remain separate. The following descriptions record authored local work; they are not claims that these files are published or production qualified.

| Local path | Authored scope |
|---|---|
| combat_lab/hp_status.py | Current-HP status thresholds, Hero quarter-HP minimum, buildup windows, proper-turn clocks, Burning cadence, Freeze/Binding/Sonic, and explicit unresolved timing policies |
| combat_lab/technology_combat_schema.py | Strict scene/script/paired-plan request contracts, discoverable policies, permissions, channels, ammunition, fields, and resource/work/result bounds |
| combat_lab/technology_combat.py | Shared scripted/study resolver; actual fuel and payload costs on misses; transactional stock/Hex/action spending; Sonic; Disruptor; selected ammunition; utility counters; reserve provenance |
| combat_lab/technology_combat_fixtures.py | Source-qualified, explicitly bounded fixtures using actual M2 construction budgets; level-1 fixture correction remains necessary |
| combat_lab/technology_combat_jobs.py | Bounded paired encounters, seeded replay, paged receipts/traces, source-checked checkpoints and cancellation/resume |
| tests/test_technology_combat.py | Deterministic status, transaction, ammunition, field, channel, reserve, capacitor, and level-budget checks |
| tests/test_technology_combat_jobs.py | Deterministic study, paging, historical record retention, checkpoint/cancel/resume and worker capability checks |
| scripts/build_technology_combat_examples.py | Three synchronized exported schemas, four bounded example envelopes, and canon manifest |
| scripts/validate_technology_combat.py | Disposable actual stdio/worker validator, authored native protection assertions, bounded study and cancellation/recovery checks |
| docs/TECHNOLOGY_COMBAT.md | Contracts, implemented subset, source identities, explicit experimental policies and unsupported mechanics |
| docs/technology-combat-canon-manifest.json | Generated provenance manifest |
| schemas/technology-combat-v1-scene.schema.json | Generated scene schema |
| schemas/technology-combat-v1-script.schema.json | Generated script schema |
| schemas/technology-combat-v1-plan.schema.json | Generated study schema |
| examples/technology-combat-4.1/sonic_status.json | Bounded Sonic lifecycle example |
| examples/technology-combat-4.1/paid_payload.json | Bounded paid-payload/miss example |
| examples/technology-combat-4.1/disruptor_fields.json | Bounded Breach/interference example |
| examples/technology-combat-4.1/bounded_study.json | Small seeded paired study example |

Existing locally edited paths: combat_lab/research_api.py, combat_lab/worker.py, combat_lab/deployment.py, tests/test_research_deployment.py, .github/workflows/validate.yml, README.md, CHANGELOG.md, and docs/ENGINEERING_ROADMAP.md.

The original local checkout was based on imported commits corresponding to the review stack. For connector publication, use the actual upstream parent 58b39ed9266d6b6aeee2f87d8a52e6765dba7d64, rechecking the remote head first. Do not substitute an imported local hash as an upstream parent.

## Known implementation boundaries

Authored ammunition effects cover red impact, blue precision, black destructive, red Inferno, blue Frost, green Entanglement, black Ruin and green Lifeburst. These use actual stock and funding, with fixed secondary effects separated from intrinsic hardware damage. Native-function costs and payload costs are paid on misses.

The local resolver rejects unsupported green stabilization and white range combat until mechanical/spatial delivery exists. It rejects black Hex ammunition pending the complete medical combat model. White Blindness/Cipherlight and complete gadgets are not implemented. Shaped spell combat is rejected rather than bypassing personal channel binding.

Authored channel validation uses the latest author INT-only untrainable personal-channel rule. Equipment, attack and utility funding remain separately qualified. Enchantment reserves cannot fund empowerment or be laundered through capacitor transfers. Independent machine/pilot resources, machine combat and group control remain future work.

Policies exposed as unresolved or experimental include status timing/expiry, hybrid threshold timing, Burning upgrade timing, zero-HP test behavior, exact fractional status thresholds, mixed personal/external channel accounting, field critical handling, the supplied interference contest, suppression timing, trapped attacks, Binding delivery and Overcharge cost ordering. Declared stock units and test hardware supply ratings do not certify complete catalogue recipes or new canon.

## Validation actually observed

| Check | Result and limit |
|---|---|
| Focused status/effects/study suite before the level-budget addition | 48 tests passed |
| Latest expanded focused suite | 49 tests attempted; one level-1 fixture error, so the suite is not passing |
| Actual disposable stdio numerical examples | Passed before the final level-budget addition; no connected new-extension execution |
| Independent Draft 2020-12 schemas and four examples | Passed on an earlier generated revision; regenerate and rerun after the last schema changes |
| Last completed portable full regression | 547 entries: 539 passed, six skipped, two known Windows-native ctypes.WinDLL import errors; predates the final local changes |
| Final full regression started before disconnection | Incomplete/unavailable; no final result claimed |
| Historical powered validator | 36 portable tests passed |
| Four-tool discovery | Passed; unchanged transport surface |
| Disposable deployment integration class | Three tests passed |
| Native Windows validation for the new powered-effects source | Not run; source has not been published |
| Existing published review-stack native validation | Previously passed 513 tests and protected suites; does not validate the new local powered-effects source |

The 48-test pass does not supersede the later failing 49-test suite. No new source hash or GitHub executable commit is available for this unpublished work.

The new validator was authored to assert one protected worker, observed below-normal priority, the retained 6-GiB Job Object ceiling and source identity. These new native assertions have not executed. Existing pacing, priority and admission limits were not intentionally changed. Authored study bounds are four cases, 1,000 trials, 100 rounds, 4,000 encounters, 50 million work units, 8-MiB results and bounded traces; their native end-to-end verification remains required.

## Exact next correction

The added test test_level_one_through_one_hundred_use_real_build_and_reservoir_budgets fails while constructing the level-1 fixture:

    ValueError: $.build.ranks: expected within earned TP

The fixture inherits accuracy, physical-damage and HP training ranks from the older level-5 template. At level 1 these exceed earned TP. The constructor correctly rejects the fixture.

In technology_combat_fixtures.py, inside the existing level == 1 branch, clear each character's build.ranks to an empty object. Keep the already reduced level-1 Skill allocation within the real AP budget. Do not add free training grants, mana or attributes to make the fixture pass. Then rerun the level sweep at 1, 5, 25, 50, 75 and 100 and all focused checks.

## Recovery and completion order

1. Restore access to the existing development directory. Preserve unrelated work and inspect the actual source/diff before further edits. The source-byte recovery status is currently unknown.
2. Apply the level-1 fixture correction. Regenerate schemas/examples. Run focused tests, independent schema validation, actual disposable stdio examples, repository/staged-diff checks, historical regressions and the relevant protected scripts.
3. Inspect the transaction/reserve/channel changes and verify current-canon provenance. Preserve strict unsupported-mechanic rejection.
4. Publish only a completed reviewed code unit on a new stacked branch, based on the current verified upstream review head. Verify every changed blob and the resulting remote ref. Do not publish inaccessible or reconstructed source as though it were the tested local revision.
5. Run the complete required native Windows suite and the new disposable single-worker validator. Fix any failures, verify exact source identity, and report actual counts.
6. Continue the remaining M3b catalogue/mechanics, then machine combat/cybernetics, groups/persistence, integrated HP spatial combat and bounded observation-limited tactics/expeditions in dependency order.
7. Obtain required author review for exceptional merges and eventually use the reviewed guarded deployment procedure. Recheck production queue status before any service-affecting action. Verify actual new connected execution after authorized deployment.

No deployment approval is requested at this blocked checkpoint. Continuing source validation requires a usable execution environment; it does not require permission to interrupt the live service.

## Research readiness at this checkpoint

| System | Readiness |
|---|---|
| Installed M1–M3a | Existing connected functionality; unchanged |
| Conventional/Honed/Hulking/Vibro compiler | Published review code in PR #18; not installed |
| Numerical material/machine receipts | Published review subset in PR #19; no machine combat |
| Runtime evidence/protection gates | Published review code in PR #20; not installed |
| Sonic/Disruptor/selected payload combat | Unpublished local development; failing latest fixture suite; not research ready |
| Complete M3b catalogue and current-canon comparisons | Incomplete |
| Machine combat, cybernetics and linked control | Incomplete |
| Group/persistent encounters and servicing | Incomplete |
| Integrated HP spatial engine | Incomplete |
| Bounded tactics and expeditions | Incomplete |
| Comprehensive level-1–100 Orbcraft balance research | Not ready |

For the previously published units, native evidence and historical preservation detail, see [the prior progress report](ENGINEERING_UPGRADE_PROGRESS_2026-12-01.md).
