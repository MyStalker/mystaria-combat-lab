## Pending review - running jobs survive a busy queue

- Found during balance round 1 on the installed lab: submitting large research
  sweeps while a job ran failed that job with "Simulation failed:
  OperationalError" (a checkpoint write hit SQLite's 5 s busy timeout) and
  briefly made the worker look offline to later submits.
- Research `job.submit` now validates and expands its plan before taking the
  queue write lock and reuses that expansion inside the transaction.
- The worker's progress, batch, completion and failure writes retry a busy
  queue (up to 300 s, or until the worker stops) instead of failing the job. A
  failed job caused by SQLite now records the SQLite message.
- The stdio adapter retries a tool call for up to 30 s while the queue is
  locked, instead of answering "Experiment storage unavailable" after one 5 s
  busy timeout. Every call is safe to repeat (writes roll back; mutations are
  idempotent by id). Storage errors now carry a short `detail`.
- CI: the reasoning lane ran 27 of its 30 minutes on a good runner and timed out
  on a slower one, so countersensors, links, team and mission move to a new
  `coordination` lane. Every command is unchanged.
- No engine, digest, resource, installation or canon change.

## Merged in PR #48 (`e80387f`) - mission sequences (4.3-M3a)

- Add hp-mission-1: ordered encounter, travel, rest and service steps over
  hp-team-1 encounters. Party HP, Shimmer, pools, stock, destroyed machines and
  the knockout count carry; nothing refills without a declared step.
- Applies the author's December 10 rulings (24 miles per day on a default road,
  half on difficult and a quarter on very difficult ground; MP recovery 50% per
  day and 100% per night of sleep; field repair equal to defensive spell Power)
  and the approved knockout, sleep recovery, daily refuelling and fuel density
  rules. Carryover, proration, repair tariff and outcome are labeled tests.
- Four schemas, seven requests, four controls, 23 focused tests and an additive
  native gate in the reasoning lane. No installation, resource or canon changes.
- The idle worker now polls again when a submit holds the queue write lock past
  SQLite's busy timeout, instead of exiting; mission submits also prepare before
  taking the lock.

## Merged in PR #47 (`88bbf81`) - 4.3 interim release review

- Review of PRs #41-#45 found no engine release blocker; see
  [the review](docs/RELEASE_REVIEW_4_3_2026-12-10.md).
- The guarded installer stage now also runs `inspect_mcp_discovery.py`, and a test
  fails if any CI lane script is missing from the installer stage.
- Add hidden-data leakage tests for countersensors, links and team coordination, and
  a paired cross-policy fixture study script. README/roadmap record PR #45 merged.
  No engine, schema, installation, resource or canon change.

## Merged in PR #46 (`fd5a84a`) - Amplifier x Economizer for Barrier Projectors

- Author decision (December 10, 2026): the approved Fabricator Amplifier x
  Economizer multiplicative rule extends to Barrier Projectors and Hardlight.
- hp-projector-1 and hp-defense-1 gain an opt-in policy,
  `amplifier_times_economizer_multiplicative_author_approved_2026_12_10`, that
  admits one Amplifier with one Economizer per field: BR 1.35x, cost 1.125x of
  native, exact fractions. Default policies, scenes and results are unchanged.
  Duplicate modules and a dual Emitter with either module still reject.
- Hardlight has no Amplifier or Economizer hardware in the lab yet, so nothing
  changes there; the ruling applies when that hardware is modeled.
- Downstream schema exports regenerated; no example payload changed.

## Merged in PR #45 (`f274a7d`) - linked team target coordination (4.3-M2b)

- Add hp-team-1: an attacker with an actual Cipherlight sending module announces
  its current target position; same-team planners with a receiving module weigh
  it with authored focus or spread weights against their frozen default plan.
- Delivery uses the hp-links-1 sender Range and Line of Light. Marks are
  identity-free, same-round only and never grant attack permission. No
  coordinators replays hp-links-1 exactly.
- Five schemas, eight requests, four controls, 19 focused tests and an additive
  native gate in the reasoning lane. No installation, resource or canon changes.

## Merged in PR #44 (`2a65b8e`) - Cipherlight contact links (4.3-M1e)

- Add hp-links-1: a sensor operator carrying an actual Transmitter or Transceiver
  shares its current identity-free contacts with same-team Receiver or
  Transceiver carriers within the approved sender broadcast Range (QI-V
  100-10,000 ft, QVI 30,000 ft, times size factor) and an uninterrupted Line of
  Light. Countersensors apply before the relay.
- Body blocking, clear air, same-round use, zero tariff and one investigation step
  for receive-only listeners are tests; no attack permission. Empty shares replay
  hp-countersensors-1 exactly.
- Five schemas, eight requests, four controls, 18 focused tests and an additive
  native gate in the reasoning lane. No installation, resource or canon changes.

## Merged in PR #43 (`ab70488`) - countersensor concealment (4.3-M1d)

- Add hp-countersensors-1: owner-worn countersensor modules using the approved
  effective concealment tier max(0, Quality + equipment size - target size)
  against matching Mana Sensor or Echosounder Quality; higher tier conceals.
- Equal-tier contests (declared detected or concealed), lower-tier detection,
  owner-only non-stacking coverage, declared body sizes and zero tariff are tests.
  Observers never learn tiers; empty countersensors replay hp-sensors-1 exactly.
