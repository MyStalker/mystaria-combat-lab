# Mission sequence isolation - 4.3-M3a

Read docs/HP_MISSION.md before editing hp-mission-1. Freeze prior engines,
including hp-team-1; each encounter is an unchanged hp-team-1 trial whose party
state is replaced by the carried values before the first event. Apply only the
approved travel pace, MP/sleep recovery, knockout, field repair, refuel and fuel
density rules; carryover scope, proration, repair tariff and outcome are
labeled tests. Nothing refills without a declared step. Sync exports/API/worker
and validate_hp_mission.py; retain every gate. No exploration, hazards,
installation, resource or canon changes.

# Linked team coordination isolation - 4.3-M2b

Read docs/HP_TEAM.md before editing hp-team-1. Freeze prior engines, including
hp-planning-1 and hp-links-1. Coordinators compare the frozen default plan with
one plan restricted to marked or unmarked hostiles; focus/spread weights, mark
content, same-round use and zero tariff are labeled test policies. Marks are
positions only and never grant attack permission; no coordinators replays links
exactly. Sync exports/API/worker and validate_hp_team.py; retain every gate. No
lookahead, installation, resource or canon changes.

# Cipherlight contact link isolation - 4.3-M1e

Read docs/HP_LINKS.md before editing hp-links-1. Freeze prior engines, including
hp-countersensors-1. Apply only the approved Transmitter/Receiver/Transceiver
roles, sender-owned broadcast Range by Quality times size factor and the Line of
Light wall limit. Path blocking by bodies, clear air, same-round content, zero
tariff and listener investigation are labeled test policies. Relayed rows stay
identity-free and never grant attack permission; empty shares replay
countersensors exactly. Sync exports/API/worker and validate_hp_links.py; retain
every gate. No relays, Prismind transit, installation, resource or canon changes.

# Countersensor concealment isolation - 4.3-M1d

Read docs/HP_COUNTERSENSORS.md before editing hp-countersensors-1. Freeze prior
engines, including hp-sensors-1. Apply only the approved tier max(0, Quality +
equipment size - target size), higher-tier defeat of the matching mechanical mode
and the natural-perception boundary. Equal/lower checks, owner-only coverage,
non-stacking, declared body sizes and tariff are labeled test policies. Never
reveal tiers or owners to the observer; empty countersensors replay sensors
exactly. Sync exports/API/worker and validate_hp_countersensors.py; retain every
gate. No holograms, Counterwave bonuses, installation, resource or canon changes.

# Handheld sensor contact isolation - 4.3-M1c

Read docs/HP_SENSORS.md before editing hp-sensors-1. Freeze prior engines,
selectors and schedulers. Sensors are actual owned, equipped handheld assemblies;
apply only the approved ranges, Echosounder detail tiers, Mana Sensor wall limit
and Sonic 0.5x acoustic scramble. Contacts carry position and footprint only,
never identity, team, sheets, intent or RNG. A contact may choose one investigation
step for an idle approach actor and never grants attack permission. Matched
Quality, tariff, obstruction and mana-target choices are labeled test policies.
Preserve exact disabled replay, bounded geometry and source-safe recovery. Sync
exports/API/worker and validate_hp_sensors.py; retain every gate. Countersensors,
fusion, machine feeds and broader communication stay open. No installation,
resource, credentials, old-record or canon changes.

# Multi-core worker policy - author direction, December 9, 2026

The author asked for more CPU cores and no deliberate pacing sleep. The engine is
CPU-only; never claim GPU/VRAM acceleration. combat_lab/resources.py owns the
process count, Job Object process limit and commit ceiling; validators and the
deployment evidence gate compare against it. combat_lab/parallel.py must return
results in trial-index order so digests, checkpoints, cancellation and resume
equal single-process execution; tests/test_parallel.py and the recorded research
acceptance digest guard this. New job types may opt in only through the same
ordered scheduler. Below-normal priority, the 4 GiB coordinator target, single
coordinator/queue, seeded reproduction and installation deferral are unchanged.

# Bounded geometric planning isolation - 4.3-M2a

