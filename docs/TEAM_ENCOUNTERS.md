# Stationary teams and consecutive waves

`encounter-1` / `encounter_job_v1` is an isolated 4.1-M5 substage over the
unchanged `shared-burning-1` body resolver. It schedules actual physical bodies
and controllers without converting a pilot and machine into two free turns.
Version labels remain `4.0.0` and `research-1`; the four outer MCP tools remain
unchanged. This is reviewed development source, not installed functionality.

## Interface

Use the existing schema-4 programmable-research envelope with:

| Action | Result |
|---|---|
| `encounter.specification` | Strict scenario/plan schema and bounded capabilities |
| `encounter.prepare` | Read-only qualification, actual controllers and physical rosters; zero executed trials |
| `encounter.job.submit` | Immutable queued paired team/sequence trials on the protected worker |
| Existing `job.status/results/cancel/resume` | Progress, paged receipts/traces, cancellation and source-checked continuation |

The two exported schemas and four complete requests are in
`schemas/encounter-v1-*.schema.json` and `examples/encounters-4.1/`.
Preparation accepts a case offset and limit; no adapter-side combat is executed.
Submission requires an observed matching `encounter-1` worker.

## Actual bodies, costs and clocks

Every real entity has one strategy, including an explicit hold. Every phase
declares its physical participants, including actual machine operators and
applicable helpers. All entities must participate somewhere. Party membership
stays constant; enemy waves use disjoint identities. Hidden tanks, parked party
members and recycled opponents with fresh state are rejected.

Initiative belongs to actual controllers. Personal and controlled-machine
strategies share actions, offense and channel budgets. Real construction,
qualification, HP, Guard, cover, MP, Hex, fuel, handling, bandwidth, computation,
target memory, conditions and paid utilities use the existing atomic resolver.
An exhausted machine can fall back to its controller's legal personal attack;
spent offense prevents another body from buying a second attack.

Autonomous activation is paid by the operator. A newly activated machine first
joins the next round's actor list. Before activation its physical condition clock
advances on its actual operator's turn, granting no machine actions or mana.
Already autonomous machines pay actual operation costs, including during holds
and intermissions. Existing one-potential-Hero-linked-machine restrictions remain.

Targets are ordered, confirmed inputs. Friendly effects require an explicit flag.
Fallback tries legal listed targets with the same offensive/confirmation rolls.
There is no automatic tactical target search or a fresh roll per rejected target.
All owed end phases finish before the round-end roster outcome is evaluated.
Temporary Sonic Stun does not itself become permanent roster defeat.

## Carryover and accounting

Each trial uses one fresh Session for the entire wave sequence. A party victory
advances to the next actual enemy roster; loss, mutual disablement or the global
round limit stops the sequence. HP, MP, fuel, active effects, Guard, clocks,
structural failures and actual stock retain their identities. There is no free
healing, refill, repair, recovery, resurrection or resupply between waves.

Optional intermissions are zero to two real utility-only rounds. Conditions,
ongoing damage, actual counters and autonomous operation still execute; these
rounds can defeat the party. The round limit covers combat and intermissions
together. Traced phase boundaries include state hashes, and bounded traces carry
the actual final state.

Progress is measured in `sequence_trials`. Results distinguish
`completed_sequences` from `completed_encounters`: a stopped sequence visits
fewer waves. Team wins/draws/timeouts, visited phase totals, blocked transactions
and independent per-body metrics are retained. Confidence intervals use paired
team clusters; the small acceptance studies establish functionality, not balance.

The new sampler is `sha256-encounter-entity-event-rejection-d20-v1`. Its semantic
entity/event addresses do not consume a shared mutable random stream. Odd paired
trials exchange team channels; old RNG modules and historical digests are frozen.
Checkpoints store complete paired batches and reject changed source/configuration.

## Explicit research controls and limits

The required policy object names actual-controller initiative, paired team/ID
ties, operator-owned inactive-machine clocks, round-end roster defeat, next-round
paid autonomy, ordered confirmed targets, persistent state and proper intermission
rounds. These scheduling conventions are test policies, not new canon approvals.
All inherited body/media/qualification policies remain explicit inputs.

| Bound | Maximum |
|---|---|
| Physical entities / machines | 16 / 4 |
| Teams / phases / cases | 2 / 4 / 4 |
| Strategies / utilities | 16 / 16 |
| Paired trials per case | 1,000, even |
| Global rounds per sequence | 100 |
| Worst-case visited encounters per job | 4,000 |
| Construction / execution work | 2,000,000 / 50,000,000 |
| Request / stored result | 240,000 bytes / 8 MiB |
| Trace trials per case | 2 |
| Events / bytes per trace | 96 / 65,536 |

Conservative preflight also bounds receipts and final snapshots. Existing one
worker, below-normal priority, pacing, 4-GiB target and 6-GiB Job Object ceiling
are unchanged.

## Remaining work and deployment

This is stationary scripted two-team/wave execution. Current-HP geometry,
movement, visibility, area delivery, observation-limited AI, tactical search,
mission events and a complete component optimizer remain unfinished. Emergency
status Break choice/timing, full chronic/medical qualification, full implant and
manufacturing legality, and inherited conditional effects remain separate gaps.
The full M4, M5 and 4.1-4.3 upgrades are not complete.

Per the user's batching decision, Burning and this stage accumulate as reviewed
source. Keep installed `e38a883` running until one final guarded installation
of the completed upgrade bundle, followed by brief connected verification.
See [validation](TEAM_ENCOUNTERS_VALIDATION_2026-12-03.md) and
[roadmap](ENGINEERING_ROADMAP.md).