- Five schemas, nine requests, five controls, 19 focused tests and an additive
  native gate in the reasoning lane. No installation, resource or canon changes.

## Merged in PR #42 (`9a8fb93`) - local acceptance, venv-safe launcher and CI alignment

- Launcher: identify the worker it started by a per-launch nonce recorded in
  `worker-runtime.json`, as well as by PID, so a venv `python.exe` redirector
  (which runs the real interpreter under another PID) is still rolled back by
  token when a tunnel launch fails. Adds a redirector-shaped regression test.
- Add `scripts/local_acceptance.py`: runs the CI manifest locally in order with a
  disposable LOCALAPPDATA per command, base-interpreter check, jsonschema probe
  and one JSON summary. Nothing is installed, restarted or published.
- Split the ten-command `delivery` lane: spatial/area/launcher/barrier/environment
  stay in `delivery`; scenario/tactics/awareness/planning/sensors move to a new
  `reasoning` lane. No command changed. Six lanes run in parallel.
- Run every CI job on CPython 3.15 to match the author's Windows 3.15.2.
  A routing test now checks the workflow matrix against the manifest.

## Merged in PR #41 (`8324117`) - handheld sensor contacts (4.3-M1c)

- Add hp-sensors-1: actual owned, equipped handheld Mana Sensor and Echosounder
  assemblies (sensor, Orb and Sonic Projector) with the approved working ranges,
  Echosounder QIII hidden-body detail, Mana Sensor wall limit and Sonic 0.5x
  acoustic scrambling. Contacts are identity-free positions and footprints.
- An idle approach actor may take one investigation step toward an unexplained
  contact; contacts never grant attacks. Empty sensors replay hp-planning-1 exactly.
- Matched Quality, zero in-encounter tariff, conservative wall/body blocking for
  Echosounders and MP-pool mana targets are labeled test policies.
- Add five schemas, eight complete requests, four controls, read-only previews,
  paired jobs, source-safe recovery and an additive native gate.
- Mark PR #38, #39 and #40 as merged in the status documents. No installation,
  resource-limit, saved-record or canon changes.

## Multi-core worker without pacing sleep (merged in PR #39 at 38348bd; PR #40 at bad06fb)

- PR #40 makes the parallel cancel test deterministic and prints a disposable
  worker's exit code and stderr if it exits during acceptance.

- Author direction (December 9, 2026): use more CPU cores and remove the
  deliberate batch pacing sleep. GPU VRAM is unused by this CPU-only engine.
- Add `combat_lab/parallel.py`: research tournaments and the fifteen HP
  spatial/tactical job types run contiguous trial chunks in simulation child
  processes and combine results strictly in index order. Digests, checkpoints,
  cancellation and resume equal single-process execution; the recorded
  24,000-encounter research acceptance digest is reproduced exactly.
- Add `combat_lab/resources.py`: default simulation processes are half the
  logical processors (1-16, `MYSTARIA_SIMULATION_PROCESSES`), Job Object active
  process limit is that plus the coordinator, and the commit ceiling is 6 GiB
  plus 1 GiB per extra process. Kill-on-close ends children with the worker.
  Below-normal priority and the 4 GiB coordinator target are unchanged.
- Protected-worker gates and the deployment evidence check now compare against
  the shared policy. No combat rules, schemas, examples, canon or saved records change.

## Bounded geometric action planning (merged in PR #38 at b93fa7e)

- Add hp-planning-1: at most 37 authored ground move/attack-opportunity plans,
  explicit geometric utility, full-footprint public goals and stable explanations.
- Keep hidden sheets/current positions, intentions and RNG outside the scorer;
  check hypothetical normal vision and weapon delivery, then recheck one actual
  native move and refresh offense after real shared action/preparation/report costs.
- Add Quick/Full commitment preferences without altering combat bonuses/costs,
  strict schemas, ten requests, six controls, source-safe jobs/recovery and an
  additive native gate. Empty planners reproduce frozen awareness exactly.
  No new scheduler, machine sensors, defense/roll forecasts, team/racial INT,
  resource, installation, saved-record or canon changes.

## Bounded sight memory and paid ally reports (merged in PR #38 at b93fa7e)

- Add hp-awareness-1: actual last-observed snapshots, bounded TTL/provenance and
  one-step investigation without hidden-state tracking or blind attack permission.
- Add qualified same-team direct-sight reports, one authored shared action before
  actual range/visibility/recipient checks, no refund/retry or cached-data relay.
  Native body/action/HP/defense/outcome scheduling remains unchanged.
- Add five schemas/controls, nine complete requests, read-only previews, immutable
  paired jobs, bounded diagnostics, recovery and an additive native CI/staging gate.
  Disabled awareness reproduces frozen tactics exactly. Knowledge/route/tariff
  choices remain test policies; no machine sensors, broader planning, new canon,
  resource-limit, saved-record or installation changes.

## Observer-local reactive physical tactics (merged in PR #38 at b93fa7e)

- Add hp-tactics-1 with qualified biological normal vision and a strict pure
  observation boundary: own state, visible bodies and authored public static map.
  Hidden positions/sheets/resources, intentions and future RNG are excluded.
- Select bounded waypoint/approach/retreat movement and conventional zero-MP
  physical offense, then execute once through native legality/actions/defenses.
  Preserve smoke/eyes/cockpit boundaries, one offense and no hidden-data retry.
