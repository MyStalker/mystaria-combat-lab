# Warrior engine implementation inventory

## Isolated HP/d20 foundation — 0.8.0

The historical wound-engine inventory below is preserved. The separate HP
implementation lives in `hp_d20_rules.py`, `hp_d20_schema.py`,
`hp_d20_batch.py`, and `hp_d20_fixtures.py`.
It implements only linear ordinary HP, explicit melee profiles and requirements,
fixed per-mode AP, subtractive armor, post-mitigation critical damage, equipped
Weight, martial d20/rank caps, deterministic analytic studies and seeded
side-paired physical duels. See [full inventory/unsupported boundaries](HP_D20.md).
No old catalogue, resource, elemental, spatial or wound module was converted.

Canon was retrieved in the required order from the observed latest `main`, commit
`9c463417fca0c71f23554df568c2e332be762293`, on November 19, 2026.
The exact reference bytes and Git blob IDs are in `canon/manifest.json`.
These are provenance snapshots, not canon edits. No GitHub writes were made.

## Approved and implemented

| Mechanic | Implementation and scope | Owning reference |
|---|---|---|
| Naked d20 | Certain/Easy/Average/Hard/Very Hard/Impossible; 100/85/65/45/20/0%; latest pilot ratio cutoffs .20/.80/1.25/2.50/5.00 | 22, November 15 pilot |
| Combat Speed | SPD + DEX/4; armor mobility affects the combined result; wound/shortfall effects separate | 22, November 13 and November 8 |
| Action economy | Two actions, one offensive action; Full 2, Quick 1 and +1 category, Power 2 at final Power x1.25 and one self-PP | 22, November 15–16 |
| Double Strike | Full action, two independent rolls at 60% final Power per hand, one self-PP, no Guard while committed; Heavy shield forbidden | 22, November 13–15 |
| Physical Power | `(A * F)^2`; STR, DEX, Either, or Both=.65(STR+DEX); 31 approved primary F entries; material/workmanship applied once | 09, November 11–12; 25 catalogue |
| Workmanship | F 1/1.01/1.02/1.03/1.04; requirement factors 1/.95/.90/.85/.80; final requirements ceil once | 09, November 8 |
| Defense and impact | END² + covered AR² after penetration; strict >.75/>1.75/>3 base injury thresholds; no obsolete +10 | 22, damage/rebase/attack-form sections |
| Survivability | Ordinary three stages; Hero/Legend five, Wounded → Guard I → Guard II → Grave → Incapacitated; -5%/-10% effective attributes | 22, injury progression |
| Shields | Candidate A single-roll routing; shield contact before Parry; independent Rating²; remaining-capacity overflow only on break | 22 pilot; 29 profiles |
| Shield profiles | Light/Medium/Heavy QI–V Boughsteel, Trufula, Adamantite; Glassweave/Nullporcelain ceramic physical ratings and first-wound shatter | 29 |
| Shield handling | Material/quality/synergy STR, quality DEX, 75% eligibility, greatest relative gear shortfall once; no intrinsic shield SPD penalty | 29; 22 |
| Armor | QI Boughsteel Light25/Medium45; Full Heavy QI–V Boughsteel75/85/95/105/115, Adamantite90/105/120/140/170, Trufula60/70/80/90/100 | 09 approved working calibration |
| Penetration | Slashing0%, Blunt25%, Piercing50%, applied before AR is squared | 09 and 22, latest November 11–12; old specialized65% retired |
| Parry | Half1 action/+1, Full2/+2; same roll; prevention earns 1/2 PP; Half success cooldown; unused expiry; one strike only | 22 pilot |
| Dash | Half1/ceil(1.5M)/+25% Combat Speed; Full2/ceil(2M)/+50%, no initiative bonus | 22, November 16 |
| Reach | Short1; Medium1 or2 at +1; Long1–2; genuine control crossings, no free attack | 22, November 16 |
| Technique | 2STR+DEX used when an explicitly supplied experimental contest mapping exists | 22, November 16 |
| Progression arithmetic | +2 allocated base points per gained level; +1 all five at levels divisible by5; racial multipliers then supplied gear bonuses | 01, Shimmer progression/rebase |
| Enchantment effects | Independent modules: Berserker, Dash Edge, Mantis Blade, Burning Edge; Full doubles the eligible magical effect, not total physical Power | 36, latest Pass2; 09 |
| Fire magnitude | Slots1–6 Mixed430/1350/3800/5800/8100/15000, Full double; accumulation, three-turn refresh, .5SR PP, >SR every-second-round wound, >=4SR two wounds/round | 09/22/35 latest |
| Resources | Finite declared Leywell MP; five-turn powered window under explicit timing policy; no free refill, no inferred per-effect MP cost | 09/36 |

Shield ceramic multipliers are the newer Balanced B package, rather than older draft values.
The primary catalogue's approved F entries supersede older class/shape examples. Armor
AR ladders are approved working benchmarks, not a universal formula for other ensembles.

## Approved but requiring interpretation

The result provenance records these implementation interpretations. They are reviewable
policies, not additional canon approvals:

- Each duel is a collinear, unobstructed integer grid. Each tile is five feet. Combatants
  face their sole opponent; there are no automatic rear attacks or imaginary armor gaps.
