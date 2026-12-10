Pending December 7 review candidate: the parallel workflow is carried with the
Hardlight/combined-defense bundle. Native GitHub jobs are failing before runner startup;
main has not adopted these changes and no measured speedup/reuse is claimed yet.

# GitHub-first development and recovery

For the explicitly authorized Upgrade 2 deployment, see
[HP_D20_2.md](HP_D20_2.md) and `scripts/deploy_hp_d20_2.ps1`. They preserve
the installed branch/history, reject dirty or unknown divergent source and
active jobs, validate before restarting, and reuse the existing launcher/plugin.

Repository: https://github.com/MyStalker/mystaria-combat-lab (private, main).
Mystaria Codex is separate and unchanged by this workflow.

## Current bundled iteration policy

The author requested less repeated release overhead on December 6, 2026.
[DEVELOPMENT_WORKFLOW.md](DEVELOPMENT_WORKFLOW.md) governs coherent milestone
bundles, focused iteration, pinned parallel native CI and exact-tree reuse.
Run the full native cycle on the finished code candidate; prose-only status
commits use conservative lightweight checks. Main reuse requires verified full
PR evidence, otherwise the entire suite runs. The guarded installer's full
release checks and all publication/privacy protections remain.

## Deliberate publication

Retrieve main before development. Inspect local status and preserve unrelated work.
Complete the change, update documentation/schema/examples, run Windows unit tests,
example smoke validation and appropriate isolated worker integration. Stage explicit
paths, inspect the staged diff and run scripts/check_repository.py. Commit and push
ordinary approved safe work directly to main. Major or potentially destructive
changes use a branch for review. Never publish unfinished or untested work.

```powershell
git fetch origin
git status --short --branch
# Reconcile divergence before editing. Do not reset away local work.
python -m unittest discover -s tests -q
python scripts/validate_examples.py --smoke
# Stage only reviewed paths, then:
python scripts/check_repository.py
git diff --cached --check
git diff --cached --stat
# Commit a focused change, then:
git push origin main
git fetch origin main
git rev-parse main origin/main
```

Re-read changed files on GitHub and verify their hashes after publishing. Never
force push or bypass branch protections. No launch-time or scheduled auto-push is
installed. GitHub Actions validates pushes/PRs; it does not publish local work.

When the development environment blocks native Git networking, use the connected
GitHub tools to read main, create reviewed blobs/tree/commit with that parent and
advance main without force. Stop on divergence and re-read rather than overwrite.
Verify the ref and retrieve changed files. A successful connector publication does
not establish that native Git credentials/networking work on the user's PC.

## Original history preservation

The existing installation began with no remote and two branches. The original
six commits and both branch tips are preserved exactly in the one-time audited
`archives/pre-github-history.bundle`. The archive excludes untracked/ignored
files, credentials, databases and experiment history. It is a Git history backup,
not a runtime backup. Keep the original local branches intact.

| Original branch | Exact original tip |
|---|---|
| main | 7e01742116ed362ecb5cbb26f284efae40703cbf |
| warrior-duel-engine | 7ae4769f8e212495767b975cc32204625176fb91 |

The GitHub main source import has its own publication history. It contains the
tested latest engine plus development safeguards; original Git history is
recoverable from the bundle rather than silently squashed and lost.

After publication, the existing installation's local main was aligned with GitHub
main and configured to track origin/main. The original main tip is also retained
locally as archive/pre-github-main; warrior-duel-engine remains at its original
tip. This preserves original history while allowing future development on main.

Recovery into a **new** directory (never over an existing checkout):

```powershell
git bundle verify archives/pre-github-history.bundle
git clone --branch warrior-duel-engine archives/pre-github-history.bundle restored-original-lab
git -C restored-original-lab branch -a
```

Do not pull GitHub's independent import history into warrior-duel-engine without
planning reconciliation. Use the aligned main or a fresh clone for future native
development. Keep the existing launcher installation path and runtime state
intact. Configure native Git
authentication locally if a fresh clone prompts; never put a token in a URL or chat.

## Versioned and deliberately excluded material

Versioned: simulator source, strict Python schemas and exported MCP JSON Schema,
automated tests, developer validation scripts, validated example JSON, documentation,
historical canon snapshots and sanitized validation reports.

Excluded: API/authentication keys, encrypted credentials, .env variants, private
keys, tunnel YAML/JSON/profile directories, local configuration, SQLite/DB files,
runtime records, logs, desktop shortcuts, caches, raw results/output directories,
temporary validation output, DesktopShortCutsBackup.cmd and stdout. The last two
pre-existing untracked files are preserved locally without publication.

Runtime history remains at `%LOCALAPPDATA%\MystariaCombatLab\v1`; tunnel profiles
remain under `%APPDATA%\tunnel-client`. These are intentionally outside version
control. Restoring source alone does not restore these machine-specific resources.