- Add five controls/schemas, nine complete requests, read-only previews, paired
  jobs, diagnostics, source-safe recovery and additive native CI/staging gate.
  No machine sensors/team feeds, powered/spell planning, lookahead, racial INT,
  canon, installation, resource-limit or old-record changes.

## Reusable scenarios and objectives (merged in PR #38 at b93fa7e)

- Add hp-scenario-1 with six conditional map fixtures and authored Reach, Escort,
  consecutive Hold and timed Protect goals, actual identities/geometry/controllers,
  completed-round outcomes, failure precedence and simultaneous draws.
- Preserve native combat/clocks and exact objective-empty behavior; add strict
  schemas, complete requests, read-only authoring, protected jobs/recovery,
  objective statistics and native CI/staging gate. No prior gate removed.
- Victory policies and fixture inputs remain explicit research data. No new
  canon, tactical AI, missing area/structural rules, installation or PC limits.

## Environmental incident rebuild (merged in PR #38 at b93fa7e)

- Add opt-in source-qualified falls/natural collapse, actual area Reflex/routes,
  persistent Buried, dormant status Break choice, shared-budget struggles/rescue.
- Add nested schemas/examples, immutable worker jobs/recovery and native CI/staging
  gate. Preserve prior engines, four outer tools and PC limits; no installation.
- Prior environmental publication claim did not match GitHub. This rebuild does
  not implement support failure, machine/failed-flight impacts or hourly recovery.

## Integrated defenses and physical area packets (merged in PR #38 at b93fa7e)

- Add hp-defense-1 over one independently validated actual body/inventory/ledger,
  combining qualified enhanced willing fields with Hardlight armor/shields/weapons.
- Preserve native direct, typed hybrid and physical grenade/launcher source rules;
  reduce matching raw packets once, then apply native armor/critical and finite
  shield overflow under a named experimental combined-order policy.
- Preserve pre-damage blast field payments, one application per actual body,
  cockpit/Stonewall snapshots and actual consumable/ready-slot conservation.
- Account active field/form, held-grenade and declared launcher grips together;
  complete both control families before same-turn ordnance using shared actions.
- Add schemas/examples, API/worker/checkpoint/result routes and native acceptance.
  Older engine modules and contracts are unchanged. No general spell area,
  hostile/Collimated combination, collision, canon, GPU or deployment claim.

## Coordinated Hardlight loadouts and bundled validation (merged in PR #38 at b93fa7e)

- Add hp-hardlight-1 as a separate research mode: real separate Armor/Shield/Weapon
  projectors, complete hardware/grip accounting, native melee/armor references,
  finite shield HP and one-action coordinated controls.
- Pay independent class-weighted upkeep with exact rational internal MP/Hex and
  actual shared capacity/discharge. No per-hit mana or midturn shield-HP farming.
- Keep shield sequence/refresh/floor, fitted coverage, form qualification and
  reconfiguration tariff choices labeled tests; no canon changes or silent gaps.
- Add nested schemas, complete requests, API/job/checkpoint integration, portable
  regressions and disposable native protected-worker acceptance. Retain all previous
  acceptance commands and add the Hardlight command to the pending parallel workflow.
- Source remains a review candidate until native acceptance; no deployment,
  resource-limit increase, GPU backend or historical engine rewrite.

## Bundled development workflow and resource audit (merged in PR #38 at b93fa7e)

- Preserve every existing Windows regression/acceptance command in a declared
  manifest; run the unit suite and five isolated acceptance lanes in parallel.
- Stop duplicate feature-branch push runs, cancel superseded PR runs and use
  conservative prose-only checks with the stable required aggregate.
- Reuse a completed same-repository full PR run on main only with matching full
  tree, tested commit, workflow and command-manifest evidence; otherwise run full.
- Adopt coherent milestone bundles and reuse verified source checkouts.
- Confirm CPU-only source and configured RAM/pacing limits; live connection
  returns Session terminated. No GPU, runtime limit or installation change.

## 4.2-M2h - Qualified Barrier Projector attachments (merged)

- Add hp-projector-1 with real Amplifier, Economizer, Field Shaper and second
  dual Emitter inventory; shared equipped Weight and unchanged native ratings.
- Pay enhanced full upkeep/interception MP and Hex, respect discharge, reduce
  independent HP/status components for one attack charge and preserve atomicity.
- Retain actual hostile Reflex/action/source/range behavior and programmable
  cover. Require shaping hardware for the inherited free-mode cadence.
- Add strict schemas, ten requests, focused/job tests, bounded protected-worker
  studies and additive Windows/deployment gates. Output stacking, complete
  recipes, areas/shield order, Hardlight and spatial/tactical gaps remain open.
- PR #36 merged at `86e5ae9f28924992b0fe3fed032d3ff8e4a5fcd8`. All 1,224 native
  Windows tests and historical/new protected-worker gates pass. No canon or
  installed-runtime change; installation stays deferred.

# 4.2-M2e typed status/hybrid and physical-burst interception (review)

## 4.2-M2g - Contested anchors and outgoing direct packets (merged)

- Add hp-hostile-1: qualified opposing biological anchors, disadvantaged actual
  Reflex, native modified Attack and one shared offensive action even when resisted.
