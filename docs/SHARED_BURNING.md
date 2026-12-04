# Ongoing Burning across bodies - M4 continuation

`shared-burning-1` adds paid ordinary fire, real extinguishing supplies and proper
body-turn damage to the frozen `shared-status-1` interface. It is a separate
review unit and is not installed. The connected December 3 release remains
`e38a883fabae6a959c33a1da735dea9c00393e08`; no production queue or service change
is part of development verification.

## Interface

| Nested action | Contract |
|---|---|
| `shared.burning.specification` | Strict `scene`, `script` or `plan` schema |
| `shared.burning.resolve` | Explicit turns, paid attacks/counters and observed end-phase damage |
| `shared.burning.job.submit` | Bounded paired study with the matching protected worker |

The scene contains an unchanged shared-status scene plus actual ordinary-fire
sources, counters, extra exact capability requirements, applicable body IDs and
explicit policies. Frozen shared-status, body-interface, technology, machine and
historical engines keep their original behavior. The four outer MCP tools and
transport envelope are unchanged. Jobs use `shared_burning_job_v1`, immutable
source/configuration snapshots, existing status/cancel/resume/results actions,
sixteen-trial checkpoints and existing paging. Admission requires the matching
actual installed source and worker extension. Version labels remain `4.0.0` /
`research-1`; an unchanged version label does not identify executed capabilities.

## Qualified fire and payment

Ordinary red fire requires an actual learned/innate offensive permission,
constructed magical profile, personal red MP, lawful contact and applicable
capability anatomy. Mounted fire requires an actual owned Flame Projector,
matching rated status Power/output limit, positive native MP, real handling,
paid operation and the machine's single offensive allowance. Normal Integration,
qualified remote piloting, discharge, containment and Hex payments apply.
Legal misses still spend their real action/fuel. Failed supply or legality does
not partially commit payment or damage.

Burning itself is not an advanced incapacitating restraint: pure ordinary fire
delivers three times lawful Power as buildup and no direct damage; hybrid fire
delivers one times Power as buildup plus its applicable ordinary damage. A
confirmed critical doubles each once. Energy Resistance mitigates the applicable
direct energy packet once; it does not automatically reduce status buildup.
Status checks use the explicit inherited pre-damage effective-HP basis.

Actual permission, profile investment/Power, tariffs, material susceptibility and
adequate intervention are qualified conditional inputs, not a complete Craft or
manufacturing certificate. The fixture buys a separate explicitly experimental
Craft permission and pays its SP; it does not acquire a free spell by name.
The `ordinary_fire_test` family excludes named three-flame exceptions. Blue/White
Pyromancy, terrain exposure, colored interaction formulas and catalogue balance
are not silently approximated.

## Proper-turn damage

Approved prototype rules are pinned in `shared-burning-canon-manifest.json`:

- Every tick is `ceil(victim maximum ordinary HP / 3)` in final base damage.
  Shimmer never increases that damage-amount basis. Armor/ER is not applied again
  to this final ongoing packet.
- The first tick occurs at the end of the victim's next proper turn. Standard
  Burning subsequently ticks every other victim turn; advanced ticks every turn.
- A legitimate II-to-I downgrade restarts the standard clock at the end of the
  next proper victim turn. It does not erase or refresh accumulated buildup.
- I-to-II upgrade phase is explicitly `preserve_test` or `reset_test` because
  canon leaves it open. On-turn application/downgrade uses the declared
  next-proper-turn policy. No same-turn extra tick is inferred.
- Damage, HP loss and a tick itself never promote severity. New qualifying
  contact governs escalation. Active Burning is distinct from the three-round
  accumulation window and does not spontaneously expire with latent buildup.

Actual body clocks advance through the existing controller interface. Each
started body records its proper-turn owner until that turn ends, so a control
change cannot silently erase its owed end phase or create a second tick. Another
controller cannot advance an unfinished body turn; unsupported overlapping
ownership rejects. Duplicate/unopened end events cannot apply damage.

