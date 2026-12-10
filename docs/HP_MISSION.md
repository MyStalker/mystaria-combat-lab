# Mission sequences - 4.3-M3

`hp-mission-1` runs an ordered list of mission steps over `hp-team-1`
encounters. A party fights, travels, sleeps and stops for service, and its
actual state carries from step to step. Nothing refills unless a declared step
applies an approved rule. This is the first 4.3-M3 slice: consecutive
encounters, travel, rest and a service stop. Exploration and travel hazards are
not modelled yet.

## Steps

| Step | What happens |
|---|---|
| `encounter` | One complete `hp-team-1` encounter built from the base scene plus this step's patch. The party starts with its carried state. The party must win; a loss, mutual disablement or round limit ends the mission. |
| `travel` | Miles on a `default_road`, `difficult` or `very_difficult` route, `outbound` or `return`. Daytime MP recovery accrues. |
| `rest` | One qualifying night of sleep and long rest, optionally with medical attention. |
| `service` | Refuel declared party hardware pools from the purchased fuel store, collect declared Hex Cells and apply declared field repairs. |

At most 16 steps, 1 to 4 encounters and 8 party members. Opponents are local to
their encounter: the same ID in two encounters is two different opponents.

## What carries

For every party member: ordinary HP, the Hero Shimmer reserve and Guard state,
every owned pool (personal MP, Codex, implant and field power, Hex Cells and
consumable stock), destroyed machines and the HP-related knockout count.

Positions, status buildup, conditions, magical Sleep, fields, barriers, Hardlight
forms and round clocks start fresh in each encounter, because steps are hours
apart. That reset is a labeled test policy. Party grenades and launchers are
rejected until their stock is carried as well.

Every encounter must contain the whole party on its team, with identical
construction, hardware, pools and stock (checked by digest), and no other body
on the party team. Encounter steps may change the map, positions and opponents.

## Canon applied

Approved by the author on December 10, 2026 in the project thread (not yet
recorded in the codex):

- **Travel pace:** 24 miles per day on a default road, half (12) under difficult
  conditions and a quarter (6) under very difficult conditions.
- **MP recovery:** 50% of the reservoir per day and 100% per night of sleep.
- **Field repair:** restores HP equal to the repairer's defensive spell casting
  Power.

From the codex at `6ffdb25` ([manifest](hp-mission-canon-manifest.json)):

- **Hero knockout** (Combat): the first HP-related knockout since a long rest
  lasts 1 hour, later ones 8 hours; natural awakening raises HP to at least
  ceil(10%) of maximum; a long rest resets the count; unconsciousness is not
  restorative sleep.
- **Sleep recovery** (Combat, HP prototype): Heroes recover 50% of maximum
  ordinary HP per qualifying sleep (100% with medical attention), ordinary
  characters 10% (20%); the Hero Shimmer reserve restores to full, and the
  approved override lets a qualifying sleep end a Break lockout early.
- **Drakyn** recover no MP through rest (Sorcery); the lab's `feeding_only`
  reservoirs never recover.
- **Refuelling:** balance for about one daily refuelling stop with legitimately
  purchased fuel stores; slow out-of-combat recharge causes no personal Hex burst
  (Orbcraft, Mana Economy).
- **Fuel cargo densities:** Beanstock juice 1,000, frozen Vital Essence 10,000
  and industrial Codex cargo 100,000 MP per tonne, used for the tonnage report.

## Research policies (not canon)

- Daytime MP accrues only during travel, prorated by the fraction of a travel day
  (12 miles on a default road recovers 25%), and returns each colour toward its
  share of the mission-start reservoir. Combat, waiting and service grant none.
  Party personal reservoirs must start full so "maximum MP" is unambiguous.
- A `rest` step is one qualifying night and long rest.
- A knocked-out Hero wakes naturally and the party waits (the hours are
  reported). A defeated non-Hero stays incapacitated for the rest of the mission
  because no recovery rule for them is approved.
- Defensive spell Power for field repair is the repairer's actual resolved
  magical profile Power, where that profile carries a utility spell permission.
  Applications per stop and the MP tariff per application are declared inputs;
  repair never changes maximum HP and never restores destroyed hardware.
- Refuelling fills declared pools toward their mission-start contents, limited
  by the store per colour; Hex collection empties declared cells.
- Party machines are carried unpowered while travelling.
- Success means every encounter won by the party team and every step completed.

## Interface and limits

Actions: `hp.mission.specification`, `.templates`, `.query` (`schedule`: travel
days, nights, repair Power, fuel tonnage and the party start state, zero trials),
`.prepare` and `.job.submit`. Four templates: `patrol`, `service_stop`,
`hard_road` and `forced_march`. Four schemas in `schemas/hp-mission-v1-*`, seven
complete requests in `examples/hp-mission-4.3/`.

The fixture party is `pilot` (Hero) with a remotely operated `mech`, and `scout`
(Hero), against one `raider`. The pilot carries a conditional innate utility
spell profile with Power 60 for field repair. Each control compares the mission
with a `no_recovery` case (rest and service steps removed) or, for
`forced_march`, the first encounter alone.

Each encounter step is prepared with the unchanged `hp-team-1` bounds (at most
50,000,000 conservative work each); a mission plan may total 200,000,000. Trials
are paired; progress is counted in `mission_sequences`. Encounter `k > 0` uses a
seed derived from the plan seed and `k`; encounter 0 uses the plan seed, so a
mission's first encounter is byte-identical to the `hp-team-1` trial.

Not supported: exploration, travel hazards, vehicle travel and propulsion cost,
the 24-hour Shimmer Break timer, heal burn, Toxicity and wound healing, weather,
fuel prices and decay, recharge time, Hex waste per MP and resupply of
consumables. No installation, PC resource, saved-record or canon changes.