- Preserve incoming protection while suppressing matching outgoing HP/status for
  one real owner charge, stable anchor links, actual source fuel, native packet
  math, programmable cover, atomic failures and free movement/range escape.
- Add three schemas, eight requests, paired jobs/recovery and additive native/full
  Windows/deployment gates. Resisted fuel, DC/basis, save extremes and timing stay
  explicit tests; areas, multiple fields, other body/size interfaces, Collimator
  coexistence, Hardlight and shield ordering remain open. PR #35 is merged at
  `2cc2e08d0ff8f929574104d38b7584cd0c601a57`; all 1,185 exact-source Windows tests and native gates
  passed. Installation stays held for the final bundle.


## 4.2-M2f - Collimated direct-packet wall review

- Add hp-collimation-1: real Collimator burden, fixed one-way permeable faces,
  protected-side direct weapon/status interception and unchanged one-charge hybrids.
- Preserve programmable cover, real MP/Hex/discharge, one wall upkeep, actual action
  budgets and atomic body/status transactions. Continuous links check all face tiles
  and every committed route cell; restored light/range never reattaches automatically.
- Add strict contracts, eight requests, paired source-checked jobs, focused/native
  acceptance and additive Windows/deployment gates. PR #33 is merged; installation
  remains held. Dimensions and link/edge policies are tests; areas, multiple walls,
  Hardlight, physical-shield ordering and full engineering/tactical qualification remain open.


- Qualified condition components and native source fuel; one actual field charge
  for a hybrid hit with independent raw HP and buildup reduction.
- Frozen physical grenade/launcher bursts: snapshot field payment, conserved ready
  stock, ordinary armor/critical/body routing and explicit half-miss/origin policies.
- Programmable direct status cover, atomic receiver rebinding, zero Binding cleanup,
  unchanged counters/ticks and actual controller budgets.
- Three schemas, seven complete requests, focused/native tests and additive
  deployment/full Windows CI gates. No canon or installed-runtime change.
- PR #32 merged at `621818ea675b76e4a98f6453d9f14b8223fbade4`.

# 4.2-M2d projected fields and programmable cover (review)

- Actual self/willing ally/allied one-voxel machine anchors with source-owned
  actions/fuel, continuous range/light checks along every movement route cell,
  target exclusivity and no automatic reattachment.
- Qualified directional partial-cover map overlays; bounded expressions select
  the best packet-local ranged hit/confirmation bonus without armor/Agility changes.
- Additive source/configuration-checked worker jobs, schemas, five requests, focused
  regressions and native/deployment/Windows CI gates. Earlier engines remain frozen.
- PR #31 merged at `00a0a97c343bfc9bf59c791b21cba43e45369308`; no canon or
  installed-runtime changes. Installation stays held for the final bundle.

## 4.2-M2c handheld self-projector barriers (review, 2026-12-05)

- Add isolated hp-barrier-1 over frozen hp-launcher-1 for actual handheld self fields and direct weapon HP packets.
- Bind one real equipped projector/mount/Codex/Cell/filter manifest; preserve fixed sourced Quality BR and native costs, independent of personal stats.
- Pay activation's first upkeep, subsequent owner-turn upkeep and one full charge per matching hit; preserve discharge/Hex and atomic failure.
- Reduce raw damage before armor and critical multiplication; retain misses, typing, friendly outgoing passage and protection while incapacitated/Trapped.
- Add strict contracts/examples, paired protected-worker recovery, tests and documentation. Area/status/ranged/Collimated/Hardlight/shield ordering remain unsupported.
- PR #30 is merged; this new major stage remains a separate review unit with installation deferred to one final bundle.

## 4.2-M2b consumable launcher delivery (merged, 2026-12-05)

- Add isolated hp-launcher-1 over frozen hp-area-1 with QI auxiliary/dedicated/repeating mechanical delivery fixtures.
- Bind actual equipped component/Weight, host handling and one real connected auxiliary Gadget Mount; reject unknown powered/Quality/material conversions.
- Conserve physical ammunition across ready positions, reloads and hand throws; one action per reload/fire and one shared offensive commitment.
- Preserve printed payload ratings, status/smoke penalties, friendly exposure, shared Stonewall, atomic failure and all old engine behavior.
- Add strict schemas/examples, bounded work/pages, paired source-pinned worker jobs and protected cancellation/resume/restart verification.
- PR #29 is merged; this new delivery stage remains a separate review unit and all installation stays deferred.

## 4.2-M2a physical grenade bursts and shared Stonewall (merged, 2026-12-04)

- Correct fixed-item Accuracy to preserve temporary thrower d20 penalties, including Sleep I and critical confirmation, without adding personal attribute/training ratings.
- Harden disposable interface/area acceptance with real-progress and absolute deadlines, immediate worker-exit checks and diagnostic last status; retain trial counts and production resource policies.
- Add isolated hp-area-1 over frozen hp-spatial-1, preserving all earlier engines and four-tool transport.
- Pay real draw/throw actions, one offensive commitment and finite consumable stock once per blast; use fixed item stats and one shared attack/confirmation check.
- Resolve one exposure per real 3-D body with friendly fire, actual Agility/armor/Guard/conditions/Stability and pre-blast cover.
- Execute one Stonewall HP pool, actual obstruction, full-versus-partial coverage damage and explicit nonbearing destruction/rounding tests.
- Add strict contracts/examples, source/config-pinned paired jobs, bounded work/traces and disposable protected Windows acceptance.
- PR #28 is merged. Installation remains batched; no new canon, live balance study or complete spatial/shield/collision qualification.

