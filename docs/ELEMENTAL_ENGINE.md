# Elemental engine 0.4.0 — conditional schema 2

Schema 2 is an explicit opt-in on the existing four magic experiment names and
four MCP tools. Schema 1 retains its physical/magic rulesets and outputs. No
Codex change or numerical balance approval is made by this release.

The pinned canon is `MyStalker/mystaria-codex` main commit
`895b1729da172c7f60065f908a9b955e68c4846c`; file blobs are recorded in
[the manifest](elemental-canon-manifest.json). The current author instructions
resolve Ice/Lightning/Air specifics superseded in older passages. Always retrieve
new main before subsequent rules work rather than treating this pin as current.

## Supported approved mechanics

| Effect | Supported behavior |
|---|---|
| Accumulation | Eight independent finite pools; three target turns; valid same-element delivery adds and refreshes; source attribution, transitions and expiry |
| Fire | >=0.5 SR: one PP; >1 SR: one stage every second Burning turn; >=4 SR: two stages/turn. Refresh retains cadence; injuries use normal Guard stages |
| Ice | >=0.5 SR PP; >=1 SR SPD -15% and half movement; >=4 Frozen; >=12 Entombed; effective STR squared struggle; no ordinary Frozen actions or self-escape while Entombed |
| Wakecraft | Physical Water + erosion; physical Ice Stab + Ice; zero-direct-damage energy Freeze + double eligible magnitude and all stored Water converted once |
| Shatter | Qualify injury at ordinary incoming Power through the existing defenses; double incoming Power before ward/shield/armor injury resolution; clear Ice. Energy cannot trigger it |
| Cleanse | Wakecrafter self-only, exactly 1 MP and one available action; finite medium and channel restrictions; ordinary attack-equivalent buildup reduction; no damage |
| Water | >=1 SR reduces MR 15%; >=4 SR 30% total; no PP; AR unaffected; minimum MR zero |
| Lightning | Inert Static; attacker choice to discharge; <1 SR no effect; >=1 consumes pool and gives three-turn Shocked (-1 action); >=4 adds one-turn Stunned + Trapped |
| Air | >=0.5 SR contributes half Air to other existing pools; >1 SR doubles their effects with a nonrecursive view; >=4 consumes all magnitude in a four-Power explosion under declared conversion policies |
| Hex | Personal MP and each represented item Leywell drained separately; injury when personal MP exhausted; intense Hex ends ongoing effects and increases drain; permanent installations and sheet bonuses survive |
| Acid | Reduces physical AR, never below zero; does not reduce END; subsequent physical defense uses the reduced AR |
| Toxic | Independent tracking/resistance/expiry, real biological medium. No biological damage or Hex resource effect is inferred |
| Elemental weapons | Slots 1-6: Mixed 430/1350/3800/5800/8100/15000; Full twice Mixed; finite Leywell/medium; no automatic weapon-Power buildup or additional attack |
| Sharpness | Simulation-only completed physical Power multiplier 1 + 0.05 x slots, applied once after other completed bonuses; no purchasable enchantment ID |
| Materials | Existing Boughsteel/Adamantite/Glassweave/Nullporcelain armor and shields; ceramic armor breakage. Hearthiron QV AR 30/60/100 and Fire x3 resistance / Ice x1.5 vulnerability, with explicit handling/MR fixtures |

This is still the original open, collinear duel arena. It does not add AoE,
terrain, weather simulation, environmental ignition attacks, biological anatomy,
new Craft skills or enchantments outside represented equipment.

## Mandatory experimental procedures

All schema-1 `magic` and combat assumptions remain mandatory. In particular the
spell Power, damage/accuracy, typed SR, movement, ward, medium-unit conversion and
weapon-form injury laws remain test policies. Base SR remains effective END
squared; `(END + weight*MR)^2 * R` and `(END^2 + weight*MR^2)*R` are alternate
experimental typed-SR equations, never approved formulae.

Each schema-2 matchup also requires `elemental_policies`. The executable strict
schema is [elemental_schema.py](../combat_lab/elemental_schema.py); examples
spell out every choice, without an implicit default at submission.

