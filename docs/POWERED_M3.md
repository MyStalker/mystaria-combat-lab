# 4.1-M3a: executable powered combat foundation

Originally reviewed as `powered-4.1-m3` above M2 and M1. PRs #14–#16 are now
merged and installed source `fc018e79036a966ead692796c94a7136c6559e1c` is
[connected-verified](engineering-connected-verification.json).
The release identifier stays 4.0.0; new execution is opt-in `powered-1`, config
version 1. This is the first M3 submilestone, not a completed 4.1 release.

## Shared resolution and scope

`Session` joins the actual M1 assembly/resource receipts and M2 character/profile
receipts. One kernel handles explicit stationary attack/charge events and worker
duels. Weapon behavior consists of bounded safe expressions and generic after-hit
effects (`remember`, `armor_loss`, `er_loss`), rather than family-specific Python
damage handlers. No arbitrary callbacks, code evaluation, new RNG or GPU is used.

Each actor has independent HP, reserve, Guard state, action budgets and metrics.
Effects/memory use stable entity/component IDs. Scripts can name several actors;
automatic scheduling is deliberately limited to two duelists until M5 implements
teams, controller allocations and encounter objectives. Positions, range, area
effects, interception and movement are unsupported. These fixtures explicitly
assume an eligible in-range direct target; they do not approximate geometry.

| Boundary | Enforced invariant |
|---|---|
| Character and engineering identities | Same actual self-controlled biological/hybrid actors; mechanical/control execution deferred |
| Equipment and assemblies | Every equipped item and assembly linked; unique finished hardware burden matches the current character's Weight or Handling receipt |
| Shared parts | Same component counted once; shared assemblies grouped in one equipment link; no duplicate Weight/Handling charge |
| Powered profile | One real inherent-damage/AP component, actual required module classes, owned assembly and compatible accessible supply |
| Unpowered fallback | Explicit physical profile matching a rated actual weapon body; pure emitters have no fallback |
| Resource pool | External capacity/discharge/recharge match a distinct physical component; one actual personal reservoir per character |
| Attunement | Physical controller identity owns memory across attack profiles; one consistent assembly/capacity/replacement policy per controller |
| Commitment | M2 Quick/Full, personal CL and one-offense budgets; externally supplied output still pays actual supply/discharge/containment requirements |
| Payment | Damage/effect formulas validate and evaluate before atomic payment; misses spend fuel; failed transactions leave pools unchanged |
| Recovery | Encounter reset is explicit; no sequence, repair, refueling or implicit adventuring-day restoration is offered |

Construction feasibility is conditional on supplied sourced requirements. Caller
ratings and provenance are not independent certification of complete material,
Quality, structural Strain, tempering, Mastercraft, module compatibility, prices
or equipment anatomy. Every receipt reports `canonical_legality_certified:false`.

## Data contracts and MCP requests

The existing four tools and outer 0.13.1 transport schema are unchanged. Submit
the existing envelope with `experiment_type:hp_d20_duel_v1`, seed 0, trials 1,
configuration schema 4/ruleset `research-1`, request API version 1:

| Nested action | Payload | Result |
|---|---|---|
| `powered.specification` | `{}` or `{"section":"scene"/"script"/"plan"}` | Versioned schema, limits and unsupported mechanics |
| `powered.resolve` | `config_version`, `scene`, `events` | Read-only deterministic construction, resource and attack trace with complete configuration/source identity |
| `powered.job.submit` | `{"plan": ...}` | Persisted bounded paired-seat duel study; requires an online matching `powered-1` worker |
| `job.status`, `job.cancel`, `job.resume` | `job_id` | Existing job lifecycle; exact recorded version/source required for resume |
| `job.results` | `job_id`, optional `view`, `offset`, `limit` | Summary or paged `cases`, `receipts`, `traces`; 1–4 cases per page, at most 1 MiB |

`scene` contains M2 characters, M1 engineering, equipment-to-assembly links,
pool-to-component links, weapon bindings and explicit policies. A binding provides
cost, operating requirements, Accuracy, AP, raw/delivered damage and after-hit
expressions. Context includes the actual profile's inherent/attribute/training/AP,
current target HP/armor/ER, action/firing mode/Overcharge, component ratings and
attunement state. Supply shares sum exactly to one; transfer is distinct from use.

`events` are ordered attacks with explicit d20/confirmation results or capacitor
charging. The scripted path is for deterministic diagnostics, not Monte Carlo.
`plan` contains an immutable base scene/two declared strategies, bounded patch
cases, even trials, seed, rounds, representative traces and a work ceiling. It
reuses EventRolls with reversed seats in paired trials. Initiative uses Agility;
ties favor the first seat, reversed in its paired trial. Policies are static and
declared; no tactical intelligence or hidden-information model is claimed.

Ready envelopes: [contact trace](../examples/powered-4.1-m3/contact_trace.json) and
[QI prototype screen](../examples/powered-4.1-m3/qi_prototype_screen.json).
Executable/exported schemas are synchronized by `scripts/build_powered_examples.py`.

## Source boundaries and experimental controls

Current authority is Codex `4379a4d86f7837f02fd61eec6b5fb975fbb0e524`, pinned in
`powered-canon-manifest.json`. Approved behavior, approved working references and
unresolved numerical choices remain distinct:

| Template | Implemented behavior | Qualification / policy boundary |
|---|---|---|
| Vibro | First successful contact, including fully mitigated contact, attunes; later baseline AP ×2; no exponent; real target memory and powered misses | ×1.5/1.75 and oldest/refuse replacement are experimental; remote attunement and multi-device memory allocation unsupported |
| Basic QI package | Rapier body 6 + Drive .75 + Codex .5 + Cell .5 + Filter .25 + Sensor .25 = 8.25 Handling; no extra Orb for one local target | Approved working construction reference before reinforcement; not fully qualified structural engineering |
| Lightweight / Reinforced | Body 3/9 plus actual hardware 2.25 = 5.25/11.25 Handling; inherent/AP changes fixed at construction | Inherent/AP table and rounding remain disclosed working candidates; no runtime AP recalculation |
| Laser | Direct eligible contact uses ER; Sunder half reference Piercing AP, additive natural/equipped armor reduction to zero, no training erosion; resets between encounters | Melee/in-range fixture only; attenuation waits for geometry; focuser present with explicit experimental weight |
| Plasma | Doubled applicable ER; if some damage survives, adds 10% ordinary maximum HP; ordinary critical doubles post-mitigation result | Working reference; configurable 5/7.5/10% through expression parameter; containment module present with experimental weight |
| Accelerator | Matter Core/ignition/projectile-delivery hardware; no ordinary ammo depletion; no personal attribute damage; Burst ×3 MP/+2 Accuracy, concentrated auto ×5 MP/+25% inherent | Both modes Full-only, one attack; sweep and payload ammunition deferred; module weights/recipe qualification experimental |
| Native Overcharge | Explicit normal/max(2,2×normal)/max(4,4×normal)/max(8,8×normal) tariff; eligible inherent output ×1/1.25/1.5/2 | Attribute/training/fixed secondary effects unchanged; real output-rating check; absolute rating/Strain fixture experimental |
| Capacitor | Actual .75 Weight and 7.5 MP QI working reference; one charging action per turn, source and receiver rates respected; no transfer Hex/double spend or intrinsic damage multiplier | Initially empty; external charging only; clock begins first charge; stale charge rejected instead of inventing expiry waste; personal charging deferred |

The illustrative .25-MP attack consumes actual Codex fuel and produces declared
Hex even on a miss. It has 30 capacity-limited attacks from 7.5 MP, subject to
other requirements; the executable fixture does not promise 30 turns of victory.
The Rapier inherent 50/AP 28 comes from the equipment-conversion **working
candidate**. Armor 20/60, burden 8, trained benefits/prices, .5 DEX contribution,
internal support rating 4, containment transfer rates, ordinary material consumed
and abstract component costs are integration controls, not new canon.

Guard activation overflow selects `carry_test` or `discard_test`; resource rates
use the declared `shared_round_test` clock. `reject_transaction_test` containment
policy explicitly rejects overflowing operations atomically. Canon overflow may
escape into the environment and expose nearby entities; this milestone has no
exposure/Hexed/environmental routing and does not claim that rejection is that
canonical behavior. Expired capacitor charge is likewise unsupported until an
expiry-waste policy can account for it. Capacitor-to-capacitor charging is rejected
until charge-age routing exists, preventing transfers from extending a one-minute
buffer indefinitely. No environmental waste is silently erased.

## Worker, checkpoints and local protections

The protected single Windows worker retains its priority, pacing, memory limits,
control/cancellation and SQLite tables. New `powered_job_v1` snapshots retain
engine/source/config/seed identity. Batches of 16 use the existing research batch
table; cancellation/resume reproduces the uninterrupted simulation digest.
Historical jobs/results/checkpoints are not migrated or relabeled. The worker
keeps capability `research-1` and additionally advertises `extensions:["powered-1"]`.
Admission rejects old/stale/mismatched adapter-worker source. Publication is not
installation. The guarded installer conditionally runs each milestone validator
present in the reviewed checkout and checks its required runtime extension.

Hard ceilings: 16 scripted actors, 32 weapon bindings, 256 events, 8 cases,
10,000 trials/case, 20,000 encounters, 200 rounds, 50 million conservative work
units, 2 million construction-expression steps, 32,768 effect steps/action,
240,000 request bytes, 8 MiB stored result. Representative traces retain at most
96 events/64 KiB per trial and two trials/case. Conservative admission includes
all expression branches, component/pool context and result growth. Split larger
studies; no unrestricted parallelism or new machine requirements are introduced.

## Review and next submilestone

See [validation](POWERED_M3_VALIDATION.md). Required native gates include full
regressions, historical digests, old protected-worker acceptance, recovery tests
and the new actual disposable worker/MCP checks. No live installed queue or
service is used by the validation harness.

The 96-encounter QI screen exercises real hardware, fuel and representative event
traces under explicit conditional fixtures. It is **not** the corrected complete
experiment `af207adc-cc40-4fce-8f72-5a9b70cf4102`. M3b must source/qualify the
level 5/25/50/75/100, conventional/Honed/Hulking/Vibro and armor/opponent matrix,
provide lawful capacity reinvestment controls and run bounded balance studies.
Other technology families/statuses/special ammunition remain future M3 work;
machine/control/cybernetic catalogue legality is M4, stationary teams/sequences
and optimization M5, geometry 4.2 and optional tactical reasoning 4.3.

The owner approved merging and guarded installation of completed M1–M3a after
review. Actual connected checks are recorded separately from development tests.
Future milestones still require their own release gates and deployment review.