## 4.2-M1 current-HP positions, movement and direct delivery (merged, 2026-12-04)

- Add isolated hp-spatial-1 over frozen encounter-1 and the same HP/resource/condition resolver; preserve historical spatial-1 and all older outputs.
- Execute bounded 3-D footprints, terrain/elevation paths, exact range gates, closed sightlines, body obstruction and approved smoke/qualified endpoint rules.
- Preserve shared controller movement/actions, occupied pilot positions, actual propulsion/Hex, round upkeep and current remote-control geometry.
- Reject unsupported airborne failure instead of inventing falling/collision or free hovering; keep area/barrier/mission/tactical stages separate.
- Add strict scene/plan/query schemas, four complete requests, 44 focused tests, source-pinned paired jobs and actual disposable protected Windows verification.
- PR #27 is merged. Installation remains deferred to the final bundle; remaining 4.1 qualification gaps are not declared complete.

## M5 typed component optimizer and independent validation (review, 2026-12-04)

- Add component-search-1 over frozen encounter-1, using typed catalogue-part, actual Codex-design/fill and character-allocation/rank choices.
- Enumerate the complete bounded choice product, deduplicate physical candidates and retain explicit invalid-combination diagnostics.
- Account unique party inventory, construction stock, finished Weight, actual fuel/capacities and real attribute/SP/TP spending without changing opponents, policies, prices or grants.
- Freeze training-only selection before independent paired holdouts; preserve exact budget/tie arithmetic, separate phase metrics, source-checked checkpoints and paged receipts.
- Add two contracts, four complete requests, 28 focused tests and actual disposable Windows protected-worker/recovery validation.
- PR #26 is merged; all new installation stays deferred to the final upgrade bundle. No new canon, large balance study or complete 4.1-4.3 claim.

## M5 stationary teams and persistent waves (review, 2026-12-03)

- Add isolated encounter-1 scheduling over frozen body resolvers, with real N-body two-team rosters, controller ownership and shared action/offense budgets.
- Preserve independent actual resources and condition clocks, paid next-round autonomy, confirmed ordered targets and proper round-end outcomes.
- Carry one Session across disjoint enemy waves and optional paid utility rounds, with no automatic healing, repair or refill.
- Add entity/event-addressed paired rolls, separate sequence/visited-encounter accounting, bounded traces and source-checked checkpoints.
- Add two schemas, four requests, 36 focused tests and disposable protected Windows worker/recovery checks, including legacy build/history API compatibility.
- Defer all new installation to one final upgrade bundle per the user's preference. Burning is merged but held uninstalled; spatial/tactics, complete optimizer and medical/status gaps remain.

## M4 ongoing-body Burning and supplied extinguishing (review, 2026-12-03)

- Add isolated shared-burning-1 over frozen shared-status-1, preserving historical source/digests and the four-tool transport.
- Execute actual ordinary-fire spell/Flame Projector costs, full non-incapacitating buildup, real cover and qualified body susceptibility.
- Apply ceil(maximum ordinary HP/3) at proper body ends, normal Shimmer absorption, shared-reserve conservation and real Codex Stability failures.
- Execute paid prepared-water clears and allied reductions with immediate downgrade-clock reset; retain explicit upgrade/sharing/endpoint test policies.
- Finish owed end phases and recheck controller defeat/mutual disablement; exhausted attacks do not stop ongoing fire prematurely.
- Add three schemas, six requests, 40 focused tests and disposable native protection/recovery validation. No live deployment, new canon, large balance study or completed M4 claim.

## M4 shared restraint, Sonic and qualified counters (review, 2026-12-03)

- Add a separate shared-status-1 extension over frozen body-interface-1, preserving installed and historical behavior.
- Route sourced Freeze/Binding/Sonic through real body/controller state, cockpit cover, current-HP thresholds and actual capability requirements.
- Pay ordinary Binding with prepared Frayed Stitches from real Draped sources, including miss costs, combined nominal Channel Limit and explicit charge expiry.
- Execute qualified allied reductions, whole-captive self-escape and supplied magical hearing restoration without inventing counter check formulas.
- Add condition strategies, distinct persistent-incapacitation outcomes, Frayed accounting, immutable bounded jobs, three schemas, six examples and 46 focused tests.
- Preserve worker limits, saved records and the four outer tools. No installed release, automatic status Break, new canon or complete M4 claim.

## M4 installed body interfaces and occupied Sleep (review, 2026-12-03)

- Derive QI-VI passive implant enhancements and specialized qualification from actual installed assemblies; one bonus per system and the shared 15-source limit.
- Preserve cybernetic END/Skill and racial mana distinctions; parameterize additive biological HP penalties explicitly without inventing chronic Hex Rejection rates.
- Execute real native utility supply, Integration, shared Bandwidth and containment with no piloting discount, alias bypass, free attack or automatic hacking success.
- Route paid Sleep attacks through occupied-shell or direct-pilot status HP, preserve conditions across control changes, and apply the real controller's check penalty once.
- Add immutable bounded worker studies, strict schemas, six examples and native protection/recovery checks. Keep medical and broader status/tactical gaps explicit.

## M4 structural combat and controller transactions (review, 2026-12-03)

