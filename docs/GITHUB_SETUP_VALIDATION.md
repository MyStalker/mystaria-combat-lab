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
