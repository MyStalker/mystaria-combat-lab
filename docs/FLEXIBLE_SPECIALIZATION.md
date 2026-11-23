# Upgrade 3.2: flexible specialization infrastructure

Engine **0.11.0**, worker capability **flexible-specialization-1**. Continue using
schema **3**, ruleset **training-1**, and the existing four ChatGPT experiment tools.
This upgrade supplies reusable tests; it does not select a balance winner, HP cap,
HP scaling formula or final price schedule. Operative canon, frozen HP engines,
historical input/output digests, reports and runtime state are preserved.

## Attack policies

Optional `parameters.attack_roll_policy` is `legacy` or `natural_1_20`. Omission
retains historical training-1 arithmetic. The new policy makes natural 1 a miss
and natural 20 a hit/threat, even when ordinary totals would imply otherwise.
Confirm independently against the exact original attack bonus and `10+evasion`,
including declared `temporary_modifiers` and temporary Sleep penalties. Natural
1 fails confirmation and natural 20 confirms. Failed confirmation deals normal
damage. Criticals still double final post-armor damage; armor can reduce it to zero.

For H = hit probability with overrides, `0.05 <= H <= 0.95`, critical probability
per attempt is `H/20`, and expected damage is `normal_post_armor * (H+H/20)`.
At otherwise impossible defense H=.05 and critical=.0025; at overwhelming attack
H=.95 and critical=.0475. The same policy drives sampled rolls and analytics.
Attack-only natural rules do not alter Technique or ordinary nonattack contests.

## HP policies

Optional `parameters.hp_training` declares both `cap` and `benefit`:

```json
{
  "cap": {"kind": "percent_untrained", "percent": 50},
  "benefit": {"kind": "linear_level", "per_level": 0.5}
}
```

`cap.kind: uncapped` omits `percent`; `benefit.kind: static` omits `per_level`.
Static benefit uses the existing HP schedule's `unit`. Linear benefit is
`unit + per_level*(level-1)` per rank. These are configurable experimental
families, not adopted formulas. Arbitrary nonnegative percentages, including
50/100/150/37.5, are supported within documented technical transport bounds.

Let U = `max(1,floor(50+4*effective_END))`. The maximum purchased-HP allowance is
`floor(U*percent/100)`, excluding Shimmer and all purchased HP. Apply the allowance
to the exact trained benefit before the existing final ordinary-HP floor.
Hero reserve still equals final ordinary maximum HP; it does not increase the cap.
Omitting `hp_training` preserves the old uncapped, static calculation exactly.

Every paid rank must increase rounded ordinary HP. Zero-benefit ranks reject
before queueing; the generator stops buying them. A last rank that crosses the
allowance is allowed at its full TP price and reported explicitly, including
the partially effective rank, nominal/effective HP, every rank's effective gain,
the cap allowance and a warning. Users can inspect or choose a different purchase.
No refund, fractional price or silently wasted TP is inferred.

Prices and benefits are independent: all existing per-statistic price ladders,
cost multipliers and static units remain available. Accuracy/evasion still grant
+1 each rank with multiplier 1. Revised accuracy prices use the existing independent
`training_schedule.accuracy.price_ladder` interface, separately from evasion.

## Candidate configuration

`training_generation.candidate_parameters()` and the three small examples retain:

| Candidate | Value or interface |
|---|---|
| Physical attribute damage coefficient | 0.3 |
| Physical WR multiplier | 1.4, separate from the stored weapon rating |
| Physical damage per rank | +24 |
| Static HP per rank | +40 |
| HP first-eight-rank discount | Ranks 1–4: 1 TP each; 5–8: 2 each |
| Revised physical accuracy prices | Four-rank bands: 2/5/10/17/26/37/50 TP each |
| Evasion | Approved Upgrade 3.1 ladder; +1 each rank |