- Add sourced Frame/plating combat, actual controller training and immutable mechanical construction binding.
- Execute real MP/discharge/Hex, qualified remote half-cost piloting, paid autonomous activation and computation, structural failures and Codex Stability.
- Preserve independent ordinary HP and one exact shared Hero reserve across supported modes; resolve cockpit cover and bounded Anchor/upkeep fixtures.
- Add conditional Prismind training/output controls, actual Bandwidth, rapid recharge, immutable paired worker jobs and six synchronized examples.
- Keep status routing, full cybernetics, groups, spatial play, manufacture and open numerical policies explicit. No installed source or production history change.

## Sourced M3b powered-effects substage (review, 2026-12-03)

- Rebuild the unavailable December 2 effects source from current canon as an isolated technology-combat-1 extension.
- Add current-HP Burning/Freeze/Binding/Sonic state, actual eligible Disruptor field targets, selected paid ammunition and counted utility counters.
- Commit complete attack transactions atomically, including miss costs, stock, waste, actions and combined INT-only personal channel.
- Add bounded paired worker studies, source-checked resume and paged results without changing the outer four-tool transport or historical engines.
- Synchronize three schemas, four examples, focused tests, native protected-worker validation and conditional deployment gates.
- Keep unresolved timing/contest/channel/stock policies explicit. No installed release, new canon, large balance study or completed M4–4.3 claim.

## Runtime evidence and deployment protection gates (review, 2026-12-01)

- Add read-only runtime.status with actual adapter/worker process paths and complete queue counts.
- Observe Windows Job Object memory/process ceilings and priority rather than inferring them from version labels.
- Guard new releases against executable/source/protection mismatch while retaining old rollback verification.
- Add five portable tests and actual disposable Windows-worker protection assertions to the existing validator.
- No service-control endpoint, limit change, queue mutation or credential access is added.

## 4.1-M4 numerical construction substage (review, 2026-12-01)

- Add sourced mixed-material Structure/Frame and independent plating receipts, including eligible VI profiles.
- Calculate vehicle manipulation, propulsion, overload brackets, Integration and autonomous computation independently; reject missing material/size profiles.
- Preserve unique inventory and task-specific mechanics; expose explicit peak-demand/rounding controls and unsupported legality.
- Add strict schema, three executable stdio requests and eleven focused tests; no installed service or database changes.
- M4 combat/controller/Shimmer/cybernetic integration and M5–4.3 remain unfinished.

## 4.1-M3b — Technology catalogue and full matrix compiler (review, 2026-11-29)

- Bind sourced shape/material/Quality profiles to actual engineering, training and governing Weight/Handling receipts.
- Preserve independent STR/Honed/Hulking identities, construction-fixed inherent/AP, physical target memory, real hardware and fuel, explicit structural demand and unknown recipe boundaries.
- Add budget-preserving qualification/training planning and optional actual Handling reinvestment.
- Compile all five required levels, six opponents, six construction families and AP alternatives, plus a conventional war-pick control: 390 cases in bounded compatible powered plans.
- Add three read-only nested actions, fifteen deterministic/integration tests, two schemas/examples and actual stdio verification; preserve existing worker limits and historical transports/digests.
- Source update is a separate review milestone, not an automatic merge or installed upgrade; complete 4.1 and the later spatial/tactical stages remain pending.

## M1–M3a connected Windows verification (2026-11-28)

- Owner approved merging PRs #14–#16; installed worker now reports reviewed source `fc018e79036a966ead692796c94a7136c6559e1c` and the exact expected source hash.
- Actual MCP construction/current-character/powered actions execute; worker advertises `powered-1` while compatible version labels remain 4.0.0/research-1.
- Two actual 24-encounter worker studies repeat exactly; receipts/traces, first-contact AP, real 8.25 Handling, miss costs, fuel exhaustion and compatible physical fallback verified.
- Historical 6,000-encounter Vibro record retained. Main Windows suite passed all 481 tests; this small connected screen is not the full balance matrix or complete 4.1 release.
- Record sanitized source/configuration/job/digest evidence in `docs/engineering-connected-verification.json`; documentation only, no additional installation required.

## 4.1-M3a — Powered combat foundation (review branch, 2026-11-28)

- Bind current characters to real component/assembly burden, rated profiles, physical target-memory controllers and independent supplies.
- Resolve safe programmable powered attacks with atomic miss costs, Hex, genuine fallback designs, current Guard and shared Quick/Full/offense budgets.
- Provide explicit conditional Vibro/Laser/Plasma/accelerator/Overcharge/Capacitor fixtures; preserve unsupported geometry, waste routing and full catalogue qualification boundaries.
- Add bounded paired-seed worker studies, representative traces, saved-batch cancellation/resume and paged results through the unchanged four MCP tools.
- Add 36 focused tests, three schemas, two examples and actual disposable Windows worker acceptance; extend guarded stage checks conditionally.
- Preserve historical engines/digests/results and current infrastructure. Full research matrices, remaining 4.1 milestones and installed deployment remain pending.

## 4.1-M2 — Current characters and commitment checks (review branch, 2026-11-27)