Read docs/HP_PLANNING.md before editing hp-planning-1. Freeze prior engines,
selectors and schedulers. Pass only restricted awareness, own authored preferences
and whole-footprint public goal anchors to the pure scorer. No Session, hidden
sheets/current positions, intentions, future RNG or native counterfactual probes.
Bound offsets/modes/paths and both normal-sight/weapon rays before queueing. Utility
units are preferences, never damage/accuracy bonuses or racial INT. Select one
move, recheck natively once and refresh actual offense after all paid controls/
reports; no hidden-block or post-roll retry. Preserve current-sight attacks,
shared actions, prior memory fallback, exact disabled replay and source-safe
recovery. Sync exports/API/worker and validate_hp_planning.py; retain every gate.
Machine sensors, broader reasoning/remaining mechanics and final release stay open.
No installation, resource, credentials, old-record or canon changes.

# Sight memory and paid-report isolation - 4.3-M1b

Read docs/HP_AWARENESS.md before editing hp-awareness-1. Freeze prior engines,
selectors and schedulers. Cache only actual sight snapshots with provenance and
bounded TTL; never track hidden current positions/sheets, intent or RNG. Reports
copy fresh direct sightings only, never caches, and spend the authored shared
action before actual delivery checks. Preserve qualification, range, normal
sight/eyes/mouth/consciousness boundaries, no refund/retry and actual arrival time.
Memory can select an investigation step; it grants no blind attack permission.
Reset fresh-trial state, preserve exact disabled replay and source-safe recovery.
Synchronize exports/templates/API/worker and validate_hp_awareness.py; retain all
earlier gates. Communication/TTL tariffs are research inputs, not canon. Machine
sensors, broader communication/reasoning and final release acceptance remain open.
No installation, resource-limit, saved-record or canon changes.

# Observer-local physical tactics isolation - 4.3-M1a

Read docs/HP_TACTICS.md before editing hp-tactics-1. Freeze every prior engine and
scheduler. Keep the pure selector restricted to validated observer-own state,
visible bodies and explicitly public static map. Never pass Session, hidden
positions/sheets/resources/intentions, future RNG, machine sensors or team feeds.
Preserve normal-vision smoke/eyes/cockpit boundaries, actual source qualification,
shared action costs, native execution rechecks and no hidden-block retry. No
powered/spell/Hardlight or racial intelligence equivalence. Reset trial memory;
bound decisions, diagnostics and geometry. Synchronize exports, API/worker,
recovery and validate_hp_tactics.py; retain all earlier gates. Empty actors use
the preceding scenario mode. Full M1/M2 and release acceptance remain open.
No installation, resource-limit, saved-record or canon changes.

# Reusable objective scenario isolation - 4.2-M3a

Read docs/HP_SCENARIO.md before editing hp-scenario-1. Freeze prior engines and
the native scheduler. Goal predicates are explicit research inputs, not new
canon, permissions or tactical AI. Preserve actual identities/footprints, distinct
controller Hold credit, paid operation/movement, independent escort proximity,
round-end failure precedence and all owed body clocks before outcomes. Empty
goals use the native scheduler exactly. Keep exports/templates, API/worker,
checkpoint/recovery and validate_hp_scenario.py synchronized. Keep every earlier
CI/staging gate and final acceptance requirements; source publication is not
deployment. Remaining M2 areas/shields/structures and full spatial/tactical work
are not complete. No installation, resource or old-record changes.

# Environmental incident isolation — 4.2-M2k

Read docs/HP_ENVIRONMENT.md before editing hp-environment-1. Freeze earlier
engines. Incident distance/DC/impact/material access must be sourced; never infer
collapse permission, failed-flight landing or prepared defenses. Preserve fall
Break, one actual area Reflex/body, reachable safety, persistent rubble separate
from restraint, conscious Buried II struggle, shared actions and no second Guard
sacrifice. Timing/cover/pressure and unresolved terrain are explicit tests. Sync
nested exports and run validate_hp_environment.py plus full native acceptance.
This rebuild corrects an unsupported prior environmental publication claim.
No per-stage installation, resource change, old-result migration or new canon.

# Combined defense isolation — 4.2-M2j

Read docs/HP_DEFENSE.md before editing hp-defense-1. Preserve every older engine,
including standalone hp-hardlight-1. One independently validated manifest and one
ledger own all actual source, field, armor, shield and HP state. Matching raw BR,
native armor/critical, finite shield and native HP/Guard ordering is an explicit
research policy, not newly approved canon. Preserve independent hybrid buildup,
complete per-attack enhanced tariffs, pre-damage blast snapshots, actual hand/stock
and controller budgets, continuous links and atomic failures. Never make ongoing
status ticks or internal/structural packets into new crossing attacks. Keep all
nested schemas/examples synchronized; add validate_hp_defense.py to full native
acceptance. Merged in PR #38 after full native CI; it stays uninstalled until the
final bundle. No resource changes or per-stage deployment.