The retained prices were recovered from the preceding November 23 balance discussion:
HP discount was candidate C; the revised accuracy table was a proposed experiment.
The present mission authorizes retaining them as configurable **candidates**, not
final canon. Accuracy continues explicitly as `2+b*(b+2)` for four-rank band b,
with b=0 at rank 1 (65/82/... after the listed bands); this extrapolation is a
labeled test formula. HP resumes the original rank-9 ladder after rank 8.
Magical accuracy retains its separate historical ladder unless explicitly changed.
Both presets can be replaced through independent ladders without source edits.
AP remains based on the frozen original construction rating, unaffected by the
new runtime WR multiplier. Catalogue values are not rewritten.

## Reusable generated builds through ChatGPT

Provide **either** ordinary `matchups` **or** `build_generation` in configuration.
The latter has `version: 1` and 1–16 matchup declarations. Each declaration supplies:

- `name`, `level`, `population`, `intentional_counter`, `limit`.
- `left` and `right`: each supplies `specializations`, `primary_share`,
  `support_fraction`, all five `attribute_weights`, `equipment_profile`.

`population` is `hero_vs_nonhero`, `nonhero_vs_nonhero`, or `hero_vs_hero`.
Hero/ordinary puts the Hero on the left. `limit` bounds rounds (duels) or attempts
(attack studies). Mirrored duels require even trials; existing work ceilings apply.

Each build selects one specialty from accuracy/damage/evasion/health/armor, two
distinct specialties, or generalist alone. All six pairings of accuracy/damage/
evasion/health are supported. `primary_share` is the first specialty's proportion
of specialty investment; `support_fraction` allocates compensatory TP (normally .2).
Zero support is allowed for explicit controls. Generalists target equal spending
on accuracy, damage, HP and evasion. Weighted largest-remainder allocation spends
legal whole attribute points. Hero SP/TP and explicit equal-budget non-Hero
advancement are separately validated, without asserting a general mortal leveling law.

With compensatory investment enabled, offensive specialists target the generalist's
accuracy; defensive specialists target half its purchased accuracy (at least one
rank) and at least half generalist post-armor damage against the reference armor.
These safeguards can exceed requested support shares. Remaining purchases target
weighted TP cost shares; discrete prices, caps and scarce low-level budgets can
prevent exact ratios or safeguards. Actual allocation and warnings are exported.
The fixtures are declared policies, not automatic restrictions on game characters.

Python API: `build_spec`, `generate_fighter`, `generate_matchups`, `diagnostic_batches`
in `combat_lab/training_generation.py`. `diagnostic_batches` returns bounded,
interface-ready requests, defaulting to 252 matchups across seven levels, three
populations, six basic builds and six hybrids. Change ratios, levels, populations,
weights and prices without adding experiment names or rewriting source.

All generated gear is an explicit diagnostic fixture; it is not a converted catalogue
or item-wealth simulation. STR-only blunt weapons are used to isolate TP allocation;
hand, requirements and combined Weight are checked. Existing anchors are retained
at L10/50/100; the additional anchors are explicit experimental equipment values:

| Level | WR | Light AR/Weight | Medium AR/Weight | Heavy AR/Weight |
|---|---:|---:|---:|---:|
| 1 | 4 | 2/1 | 4/2 | 6/3 |
| 5 | 8 | 6/3 | 12/6 | 20/12 |
| 10 | 12 | 10/6 | 20/12 | 35/22 |
| 25 | 26 | 22/12 | 40/22 | 60/34 |
| 50 | 45 | 40/20 | 75/35 | 110/55 |
| 75 | 61 | 53/28 | 95/45 | 140/70 |
| 100 | 77 | 65/35 | 115/55 | 165/85 |

Other levels require explicit ordinary matchups; there is no hidden interpolation.
Arbitrary custom weights that cannot carry selected equipment reject as illegal.
Racial conversion, wealth, named Crafts and spatial tactics remain separate work.

## Diagnostic output