- Separate current HP/d20 constructor: revised HP/Skill progression, 13 racial profiles, separate budgets and universal Accuracy/Agility/derived Poise.
- Preserve natural, enchanted, cybernetic and qualification-only attributes; enforce the shared enhancement-source ceiling and approved Mana Capacity ladder/racial exceptions.
- Add reusable deterministic Quick/Full, personal channel, one-offense, permission, maneuver and critical-confirmation diagnostics.
- Export opt-in schemas/examples through the existing four-tool envelope; numerical checks do not spend fuel or apply combat effects.
- Keep unresolved prices, benefits, Poise conversion, allowance interpretation and damage profiles explicitly experimental. No canon change, historical migration, merge or installation.

## 4.1-M1 — Numerical engineering foundation (review branch, 2026-11-27)

- Pin current upstream source/canon and document the architecture, gaps and phased 4.1–4.3 plan.
- Add bounded numerical component graphs, sourced requirement receipts, shared inventory and Weight/Handling accounting.
- Add entity/team/controller identities and atomic multicolor resource transactions with separate transfer, consumption, waste, refueling and servicing totals.
- Reproduce illustrative QV fuel/day arithmetic through deterministic resource fixtures.
- Expose opt-in nested numerical actions, schemas/examples and portable tests without changing the four-tool transport.
- No character/mecha combat, cybernetic legality, spatial/tactical execution, canon change or local installation is claimed. Release remains 4.0.0.

## 4.0.0 connected verification complete (2026-11-24)

Owner-account deployment repair installed and actual ChatGPT research invocations
verified. Adapter/worker 4.0.0, historical record retained, unchanged submission
schema, repeated live HP study, composable Deflection, exact TP substitution and
independent-seed optimization confirmed. No final numerical canon adopted.

## 4.0.0 deployment helper repair (2026-11-24)

- Fix installation-directory field shadowing install().
- Separate attempted source replacement from started services during recovery.
- Surface subprocess output and precise errors in the owner-account terminal.
- Test the actual deployment class with real disposable Git staging and rollback.

# 4.0.0 — Programmable research engine (2026-11-24)

- Versioned safe JSON expressions, dependency checks/traces and bounded event effects.
- Composable gear/Deflection, lawful construction, exact equipment TP substitution.
- Bounded optimization, tournaments/sweeps, universal ladders and immutable checkpoints.
- Persistent resumable batches and stable four-tool schema without routine rediscovery.
- Staged local deployment/recovery and current official remote-access instructions.
- Historical engines and 3.4 controls preserved; no final numerical canon.
- Development/protected-worker verification is distinct from connected local installation.

# 0.13.1 — MCP discovery envelope and adapter diagnostics

Reduce discovery schema expansion, preserve strict versioned backend validation,
and expose responding-adapter fingerprints separately from worker runtime. Add
actual stdio inspection and pre-queue rejection coverage. No combat, economy or
frozen-result changes. Regular-chat verification remains a separate requirement.
See [MCP discovery](docs/MCP_DISCOVERY.md).

# 0.13.0 — Upgrade 3.4 (November 23, 2026)

Specialty identity policies, independent requirements/scaling/fixed-AP receipts,
weapon/TP contribution controls, version-3 independent build philosophies, legal
equipment candidates/budgets, detailed purchase diagnostics and opt-in support
spending. No canonical specialty conversion or final balance values selected.
Frozen engines and v1/v2 generators preserve their historical digests. See
[Specialty weapons](docs/SPECIALTY_WEAPONS.md).

## 0.12.0 — Foundational progression (Upgrade 3.3)

- Independent base-stat/attribute conversions, explicit low starts and once-only racial rebasing.
- Independent current-level benefit curves, capped/uncapped HP and retained early-purchase receipts.
- Endpoint-preserving runtime weapon progression and optional monster-only preparation modifiers.
- Version-2 primary-first builds, separate earned/available budgets, identity/duplicate warnings.
- Thirteen-race fixtures, legal marginal-attribute comparisons and contribution/route diagnostics.
- Strict schemas, five small examples, protected-worker checks and guarded deployment synchronized.
- Historical rulesets, version-1 generation, digests, catalogue/AP and private state preserved.
- No final numerical balance values selected; see docs/FOUNDATIONAL_PROGRESSION.md.

## 0.11.0 — Flexible specialization (Upgrade 3.2)

- Optional natural 1/20 attack and confirmation overrides, sharing exact analytic/sampled rules.
- Independently configurable ordinary-HP percentage caps, static/level-scaled rank benefits,
  rejected zero-benefit purchases and explicit partial-rank diagnostics.
- Reusable schema-3 build generation across seven levels, all populations and six core hybrids,
  configurable attributes/TP ratios, legal ledgers and offensive safeguards.
- Expanded route, investment, critical, remaining HP/reserve and defeat diagnostics;
  flexible author-approved balance preferences, without forced counter cycles.
- Preserved historical digests, independent price ladders and numerical candidates;
  new worker capability gating and worker-produced version/source attestation.
- Existing guarded Windows deployment retained and strengthened. See docs/FLEXIBLE_SPECIALIZATION.md.

# Combat Lab changelog

## 0.8.0 — HP/d20 Upgrade 1 (review)

- Add isolated schema-1 `hp_d20_attack_study_v1` and `hp_d20_duel_v1`,
  strict profiles/Weight/skill validation, fixed AP, subtractive armor, analytic
  d20 probabilities, bounded sampled sequences/duels, paired uncertainty and provenance.
