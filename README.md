## Mission sequences - 4.3-M3 review candidate

The [mission layer](docs/HP_MISSION.md) chains `hp-team-1` encounters with
travel, rest and service steps. The party's HP, Shimmer, MP, fuel, stock,
destroyed hardware and knockout count carry between steps. Travel uses the
approved 24/12/6 miles per day, MP recovers 50% per travel day and fully per
night of sleep, and field repair restores the repairer's defensive spell Power.
Four schemas, seven requests and four controls are synchronized. Unmerged and uninstalled.

## Linked team target coordination - 4.3-M2b (PR #45 merged)

The [team layer](docs/HP_TEAM.md) lets an attacker announce its current target
position over actual Cipherlight hardware. Same-team planners can focus on the
marked target or spread to another one, using authored research weights against
their unchanged default plan. Marks carry no identity and never permit an attack.
Five schemas, eight requests and four controls are synchronized. Merged in PR #45 (`f274a7d`); uninstalled.

## Cipherlight contact links - 4.3-M1e (PR #44 merged)

The [link layer](docs/HP_LINKS.md) lets a sensor operator share its current
identity-free contacts over actual Cipherlight Transmitter, Receiver and
Transceiver modules. Delivery uses the approved sender broadcast Range and needs
an uninterrupted Line of Light; walls and range limits stop it and countersensors
act first. A receive-only ally may take one investigation step, never an attack.
Five schemas, eight requests and four controls are synchronized. Merged at `2a65b8e`; uninstalled.

## Countersensor concealment - 4.3-M1d (PR #43 merged)

The [countersensor layer](docs/HP_COUNTERSENSORS.md) applies the approved
concealment tier, max(0, Quality + equipment size - target size), against the
Quality of a matching Mana Sensor or Echosounder. A higher tier removes the body
from that sample; equal-tier contests and coverage remain declared research
policies. Natural vision is unaffected and observers never learn tiers. Five
schemas, nine requests and five controls are synchronized. Merged at `ab70488`; uninstalled.

## Handheld sensor contacts - 4.3-M1c (PR #41 merged)

The [sensor layer](docs/HP_SENSORS.md) lets actors operate actual handheld Mana
Sensor and Echosounder hardware with the approved working ranges, Echosounder
detail tiers, Mana Sensor wall limit and Sonic acoustic scrambling. Contacts are
identity-free positions that can prompt one investigation step; they never permit
an attack. Matched hardware, tariff and Echosounder wall blocking are research
policies. Five schemas, eight requests and four controls are synchronized.
Sensor fusion and machine feeds stay open. Merged at `8324117`; uninstalled.

## Bounded geometric action plans - 4.3-M2a merged

The [planning layer](docs/HP_PLANNING.md) compares reachable ground moves and
physical attack opportunities against explicit authored preferences and public
objectives. It can move into range, retain a Quick Attack after Dash, or hold for
Full Attack. Only permitted knowledge enters scores; native movement rechecks
once and offense refreshes after real preparation/report costs. Five schemas,
ten requests, six controls and protected recovery are synchronized; see
[evidence](docs/HP_PLANNING_VALIDATION_2026-12-09.md). Utility is a research policy;
machine sensors, broader reasoning and remaining mechanics stay open. Merged in PR #38 (b93fa7e); uninstalled, final-bundle installation remains deferred.

## Sight memory and paid ally reports - 4.3-M1b merged

The [awareness layer](docs/HP_AWARENESS.md) adds bounded last-seen snapshots and
qualified same-team sight reports over native tactics. Actors can investigate an
unexpired position; attacks still require their own current vision. Reports copy
fresh sightings and spend a real shared action before delivery checks, with no
blocked-link refund or relay. TTL, range, route and tariff remain research policies.
Five schemas, nine requests and native recovery controls are synchronized; see
[evidence](docs/HP_AWARENESS_VALIDATION_2026-12-07.md). Machine sensors, broader
communication/reasoning and remaining spatial mechanics stay open. Merged in PR #38 (b93fa7e); uninstalled, final-bundle installation remains deferred.

## Observer-local physical tactics - 4.3-M1a merged

The [tactics layer](docs/HP_TACTICS.md) lets qualified biological actors choose
ground movement and conventional physical targets from restricted normal-vision
observations. Pure decisions exclude hidden positions/sheets, intentions and
future rolls; actual native actions/geometry still recheck legality. Five controls,
five schemas, nine complete requests and protected recovery are synchronized.
See [evidence](docs/HP_TACTICS_VALIDATION_2026-12-07.md). Broader sensors,
communication, powered/spell policies, lookahead and remaining M2 work stay open.
Merged in PR #38 (b93fa7e); uninstalled, final-bundle installation remains deferred.

## Reusable objective scenarios - 4.2-M3a merged

The [scenario layer](docs/HP_SCENARIO.md) adds six reusable maps and authored
Reach/Escort/Hold/Protect goals over the same actual native encounter. Goal
outcomes wait for complete rounds and owed effects; controller identities,
geometry, movement and resources remain real. Four schemas, ten complete requests,
read-only authoring/previews, protected jobs and recovery are synchronized.
See [evidence](docs/HP_SCENARIO_VALIDATION_2026-12-07.md). This advances scenario
authoring; remaining area/shield/structural mechanics and tactics stay open.
Merged in PR #38 (b93fa7e); uninstalled, final-bundle installation remains deferred.

## Environmental incidents — 4.2-M2k merged

The [environment layer](docs/HP_ENVIRONMENT.md) adds scheduled falling impacts,
natural collapse Reflex/routes/cover, persistent physical Buried and paid struggle
or allied rescue over combined defenses. Incident qualification and unresolved
timing/cover/rubble policies remain explicit. Automatic structural collapse,
machine/failing-flight impacts and hourly recovery are unsupported. This rebuild
corrects an unsupported previous publication claim; see
[evidence](docs/HP_ENVIRONMENT_VALIDATION_2026-12-07.md). Merged in PR #38 (b93fa7e); uninstalled, final-bundle installation remains deferred.

