# Three-flame Pyromancy: experimental flame-1

**Deployment update - November 20, 2026:** The author approved this upgrade as
the new default. Source is live on main. The existing launcher was stopped and
started, its worker advertises flame-1 with a fresh heartbeat, and its tunnel
reports ready. All 28 saved production experiments remain, with no queued or
running experiments. Verification was read-only; no new simulation or tests
were run for deployment at the author's request. Gameplay candidates below
remain explicitly experimental.

This extension changes attack form, never ordinary spell Power, accuracy,
nominal 1 MP price, channel budget, medium aliquot or legal action count.
It requires schema 2 and a **flame-1** worker (engine 0.6.0). Older inputs
without this extension keep their previous rulesets and digests. Exact-zero
typed-SR MR weight also requires this worker; old positive weights remain valid.

| Mode | Armor MR bypass candidate | Ordinary eligible Fire magnitude | Refresh |
|---|---:|---:|---|
| Ordinary Fire | 0% | 100% | Existing behavior |
| Blue Flame | 25% | 50% | Existing three-turn refresh, cadence retained |
| White Flame | 50% | 0% | None; existing Fire keeps ticking/expiring |

Only Blue Flame's **half Burning buildup** is approved gameplay canon. The
penetration numbers, White Flame, typed-SR equations and AI forecast are
explicit experiments. See [retrieved canon hashes](flame-canon-manifest.json).
No Mystaria Codex file is changed by this upgrade.

## Configuration

Add `pyromancy` to each participating Pyromancy combatant:

```json
{
  "version": 1,
  "strategy": "adaptive_flame",
  "mr_scope": "armor_only_test",
  "evaluation": "expected_injury_discounted_burning_test",
  "knowledge": "public_effective_sheet_test",
  "blue_mr_bypass": 0.25,
  "white_mr_bypass": 0.50,
  "blue_burning_multiplier": 0.50,
  "white_burning_multiplier": 0
}
```

`strategy` also accepts `ordinary_fire`, `blue_flame` and `white_flame`.
Bypass and the experimental Blue multiplier accept finite numbers in [0,1].
White's multiplier must be zero. Ordinary's bypass/magnitude remain fixed.
Other MR source scopes, unknown fields, non-Pyromancy users and schema 1
flame fields are rejected. Schema 1 still accepts exact-zero SR as a separate
declared numerical experiment on a flame-1 worker.

The existing independent `magic.typed_sr` object accepts MR weight **0 through
10**, including both existing named experimental equations. END squared and
all named elemental/material multipliers remain. A zero MR contribution is
not permission to remove an independent named Fire resistance.

Targeting-v1 composes with flame-1. Declare genuinely visible, accessible,
in-range `fire` trajectories and the real local armor-MR fixture. Never infer
gaps from a material name. Broad spells cannot choose these gaps.

## Penetration and contact order

1. Use the existing casting and implement selection; enforce real MP, medium,
   nominal channel and one-offense limits.
2. Choose flame and any legal target using current public state.
3. Resolve ordinary accuracy and its precision category penalty once.
4. Apply prepared defenses and eligible shields using their existing Power
   subtraction. Flame penetration never reduces a shield or ward.
5. Determine the location's armor-MR share, preserving independent MR and the
   existing Water-erosion ratio/rounding. Multiply that armor share by
   `(1-bypass)`, add independent MR, then evaluate **END² + effective MR²**.
   Do not halve final Defense Power or apply physical AR penetration.
6. Resolve normal magical injury. Blue/White never receive physical Power
   Attack, physical Piercing classification, Shatter or physical head bonuses.
7. On eligible residual contact, deliver ordinary/half/zero Fire magnitude.
   Penetration does not change residual Power, typed SR or status delivery.
   Positive delivery refreshes normally; White does not call Fire application.
8. Retain existing reactions, three-target-turn expiry and Burning cadence.

Armor coverage is applied before bypass. Under whole-body targeting policy,
the whole armor MR remains the starting protection. Shattered ceramic armor
has no armor share to penetrate; independent MR remains. Persistent MR is
never modified by choosing a flame.

