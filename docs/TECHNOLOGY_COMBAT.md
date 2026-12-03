# Sourced stationary technology effects — review stage

`technology-combat-1` / `4.1-M3b-effects` is opt-in and does not replace
`powered-1`, historical statuses, or any saved experiment. Its three nested
actions are `technology.combat.specification`, `technology.combat.resolve`,
and `technology.combat.job.submit`. They use the existing schema-4 `research-1`
transport and unchanged four outer tools. No source-code execution is exposed.

This implementation was rebuilt from current canon and the December 2 recovery
inventory. The disconnected workspace's original source was not recovered.
The new implementation has its own tests; earlier results do not certify it.

## Executable scope

| Interface | Implemented behavior | Boundary |
|---|---|---|
| Current-HP statuses | Burning, Freeze, Binding and Sonic; exact Hero quarter-HP threshold; new-contact escalation; pending buildup refresh/expiry; legitimate reduction/downgrade | Active expiry and hybrid ordering are explicit tests; no medical Hex or generic Cleanse |
| Burning | Ceiling of ordinary maximum HP / 3; first tick at next scheduled proper turn end, then alternate/every turn; downgrade resets timer; existing reserve absorbs | No new emergency Break from a tick; scheduled lost turns and upgrade timing are declared tests |
| Sonic | Half-Power hybrid or 1.5-Power pure buildup; critical doubling, sensor scramble, pressure, one lost turn, persistent Deafened and immunity to new Sonic condition | Hearing restoration requires actual qualified tool/supply; no acoustic geometry or machine routing |
| Disruptor | Real eligible owned field components; 1.5-Power Breach minus dedicated reinforcement; no AR/ER or creature overflow; explicit temporary integrity suppression | Scripted field targets only; field HP/suppression is not a shield-interception model |
| Ammunition | Red impact, Blue precision, Black destructive, Inferno, Frost, Entanglement, Ruin and fixed Lifeburst; actual counted stock and mana/waste spending | Green stabilization, White range/Blindness and Hex reject; ordinary stock firing counts are explicit test conventions |
| Transactions | Complete event copies; stock, payload/native fuel, containment, action, channel and state commit together; costs on misses | Actual component recipes remain caller-qualified; source labels are not canon certification |
| Personal channel | INT-only derived limit with an explicit experimental coefficient; native and ammunition draws share the same turn cap | No trained channel or caller-inflated limit; no minimum-one exception or shaped spell integration |
| Reserve isolation | Personal, hardware and enchantment-native-only labels; personal reservoirs bounded by M2; enchantment attack funding and capacitor laundering reject | Enchantment-native operating functions are not implemented here |
| Utility | Counted prepared rescue, extinguishing and magical hearing-restoration tools, actual utility permissions, one action | No inferred free cure, arbitrary self-escape or mana-funded medical spell |
| Studies | Two real constructed actors, paired initiative seats, addressed seeded rolls, bounded traces, intervals and saved 16-trial batches | No field-selection AI, N-actor scheduler, spatial simulation or mission engine |

## Authoring and policy disclosure

The scene wraps a real M3a `kernel` scene plus technology bindings, reserve roles,
field components, qualified utilities and a required policy object. Explicit
`turn_start` and `turn_end` events prevent phantom victim turns, repeated action
refills or extra attacks. Finish all open turns before advancing the round.

Read `examples/technology-combat-4.1/` and the three exported contracts. Replace
example UUIDs for real submissions. Discover scene/script/plan contracts through
`technology.combat.specification` with the corresponding `section`.

Every unresolved choice is required and labeled: pre/post-hit status threshold,
retained active buildup, Burning upgrade timer, scheduled lost-turn clock, field
critical handling, `roll_plus_power_test` integrity contest, next-round suppression,
INT channel coefficient, trapped-attack rejection and one-Hex-per-MP ammunition
waste. Burst/auto stock expenditure uses the declared kernel firing modes (3/5
stock units); mana and supernatural payload apply once. These are conditional
research controls, not additional author-approved rules or complete recipes.

Binding ammunition requires an explicit initial part. It cannot change that part
while the condition continues. Weapon requirements declare actual needed body
parts; this is a limited action-qualification interface, not anatomical modeling.
Supplemental Ruin damage is separately mitigated against ER then combined with
the ordinary attack for one Guard routing and at most one emergency Break.

## Worker, persistence and limits

`technology_job_v1` requires matching adapter/worker source identity and both
`powered-1` and `technology-combat-1` worker extensions. Publication alone cannot
make this executable on the installed connection. `job.status`, `job.cancel`,
`job.resume` and paged `job.results` reuse the existing protected queue and tables.
Resume rejects changed source/config identity. Restart does not reconstruct a
partially spent encounter: only complete saved batches are reused.

Limits: four cases, 1,000 even trials per case, 4,000 total encounters, 100 rounds,
50 million conservative work units, 240,000-byte requests, 8-MiB stored results,
two traced trials and bounded trace pages. Admission counts the entire copied
scene, not just weapon expressions. The existing single worker, pacing, priority,
4-GiB application target and 6-GiB Job Object ceiling are unchanged.

## Validation and release boundary

Regenerate with `python scripts/build_technology_combat_examples.py`.
Run `python scripts/validate_technology_combat.py` for focused tests, actual
disposable stdio examples, native protected worker, repeated seed, cancellation,
resume and history after adapter restart. All state uses a temporary directory.
The validator observes actual executable/PID/source, priority, active-process
limit and memory ceiling. It does not inspect or restart the user's installation.

CI additionally uses `jsonschema==4.26.0` with `--external-schemas` to independently
check Draft 2020-12 contracts/examples. This is a verification-only dependency;
the production engine retains its standard-library implementation.

This remains a focused M3b effects substage. Machine combat and cybernetics,
controller/linked-Shimmer transactions, groups and persistent encounters,
integrated HP spatial combat, observation-limited tactics and expeditions remain
unimplemented. The complete upgrade and comprehensive Orbcraft research are
not ready. Exceptional merge review and a later guarded deployment are separate
steps; no production change follows automatically from passing these tests.
