# Typed component search

`component-search-1` / `component_search_job_v1` adds a bounded 4.1-M5 search
runner over unchanged `encounter-1` combat. It enumerates explicit choices,
reconstructs actual inventory and characters, rejects infeasible combinations,
and compares qualified candidates with paired training and independent holdout
trials. The four outer tools, `research-1` and version `4.0.0` are unchanged.
This stage is development source for review; installation is deferred.

## Interface

| Action | Behavior |
|---|---|
| `component.search.specification` | Strict plan or dimension schema, limits and unsupported mechanics |
| `component.search.prepare` | Read-only qualification and paged candidate receipts, including rejected choices; zero trials |
| `component.search.job.submit` | Queue a source-pinned two-stage search on the protected worker |
| Existing `job.status/results/cancel/resume` | Progress, paged summary/receipts/traces and identical-source continuation |

Two exported contracts are in `schemas/component-search-v1-*.schema.json`.
Four complete requests in `examples/component-search-4.1/` demonstrate
preparation, frame/Codex combinations, TP reinvestment and enemy-wave studies.
Example UUIDs must be replaced for new submissions.

## Search choices

| Dimension | Variable input | Preserved contract |
|---|---|---|
| `machine_part` | Actual part material, Quality, size/design or explicit hardware demand; declared stock, abstract cost and provenance | Same owned component ID and catalogue family; source profile derives Weight/HP/output; actual recipe, inventory, weapon MP and computation bindings requalify |
| `codex_design` | Standard, Reservoir, Pulse or Rapid-Cycle design and explicit initial fill fraction | Same actual Codex, Quality, size, color proportions, Weight, ownership and construction; frozen resolver verifies derived capacity/discharge/recharge |
| `character_training` | Whole base attribute allocation and purchased ranks | Same body, level, race, grants, enhancements, SP permissions, equipment, prices, benefits and combat policies; real character constructor checks all spending and qualification |

Search targets belong to the first team's actual party. Party machine operators
must be in that budgeted party. Dimensions cannot overlap the same physical
component or character. There are no arbitrary patches, enemy changes, policy
knobs, free proficiency aliases or new formulas. Strategies and utility choices
stay fixed, so this is construction search rather than tactical AI.

Part replacements update both the recipe and actual engineering component.
The source catalogue determines their real finished Weight and numerical
properties. Actual Fabrication/Mastercraft and declared Quality ceilings apply.
Unknown materials and inconsistent references reject. Reservoir hardware other
than existing Codex designs is not retuned through a generic part override.
Missing manufacturing recipes, physical stock costs and learned Craft ladders
remain conditional; a feasible receipt is never a complete legality certificate.

The unchanged body constructor derives implanted attributes before rebuilding
operator Integration. A higher purchased attribute therefore grants only its
actual qualified benefit; it does not overwrite controller attributes directly.

## Budgets and accounting

One fixed budget covers the entire actual first-team party. Every physical
component is counted once across its owned assemblies, including support
hardware. Reported limits cover declared abstract cost, consumed construction
stock, finished component Weight, actual initial MP, MP capacity, Hex capacity,
consumable stock and maximum Quality. Cargo still enters actual structural
Load checks; the finished-Weight budget counts physical components.

Each party character also has explicit attribute-point, SP and TP spending caps.
The original character constructor independently enforces earned budgets, racial
exceptions and real equipment qualification. The baseline must fit every budget
before search. Candidates with static Load above their real Structure capacity
reject; search grants no limiter override.

Codex capacity is distinct from initial stock. A Reservoir cannot silently start
with extra MP: its requested fill is accounted against the same fuel budget.
The same actual pools pay combat and operating costs. Waves retain HP, fuel,
Guard and conditions through the existing persistent Session. There is no
between-wave refill or free recovery.

Cost units are `declared_abstract_units_test`, not silver or Gems. Prices and
stock are explicit research controls with source classifications; search does
not invent manufacturing economics. Fraction-based totals enforce constraints
and break close cost/Weight ties exactly; readable decimal totals are also
reported.

## Enumeration, selection and validation

The baseline is always included. The complete finite Cartesian product is
enumerated within the declared expansion bound. Identical compiled scenarios
share one candidate and retain alias receipts. Invalid combinations retain
bounded diagnostic reasons. Exceeding candidate/work/result limits rejects the
plan instead of silently truncating the search.

All qualified candidates use the same training seed and paired entity/event
rolls from `encounter-1`. Selection uses party win rate, with predeclared
abstract-cost, Weight and stable-ID tie breakers. The winner and ranking freeze
after training, before any holdout run. Every qualified candidate then receives
independent-seed validation; those outcomes are reported and never select or
reselect the winner.

Training and validation aggregates, paired confidence intervals, actual
per-body metrics, wave counts and validation traces remain separate. Progress
uses `sequence_evaluations`; actual visited encounters include both phases and
can differ from completed sequences. Small acceptance runs test execution,
not balance or out-of-sample reliability.

Selection is exhaustive only over qualified declared choices. It is not a global
optimum across all equipment, tactics, levels, manufacturing or unknown profiles.
Separate plans can supply level 1-100 constructions under their actual rules.

## Limits and recovery

| Bound | Maximum |
|---|---|
| Dimensions / choices per dimension | 6 / 8 |
| Raw Cartesian combinations | 64 |
| Unique qualified candidates, including baseline | 32 |
| Paired training / holdout trials per candidate | 1,000 / 1,000, even |
| Global rounds per sequence | 100 |
| Actual worst-case encounters, both stages | 4,000 |
| Construction / execution work | 2,000,000 / 50,000,000 |
| Request / stored result | 240,000 bytes / 8 MiB |
| Validation traces per candidate | 1 |
| Events / bytes per trace | 96 / 65,536 |

Preflight includes all holdout work, receipts, aggregates, traces and final-state
storage. It validates actual construction without executing combat. Submission
requires a matching actual worker advertising `component-search-1`.
Checkpoints identify immutable configuration, physical candidate, phase, seed
and complete paired batches. Restart reconstructs the same training selection;
changed source/configuration requires a new job.

The existing one worker, below-normal priority, pacing, 4-GiB target and 6-GiB
Job Object ceiling remain unchanged. Development acceptance uses disposable
state; no production history or service controls are involved.

## Remaining work

Spatial geometry, movement, visibility, area delivery, tactical policies and
mission events remain separate upgrades. Emergency status Break, full chronic/
medical qualification, complete implant/manufacturing legality and broader
component/discipline coverage remain open. This is a finite supported-profile
optimizer, not completion of the whole 4.1-4.3 expansion.

PR #26's encounters are merged at `20d832849374eb3fb241669244ddd3a6a067b6d9`.
Burning and encounters are held uninstalled. Keep installed `e38a883` until
one final guarded installation of the completed upgrade bundle.
See [validation](COMPONENT_SEARCH_VALIDATION_2026-12-04.md).