## Spatial-defense and workflow bundle - merged in PR #38

The bundle adds [coordinated Hardlight loadouts](docs/HP_HARDLIGHT.md)
and [combined defenses with physical area attacks](docs/HP_DEFENSE.md): actual
projector attachments, armor/shield/weapon equipment, real hand/action/fuel/stock
budgets, independent hybrid HP/buildup and pre-damage grenade/launcher snapshots.
Combined ordering and open coverage/recipe details remain explicitly labeled tests.
It also carries parallel complete acceptance and conservative evidence routing.
Full native CI passed and it merged in PR #38 (b93fa7e); it is not installed.
Existing PC resource policy remains unchanged; see the validation notes.

# Mystaria Combat Lab

## Development workflow and resource audit

Related features now use [bundled milestones and parallel CI](docs/DEVELOPMENT_WORKFLOW.md).
Every existing full acceptance command remains. Reviewed prose uses light checks;
main can reuse successful full PR evidence only for the identical complete tree.
Unknown evidence falls back to the complete suite. Source/installation remain separate.

The [resource audit](docs/PERFORMANCE_AUDIT.md) confirms a CPU-only engine: there
is no GPU/VRAM execution backend or VRAM limit to raise. Live hardware/headroom
could not be measured because the existing Lab connection returned Session terminated.
The workflow change leaves production worker limits unchanged.

## Qualified projector attachments - 4.2-M2h merged, installation deferred

The [attachment stage](docs/HP_PROJECTOR.md) adds real Amplifier, Economizer,
Field Shaper and second dual Emitter hardware, actual equipped Weight, enhanced
fuel/discharge/Hex, independent hybrid typing and one full charge per attack.
Amplifier with Economizer combines multiplicatively under an opt-in author-approved policy (December 10, 2026); other output stacking rejects. See
[validation](docs/HP_PROJECTOR_VALIDATION_2026-12-05.md). Installation remains
deferred to the final guarded bundle. PR #36 is merged at
`86e5ae9f28924992b0fe3fed032d3ff8e4a5fcd8`; all 1,224 native Windows regression tests
and protected-worker gates passed on the exact executable source.

## Hostile projector anchoring - 4.2-M2g merged, installation deferred