# Hardlight loadout research isolation

Read docs/HP_HARDLIGHT.md before editing hp-hardlight-1. Keep the preexisting
spatial/area/launcher/barrier/projection/interception/collimation/hostile/projector
engines frozen. Separate Armor, Shield and Weapon Gadgets/Mounts remain actual
accounted hardware; one coordinated control never adds attacks or merges costs.
Retain exact internal rational fuel and full shared-ledger atomicity. No shape or
reactivation can refresh same-turn shield HP. Shield ordering/floor/refresh, fitted
coverage and construction qualifications are tests, not newly approved canon.
Synchronize nested schemas/examples and run validate_hp_hardlight.py with independent
schemas plus full native acceptance. Source publication is not deployment; preserve
existing PC limits and final-bundle installation deferral. Merged in PR #38 with
the workflow changes after full native CI; never claim native acceptance for later
changes without fresh successful evidence.

# Bundled development workflow — author direction, December 6, 2026

Read docs/DEVELOPMENT_WORKFLOW.md for the current iteration and CI policy.
Build coherent milestones, use focused tests during implementation, and perform
one complete native acceptance cycle for each finished source bundle. Reuse a
verified complete checkout and fetch changes rather than redownloading it.
This supersedes per-small-step full-test wording below for development iteration
and prose-only status updates; it does not weaken final acceptance, source identity,
historical preservation, guarded installation or the author's bounded old-shield test limit.

CI now pins every job to the same event commit, preserves every old full command,
and runs isolated Windows acceptance lanes in parallel with the full unit suite.
Only explicit prose paths get lightweight checks. Main merges reuse full PR
acceptance only with successful same-repository exact-tree evidence and matching
validation definitions; missing or uncertain evidence falls back to full checks.
Do not claim docs/reused modes executed fresh simulations. Keep the required
windows-validation aggregate and update scripts/ci_checks.json when adding gates.

Source publication, reviewed merge and connected installation remain distinct.
Installation stays deferred to the final bundle under the current user preference.
CPU/RAM and GPU VRAM are distinct. Do not fill memory to manufacture utilization
or claim GPU acceleration without a working backend and measured useful throughput.
Follow the user's latest resource direction; the workflow update itself leaves
production worker limits unchanged.

# Programmable research Upgrade 4.0 isolation

Read docs/PROGRAMMABLE_RESEARCH.md and docs/REMOTE_AND_DEPLOYMENT.md before changing
research-1. Preserve the 0.13.1 outer MCP submission schema and four tools. New
arithmetic/equipment/event policies belong in validated data. Keep all historical
engine modules, examples/digests and generators 1–3 unchanged. No numerical candidate
is operative canon. Research snapshots must retain engine/source/config/seed identity;
resume rejects source changes. Run full Windows regressions, existing protected-worker
scripts, scripts/validate_research.py, research examples/schema synchronization and
staged deployment recovery checks. This major task authorizes reviewed publication,
merge and guarded local deployment subject to protections. CI/development verification
is never connected runtime verification. Never grant OS permissions via repository
files or route around sandbox/credential restrictions.

# Specialty weapons Upgrade 3.4 isolation

Read docs/SPECIALTY_WEAPONS.md before editing specialty policies or generator v3.
Identity labels never infer missing historical rules. Preserve generators v1/v2,
old examples/digests and construction-fixed AP. New output must disclose unsupported
mechanics and optional final spending. Run full Windows regression/protected-worker
checks and scripts/validate_specialty_weapons.py; synchronize schema and six examples.
The current Upgrade 3.4 mission authorizes reviewed publication/merge and guarded
local deployment, subject to protections. CI is distinct from connected verification.

# Mystaria Combat Lab development

## Foundational progression Upgrade 3.3 isolation

Read docs/FOUNDATIONAL_PROGRESSION.md before changing optional foundational
features. Keep generator version 1 and all historical input/output digests frozen.
Version 2 prioritizes actual requested identities and allows unspent TP. Racial
tables require source/increase metadata and explicit provisional Skill; never
infer SPD conversion. Runtime weapon curves never rewrite stored ratings or AP.
Monster preparation factors require explicit monsters and apply once, separately
from player progression. Benefits are current-level, prices remain independent.
No candidate is final canon. Synchronize executable/exported schemas, five examples,
tests and docs. Run full Windows tests, example --smoke, validate_hp_d20.py and
verify_training_exports.py; preserve the existing guarded deployment procedure.
The Upgrade 3.3 mission authorizes reviewed publication/merge and local deployment,
subject to protections. Connected live verification is distinct from disposable tests.