An occupied-shell application uses shell effective status HP and copies the
applicable condition to the actual occupant. Each affected body then ticks
against its own ordinary maximum HP. An exposed direct-pilot attack uses personal
defenses and status HP and never creates a shell copy. Cockpit cover applies;
exit/control changes never cleanse either body's fire.

**Occupied tick routing is an explicit research policy:** independent body
packets execute in entity-ID order against one conserved shared reserve. The
reserve is not copied or replenished per victim. Ordinary Shimmer damage routing
absorbs eligible ongoing damage; it is not a special bypass. End ticks resolve
before the declared remote protection expires, then the existing link transaction
conserves its remaining proportion. Shared routing and same-endpoint order are
not claimed as newly approved canon.

Every end event supplies `tick_stability` with exactly the due, living mechanical
bodies at phase start and two real rolls each. A tick crossing half structural HP
uses the actual Codex Stability resolver, including mana release, disabled turns
and applicable structural failure. No fabricated automatic success is supplied.
Biological ticks need no mechanical roll. Damage can wake real Sleep, and a body
already defeated/destroyed by an earlier packet receives no additional packet.

Trace receipts show each issued packet, ordinary HP loss, exact remaining-reserve
fraction and Stability result. Receiver metrics count `burning_ticks` and
`burning_packet_total`; the latter is issued final packet size, not an overkill-
adjusted HP-loss statistic. No invented last-attacker damage credit is assigned.

## Supplied counters

Ordinary allied reduction binds an actual rescue tool and qualified intervention.
It removes 0.5H at standard or 0.25H at advanced severity, measured when resolved,
with immediate downgrade/end. Isolated self-reduction is not granted by that
generic allied action.

Full dousing binds an actual water applicator and compatible owned counted
prepared supply, explicitly rated as extinguishing water. A committed attempt
costs one real action and its declared positive stock cost, even on a failed
lawful success outcome. Successful sufficient water clears buildup and prevents
later ticks until genuine reapplication. It may be a qualified self/ally action;
other restraints and actual arm/speech/sight requirements still govern legality.
Current occupied-pair counter sharing follows the inherited explicit policy.

Water sufficiency and counter success are caller-confirmed; the engine invents
neither a rescue check formula nor a universal water-volume tariff. Clearing
latent accumulated fire is an explicit qualified-water policy. These counted
prepared applications do not create terrain puddles or silently execute the
separate puddle-to-fire-tile transformation.

## Studies and remaining work

Two opposing bodies and their actual controllers use explicit physical/condition
strategies. All opened proper end phases finish before final outcome accounting;
the resolver rechecks controller death and mutual disablement after cleanup.
Exhausted attacks do not prematurely stop still-burning living bodies. The
mandatory terminal-incapacitation test still does not select future escape,
rescue or emergency Break actions. Full group scheduling is not implied.

Limits remain 240,000-byte requests, sixteen entities, four machines, 256 script
events, four cases, 1,000 even paired trials/case, 4,000 total encounters, 100
rounds, fifty million conservative work units, two million construction steps,
8-MiB stored results, bounded traces/pages and one below-normal protected worker.
No process/memory limit, pacing, production record or launcher is changed.

Emergency status Break remains unsupported: canon leaves its choice/reaction
timing open, and no automatic sacrifice or extra reaction is invented. Terrain,
other elemental interactions, complete medical/chronic Hex Rejection, multiple
linked bodies, groups/sequences, current-HP spatial combat and tactics remain
future work. Chronic rejection remains unmodeled, not zero. This does not finish
M4 or the whole 4.1 expansion.

See [validation](SHARED_BURNING_VALIDATION_2026-12-03.md), six full requests under
`examples/shared-burning-4.1`, and three exported schemas. Regenerate these new
exports with `python scripts/build_shared_burning_examples.py`. The validator
runs only the new focused suite and one disposable protected-worker acceptance
locally; Windows CI supplies the required full historical/recovery/schema gates.