- Require hp-d20-1 worker capability; retain all predecessor capabilities and
  four MCP operations, queue limits, SQLite records, pacing and resource ceilings.
- Pin the independent approved experimental Codex foundation commit b6a192a;
  add strict exported schema, ready examples, regression and protected-worker checks.
- Preserve the legacy wound engine and historical digests. Excluded mechanics
  reject rather than importing legacy conversions. Source review is not deployment.

## 0.7.0 — Spatial shield foundation (review branch; not deployed)

- Added opt-in deterministic `spatial_resolution_v1`: physical/magical/energy
  classification, Ice Wall, one-roll geometric cover, explicit experimental
  damage-form policies, remote origins, prepared walls and per-target blast exposure.
- Reused existing sheet, resource, implement, Channel Limit and wound primitives.
  Kept legacy/magic/elemental/flame duel paths unchanged. Added a spatial-1 worker
  capability gate, executable/exported schemas and three tiny example scripts.
- Verification is six bounded assertion groups and JSON/static checks only.
  No Monte Carlo, matchup analysis, production submissions or deployment.
- Unapproved avoidance/partial/blast/ceramic-conflict/magic-wear values are explicit
  policies. Full group AI and elemental lifecycle adapters remain future work.

## 0.6.0 - Three-flame Pyromancy (default release)

- Add opt-in schema-2 Ordinary/Blue/White/adaptive Pyromancy and source-aware
  armor MR bypass before the existing squared defense contribution.
- Preserve ordinary Power, spell pricing, actions, independent MR, shields,
  wards, precision accuracy, shared Burning cadence and non-Pyromancy behavior.
- Permit an exact-zero experimental MR contribution to typed SR, retaining END².
- Add public expected-injury/discounted-Burning decisions, per-mode metrics,
  strict schemas, fixture generators, regression tests and protected MCP suite.
- Author approved publication to main and deployment through the existing
  launcher on November 20, 2026. The worker advertises flame-1; all 28 saved
  production experiments remain. No additional tests or canon edits were made.


## 0.5.0 - 2026-11-20 (review branch)

- Optional targeting-v1 coverage/trajectory fixtures and ordinary/precision AI
  across existing warrior, magic and elemental encounters; precision-1 worker
  capability guards against stale deployment.
- Local AR, separately selected experimental armor-MR coverage, independent MR,
  physical head-gap/Power Attack compatibility and per-location diagnostics.
- Preserve old untargeted behavior, one-offense/action/resource rules and raw
  elemental magnitude. Ongoing statuses explicitly retain whole-body typed SR.
- Add strict validation, JSON Schema, controlled primary/material/progression
  fixtures and protected Windows worker validation. No Mystaria Codex edits.

## 0.4.0 — 2026-11-19

- Opt-in elemental schema 2 and `elemental-2` worker capability on the existing
  experiment types and four MCP tools; schema-1 and original attack regressions retained.
- Shared status pools and event pipeline for Fire, Ice, Water, Lightning, Air,
  Hex and Acid, plus Toxic tracking without invented poison effects.
- Wakecraft Water/Ice Stab/zero-damage Freeze, conversion, action-bound Cleanse,
  pre-defense incoming-Power Shatter and simulation-only Sharpness.
- Finite elemental contact media/Leywells, Mixed/Full ladder, typed defenses,
  Hearthiron QV fixtures, tactical policies and named paired controls.
- Strict explicit policies for unresolved rules, bounded traces, expanded metrics,
  reproducibility tests and protected disposable-worker validation.
- Latest retrieved Codex main: `895b1729da172c7f60065f908a9b955e68c4846c`.
  No Codex files changed; this release does not approve numerical rules or parity.

See [elemental engine](docs/ELEMENTAL_ENGINE.md) and its validation report.

## 0.3.0

Existing conditional spellcasting engine, implements and finite casting resources.
Historical details remain in README and docs/MAGIC_EXPERIMENTS.md.
# 0.9.0 — HP/d20 Upgrade 2 (November 23, 2026)

- Deployment follow-up: preserve Python diagnostic quoting under Windows
  PowerShell 5.1 using stdin transport, with four actual PS5.1 regression tests.

- Isolated schema 2 / hp-d20-2; hp-d20-1 arithmetic, sampler and golden digests preserved.
- Full Both-stat STR+DEX scaling and construction-fixed penetration recalculation.
- Landed natural-20 threats, independent confirmations with identical actual totals,
  post-armor critical doubling; unreachable defense does not auto-hit.
- Explicit experimental Coordination strengths 1..4 and none/fixed/adaptive turn
  policies, initial stances, outside-permanent-cap treatment and inspected traces.
- Strict/exported schemas, controlled examples, protected-worker regression checks
  and source-only guarded deployment procedure updated together.
- No operative canon/equipment catalogue changes or automatic deployment claim.
# 0.10.0 — Training economy and asymmetric combat experiment

- Isolated schema 3 / training-1 on existing HP experiment names; frozen versions remain.
- Explicit Attribute/SP/TP budgets, escalating unbounded training ladder and configurable effects.
- Hero/ordinary populations, reserve/Break, normal/critical one-hit and status/resource metrics.
- Legal roster, deterministic tests, protected worker verification and sanitized calibration exports.
- Guarded source-only deployment and explicit connected discovery verification procedure.
- Candidate coefficients remain experimental; numerical balance is incomplete.
