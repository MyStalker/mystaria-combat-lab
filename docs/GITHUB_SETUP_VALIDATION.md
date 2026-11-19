# GitHub-first setup validation — 2026-11-19

Engine version 0.3.0; magic ruleset
`physical-magical-2026-11-19/magic-1/conditional`. No combat rules changed.

- 135 existing automated tests passed on Windows CPython 3.15.2.
- All eight published example JSON files passed the strict MCP validator; exported
  discovery schema matched the running adapter definition.
- The actual mage-symmetric.json and mage-pyromancer.json examples completed
  isolated protected-worker MCP smoke runs: seed 42, 20 encounters each, covering
  caster_duel_v1 and caster_vs_warrior_v1. Published trial counts remain 2000.
- Existing scripts/validate_magic.py completed with --trials 200, including the
  frozen 20,000-trial attack regression, repeated 2400-encounter magic scenarios,
  warrior scenarios, progression/defense and coefficient dispatch, cancellation,
  invalid-rule rejection and adapter-restart persistence checks.
- All 113 historical Git blobs were scanned for common key/token/private-key,
  credential-URL and tunnel-ID patterns; no matches. This is a heuristic scan,
  followed by file-list and configuration review, not a guarantee for future edits.
- The complete original six-commit Git bundle verified successfully, and was
  restored into a disposable checkout with both original branch tips checked.
- Staged-path/content policy and whitespace checks passed before publication.

Tests used temporary data directories and separate workers/adapters. Existing
runtime history, credentials, tunnel profiles and live services were untouched.
Raw output from this setup run stays in ignored validation-output/. Historical
sanitized reports remain tracked for reproducibility. No balance conclusion or
canon approval follows from these development checks.

GitHub publication and post-write retrieval are verified separately against the
actual remote ref; this report does not pre-claim that those writes succeeded.

## Publication verification

The initial source import `b85d046d7b61f39a47578b2978cbf8d59054e5cb` was published
to private main through the connected GitHub API. All 102 remote file/blob hashes
matched the staged tree, and AGENTS.md plus both caster example contents were
retrieved and matched. Native Git networking in the development sandbox remained
blocked; API publication/readback succeeded. Local main was aligned to the exact
remote commit while preserving the original main at archive/pre-github-main and
leaving warrior-duel-engine unchanged.

The first hosted Windows CI run exposed five launcher tests depending on real
machine installation paths. Tests now use temporary profile fixtures and the
active interpreter. The shortcut installer accepts an optional PythonWindowless
parameter for isolated testing; its existing default remains unchanged. Hosted
CI results must be read from the actual workflow run, not inferred from local
success. No live tunnel configuration or credential is supplied to CI.
