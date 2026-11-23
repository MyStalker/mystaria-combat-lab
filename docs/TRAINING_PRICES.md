# Upgrade 3.1: independent training prices

Engine 0.10.1, worker capability `training-prices-1`; existing schema 3 / `training-1`, existing four ChatGPT tools.
The approved evasion experiment changes purchased prices only. Every evasion
rank grants +1. Attribute accuracy/evasion, other engines, historical examples,
reports and simulation digests retain their existing behavior.

Each statistic under `parameters.training_schedule` accepts `cost_multiplier`,
`unit`, and an optional `price_ladder`. Omitting the ladder preserves the exact
original four-rank schedule: `2 + b*(b+3)/2`, `b=floor((rank-1)/4)`.
Existing total-cost ceiling after applying the multiplier remains unchanged.
Accuracy, magical accuracy and evasion retain multiplier 1 and unit 1; all
statistics can select their own independent price ladder. Custom numerical
prices for other statistics are experimental inputs, not approved canon.

A ladder has 1–32 inclusive, contiguous `bands` starting at rank 1, each with
`first_rank`, `last_rank`, `tp_per_rank`, followed by a required `continuation`.
Prices must be positive and nondecreasing across bands and continuation.
Supported continuation formulas begin immediately after the final explicit band:

| Kind | Fields | Cost beyond explicit bands |
|---|---|---|
| `original_ladder` | `source_start_rank`, `source_ranks_per_rank` | Sum that many successive original ranks, advancing through the original ladder for each purchased rank |
| `quadratic_bands` | `ranks_per_band`, `initial_cost`, `linear`, `quadratic` | At continuation band b starting from 0: `initial_cost + linear*b + quadratic*b*(b-1)/2` |

Costs use bounded closed-form arithmetic, with no loop proportional to a
user-supplied rank. Transport bounds are technical limits, not game rank caps.
Workers predating `training-prices-1` reject custom ladders before queueing.
The complete supplied schedules and resolved TP ledgers appear in each result.

## Approved evasion preset

| Purchased ranks | TP per +1 evasion |
|---|---:|
| 1–4 | 2 |
| 5–6 | 8 |
| 7–8 | 14 |
| 9–10 | 22 |
| 11–12 | 32 |
| 13–14 | 44 |
| 15–16 | 58 |
| 17–18 | 74 |

For purchased rank r > 4, price is `original(2*r-5)+original(2*r-4)`.
Thus ranks 19–20 cost 92 each, ranks 21–22 cost 112 each, indefinitely.
This preserves the former two-rank price per evasion increment after rank 4
while granting a useful +1 at every purchase. The explicit table continues with
`{"kind":"original_ladder","source_start_rank":33,"source_ranks_per_rank":2}`.

Python builders select `parameters(prices='evasion_3_1')`; default `parameters()`
keeps legacy prices. ChatGPT supplies the explicit `price_ladder` shown in the
small [duel](../examples/training-3.1-duel.json) and
[attack study](../examples/training-3.1-attack.json). No new tool name is needed.

## Standing diagnostic method

Routine specialists aim for approximately 80% specialty / 20% weakness TP.
Discrete prices can move those shares. Offensive builds target at least the
same-level, same-resource generalist's accuracy, exceeding 20% support when
needed. Defensive specialists buy damage training and target at least half the
generalist's purchased accuracy ranks, preserving most TP for their specialty.
This offensive floor is an explicit diagnostic policy, not a new approved combat
rule. Weakness spending covers accuracy, damage, HP and evasion outside
the specialty. Remaining TP too small for the next specialty rank can fund
support; every purchase remains budget-checked. These are diagnostic fixture
policies, not character-building restrictions or a claim of achieved balance.

`fighter()` defaults to the rounded `specialist` policy; the old `extreme` argument
is an alias for that policy. `balanced` distributes across four core stats.
Explicit `attribute_only` fixtures and `historical_fighter()` remain available
for isolated controls and reproduction. Civilians and deliberately dysfunctional
pure specialists are excluded from the routine assessment roster.

Priority remains Hero/non-Hero, then non-Hero/non-Hero, then Hero/Hero. Heroes
are intentionally advantaged. Assess comparable builds against a declared pool,
preserve meaningful counterplay, and allow intentional counters near 90% wins.
Identify lawful routes to success for otherwise unavoidable defeats; the current
stationary engine does not model full spatial counterplay. Extensive balance
experiments are deferred to ChatGPT after deployment.

`scripts/training_diagnostics.py` writes future studies to
`docs/training-diagnostics-3.1`, preserving the prior report directory.
`scripts/verify_training_exports.py` checks the frozen historical source identity
and exact seeded output reproduction rather than relabeling old exports as new.

## Validation and deployment

Run the full unit suite, `scripts/validate_examples.py --smoke`,
`scripts/validate_hp_d20.py` and `scripts/verify_training_exports.py`.
The protected worker validation repeats old and new examples, checks the frozen
legacy seed-42 digest and preserves cancellation/resource protections.

Publish reviewed source/schema/tests/examples/docs together, then run the existing
guarded `scripts/deploy_training_1.ps1 -ExpectedMainCommit <exact-main-sha>`.
It now checks engine 0.10.1 and validates historical exports before restart.
It refuses local changes, divergence, moved main or active jobs. It preserves
existing branches, launcher, credentials, runtime history and resource limits.
Refresh the existing plugin's discovery; submit both Upgrade 3.1 seed-42 examples
twice with fresh UUIDs and compare digests, running version and source hash.
Publication, local worker deployment and connected verification are separate.