| Policy group | Declared interpretation and alternatives |
|---|---|
| Event order | `physical_injury_then_delivery_then_conversion_then_reactions_test` |
| Physical Wake forms | `water_blunt_ice_piercing_test`; damage-form choice is a fixture, not newly approved spell canon |
| Shield status contact | `residual_body_contact_test` treats actual positive shield overflow as eligible body contact; `unresolved_breakthrough` halts instead. Fully absorbed/missed/parried attacks never deliver |
| Resistance feedback | Water snapshots un-eroded SR for its active pool; Air uses un-eroded MR for its amplification trigger; other elements use current eroded MR. This prevents Water/Air circular recalculation |
| Water rounding/conversion | Fractional MR or floor remaining MR; restore MR at three-turn expiry under the existing magic policy; `clear_water_restore_mr_immediately_test` on conversion |
| Ice rounding/actions | Floor or ceil half tiles; `held_implement_casts_test` allows existing casting without granting an ordinary action; struggle costs one action once/turn or two actions; explicit unresolved alternatives |
| Entombed | Ordinary three-turn expiry is a test choice, or halt at pending expiry. Shatter defaults to Frozen only; `include_entombed_test` is a separate experimental choice |
| Cleanse | Selected pool or all pools, each receiving the ordinary attack amount. Recompute conditions or refuse already-active substantial conditions; separately opt into clearing discharged Lightning. Pre-defense ordinary offense magnitude; one Level-I aliquot |
| Lightning | Add contact before discharge; retain or consume ineffective discharge; stun counts within three Shocked turns or three follow stun; no refresh or refresh Shocked without extending a live stun |
| Lightning timing/Trapped | Next available own action is removed in this instant-action engine. True in-progress/reaction interruption is unresolved. Trapped uses Certain attack baseline while retaining shield/parry routing under an explicit test policy |
| Air | Add-then-double or double-then-add; react after delivery or end target turn; sum raw or derived magnitude x4, or halt unresolved; injury uses END squared + MR squared snapshotted before clearing, not four injury stages |
| Hex | Explicit onset, normal/intense personal and per-Leywell drain, dry injury stages/cadence and order. Quantities can instead be `unresolved`. Intense transition/reapplication ends currently active represented effects; it does not continuously forbid new activations |
| Acid | Declared fractions of intact AR at >1 and >=4 SR; restore on expiry or retain peak loss. `unresolved` stops at the first substantive effect |
| Fire interventions | No automatic extinguishing from an offensive Water hit, or an explicit experimental Water-magnitude subtraction. Cleanse and explicit board interventions can clear Fire |
| Hearthiron | Apply x3 Fire and /1.5 Ice to typed SR as a declared placement test; QI-IV and missing physical tables are rejected |
| Toxic | `tracking_only`; no invented poison outcomes |
| Enchantment conservation | Existing scheduled activation or explicit `conserve_visible_state_test` with a conserving strategy; no activation when medium is exhausted |

Hex fixture values (1/2 MP, one injury every two dry ticks) and Acid (15%/30%)
in examples are deliberately **unapproved test inputs**. Their familiarity must
not be mistaken for numerical approval. Neither 70% spell magnitude nor any other
coefficient is selected as balanced.

## Deterministic event pipeline

1. Declare an action and strategy from visible state, reserve/pay legal actions,
   nominal channel, actual MP and genuine medium. Never inspect a future roll.
2. Compute ordinary completed attack Power. Apply Sharpness once for a physical
   benchmark weapon. Resolve actual accuracy route using the existing sampler.
3. If physically hitting Frozen, preview the ordinary ward/shield/body injury
   without spending resources or changing armor. Only an injuring preview permits
   Shatter to double incoming Power. Then resolve actual defenses once.
4. Resolve physical or energy injury. Pure Freeze has no direct injury path.
5. Deliver the eligible elemental packet once. Different raw pools remain
   separate; refresh never creates a second attack or resets Burning cadence.
6. Freeze converts all raw Water to Ice with attribution and restores Water-eroded
   MR under the named policy. Air contributions are derived views, never new raw
   packets. Lightning consumes only its own pool on successful discharge.
7. Recalculate transitions; intense Hex ends existing applicable ongoing effects.
   Air detonation snapshots defense, atomically clears all pools/elemental action
   conditions, and resolves one bounded injury attack. It cannot recurse.
8. At target turn end, count active severity turns, MR/AR changes and derived Air
   contribution; apply Fire cadence and declared Hex drain; process end-turn Air
   when selected. Decrement pool and discharge clocks. Track clears and expiry.

Physical injury precedes delivery, so a wound can alter effective END used for
a newly delivered pool. This ordering is an experimental procedure, not a hidden
canon decision. Water's active threshold snapshot survives refresh and is reset
only after the pool clears. MR never recursively erodes its own denominator.

## Configuration and strategies

Use existing magic experiment names with `configuration.schema_version: 2`.
Every combatant adds `elemental` with these required fields:

| Field | Values |
|---|---|
| `personal_mp` | Actual noncaster initial MP; 0 for casters (their MP remains exclusively in `caster.initial_mp`) |
| `wake_tactic` | `water_only`, `ice_only`, `freeze_only`, `water_to_freeze`, `shatter`, `mixed` |
| `cleanse` | Boolean; only a Wakecrafter may enable |
| `strategy` | `baseline`, `adaptive`, `conserving` |
| `lightning_mode` | `build`, `discharge`, `at_one`, `at_four`; choice uses visible stored magnitude and known packet Power |
| `sharpness_slots` | 0-6; incompatible with a deliberately replaced powered weapon effect; capacity must be explicitly available |

Typed resistance fixtures name all eight elements. `elemental_edge` weapon
effects include element, slots/mode, finite Leywell tier/MP/cost and compatible
`medium_kind`/`medium_units`. Ordinary weapons do not acquire elemental magnitude
from their physical Power. Offhand combinations require actual legal dual wielding
and the existing Double Strike; Air does not grant a third hit.

Adaptive Wakecraft builds Water before converting, seeks Freeze and legal
physical Shatter, and evaluates Cleanse against visible injury/action/resource
danger. Baseline Cleanse uses the largest relative buildup. Adaptive casters
can select an injuring backup when visible resistance defeats accumulated
status; Pyromancy's status strategy avoids needless Engulfed refreshes.
Spellblade and conserving MP fallback remain available. Switching to a sheathed
weapon costs one action and stows implements; no automatic switch back is granted.
Conserving elemental warriors can gate activation on reach/current condition.
These are deterministic heuristics, not optimally solved combat policies.

Optional matchup `control` names another unique matchup in the same submission.
Paired deltas use that requested control, with common event-addressed samples and
side swaps. Without `control`, compare to the first matchup. Primary 95% bounds
are Hoeffding intervals on independent seed-cluster means; outcome intervals
include draws/timeouts/unresolved. They are conservative and per-comparison.

## Examples and diagnostics

`elemental-smoke.json` supplies the eight required diagnostic encounters.
The six Wake tactics each have an opponent sweep (unenchanted, Sharpness and all
eight tracked elemental families). `elemental-pyromancer.json` is the control
discipline sweep. Additional files compare 60/70/80%, defensive materials,
Cleanse, shields, resistance, tactics, and illustrative low-to-high progression.
All start at five tiles. Progression examples audit allocated attribute points;
race, complete SP/wealth/equipment costs remain **unverified**. Do not infer
equal-development parity from equal level, Quality or a fixture label.

Outputs retain wins/losses/draws/timeout/unresolved, cluster 95% intervals, paired
deltas, mean/median/histogram duration, inflicted and received wounds, armor/shield
outcomes, remaining resources, MP versus Leywell depletion, raw magnitude peaks,
applications/transitions/active turns, conversion, Shatter Power and raw injury
gain, Cleanse removed buildup, Lightning outcomes, Air amplification/explosion,
Hex drains and AR/MR losses. Bounded traces show actual order and source labels;
truncation is explicit. Quantitative resource diagnostics are descriptive means,
not additional unsupported significance claims.

## Verification and deployment

Run these on Windows in a disposable validation context:

```powershell
python -m unittest discover -s tests -q
python scripts/validate_examples.py --smoke
python scripts/validate_elemental.py
python scripts/validate_magic.py --trials 100 --output validation-output/legacy-check.json
```

The elemental harness uses the real stdio MCP adapter and independent protected
worker with temporary data, no tunnel or user records. It verifies repeat digest,
idempotency, retained results after adapter restart and cancellation with no
partial result. [ELEMENTAL_VALIDATION.json](ELEMENTAL_VALIDATION.json) records the
actual diagnostics and explicitly states that this is not the connected live
ChatGPT tunnel. Historical schema-1 and original seed-42 digests are preserved.

The live worker must advertise `elemental-2`. Schema 2 is rejected on `magic-1`;
new workers continue to accept schema 1. Let wanted active jobs finish. Use the
existing **Stop Mystaria Combat Lab**, then **Mystaria Combat Lab**, wait for
ready and refresh/reconnect the existing plugin. No second worker/tunnel/plugin
should be created for deployment. No service is automatically stopped by this
upgrade. Completed records, local launcher, credentials and resource limits stay
in their existing locations. Live connected smoke tests require that restart.

## Remaining boundaries

No definitive 50% balance conclusion is supported until spell damage/accuracy,
typed SR, medium conversions and genuine development budgets are approved or
verified. True reaction interruption, full spell takeover, spatial AoE/splash,
conductive composite materials, unmodeled armor/item Leywells, installed armor
enchantments, unapproved Toxic outcomes and QI-IV Hearthiron remain unsupported.
Unresolved policies return an explicit unresolved encounter when encountered;
other interpretations must remain visibly experimental in every result.