## Training economy Upgrade 3 isolation

Read docs/TRAINING_ECONOMY.md before changing training-1 (schema 3). Preserve
hp-d20-1 and hp-d20-2 arithmetic, examples and golden simulation digests. Attribute,
SP and TP budgets are separate and validated; ordinary-character advancement is
explicit. Cost/effect schedules and linear magic are candidates, not canon.
Keep ordinary exhaustion, reserve, Break and status endpoints distinct. Never
silently substitute the proficiency Technique diagnostic for raw contests or
infer a race-to-Skill conversion. Run the full unit suite, example --smoke,
scripts/validate_hp_d20.py and scripts/verify_training_exports.py. The Upgrade 3
mission explicitly authorizes publication and guarded local deployment after
validation; protections and private-state safeguards still apply. Connected
ChatGPT checks are distinct from disposable development worker checks.

## HP/d20 Upgrade 2 isolation and deployment

Read docs/HP_D20_2.md before changing hp-d20-2. Preserve the hp-d20-1 modules,
manifest and exact example digests. Schema 2 selects separate versioned modules;
Coordination strengths/policies remain experiments, never approved numerical canon.
Run the full unit suite, example --smoke and scripts/validate_hp_d20.py; the last
script covers both HP versions in a disposable protected worker. Publication and
deployment are separate. Live source updates, launcher Stop/Start and connected
smoke checks require explicit deployment authorization, as supplied by the
November 23 Upgrade 2 task; routine synchronization alone does not authorize them.

## HP/d20 experimental isolation

Read docs/HP_D20.md before changing hp-d20-1. Keep the approved Batch 1
replacement prototype separate from every legacy wound/magic/spatial mode.
Reject unsupported maneuvers and missing equipment conversions; no implicit
material/Quality, shield, Shimmer or initiative conversion. Preserve old digests.
HP schemas and discovery exports/examples must agree. Run the unit suite,
scripts/validate_examples.py --smoke and scripts/validate_hp_d20.py in disposable
state; never submit development jobs to the connected queue or restart services.
Major engine extensions require review; publication is not deployment.

## Spatial shield foundation

Read docs/SPATIAL_COMBAT.md before changing spatial-1. This opt-in deterministic
delivery mode has explicit avoidance, blast, material-conflict and magic-wear
policies. Preserve old duel digests and the distinction between physical solids
and wound-free anchored energy shields. Do not infer canonical AoE formulas.
The November 20 shield upgrade explicitly limits verification: use
`python -m unittest discover -s tests -p test_spatial.py -q` and
`python scripts/validate_examples.py` (without --smoke). This task-specific author
limit supersedes broad simulation/worker checks below for this upgrade. No live
queue submissions or service restarts. The review branch's CI mirrors that limit.

## Three-flame compatibility

Optional per-combatant `pyromancy` fields require schema 2 and a flame-1 worker;
exact-zero typed-SR MR weight requires flame-1 on either magic schema. Read
docs/THREE_FLAME_PYROMANCY.md. Preserve old untargeted/targeted digests, the END²
foundation, finite MP/medium, actual shields and independent MR. Only the armor
share of direct-impact MR may be bypassed under the current experiment. Local
coverage precedes bypass; square the resulting MR once. Never apply this to SR
or physical AR. White contributes/refreshes no Fire and does not extinguish it.
Blue's half buildup is canon; bypass percentages, White and typed SR are not.
Run scripts/validate_flames.py for protected local MCP/worker verification.
This is disposable development execution, not live deployment or a restart.

## Precision targeting compatibility

The targeting-v1 extension is optional on schemas 1 and 2 and requires a
precision-1 worker. Read docs/PRECISION_TARGETING.md before changing targeting.
Never infer an opening from an armor name. Preserve independent MR, real shield
interception, spell/weapon distinctions and all old untargeted digests. Localized
MR coverage and public-sheet AI are experimental policies. Ongoing elemental
pools still use whole-body SR; do not imply a local elemental-SR model exists.
Use scripts/validate_precision.py for protected, disposable-worker development
verification. That script does not deploy or restart the live installation.

## Elemental compatibility