The [hostile-anchor layer](docs/HP_HOSTILE.md) adds actual disadvantaged Reflex,
one offensive commitment, incoming enemy protection and matching outgoing direct
packet reduction. Real source/field fuel, stable target identity and programmable
cover remain. Resisted fuel/DC integration are explicit tests; multiple fields,
areas and shield ordering stay open. [PR #35](https://github.com/MyStalker/mystaria-combat-lab/pull/35) is merged at
`2cc2e08d0ff8f929574104d38b7584cd0c601a57`. All 1,185 tests and protected acceptance gates passed on the
exact executable source; see [validation](docs/HP_HOSTILE_VALIDATION_2026-12-05.md).
Installation stays deferred to the final guarded bundle.

## Collimated fixed one-way walls - 4.2-M2f merged stage

The [Collimated wall layer](docs/HP_COLLIMATION.md) adds an actual paid Collimator,
a fixed protected face, 45-ft continuous full-face light/range checks and qualified
direct weapon/status interception. Real source/field fuel and programmable cover
remain; outward fire and creature passage are free. Shape/edge/link policies are
explicit experiments; area packets and multiwall/shield order remain unsupported.
PR #33 is merged at `ceab3e81c102eb229283948a55f4bb09287d7535`.
Installation stays deferred to the final guarded bundle.

## Typed status and physical-burst interception - 4.2-M2e merged stage

The [typed packet layer](docs/HP_INTERCEPTION.md) adds qualified Freeze/Binding/
Sonic/ordinary fire and frozen grenade/launcher interception. Hybrid components
are reduced independently for one actual field charge; source fuel, shared action
budgets, programmable direct cover and atomic body/status resolution remain.
Status/critical ordering, snapshot blasts and half-damage miss compatibility are
explicit tests, not final area/save canon. PR #32 is merged at
`621818ea675b76e4a98f6453d9f14b8223fbade4`. Installation stays held for the bundle.

## Projected fields and programmable cover - 4.2-M2d merged stage

The [projected-field/cover foundation](docs/HP_PROJECTION.md) adds willing ally/object
anchors, actual range/light continuity along movement paths, and bounded programmable
directional cover for direct ranged hit/confirmation checks. Fixtures are research
settings, not new cover canon. Schemas/examples/tests/native gates are synchronized.
PR #31 is merged at `00a0a97c343bfc9bf59c791b21cba43e45369308`. Installation
remains deferred to the final guarded bundle; broader interception and walls stay open.

## Self-projector barriers - 4.2-M2c merged stage

The new [self-barrier layer](docs/HP_BARRIER.md) adds actual handheld Kinetic/Energy
projectors, equipped manifests, automatic upkeep and fixed per-hit fuel. Matching
direct weapon damage loses BR before armor and critical multiplication; failed
payments grant no partial defense. No shield HP, status/area interception,
ranged anchors or Collimated/Hardlight behavior is inferred. See
[validation](docs/HP_BARRIER_VALIDATION_2026-12-05.md). Installation remains deferred.

## Consumable launcher delivery - merged, installation deferred

The new [launcher substage](docs/HP_LAUNCHER.md) adds QI auxiliary, dedicated and
repeating delivery, actual equipped/mounted hardware, finite ready positions and
paid one-action reload/fire. It reuses the frozen grenade blast resolver and
conserves shared hand/launcher stock and offensive actions. Powered fuel, complete
recipes and higher-Quality conversion remain outside this conditional fixture.
See [validation](docs/HP_LAUNCHER_VALIDATION_2026-12-05.md). Installation stays
deferred to the final bundle.
PR #30 is merged at `3c044b74de60f39e29ddf8a55f23473984749e87`.

## Current-HP grenade areas - merged, installation deferred

The new [area substage](docs/HP_AREA.md) executes finite physical grenade stock,
one shared attack roll, friendly blast exposure and shared Stonewall durability
over the same HP/Guard/controller resolver. Item ratings and geometry policies
remain explicit test inputs. See [development validation](docs/HP_AREA_VALIDATION_2026-12-04.md).
Projected shields, spell areas, formation and collision remain later work.
PR #29 is merged at `25a4b541812300f1917013d2db62b2126f581f27`.

## Current-HP spatial combat - merged, installation deferred

The new [spatial foundation](docs/HP_SPATIAL.md) executes actual map positions,
footprints, terrain/elevation routes, shared controller movement, qualified range,
closed sightlines and approved smoke penalties over the unchanged HP resolver.
Remote controls use actual geometry, and powered flight pays real upkeep.
See [development validation](docs/HP_SPATIAL_VALIDATION_2026-12-04.md).
PR #28 is merged. Broader area effects, projected barriers, falling/collision and
tactical AI remain later stages. All installation stays deferred to one final bundle.

## Typed component optimizer - merged, installation deferred

The new [component search](docs/COMPONENT_SEARCH.md) enumerates explicit
machine-part, Codex-design and character-training choices, reconstructs actual
qualified inventory, and enforces shared Weight, stock, fuel and spending limits.
Training selects a winner before independent validation. The existing protected
worker runs all trials; preparation executes none. See
[development validation](docs/COMPONENT_SEARCH_VALIDATION_2026-12-04.md).
PR #27 is merged at `46502a5e3ff0bb2f0479b535d04c72ac1d80fcb8`.

## Stationary teams and carryover - merged, installation deferred

The new [team encounter layer](docs/TEAM_ENCOUNTERS.md) schedules multiple
actual bodies under two teams, shares real controller budgets, and carries the
same state through consecutive enemy waves. Read-only preparation and protected
paired sequence jobs use the existing four tools. See
[development validation](docs/TEAM_ENCOUNTERS_VALIDATION_2026-12-03.md).
PR #26 is merged at `20d832849374eb3fb241669244ddd3a6a067b6d9`.

Installations are now batched at the user's request: continue reviewed development
and do one final guarded installation when the remaining upgrades are ready.
Installed source remains `e38a883`; no PowerShell action is required now.

## Ongoing-body Burning - merged, installation deferred

The new [Burning continuation](docs/SHARED_BURNING.md) adds paid ordinary fire,
proper pilot/machine damage clocks, conserved Shimmer absorption, qualified water
and severity-downgrade timing. Bounded studies finish real end phases before
accounting for defeat or controller loss. PR #25 is merged at `b27bc38`, and
installation is held for the final bundle. The connected release remains the verified source below. See
[development validation](docs/SHARED_BURNING_VALIDATION_2026-12-03.md).

## Shared restraint and Sonic - connected installation verified

The new [shared-status continuation](docs/SHARED_STATUS.md) adds sourced
Freeze/Binding/Sonic on occupied bodies, actual Frayed Stitch Binding fuel,
qualified rescue/escape/hearing counters and bounded condition strategies.
PR #24 is merged and installed at `e38a883fabae6a959c33a1da735dea9c00393e08`.
The connected adapter and protected worker match the tested source and advertise
`shared-status-1`. Five connected scripts pass; two four-trial/four-round checks
with seed `20261203` repeat exactly. The queue is idle, all 464 prior records
remain, and the historical 6,000-trial result is available. See the
[connected receipt](docs/shared-status-connected-verification-2026-12-03.json)
and [development validation](docs/SHARED_STATUS_VALIDATION_2026-12-03.md).

Older deployment-status entries below are historical. Emergency status Break,
complete medical qualification, full group/component optimization, spatial play and tactics
remain unfinished; this does not complete the whole M4 or 4.1 expansion.

## Connected deployment verified — December 3, 2026

The approved PR #18–#23 source is merged and installed at
`212e925d010d3dbacaa0fd3dd55a97ceb3acbeb7`. The connected adapter and worker
match the tested engine hash and retain the existing process/memory protections.
Two four-trial, two-round `body-interface-1` checks with seed `20261203` completed
with identical simulation digests. The queue returned to idle and the historical
6,000-trial record remains available. See the [connected verification record](docs/engineering-2026-12-03-connected-verification.json).

Earlier review-stage/not-installed statements below describe pre-merge snapshots;
this entry supersedes their deployment status. Full medical/chronic qualification,
other shared statuses, groups, spatial HP combat and tactics remain unfinished.


The [body-interface substage](docs/BODY_INTERFACE.md) generates sourced
implant enhancements from actual inventory, pays native utility MP/Hex without
a mech discount, and routes occupied-shell versus direct-pilot Sleep. These are
review-stage source capabilities; biological/chronic qualification, other shared
statuses and the full M4 release remain incomplete and uninstalled.

The [M4 structural-combat substage](docs/MACHINE_COMBAT.md) executes independent
machine/pilot HP, actual operating and attack costs, structural and Codex failures,
shared Guard conservation, cockpit cover and explicit controller transactions.
It is review-stage development code, not an installed release or completed M4/M5,
spatial combat, cybernetic installation or tactical engine.

The review-stage [sourced technology effects](docs/TECHNOLOGY_COMBAT.md) add
transactional Sonic, Disruptor and selected ammunition execution, current-HP
status lifecycles, explicit turn clocks and bounded protected-worker studies.
This is a rebuilt M3b substage, not the completed engineering/spatial/tactical
upgrade or an installed release. See its explicit unsupported mechanics.

[Read-only runtime diagnostics](docs/RUNTIME_DIAGNOSTICS.md) expose actual
executable/source identity, queue counts and observed worker protections after a
reviewed upgrade; older workers' missing runtime evidence remains explicitly unknown.

The review-stage [machine construction substage](docs/MACHINE_CONSTRUCTION.md)
adds source-qualified numerical Structure/Frame, mixed materials, plating,
locomotion, Integration and flat Structure Check diagnostics. These read-only
receipts do not yet implement machine combat, linked Shimmer or cybernetic
installation, and do not certify incomplete construction recipes.

## Technology study compiler — M3b review

[M3b](docs/TECHNOLOGY_M3B.md) adds source-pinned weapon/armor profiles, real budget
and qualification planning, and the complete 390-case Vibro matrix. It compiles
standard bounded `powered-1` plans that the installed M3a worker can execute;
the new compiler API itself requires a later reviewed installation. All unresolved
rounding, progression, prices and structural demands remain explicit controls.

## M1–M3a connected installation verified

The completed engineering, current-character and powered-combat foundation
milestones were merged through PRs #14–#16 and verified on the installed Windows
worker at commit `fc018e79036a966ead692796c94a7136c6559e1c`. See the
[connected verification record](docs/engineering-connected-verification.json).
Two actual 24-encounter powered studies repeated identically; real construction,
character, first-contact, miss-fuel and exhaustion/fallback checks passed through
the existing MCP connection. The historical 6,000-encounter Vibro record remains
available. These are installation checks, not completed balance research.

Version labels remain `4.0.0` / `research-1`; discover the new nested actions and
the worker's `source.extensions:["powered-1"]`. The full 4.1 expansion, machinery,
scheduled teams/sequences, 4.2 spatial combat and 4.3 tactics remain future work.

## Powered combat — 4.1 milestone 3a

[M3a](docs/POWERED_M3.md) connects real component burden, atomic operating fuel,
target-specific attunement and current attack commitment to one expression-driven
damage kernel. It adds bounded paired worker studies and explicit Vibro, Laser,
Plasma, accelerator, Overcharge and Capacitor fixtures. This completed milestone
is conditional research infrastructure; full 4.1 remains incomplete.
Discover `powered.specification` in the existing four-tool envelope.

## Current characters — 4.1 milestone 2

[M2](docs/CHARACTER_M2.md) adds a separate current HP/d20 numerical constructor,
universal Accuracy/Agility, derived Poise, sourced racial/progression and enhancement
receipts, and shared Quick/Full commitment checks. This layer depends on M1 and
preserves the historical research duel.
Discover `character.specification` through the existing research envelope.

## Engineering expansion — 4.1 milestone 1

The [repository audit and phased architecture](docs/ENGINEERING_ROADMAP.md) maps
the 4.1 engineering, 4.2 spatial and 4.3 optional tactical upgrades. The first
[numerical milestone](docs/ENGINEERING_M1.md) adds component receipts, shared
Weight/Handling accounting, multiple entity/controller identities and atomic
color-aware resources through the existing envelope. Historical engines remain
unchanged; this numerical layer alone is not the full 4.1 combat release.

## Programmable research — Upgrade 4.0

Experimental formulas, event effects, composable equipment/Deflection, exact TP
substitution, optimization, resumable tournaments/sweeps, universal ladders and
versioned checkpoints now use the existing four MCP tools and unchanged outer schema.
Start with [the reference](docs/PROGRAMMABLE_RESEARCH.md),
[ready requests](examples/research-4/), [handoff](docs/RESEARCH_HANDOFF.md),
and [remote deployment/recovery](docs/REMOTE_AND_DEPLOYMENT.md).
[HP acceptance](docs/RESEARCH_ACCEPTANCE.md) and
[connected verification](docs/research-4-connected-verification.json) confirm the
installed 4.0.0 runtime and identical repeated live studies. No balance values are canonized. Historical rules and digests remain.

## MCP discovery repair — 0.13.1

A small stable transport schema replaces deeply expanded discovery unions; strict
versioned input validation still runs before queueing. Status reports adapter schema
fingerprints separately from the worker. See [MCP discovery](docs/MCP_DISCOVERY.md)
for regular-ChatGPT import checks, actual stdio inspection and remaining verification.

## Specialty weapons — Upgrade 3.4 / 0.13.0

Explicit conventional/Hulking/Precision policies, independent attribute/weapon/TP damage,
lawful equipment choices and version-3 complementary build diagnostics are available
under schema 3 / training-1, capability specialty-weapons-1. Detailed historical specialty
rules remain a source gap; these are transparent configurable approximations.
See [Specialty weapons](docs/SPECIALTY_WEAPONS.md), six `examples/training-3.4-*.json`
requests and the [source manifest](docs/training-3.4-canon-manifest.json).
Original 3.3 and older controls retain their behavior and digests.

## Foundational progression — Upgrade 3.3 / 0.12.0

Independent base derived stats, low starts and explicit racial rebasing, current-level
training benefit curves, front-loaded runtime weapon curves, optional introductory
monster factors, identity-first generator version 2 and attribute-economy diagnostics
are opt-in on schema 3 / `training-1`. Historical arithmetic and generation remain.
See [configuration and deployment](docs/FOUNDATIONAL_PROGRESSION.md),
[five seed-42 examples](examples/training-3.3-generated.json), and
[validation](docs/FOUNDATIONAL_VALIDATION.md). Requires **foundational-progression-1**.
Numbers remain experimental; publication does not install the Windows worker.

## Flexible specialization — Upgrade 3.2 / 0.11.0

Schema 3 / `training-1` adds opt-in natural 1/20 overrides, ordinary-HP training
caps and level-scaled benefits, compact legal build generation and expanded
investment, damage, one-shot, duration and Shimmer diagnostics. Historical inputs
retain their exact behavior. No final HP cap or scaling is adopted.
See [configuration, approved assessment philosophy and deployment](docs/FLEXIBLE_SPECIALIZATION.md),
[small duel](examples/training-3.2-duel.json), [attack study](examples/training-3.2-attack.json)
and [generated-build request](examples/training-3.2-generated.json).
Requires worker **flexible-specialization-1**. Run the existing guarded deployment
script against the reviewed main commit, refresh the existing plugin, and repeat
all three examples twice through ChatGPT. Publication and CI do not deploy the PC.

## Configurable training prices — Upgrade 3.1 / 0.10.1

Schema 3 / `training-1` now accepts independent per-statistic price bands and
explicit continuation formulas. Missing ladders keep legacy prices. The approved
evasion experiment grants +1 every rank at the new paired prices; routine
specialists use roughly 80/20 TP with accuracy and offensive safeguards.
See [complete configuration and testing method](docs/TRAINING_PRICES.md),
[small duel](examples/training-3.1-duel.json) and
[attack study](examples/training-3.1-attack.json). Historical reports are frozen.
Use the existing guarded deployment script for 0.10.1, then refresh the existing
plugin and verify both new examples twice through ChatGPT.

## Training economy and asymmetric combat — Upgrade 3 / 0.10.0

Opt into **schema 3 / training-1** using the existing HP attack-study/duel names.
Adds legal Attribute/SP/TP ledgers, escalating training, configurable damage/HP
effects, explicit ordinary-character budgets, Hero reserve/Break metrics, finite
candidate magic and isolated HP-based Sleep diagnostics. Older engines remain.
Read the [rules and limits](docs/TRAINING_ECONOMY.md),
[initial balance report](docs/training-diagnostics/BALANCE_REPORT.md), and
[small seed-42 duel](examples/training-1-duel.json).
Numerical balance remains incomplete. Publication does not deploy the worker.
Use [the guarded existing-installation procedure](scripts/deploy_training_1.ps1),
then refresh the existing plugin and verify connected schema-3 digests twice.

## HP/d20 Upgrade 2 — 0.9.0

Select configuration schema **2**, ruleset **hp-d20-2**, on the existing HP
experiment names. Adds full Both-stat STR+DEX damage with corrected fixed AP,
natural-20 confirmed criticals using identical modified Attack/defense totals,
and explicit experimental +1/+2/+3/+4 per-turn Coordination strategies.
Schema 1 / hp-d20-1 stays frozen; wound/magic/spatial types and history remain.
See [complete rules, decisions and deployment](docs/HP_D20_2.md),
[small duel](examples/hp-d20-2-duel.json),
[critical trace check](examples/hp-d20-2-critical.json), and
[Coordination check](examples/hp-d20-2-coordination.json).
Publication does not install or restart the existing Windows worker. Use the
existing launcher after a guarded source update; then refresh the existing
plugin and verify live digests before broad balance testing.

## HP/d20 experimental foundation — 0.8.0 review

`hp_d20_attack_study_v1` and `hp_d20_duel_v1` add isolated linear ordinary-HP
physical studies and paired duels through the same four MCP tools. Configuration
schema 1 explicitly selects `ruleset: "hp-d20-1"`; the running worker must
advertise **hp-d20-1**. The operative wound engine and legacy inputs/history remain
intact. See [rules, fixtures, statistics and deployment](docs/HP_D20.md),
[20-trial study](examples/hp-d20-attack.json), and
[20-trial paired duel](examples/hp-d20-duel.json).
This review build has not been installed or verified through the connected plugin.
The existing installation needs its source refresh and authorized Stop/Start after
review/merge, followed by existing-plugin discovery refresh and a ChatGPT smoke test.

## Spatial shield foundation — 0.7.0 review

Opt-in `spatial_resolution_v1` adds deterministic Ice Wall, held-shield contact,
remote spell origins, prepared deployment and independently resolved area
exposure. It requires a **spatial-1** worker and `trials: 1`. Existing duel modes
retain their behavior. This is a scripted foundation, not autonomous group
balance simulation. See [mechanics, policies and limitations](docs/SPATIAL_COMBAT.md)
and [minimal verification](docs/SPATIAL_VERIFICATION.md). No balance experiments
or live deployment are part of this upgrade.

## Three-flame Pyromancy default (0.6.0 / flame-1)

The optional experimental three-flame extension supports Ordinary, Blue, White
and adaptive public-state casting, armor-only MR bypass, independent exact-zero
typed-SR MR weight and targeting-v1. See
[configuration, boundaries and deployment](docs/THREE_FLAME_PYROMANCY.md).
The author approved this build as the default on November 20, 2026. It is live
on main, and the existing installation was restarted with a healthy flame-1
worker and its original connection/history. No additional tests were run for
this deployment, as requested. Proposed numerical values remain experimental.


Version **0.5.0** adds optional **targeting-v1** to the existing warrior, magic
and elemental encounter types. See [precision targeting](docs/PRECISION_TARGETING.md)
and the [controlled Nullporcelain comparison](examples/precision-pyromancer-nullporcelain.json).
Only explicit, visible, accessible location fixtures can be selected. Unconfigured
encounters keep their historical behavior. MR coverage policies are experiments;
the upgrade does not approve new spell Power, MP costs or elemental-SR formulas.

Elemental upgrade **0.4.0** adds opt-in schema 2 on the existing magic experiment
types: Ice/Shatter, Wakecraft conversion and Cleanse, Lightning, Air, Hex, Acid,
Toxic tracking, finite elemental weapons and simulation-only Sharpness. Read
[the engine/policy reference](docs/ELEMENTAL_ENGINE.md),
[validated smoke input](examples/elemental-smoke.json) and
[actual isolated-worker report](docs/ELEMENTAL_VALIDATION.json).
Schema 1 retains its historical behavior. The live service requires the existing
launcher Stop/Start and plugin refresh before schema 2 can run; active jobs must
finish first. This release makes no canon or equal-development balance approval.

Private development repository: https://github.com/MyStalker/mystaria-combat-lab.
Read [AGENTS.md](AGENTS.md) and the [GitHub workflow](docs/GITHUB_WORKFLOW.md)
before developing. Completed approved changes must be tested and published;
unfinished work is never automatically pushed. The separate Mystaria Codex owns
canon; see the [canon/assumption boundary](docs/CANON_BOUNDARY.md).

Ready examples: [caster duel](examples/mage-symmetric.json) and
[caster vs warrior](examples/mage-pyromancer.json). Both are conditional diagnostic
fixtures. Validate all examples and run both through an isolated protected worker:
`python scripts/validate_examples.py --smoke`. The exported MCP submission schema
is in [schemas/](schemas/README.md).

Spellcasting upgrade **0.3.0** adds conditional Pyromancy/Wakecraft encounters,
shared elemental conditions and resource/strategy/coefficient studies through the
same four MCP tools. See [magic experiments](docs/MAGIC_EXPERIMENTS.md) for examples,
required experimental policies, supported rules, and restart/refresh instructions.
The canon audit is [here](docs/SPELLCASTING_INVENTORY.md). Combat Speed initiative
is recorded in a [separate revision](docs/INITIATIVE_REVISION.md). Existing history,
launcher, credentials, tunnel and frozen attack model are preserved.

A headless Windows service with four ChatGPT tools for submitting, checking, retrieving, and cancelling balance experiments. The worker runs separately from the MCP connection. Results and experiment IDs survive adapter restarts.

## Warrior encounter engine — 0.2.0

`warrior_duel_v1` adds full turn-based encounters, 31 primary melee profiles, supported
armor/shields, movement and reach control, two-action tactics, wounds/Shimmer Guard,
Parry, Dash, Double Strike, finite powered effects, and bounded Fire conditions. Batches
produce victory/draw/timeout/unresolved outcomes, reproducible digests, histograms,
paired comparisons, initiative splits, confidence intervals, and optional small traces.

**Weapon-form injury adjustment is still unresolved in canon.** Full wound-duel results
therefore require an explicit `base_impact_test` experimental policy; they are not final
canonical balance verdicts. Movement, Technique and applicable timing/resource fixtures
are also declared explicitly. The engine can instead stop at a missing rule and report
an unresolved encounter. It does not fill gaps with invented numerical canon.

- [Implementation inventory and missing rules](docs/IMPLEMENTATION_INVENTORY.md)
- [Submission schema, limits, and existing-plugin refresh steps](docs/EXPERIMENTS.md)
- [Small seven-matchup scenario suite](examples/warrior-scenarios.json)
- [100,000-encounter symmetric fixture](examples/symmetric-warriors.json)
- [Validation report](docs/UPGRADE_REPORT.md)

The four MCP tool names, old argument format, old SQLite records and original seed42
20,000-trial digest remain compatible. The submission schema now also accepts optional
`experiment_type` and `configuration`. **Stop and Start with the existing shortcuts,
then refresh the existing ChatGPT plugin's tool discovery** before using duel submissions.
No second tunnel or plugin is needed. A stale worker rejects new duel jobs safely.

Development checks (all isolated from existing experiments/credentials):

```powershell
& 'C:\Python315\python.exe' -m unittest discover -s tests -v
& 'C:\Python315\python.exe' scripts/validate_duels.py --trials 10000
```

The validation script exercises the same MCP stdio tools and independent resource-limited
worker in a disposable data directory. It is a development check, not another experiment UI.

## One-click Windows launcher (existing installation)

Your existing tunnel profile and ChatGPT plugin are reused. **Do not create another tunnel or plugin.** The older manual installation instructions below are for a new installation only.

1. Double-click **Install-Desktop-Shortcuts.cmd** in this folder once. It installs four desktop shortcuts without administrator privileges. If Windows asks about the downloaded script, review the local files before allowing it to run.
2. Double-click **Mystaria Combat Lab** on your desktop. On its first tunnel start, enter your existing runtime API key in the masked window. It must have Tunnels Read + Use. The launcher saves an encrypted copy for this Windows user; do not put it into ChatGPT.
3. Wait for **Combat Lab is ready**, then open ChatGPT and use the existing **Mystaria Combat Lab** plugin. Ask Quill to run an experiment. You can close the status window; the services keep running.

After a Windows restart, double-click the same shortcut. No automatic sign-in startup is installed. Saved credentials are retrieved automatically. Startup verifies the worker heartbeat, the dedicated tunnel process, and the tunnel client's readiness check with a successful control-plane poll. This indicates that MCP should be available; ChatGPT workspace/plugin access must still be correct.

| Desktop shortcut | What it does |
| --- | --- |
| Mystaria Combat Lab | Start missing components; reuse already running ones; show health |
| Stop Mystaria Combat Lab | Explain experiment consequences, ask before stopping, then stop only this lab |
| Mystaria Combat Lab Status | Check services, readiness, saved-record count, credentials, and missing files |
| Mystaria Combat Lab Credentials | Replace the encrypted runtime key using a masked prompt |

Each window also has Start, Stop, Check status, Replace credentials, and Remove saved key buttons. Status is a snapshot; click Check status to refresh it. Closing the window after an operation does not stop services. During an operation, let it finish before closing.

### Credentials

The key is protected with Windows DPAPI **CurrentUser**, verified by decrypting it before replacement, and stored only as ciphertext at `%LOCALAPPDATA%\MystariaCombatLab\v1\runtime-key.dpapi`. The same Windows user/profile is required to unlock it. No key appears in shortcut arguments, source files, Git, or launcher logs. The key is supplied only in the tunnel child's environment; runtime memory is still accessible to programs with sufficient access to your Windows account. No API key is changed or revoked.

To replace it, open the Credentials shortcut and paste the key into the masked prompt. Stop and start Combat Lab to apply the replacement to a running tunnel. Remove saved key deletes only the encrypted local copy, without revoking the key or stopping an existing connection. The next tunnel start prompts again. Cancelling the prompt cancels startup. If Windows cannot encrypt/decrypt the key, startup fails with an explanation instead of saving plaintext.

### Stopping and existing manual processes

Stop first shuts down the dedicated tunnel, then asks the worker to stop at its next checkpoint. Running experiments are marked **failed**; rerun them with a new UUID. Queued experiments wait for the next start. Completed records are preserved. The tunnel gets a graceful Windows Ctrl+Break signal and up to 15 seconds to exit. A Windows Job Object then cleans up only its dedicated supervisor/tunnel/adapter process tree, including when the supervisor crashes. The worker retains its original independent resource controls and lock.

Already-running manual services are reused on Start. **One-time transition:** an older worker has no cooperative stop support, and a manually started tunnel is not owned by the launcher's supervisor. Stop will explain which original PowerShell window needs **Ctrl+C**; it will not force-stop those processes. Once the old Combat Lab worker and its dedicated tunnel have exited, use Start. Subsequent stops are automatic. Leave all Battleboard windows alone.

The worker runs at below-normal priority with no batch pacing sleep and, by default, one coordinator plus up to half the logical processors as simulation processes (`MYSTARIA_SIMULATION_PROCESSES`, 1–16). It keeps a 4 GiB coordinator memory target and a Windows-enforced Job Object commit ceiling of 6 GiB plus 1 GiB per extra simulation process, and uses no GPU. See [the resource audit](docs/PERFORMANCE_AUDIT.md). The launcher does not change these settings. It uses an ephemeral loopback health port for its tunnel, avoiding the Battleboards' ports. It does not edit the existing tunnel YAML, register tunnels/plugins, or change experiment schemas or combat rules.

### Troubleshooting

- **Missing file:** the window lists the exact missing executable/configuration. Installed paths are at the top of `combat_lab/launcher.py`. Keep the project in place; rerun the shortcut installer if you move it.
- **Key rejected / tunnel not ready:** verify internet access, runtime key Tunnels Read + Use permissions, and your existing tunnel/workspace association. Replace credentials, then stop/start. Authentication failures may appear as a readiness timeout because tunnel output is deliberately not captured.
- **Worker failed to start:** check `%LOCALAPPDATA%\MystariaCombatLab\v1\worker-launch.log`. Its Job Object process and memory limits must be applicable. No tunnel output or raw HTTP is captured by the launcher.
- **Another operation is in progress:** let the other window finish, then check status. A per-user file lock prevents concurrent launches/stops.
- **Uninspectable or duplicate tunnels:** the launcher refuses to guess or start another tunnel. Close only old Combat Lab tunnel windows, then retry. Never stop all Python or tunnel-client processes.
- **Ready here but unavailable in ChatGPT:** check the existing plugin is enabled for the correct chat/workspace; reconnect that plugin if needed. Local readiness does not prove ChatGPT authorization.
- **Worker healthy but jobs wait:** the existing worker pauses when available physical RAM is below 4 GiB. Close memory-heavy programs or wait.
- **Shortcuts cannot be installed by a sandboxed assistant:** double-click the included `.cmd` installer yourself in Explorer. It also works with a redirected/OneDrive desktop.

Optional terminal diagnostics (desktop shortcuts do not require these):

```powershell
& 'C:\Python315\python.exe' -m combat_lab.launcher status --console
& 'C:\Python315\python.exe' -m unittest discover -s tests -v
```

### Launcher validation on 2026-11-19

Automated checks run with disposable data directories, never against existing Battleboards. They cover DPAPI, identity checks, missing-file/credential failures, concurrent-operation locks, duplicate worker startup, graceful worker shutdown, retained experiment results, unrelated Python survival, and the four-tool MCP schema. A local tunnel stand-in verifies the real supervisor's Ctrl+Break delivery and Job Object cleanup of its adapter child. Tunnel readiness is stubbed in worker-start tests; these are not authenticated tunnel-start tests.

The pre-existing 20,000-trial experiment `22d2ce17-b62a-4e8b-a97b-57e27647f385` was retrieved successfully through the live ChatGPT plugin during launcher development, with the expected digest and worker online. All four plugin tools remained exposed. The development sandbox could not write the actual desktop or inspect/control the normal desktop's running processes; the included installer is required outside that sandbox. Authenticated startup, repeated startup, shutdown of the real tunnel, reboot behavior, and live Battleboard survival through a shutdown remain unverified until the first desktop run. No existing Battleboard was stopped or modified.

## First experiment

The first model compares Full Attack, Quick Attack, and Power Attack against the same eligible single target, using the same seeded d20 sample for all three. Supply the resolved accuracy category and the otherwise lawful final physical Attack Power. Quick Attack spends one action at one harder category. Power Attack spends two actions, retains the base accuracy, multiplies final Power by 1.25 once, and applies one self-Pressure Point through the start of the user's next turn. The model reports that point without simulating the subsequent turn.

The supplied Power threshold is an experimental benchmark. The output counts hits that meet that benchmark. It does not determine armor, Impact, injury, defenses, retaliation, or encounter outcomes. Independent physical Weapon Rating formulas remain experimental and are outside this model. Future models need named assumptions and separate versions.

Each completed result includes the exact inputs, hit counts, analytic hit probabilities, a stable simulation digest, model and sampler versions, Python version, and the canon commit and file hashes. The digest excludes job IDs and runtime metadata so identical inputs can be compared across runs.

Sources: [Mystaria combat rules](https://github.com/MyStalker/mystaria-codex/blob/9c463417fca0c71f23554df568c2e332be762293/22_Combat_Endurance_and_Shimmer_Guard.md), [canon changelog](https://github.com/MyStalker/mystaria-codex/blob/9c463417fca0c71f23554df568c2e332be762293/10_Canon_Changelog.md), [Battleboard bridge architecture](https://github.com/MyStalker/fantasia-battleboard/blob/main/docs/BRIDGE_PROTOCOL.md), [Battleboard stdio adapter](https://github.com/MyStalker/fantasia-battleboard/blob/main/battleboard/remote_mcp.py).

## Windows setup

Use 64-bit CPython 3.10 or newer. The service uses the Python standard library. Keep this folder on a local drive. In PowerShell, open the folder and run:

```powershell
python -m unittest discover -s tests -v
python -m combat_lab.worker
```

Leave the worker running. It should print `Mystaria Combat Lab worker ready.` Starting it is an installation step. Submit and manage experiments in ChatGPT.

The worker runs at below-normal priority without a pacing sleep and uses no GPU. Research tournaments and the HP spatial/tactical job types split trials across simulation processes (default half the logical processors, at most 16; override with `MYSTARIA_SIMULATION_PROCESSES`) and combine them strictly in trial order, so seeded results, checkpoints and digests equal a single-process run. Other job types remain single-process. It stops a run if coordinator private commit reaches the 4 GiB target at a checkpoint. Windows enforces a Job Object commit ceiling of 6 GiB plus 1 GiB per extra simulation process for the whole worker tree, ends simulation processes with the worker, and the worker fails to start if those limits cannot be applied. Work waits when available host physical RAM falls below 4 GiB. The queue accepts up to eight queued or running jobs and each job accepts up to two million trials. There is room for 1,000 retained experiments per data directory.

Keep the worker and tunnel adapter under the same Windows account. Both use the SQLite store under `%LOCALAPPDATA%\MystariaCombatLab\v1`. Queued jobs resume on worker restart. A job interrupted while running is marked failed. Use a fresh UUID to rerun it. A retry with the original UUID and identical inputs retrieves the original job. Cancelled jobs keep their status and progress without publishing partial results.

## Dedicated Secure MCP Tunnel

Create a tunnel for **Mystaria Combat Lab** in [OpenAI Platform tunnel settings](https://platform.openai.com/settings/organization/tunnels). Associate the owning Platform organization and intended ChatGPT workspace. Creation requires Tunnels Read + Manage. The runtime key and the person selecting the tunnel need Tunnels Read + Use. Use the Windows x64 download from the [official tunnel-client releases](https://github.com/openai/tunnel-client/releases/latest).

In a second PowerShell window, open this folder. Substitute the path to your extracted executable and the ID of the new tunnel. The profile stores the command and tunnel ID. The runtime key is entered at a masked prompt and passed through a temporary environment variable. Keep the key out of chat, command arguments, screenshots, source files, and support logs.

```powershell
$tunnelClient = 'C:\Tools\tunnel-client\tunnel-client.exe'
$tunnelId = 'tunnel_replace_with_combat_lab_id'
$profile = 'mystaria-combat-lab'
$pythonPath = (Get-Command python -CommandType Application | Select-Object -First 1).Source
$adapterPath = (Resolve-Path .\run_mcp.py).Path
$mcpCommand = '"{0}" -u "{1}"' -f $pythonPath, $adapterPath

& $tunnelClient help quickstart
& $tunnelClient init --sample sample_mcp_stdio_local --profile $profile --tunnel-id $tunnelId --mcp-command $mcpCommand
if ($LASTEXITCODE -ne 0) { throw 'Tunnel profile setup failed.' }
```

Use the same profile for each launch:

```powershell
$key = Read-Host 'Combat Lab tunnel runtime key' -AsSecureString
$previousKey = $env:CONTROL_PLANE_API_KEY
try {
    $env:CONTROL_PLANE_API_KEY = [System.Net.NetworkCredential]::new('', $key).Password
    & $tunnelClient doctor --profile $profile --explain
    if ($LASTEXITCODE -ne 0) { throw 'Tunnel diagnostics failed.' }
    & $tunnelClient run --profile $profile
} finally {
    $env:CONTROL_PLANE_API_KEY = $previousKey
    $key.Dispose()
}
```

Confirm active polling and readiness in the client's local admin UI or `/readyz` using the local address it reports. In [ChatGPT Plugins](https://chatgpt.com/plugins), add a private custom MCP server named **Mystaria Combat Lab**. Select **Tunnel** and the new tunnel ID. Use **No authentication** for this local stdio adapter where the workspace allows it. The dedicated tunnel uses its configured workspace association for access. Keep both processes up while testing. The Python service opens no network port. See the [OpenAI Secure MCP Tunnel guide](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels).

## Verify from ChatGPT Work

1. Select the **Mystaria Combat Lab** plugin in a new Work chat. Check that it discovers `submit_experiment`, `experiment_status`, `experiment_results`, and `cancel_experiment`.
2. Ask ChatGPT to submit an experiment with a fresh UUID, seed **42**, **20,000** trials, difficulty **average**, Attack Power **100**, and experimental threshold **120**. Poll status to **completed** and retrieve the result.
3. Expect **12,948** Full Attack hits, **8,979** Quick Attack hits, and **12,948** Power Attack hits. The Power Attack alone meets the fixture threshold, with final Power **125**. Compare the simulation digest with `be0f843ab4ea04fa116eafecc2d99c2442156e9fb2e1ee9bbfa47b8002442a0c`. Resubmit with a new UUID and the same inputs and check that the digest matches.
4. Submit a fresh two-million-trial experiment and cancel it immediately. Verify its status is **cancelled** and no result is published. If the run completes before the separate cancellation call, repeat with two large jobs and cancel the queued one promptly.
5. On the intended PC, play YouTube during a two-million-trial run. Check video playback and the worker's CPU and commit size in Task Manager. Record the result before increasing load.
6. Stop only the dedicated Combat Lab tunnel client. A new ChatGPT tool call should fail to reach this service. Restart it and check the earlier result by ID. This verifies the separate tunnel path and durable storage.

If discovery fails, rerun `doctor`, verify the workspace association, and confirm the running profile launches the intended Python and script. If the adapter responds but reports the worker offline, verify both launches use the same Windows account and the worker reached its ready message. A job can remain queued if the PC has less than 4 GiB of available RAM.


## Live-verified Fire versus Cleanse check

For a complete versioned Schema 2 submission, use
[examples/schema2/fire-vs-cleanse.json](examples/schema2/fire-vs-cleanse.json) and
[the submission guide and actual connected-MCP results](docs/FIRE_CLEANSE_SMOKE.md).
This includes every required elemental policy. It targets the deployed 0.4.0
runtime from the pending elemental-engine PR; it does not merge that code or
promote experimental Cleanse interpretations to canon.
