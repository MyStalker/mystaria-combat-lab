# Upgrade 3 validation and deployment boundary

Validated on Windows with Python 3.15, November 23, 2026. Engine 0.10.0;
schema/output 3, ruleset/capability training-1. Operative combat and HP/d20-1/2
remain available. Publication and installation are separate.

## Completed development checks

- **304 unit/regression tests passed**, including 15 new training tests and a
  real PowerShell 5.1 transport/queue/runtime-snippet test for the new deployer.
- **37 example JSON files** and exported discovery schema validated; two legacy
  caster examples executed in an isolated protected worker.
- Protected Windows MCP/worker checks ran both training examples **twice**, both
  HP versions, critical/Coordination cases, adapter-restart persistence, running
  cancellation and the frozen original seed-42 digest. Below-normal worker
  priority and original pacing/memory limits remain enforced.
- **252 legal roster fixtures**: 14 archetypes × 3 levels × 3 allocation variants
  × Hero/non-Hero. **252 controlled conditions × 400 = 100,800 encounters**,
  seed 42, mirrored sides, 200 independent clusters per condition. All manifests
  and budgets verified; three conditions per result set repeated exactly.
- Source/budget/parameter provenance, per-population/opponent outcomes, uncertainty,
  HP/Shimmer/Break, status, one-hit and failed-route metrics are exported. See
  [the balance report](training-diagnostics/BALANCE_REPORT.md). Balance is incomplete.

## Frozen and new seed-42 digests

These are 20-trial-per-matchup examples; UUIDs and source checkout ref are not
part of the stable simulation digest.

| Example | SHA256 |
|---|---|
| hp-d20-attack.json | 6f1948a3f4c8466bada7c60e935b834777bdc44698a82f857342ba23bf358119 |
| hp-d20-duel.json | 1e253bfe467c5d0a987bae029f7d1f65cbc87059bf32f311e7ec61e58c9f6884 |
| hp-d20-2-attack.json | b21f842a32b4568978482de0b654295c6e884f9f22522af79386b7585c4d0da2 |
| hp-d20-2-duel.json | b7d59151e3764c024d6bdf5948b6b85c963601e6b86ea690436aa4f8076497f4 |
| hp-d20-2-critical.json | c1919eee724096b1e52c4834d0defcddfc84355b77c9d707fa748580d4b08620 |
| hp-d20-2-coordination.json | 10c12f54bb92fc8a6ffd7522e6e2d9771878de2eabf87b1c3113647789a45bac |
| training-1-attack.json | 4b2492e82e1cf88a77b0651145d556ac6ac27529c17499f28fdb0039015b1498 |
| training-1-duel.json | b636117cd5008caadc0dffee245351469d81676a358058e0f20a4568623b59e2 |

The original 20,000-trial legacy seed-42 regression remains
`14cc883cde7fb886d082f3e0375f13e4bbb600c485bee84fe8faeac08a0180cd`.

## Local installation and connected verification

The installed source was independently observed at **0.9.0**, and the real local
database advertised **hp-d20-2**, with no active/queued jobs at inspection. This
development session cannot write the installed checkout outside its permitted
workspace roots. No new running worker or connected training-1 execution is
claimed by these developer checks.

After publication, use `scripts/deploy_training_1.ps1 -ExpectedMainCommit <reviewed-main-sha>`
in normal Windows PowerShell. It checks the actual queue, installed source and
Git history, validates and calls the existing launcher. Refresh the existing
Combat Lab plugin, then run the two small examples twice with fresh UUIDs through
ChatGPT. Require training-1, engine 0.10.0, matching executed source hashes and
the above digests before claiming local/connected deployment success.

Open mechanics include full catalogue/wealth/race-to-Skill conversion, spatial
and group tactics, shields, named Craft channels, most statuses/counters and
Technique maneuvers. Their absence is documented and rejected, not silently
counted as a loss or promoted into a canon coefficient.