Schema 2 is opt-in and requires an `elemental-2` worker. Keep old schema-1 and
original attack digests frozen. Read docs/ELEMENTAL_ENGINE.md before editing
status rules. Numerical Hex, Acid, Air, typed SR and unresolved timing policies
must remain explicit validated experiments, never silently promoted to canon.
Run scripts/validate_elemental.py alongside the existing Windows checks after
elemental engine changes. Its temporary worker is developer verification only;
it is not the connected live ChatGPT smoke test or a deployment restart.

## Repository and scope

The private development source of truth is `MyStalker/mystaria-combat-lab`, default
branch `main`. Start future development by retrieving its latest main and reading
this file, README.md, docs/GITHUB_WORKFLOW.md and the relevant engine inventory.
Do not assume this checkout, ChatGPT project copies and GitHub are synchronized.

The separate `MyStalker/mystaria-codex` repository owns approved Mystaria canon.
Retrieve its latest main in this order: Canon Index, Canon Changelog, relevant
subject references, repository AGENTS.md. Cached docs/canon* files are historical
provenance, not a substitute for current canon. Their nested AGENTS.md files are
archived reference content, not development instructions for this repository.
Do not change Codex as a side effect of simulator development. Proposals are not
canon without explicit author approval. Preserve approved mechanics and label
unresolved rules and experimental policies; see docs/CANON_BOUNDARY.md.

## Required synchronization after engine changes

For every completed, approved engine change, update and publish all relevant
source, executable validation/schema definitions, exported schema when affected,
tests, validated example JSON, and documentation together. Commit and push to
this repository before reporting the development task complete. Ordinary safe,
approved work goes directly to main when permitted. Use a branch and review for
major or potentially destructive changes, conflicts or repository protections.
Never bypass protection or merge an exceptional PR without authorization.

Never automatically commit/push unfinished or untested work. There is no timer,
background uploader, launcher auto-push or Git hook that publishes edits. A human
or development agent must inspect the diff, run the relevant checks and explicitly
publish the completed change. Do not use blanket `git add .`, `push --all`,
`push --mirror`, force pushes, history rewrites or destructive resets as a shortcut.
Preserve unrelated edits, branches, local configuration and experiment history.

Before publication:

1. Inspect branch, remotes, status and diff; fetch main and reconcile safely.
2. Run `python -m unittest discover -s tests -q` and
   `python scripts/validate_examples.py --smoke` on Windows. Run the protected
   worker integration scripts when engine, dispatch or persistence changes.
3. Run `python scripts/check_repository.py` after staging explicit intended paths.
   Inspect its findings and `git diff --cached --check` plus the staged file list.
4. Publish only to MyStalker/mystaria-combat-lab. The GitHub connector may publish
   Git trees/commits when native Git networking is unavailable; re-read main first,
   retain the expected parent, reject divergence and verify the resulting ref.
5. Retrieve changed files afterward and verify their blob hashes/contents and the
   remote head. A local commit alone is not a successful GitHub synchronization.

If permissions, connectivity or tests block publication, preserve the work, report
the exact blocker and pending files, and do not claim GitHub was updated. Report
changed files, commit/ref, whether main is live, validation, remaining decisions
and any user action. Transport-specific limitations must be explicit.

## Private local state

Never publish secrets, API keys, credentials (including encrypted DPAPI blobs),
authentication headers, tunnel profiles/IDs/configuration, local databases,
runtime records, logs, shortcuts or temporary experiment output. Keep .gitignore
current. Existing runtime data lives outside the checkout under LOCALAPPDATA;
the existing tunnel profile lives under APPDATA. Preserve both. Do not relocate,
read out credentials, restart the user's services or change resource limits as
part of a routine Git synchronization.

Curated sanitized reproducibility reports, source provenance and deliberately
reviewed example JSON are versioned. Raw experiment history remains local. Do
not regenerate or publish the one-time archives/pre-github-history.bundle after
ordinary changes; it preserves the audited original pre-GitHub Git history.

## Experiment interface and safety

ChatGPT through the connected Mystaria Combat Lab MCP remains the experiment
control interface: submit_experiment, experiment_status, experiment_results and
cancel_experiment. No separate experiment GUI. Never fabricate results or silently
replace unsupported mechanics. Developer test harnesses use disposable data and
do not manage the user's live queue. Preserve the below-normal single coordinator
worker and its ordered simulation processes, the shared resource policy, memory
ceilings, cancellation, seeded reproduction, old records and legacy seed-42 regression.
