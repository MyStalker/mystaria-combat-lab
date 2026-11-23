# HP/d20 Upgrade 1 validation and delivery

Validation date: November 22, 2026 (America/Chicago).
Runtime: Windows; existing Python environment; version 0.8.0 review build.
All jobs below used disposable state. No connected ChatGPT jobs, installation
refresh, live worker restart, tunnel change, credential access or Battleboard
operation occurred.

## Executed checks

| Check | Actual result |
| --- | --- |
| HP-specific unit/regression suite | 19 tests passed, included in the full suite |
| `python -m unittest discover -s tests -q` | 271 tests passed |
| `python scripts/validate_examples.py --smoke` | 31 JSON examples and discovery export validated; both existing caster modes completed 20-trial protected-worker smoke checks |
| `python scripts/validate_hp_d20.py` | Passed real protected worker + MCP stdio, four-tool discovery, status/progress, same-input retries, repeat/in-process digest comparison, adapter-restart persistence, running cancellation and retained legacy result |
| HP attack study, seed42, 20 sequences | 20 HP exhaustions; zero timeout/unsupported |
| HP duel, seed42, 20 encounters / 10 paired clusters | 10 wins per side; zero draw/timeout/unsupported |

The arithmetic regression includes every required author example: HP118/354/594;
100 damage/AP25 versus armor60 =65 and critical130; armor10 does not increase raw
damage; armor200 yields zero; Piercing50AP yields90, Slashing yields40; warhammer
AP22/raw213/net120/five normal hits; 55% hits including 5% criticals at equal
bonuses; independent alternate AP; fixed AP under attribute/bonus changes;
fractional calculations, hard minimum1, equipment/Weight rejection and rank caps.

The original 20,000-trial seed42 regression remained
`14cc883cde7fb886d082f3e0375f13e4bbb600c485bee84fe8faeac08a0180cd`
for Power1000/threshold500. The existing Power100/threshold120 frozen digest
`be0f843ab4ea04fa116eafecc2d99c2442156e9fb2e1ee9bbfa47b8002442a0c`
and warrior golden digest were also preserved by the passing existing suite.

HP example stable digests:

- Attack: `6f1948a3f4c8466bada7c60e935b834777bdc44698a82f857342ba23bf358119`
- Duel: `1e253bfe467c5d0a987bae029f7d1f65cbc87059bf32f311e7ec61e58c9f6884`

Executed engine source SHA256 (normalized Python source):
`70429bc87ef3261c617115a7afcd2b480348cac20e662cbc94d4868eb8576280`.
These tiny fixtures verify implementation, not broad game balance.

## Provenance and remaining delivery stages

Exact Lab files changed:

```text
.github/workflows/validate.yml
AGENTS.md
CHANGELOG.md
README.md
combat_lab/__init__.py
combat_lab/experiments.py
combat_lab/hp_d20_batch.py
combat_lab/hp_d20_fixtures.py
combat_lab/hp_d20_rules.py
combat_lab/hp_d20_schema.py
combat_lab/mcp.py
combat_lab/store.py
combat_lab/worker.py
docs/CANON_BOUNDARY.md
docs/EXPERIMENTS.md
docs/HP_D20.md
docs/HP_D20_VALIDATION.md
docs/IMPLEMENTATION_INVENTORY.md
docs/hp-d20-canon-manifest.json
examples/hp-d20-attack.json
examples/hp-d20-comparisons.json
examples/hp-d20-duel.json
examples/hp-d20-submit.json
schemas/README.md
schemas/hp-d20-v1.schema.json
schemas/submit_experiment.schema.json
scripts/validate_examples.py
scripts/validate_hp_d20.py
tests/test_hp_d20.py
```

The independent Codex approval update is live on main at
`b6a192a23d81562d1379d78c739b66f6beee4f15`, changing exactly:

- `00_Mystaria_Canon_Index.md`
- `10_Canon_Changelog.md`
- `22_Combat_Endurance_and_Shimmer_Guard.md`

The engine extension is based on latest Lab main
`d4c79f42869726929c0d5b0ac3e066a86223c3d0` and requires a review branch/PR
because it is a substantial engine extension. It must not be merged without
author authorization. The existing installed source and connected worker were
left untouched. No claim of connected HP/d20 availability is made.

After review/merge: refresh the existing installation's source safely, finish
active wanted jobs, use its original Stop/Start shortcuts, refresh discovery on
the same plugin, then submit/retrieve a small HP example twice through ChatGPT.
That connected smoke test is still pending. Do not create another installation,
tunnel, plugin or database. See [the deployment boundary](HP_D20.md#validation-and-deployment)
and [the ready-to-submit payload](../examples/hp-d20-submit.json).

Full equipment conversions, shields/Shimmer, magic/statuses, tactical movement,
ranged combat, structures/enchantments, undefined maneuvers, permanent initiative,
and complete loadout/wealth validation remain excluded or unresolved. Their
existing legacy implementations remain intact.