Existing experiment results expose matchup win rates, per-build/population aggregate
performance, analytic hit/confirmed-critical probabilities, post-armor damage,
expected damage per attempt, ordinary/critical one-shot potential, round duration,
and successful-hit endpoint distributions. The 3.2 feature paths additionally expose:

- `diagnostic_version: flexible-specialization-1` and flexible balance preferences.
- `combatants[].investment`, attributes, actual TP shares, partial HP-rank diagnostics.
- Remaining ordinary HP/reserve distributions and final Guard state counts.
- Expected and realized confirmed-critical probability per attempt.
- `analytic[].static_normal_hits_to_defeat`, including dormant Break and reserve loss.
- `offensive_route_diagnostics`: zero normal damage routes and initial expected
  damage insufficient for one ordinary HP pool within the limit. These are warnings,
  not proofs that every tactic/status route fails; no chip-damage guarantee exists.
- `build_generation_diagnostics`: requested/actual investments, damage relative to
  the comparable generalist and unmet support/ratio warnings. Expanded legal inputs
  remain available under `resolved_configuration.matchups`.

Full original input, expanded configuration, sampler, seed, source identities,
manifest and deterministic simulation hash accompany the result. New keys are
conditional on new features; frozen old inputs keep their exact output digests.
`experiment_status` includes **worker-produced** version, source hash/commit and
capabilities while a 3.2 worker heartbeat is fresh. This is independent of the
version of the MCP adapter or an installed source import.

## Approved assessment philosophy

No rigid counter cycle is required. All specialties need practical value and
meaningful strengths/weaknesses; none should be universally inferior.

| Specialization | Preferred comparable-opponent average duel win rate |
|---|---|
| Damage | 45–55% |
| Evasion | 45–55% |
| Health | 40–55% |
| Accuracy | 35–50% |
| Generalist | 45–55% |

These are preferences, not acceptance gates. Accuracy can be weakest standalone
while valuable in support, preferred over broadly inferior damage. Intentional
counters may approach 90%, with meaningful available counterplay. Hero/ordinary
is the primary environment and Heroes retain substantial intrinsic advantage;
the table is not a Hero-versus-ordinary parity target. Keep ordinary/ordinary and
Hero/Hero diagnostics without optimizing primarily for rare PvP.

Damage builds with modest durability should normally survive one comparable
ordinary generalist hit. STR plus dedicated TP can produce exceptional burst;
STR alone should not routinely one-shot trained peers. Health builds aim for
roughly half comparable generalist post-armor damage plus superior survival.
These are test goals, not assertions that this infrastructure has achieved them.

## Verification, publication and deployment

Run full Windows unit tests, `scripts/validate_examples.py --smoke`,
`scripts/validate_hp_d20.py`, and `scripts/verify_training_exports.py`.
The protected worker script repeats old and all three new seed-42 examples,
checks worker-produced source/version, persistence, cancellation and legacy hashes.
On Linux, arithmetic/schema/regression tests can run; genuine Windows launcher,
PowerShell and protected worker checks require Windows or the Windows CI job.

After reviewed publication to main, use the existing guarded script on the existing
Windows installation: `scripts/deploy_training_1.ps1 -ExpectedMainCommit <main-sha>`.
It validates before restarting, preserves source branches/history and private state,
rejects dirty/divergent/moved main or active jobs, and compares fresh worker-produced
source/version with installed source. Existing pacing, single worker, memory limits,
launcher, tunnel and credentials remain intact. No new remote command endpoint exists.

Refresh discovery on the existing Combat Lab plugin. Submit each
`examples/training-3.2-{attack,duel,generated}.json` twice with fresh UUIDs. Confirm
engine 0.11.0, capability flexible-specialization-1, matching source hash/commit,
expanded features and equal per-example simulation digests. A CI pass or publication
is not a Windows-PC deployment or a connected ChatGPT verification.
