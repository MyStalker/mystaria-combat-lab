# Upgrade 2 validation and delivery record

November 23, 2026 (America/Chicago). Engine 0.9.0, ruleset hp-d20-2,
configuration/output schema 2. Separate operative canon repository unchanged.

## Executed Windows validation

| Check | Result |
| --- | --- |
| Full unit/regression suite | 284 tests passed |
| Examples and exported discovery schema | 35 examples validated |
| Example --smoke | Both existing caster types completed protected-worker checks |
| HP protected-worker integration | Both HP versions, six fixtures, repeated seed-42 digests, in-process agreement and adapter-restart persistence passed |
| Controlled critical trace | Confirmed critical and failed confirmations observed with declared temporary modifiers |
| Coordination fixture | Baseline + 12 policy/strength combinations; all four strengths and real switching verified |
| Existing resource controls | Below-normal priority, one worker, 4 GiB target / 6 GiB Job Object ceiling, pacing retained |
| Persistence/cancellation | Running cancellation and retained legacy result passed using disposable state |

No large balance study was run. All developer simulations used disposable state.
The source SHA256 of the executed normalized Python files is
`7f25fdabf58b0589da47f8a86386944c1190d02bce0a32b30a118c1fd79dd407`.
Source base main is `1c45a4ab2b3fa5faf96ff8480d0605ec68d34639`;
current canon reference is `d9b51957af3aa9fca1a56102aae9662763406ba1`.

## Stable seed-42 digests

Each fixture was executed twice through an isolated actual Windows worker/MCP
adapter and compared with direct execution. These are local protected-worker
checks, **not verification through the live ChatGPT connection**.

| Fixture | Simulation SHA256 |
| --- | --- |
| Frozen hp-d20-1 attack | `6f1948a3f4c8466bada7c60e935b834777bdc44698a82f857342ba23bf358119` |
| Frozen hp-d20-1 duel | `1e253bfe467c5d0a987bae029f7d1f65cbc87059bf32f311e7ec61e58c9f6884` |
| hp-d20-2 attack | `b21f842a32b4568978482de0b654295c6e884f9f22522af79386b7585c4d0da2` |
| hp-d20-2 duel | `b7d59151e3764c024d6bdf5948b6b85c963601e6b86ea690436aa4f8076497f4` |
| hp-d20-2 critical diagnostic | `c1919eee724096b1e52c4834d0defcddfc84355b77c9d707fa748580d4b08620` |
| hp-d20-2 Coordination diagnostic | `10c12f54bb92fc8a6ffd7522e6e2d9771878de2eabf87b1c3113647789a45bac` |

Frozen original attack digest
`14cc883cde7fb886d082f3e0375f13e4bbb600c485bee84fe8faeac08a0180cd`
was also verified through the protected worker. The full suite preserves legacy
warrior/magic/elemental/spatial behavior and golden results. No historical result
record or original history archive was changed.

## Deployment boundary observed during development

### Windows PowerShell 5.1 follow-up

The first user execution was blocked by the user's script execution policy.
After a process-only RemoteSigned setting, the initial queue check failed because
Windows PowerShell 5.1 stripped embedded quotes from native Python `-c` arguments.
The failure occurred before fetch, source switching or launcher restart.

The deployment script now sends Python source through stdin. Four regression
tests execute actual Windows PowerShell 5.1 with disposable SQLite state, covering
quote preservation, idle/running/queued checks, Python failure handling, normal
argument forwarding, and the actual post-restart capability/provenance snippets.
The full suite now contains 288 passing tests. This changes no combat modules,
engine-source hash or simulation digests. The follow-up additionally changes
`tests/test_deployment.py`, bringing the complete Upgrade 2 file inventory to 28.

The existing installation's readable source is version 0.8.0 at local commit
`28c23798da1aaac79f3df9631d1b84c1ce14ded4`, an installation commit containing
the source published at main `1c45a4ab2b3fa5faf96ff8480d0605ec68d34639`.
Its tracked source snapshot matches that remote source; archive bytes were also
checked exactly. Its historical installation branch is separate from GitHub main.

The current development sandbox excludes the actual installation from writable
roots. Native Git access there returns Permission denied, and live SQLite
inspection is unavailable. A copied development workspace is not deployment.
The existing ChatGPT connection was read successfully and reports worker online,
capability hp-d20-1. No live source replacement or restart is claimed here.

Use the checked `scripts/deploy_hp_d20_2.ps1` outside the sandbox with the actual
installation path and the final reviewed remote main commit. It rejects local
changes and active jobs, preserves divergent installation history when the source
exactly matches the known baseline, validates the release, and reuses Stop/Start.
Then refresh discovery on the existing plugin and perform the connected tests.
No new tunnel, plugin, install directory or runtime database is needed.

## Changed files

```text
AGENTS.md
CHANGELOG.md
README.md
combat_lab/__init__.py
combat_lab/experiments.py
combat_lab/hp_d20_v2_batch.py
combat_lab/hp_d20_v2_rules.py
combat_lab/hp_d20_v2_schema.py
combat_lab/mcp.py
combat_lab/store.py
combat_lab/worker.py
docs/CANON_BOUNDARY.md
docs/GITHUB_WORKFLOW.md
docs/HP_D20.md
docs/HP_D20_2.md
docs/HP_D20_2_VALIDATION.md
docs/hp-d20-2-canon-manifest.json
examples/hp-d20-2-attack.json
examples/hp-d20-2-coordination.json
examples/hp-d20-2-critical.json
examples/hp-d20-2-duel.json
schemas/README.md
schemas/hp-d20-v2.schema.json
schemas/submit_experiment.schema.json
scripts/deploy_hp_d20_2.ps1
scripts/validate_hp_d20.py
tests/test_hp_d20_v2.py
tests/test_deployment.py
```

## Remaining mechanics

Coordination strength and timing/cap/adaptive policies are experiments, not
final canon. Natural-20 auto-hit against unreachable defense remains unapproved
and is not implemented. Temporary fixtures do not expire mid-encounter; scheduled
effects remain unsupported. Actual status/magic delivery, shields, Shimmer,
movement, structures, catalogue/material/enchantment conversion and other Upgrade 1
unsupported mechanics remain outside this isolated physical engine.