## Tactical selection

Adaptive mode jointly enumerates all three modes and permitted targets. It
enumerates the existing twenty-face accuracy distribution without drawing RNG.
Prepared Ward and compatible Seizure expectations and legitimate anti-magic
shield absorption are included. It maximizes current expected direct injury
plus marginal predicted Burning injury over three target turns. Forecasts use
current END/SR, current raw/derived Fire, Air amplification, remaining lifetime
and cadence, cap injury at the opponent's remaining stages, and include small
bounded pressure/accumulation utility. Equal scores prefer Ordinary, then Blue,
then White, with the ordinary surface before locations in declared order.

Delayed Burning stages receive a **0.5-per-target-turn discount** (0.5, 0.25,
0.125). This explicit greedy time preference values an immediate injury above
an otherwise identical possible later injury; it does not estimate actual
survival probabilities or change real Burning damage/timing.

This is a deterministic greedy public-sheet test heuristic. It does not infer
hidden stats, inspect future outcomes, solve future retaliation, or forecast
future attacks. Current SR is held fixed during its three-turn forecast;
actual wounds and subsequent stat changes still use the real engine. MP and
medium are checked by ordinary casting legality; modes have identical costs,
so their relative costs do not require an invented utility discount.

Fixed Ordinary preserves the previous targeting heuristic and combat behavior.
Fixed Blue/White use the same declared flame forecast for target selection.
The actor's existing movement, defense, conservation and weapon-fallback
strategy remains independent. The test fixtures use ordinary aggressive basic
spells without fallback, preserving the warrior's ordinary offensive strategy.

## Diagnostics

Results add `combatants[].flames`, including attempts, selection fraction,
residual-contact hits/hit rate, direct injury stages, delivered magnitude and
sum of the armor-MR ratings bypassed across attempts. The latter is an
exposure diagnostic, not guaranteed prevented injury and not persistent MR loss.
`burning_wounds` records actual later Fire-caused stages separately. Later ticks
belong to a shared pool; no artificial causal allocation among contributing
flame colors is asserted. Existing per-location targeting, aggregate wounds,
Burning transitions/turns, resources, duration, outcomes and cluster intervals
remain. Bounded traces add `flame_choice`; ordinary `cast` retains `mode: fire`
as its elemental-delivery classification.

## Reproduce and deploy

```powershell
python -m unittest discover -s tests -q
python scripts/build_flame_examples.py
python scripts/validate_examples.py --smoke
python scripts/validate_flames.py --primary-trials 5000 --secondary-trials 1000
```

The final command uses the existing stdio MCP adapter and one disposable
protected worker, without credentials, tunnel, original database or live queue.
It records raw machine-readable results in ignored `validation-output/flame-1`
and checks smoke reproduction, old digests, retry, cancellation and persistence.
It is developer execution, **not connected production deployment**.

The compact published example is `examples/flame-1/smoke.json`. The builder
writes the full reproducible experiment matrix to ignored
`validation-output/flame-fixtures`; use `--published-example` only when updating
the curated example. Full inputs also travel with each raw result. This keeps
large repetitive generated suites out of source review.

For deployment, first let live jobs finish and review the focused engine PR.
Use the existing installation/launcher to select the reviewed source, then
**Stop Mystaria Combat Lab**, **Mystaria Combat Lab**, and refresh/reconnect
the existing plugin. Do not create another installation or tunnel. Verify a
connected flame-1 submission and retrieve its engine version/ruleset before
claiming deployment. The development command never restarts live services.

The balance suite uses seed 42 and common event-addressed rolls with side
swaps. Five thousand encounters mean 2,500 independent seed clusters, not 5,000
independent observations. Confidence intervals are conservative per-comparison
95% Hoeffding bounds; they are not multiplicity-adjusted discovery guarantees.
Level/Quality and allocated points are controlled, but race, SP, wealth,
complete build legality and equipment pricing are not verified parity.