- A prepared Parry commits to the first incoming melee attempt. It is consumed without
  selecting after seeing the roll. Natural misses and shield contacts yield no Parry PP.
  Earned PP expires at the end of the parrier's next own turn and refreshes by maximum.
- Initiative ties use the authorized DM coin option, seeded once. Paired side swaps reverse
  that tie decision. Initiative refresh after changing SPD is an explicit experiment policy.
- Only supported, unambiguous PP sources are generated: reckless self-PP, Parry and Fire.
  No automatic reach, offhand or adjacency PP is invented. General offhand Attack/Defense
  qualification/cancellation cannot yet be faithfully automated.
- Effective sheet attributes are supplied or derived from a supplied racial starting sheet.
  The engine does not validate SP purchases, race-specific abilities, wealth, or Soul Strain
  affordability. `hero` also represents a Legend's equivalent injury track/initiative priority;
  it does not grant any other Hero ability.

## Explicitly experimental configuration

Every duel result is labeled **CONDITIONAL EXPERIMENT**, including the complete input,
resolved sheet, assumptions, ruleset, sampler and canon commit. Nothing here approves rules.

| Required or conditional fixture | Why it is not an approved default |
|---|---|
| `form_injury: base_impact_test` | Applies the approved pre-form impact stages directly for a diagnostic. Final Slashing/Blunt/Piercing injury adjustment is unresolved. `unresolved` halts on relevant body contact instead. |
| `movement_tiles`, `movement_action_cost` | Ordinary movement baseline, SPD brackets and action cost are not finalized. Five tiles and zero-action ordinary movement are declared benchmark fixtures. |
| `initiative_refresh` | Mid-combat SPD refresh timing is open; choose fixed initial order or round-start re-evaluation. |
| `technique_cutoffs` | Numeric opposed-Technique category mapping and crossing-check expenditure/retries are open. The test checks at the crossing during the selected movement and stops on failure. Without cutoffs, a required crossing reports unresolved. |
| `fixture_speed_multiplier`, `fixture_str_requirement` | Full armor mobility/support formula not finalized; AR is never used to invent burden. Values are final ensemble fixtures. |
| `fixture_slot_capacity` and `fixture_mp_cost` | Slot economy remapping and specific enchantment mana colors/bands remain open. No Quality-to-slot or effect-to-MP formula is inferred. |
| `activation: start_turn_when_expired_test` | Reactivation/simultaneous activation timing remains open. This test schedule pays the declared MP and lasts five own turns. |
| `fire_tick: end_target_turn_test` | Fire's exact tick/expiry boundary is open. This policy counts target end-turns, preserving Burning cadence across refresh. |
| `weapon_handling: shortfall_only_test` | Optional override keeps an attack legal under the approved SPD shortfall penalty; generic lower weapon eligibility boundaries are unresolved. Default halts on any weapon shortfall. |
| `stat_enchantment` | Blank/Mixed bonuses and Soul Strain are declared fixtures already included in the sheet. Slot-based resource remapping is not invented or double-applied. |

There is no custom numerical Power or SR override disguised as canon. Experiments using
other proposed formulas need a separately versioned implementation and tests.

## Missing rules and unsupported mechanics

**Final canonical warrior-versus-warrior wound win rates remain blocked** by the final
damage-form injury adjustment. The explicit source boundary is 22, November8,
“IMPORTANT FORM INJURY BOUNDARY”: qualitative 5/5,3/5,1/5 are not numerical multipliers.
Neither the newer primary F approvals nor the pilot accuracy approval closes that gap.

Other intentionally unsupported features:

- Grapple initiation/escape costs, Technique mapping, failure-PP timing, retry limits;
  trips, shoves, disarms and throws. No free or surrogate maneuver is supplied.
- Ranged attacks, mounted charges, horde coverage, terrain, obstacles, diagonal grid
  metrics, simultaneous flanks, weak-point selection, headshots and special techniques.
- Dynamic ordinary offhand Attack/Defense roles and general multi-source PP cancellation.
- Dual-heavy handling; exotic hands/grips; non-primary weapon modes; improvised pommels.
- Unlisted armor profiles/quality extrapolation, general armor wear, repairs; special shield
  powers such as Bellcopper resonance, Thornspring, Hearthiron, Skyvein and Reprise Bronze.
  Ceramic shield physical shatter is implemented; magical interception is outside scope.
- Typed SR with MR/element resistance; Fire against special materials; elemental transfer
  through a breaking shield; environmental oil/conduction/cleansing timing and costs.
- Ice, Lightning discharge, Water MR erosion, Acid AR erosion, Air and Hex effects. Several
  approved directions exist, but their complete numerical/timing integrations remain open.
- Other weapon/shield enchantments including Concussive and Guardian; multiple powered
  effects per item; Leywell charging during combat; colors, replenishment and actual fuel
  volume. Mana Blade's elemental-only/hybrid strike is unresolved and not implemented.
- Automatic Blank/Mixed stat budgets, six-slot capacity/price/SP mapping, Soul Strain reserve
  costs or legality. Supplied effective sheets can represent those loadouts, explicitly.

The schema rejects unsupported configurations it can identify in advance. A required
missing procedure encountered during play produces an **unresolved** outcome with a reason,
never a win, draw, invisible fallback, or timeout. A round-limit timeout is reported separately.
