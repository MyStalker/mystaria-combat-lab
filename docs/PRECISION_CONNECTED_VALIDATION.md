# Connected precision targeting verification — November 20, 2026

**Deployment verified.** After the author's restart, the existing connected Combat Lab adapter and worker executed version **0.5.0** with **targeting-v1**. The 80-encounter smoke reproduced the development digest exactly. All **60,000 comparative encounters** then completed through the connected MCP; all three batch digests exactly match their protected development runs. There were **zero unresolved, draw or timeout outcomes**.

Ruleset: `physical-magical-2026-11-19/elemental-2/conditional/targeting-1`. Seed: **42** throughout.

**Source status:** the running engine is the tested precision build from [PR #2](https://github.com/MyStalker/mystaria-combat-lab/pull/2), commit `5a3d071738eb725b241e0cb8d4bacdb2563c30c2`. That major-code review remains unmerged. This update adds documentation/data to `main`; it does not merge or change engine source, gameplay canon, spell Power, coefficients, 1 MP costs or resource limits. The earlier 'restart pending' statement in the development report is historical and superseded by this connected verification.

## Primary comparison

Level-25 Pyromancer, Quality II implement and ordinary 1 MP attacks against a level-25 warrior wearing Heavy Quality II Nullporcelain. The warrior retains ordinary targeting and approved Power Attack in all four cases. The caster wears Light Quality II Boughsteel. Both have 49 in END and their principal offensive attribute, 25 in the other attributes; the caster has 49 finite MP and medium units. Start: five tiles. No enchantments, free wards or caster weapon fallback. The opening profile is an explicit hypothetical fixture, not a universal property of Nullporcelain.

| Configuration | Encounters | Pyromancer wins | Win rate | Conservative 95% interval | Mean rounds |
|---|---:|---:|---:|---:|---:|
| ordinary | 10,000 | 0 | 0.00% | 0.00%–1.92% | 7.6600 |
| precision_policy_A | 10,000 | 158 | 1.58% | 0.00%–3.50% | 7.6398 |
| precision_policy_B | 10,000 | 0 | 0.00% | 0.00%–1.92% | 7.6600 |
| precision_no_opening | 10,000 | 0 | 0.00% | 0.00%–1.92% | 7.6600 |

Intervals are per-comparison distribution-free Hoeffding bounds on **5,000 independent seed clusters** per primary row; the two side-swapped encounters in a cluster are not treated as independent. These intervals are conservative. The JSON record retains paired-difference intervals and normal diagnostics. Zero observed wins does not prove zero underlying probability.

The localized-MR fixture raises observed Pyromancer wins to **158/10,000 (1.58%)**. It does not approach the intended parity benchmark. Under whole-body MR the AI chooses ordinary targeting; with no accessible opening it also chooses ordinary targeting, reproducing the baseline wins and combat duration exactly.

## Target choices and wound sources

| Caster configuration | Ordinary attempts | Gap attempts | Gap hits | Direct wound stages | Elemental wound stages | Mean MP and medium spent |
|---|---:|---:|---:|---:|---:|---:|
| ordinary | 76600 | 0 | 0 | 0 | 738 | 7.6600 |
| precision_policy_A | 0 | 76398 | 15338 | 15338 | 0 | 7.6398 |
| precision_policy_B | 76600 | 0 | 0 | 0 | 738 | 7.6600 |
| precision_no_opening | 76600 | 0 | 0 | 0 | 738 | 7.6600 |

All caster offensive casts remain nominal **1 MP**. Direct spell hits do not acquire physical Power Attack or the physical protected-head-gap Power multiplier. Warrior Power Attack counts, precision combinations, per-location misses and protection counterfactuals are retained in the JSON record. Wounds mean injury-stage advances; later elemental ticks are not assigned an invented body location.

## Secondary comparisons

Each row uses **1,000 encounters**. Treatment rows give both combatants precision targeting, so the treatment effect is not caster-only. These fixtures cover Heavy Nullporcelain, Glassweave and Boughsteel, physical Water attacks, Ice Stab and level/Quality progression. Enchantments remain absent.

| Matchup | Caster wins | Win rate | Conservative 95% interval | Mean rounds |
|---|---:|---:|---:|---:|
| nullporcelain_pyromancy_ordinary | 0/1000 | 0.00% | 0.00%–6.07% | 7.676 |
| nullporcelain_pyromancy_both_precision | 6/1000 | 0.60% | 0.00%–6.67% | 7.050 |
| nullporcelain_wakecraft_ordinary | 598/1000 | 59.80% | 53.73%–65.87% | 6.626 |
| nullporcelain_wakecraft_both_precision | 592/1000 | 59.20% | 53.13%–65.27% | 6.586 |
| glassweave_pyromancy_ordinary | 0/1000 | 0.00% | 0.00%–6.07% | 7.676 |
| glassweave_pyromancy_both_precision | 8/1000 | 0.80% | 0.00%–6.87% | 7.074 |
| glassweave_wakecraft_ordinary | 0/1000 | 0.00% | 0.00%–6.07% | 7.676 |
| glassweave_wakecraft_both_precision | 8/1000 | 0.80% | 0.00%–6.87% | 7.074 |
| boughsteel_pyromancy_ordinary | 888/1000 | 88.80% | 82.73%–94.87% | 5.068 |
| boughsteel_pyromancy_both_precision | 884/1000 | 88.40% | 82.33%–94.47% | 5.036 |
| boughsteel_wakecraft_ordinary | 0/1000 | 0.00% | 0.00%–6.07% | 7.676 |
| boughsteel_wakecraft_both_precision | 10/1000 | 1.00% | 0.00%–7.07% | 7.224 |
| L50_Q4_pyromancy_ordinary | 0/1000 | 0.00% | 0.00%–6.07% | 7.676 |
| L50_Q4_pyromancy_precision | 6/1000 | 0.60% | 0.00%–6.67% | 7.050 |
| L50_Q4_wakecraft_ordinary | 760/1000 | 76.00% | 69.93%–82.07% | 6.942 |
| L50_Q4_wakecraft_precision | 754/1000 | 75.40% | 69.33%–81.47% | 6.898 |
| L100_Q5_pyromancy_ordinary | 0/1000 | 0.00% | 0.00%–6.07% | 4.628 |
| L100_Q5_pyromancy_precision | 14/1000 | 1.40% | 0.00%–7.47% | 5.718 |
| L100_Q5_wakecraft_ordinary | 738/1000 | 73.80% | 67.73%–79.87% | 6.816 |
| L100_Q5_wakecraft_precision | 672/1000 | 67.20% | 61.13%–73.27% | 6.326 |

Nullporcelain's existing physical AR0 helps explain why physical Wakecraft differs from Pyromancy. These are conditional equipment and delivery comparisons, not verified equal-development balance verdicts.

## Reproduction and provenance

| Batch | Experiment UUID | Comparative encounters | Simulation SHA-256 |
|---|---|---:|---|
| primary | `81f13ea9-13be-4811-9b26-e22e270fa9df` | 40000 | `79c4ea911128ffbc9819edb7ac330d182104b5f30785b6d6340807649576ffef` |
| materials | `4528a692-78f2-4bea-8230-018cd980f79f` | 12000 | `86cedde24e7813a1a2f3ac344c8f63bb0ea5ce91fda695072e3705c93c65a6ea` |
| progression | `176ea41a-3c9d-4c7d-a6eb-49edae587cc7` | 8000 | `4f45f7b67a803783946a2345980e77770ad49d81e8273576ed1a540e0b9718b4` |

The smoke used UUID `9733b8f0-3023-48ba-a7b8-a09f5c926a20` and digest `1b861d6dd30b863997d489e79db0a3b7ef2905392fd2d06d875f06f761b13ff1`. Each completed result was retrieved from the connected MCP and compared with the immutable [development validation](https://github.com/MyStalker/mystaria-combat-lab/blob/5a3d071738eb725b241e0cb8d4bacdb2563c30c2/docs/PRECISION_VALIDATION.json).

The current Canon Index, Changelog, Combat, Magical Media, Equipment and repository instructions were retrieved from latest `MyStalker/mystaria-codex/main` before the runs. Their blob SHAs are in the JSON record. No Codex files changed.

## Remaining scope and next work

- Ongoing Burning, Freeze and other status pools still use **whole-body typed SR**. Policy A tests localized **direct impact** only; it does not settle a fully localized elemental-status model.
- Armor-MR coverage policies, public-effective-sheet AI, complete spell Power/accuracy and the retained legacy Channel Limit treatment remain declared simulator assumptions where not approved. No simulation result canonizes them.
- Secondary sample sizes are smaller; increase them before interpreting small differences. Establish full race/SP/wealth/equipment parity before final balance rulings.
- Restart and connection blockers are resolved. No further restart is needed for this build. PR #2 still requires review/authorization before merging its major engine changes.

## Files added by this documentation update

- `docs/PRECISION_CONNECTED_VALIDATION.md` — this human-readable connected verification.
- `docs/precision-connected-validation.json` — curated actual results, source references, confidence intervals, targeting/resource metrics and experiment identifiers.
- `examples/schema2/precision-pyromancer-nullporcelain.json` — exact primary fixture. It requires the running v0.5.0 precision build; the unmerged `main` engine source does not yet implement it.
