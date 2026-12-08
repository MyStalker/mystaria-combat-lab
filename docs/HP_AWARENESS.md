# Sight memory and paid ally reports - 4.3-M1b

`hp-awareness-1` adds bounded last-seen knowledge and explicit biological ally
reports over the frozen `hp-tactics-1` engine. Actors may investigate remembered
positions without learning the hidden target's current state. Physical attacks
still use the attacker's current direct vision and actual native legality.

This is an additive research mode. The known map, visible identity/faction/
targetable state, vision range, memory TTL, reporting qualification/range,
one-action tariff and clear-sight communication route are explicit test inputs.
They establish no universal Mystaria speech, hearing, action-cost or knowledge
rules. Current additive HP/d20 and prior source qualification remain authoritative.

## Knowledge and memory

The pure selector receives a strict value with two parts:

| Part | Contents |
|---|---|
| `local` | Frozen observer-local observation: own state, currently visible bodies and public static map |
| `memories` | Last-observed body identity, faction, position/shape, targetable flag, observation round, source actor and own-sight/ally-report provenance |

No enemy exact HP, armor, damage, resources, scripted intentions or future RNG is
added. Memory never looks up the target's actual current position or condition.
Hidden movement, damage and defeat do not silently refresh a remembered row.
There is no external initial-memory field or caller-authored sighting injection.

Runtime records direct sight at the actor's native movement/offense phases and
when generating its report. Query previews merge current local sightings into a
temporary value without recording, expiring or paying anything. Native geometry
work counters may advance during previews; combat state does not.

An entry remains usable while `0 <= current_round - observed_round <= ttl_rounds`.
TTL is an explicit integer from zero to ten; zero permits only the same round.
Runtime sampling prunes expired rows. Seeing a body again refreshes its snapshot;
unseen bodies are not extrapolated. Empty last-seen squares do not automatically
erase knowledge in this foundation. Each actor retains at most fifteen other
actual body IDs. Fresh trials reset all memory.

## Investigating last-seen positions

Only explicitly listed `approach_visible` actors may investigate. Current visible
hostiles retain the existing local policy. With none visible, the policy chooses
one unexpired remembered targetable hostile by footprint distance then stable ID.
It selects one orthogonal step toward that last-seen anchor, using the largest
horizontal separation axis first. It stops at the remembered anchor or when no
perceived legal step exists. It does not try a second remembered target or learn
from a hidden obstacle to select another action.

The old pure movement selector receives the proposed destination, own state,
known map and currently observed bodies. Remembered bodies are not inserted as
fake visible entities or assumed present-day obstacles. Native geometry then
checks the selected move against actual bodies, terrain and resources once.
Unknown obstruction can block it; ordinary movement/action restrictions remain.

Remembered or reported targets supply no attack permission. The physical offense
selector receives only the frozen current-local observation. A fighter may move
toward a report while its own eyes are otherwise unable to see the reported
target, but cannot shoot merely because that target appears in memory.

## Explicit action-paid reports

Each authored sender plan names distinct declared same-team biological recipients,
a qualified range and provenance. It schedules at most one report attempt on the
sender's actual turn, after movement/native preparation and before offense. No
extra turn, initiative entry or off-turn action is granted.

The sender must have an open turn, own readiness, an available mouth/eyes and one
remaining action. The report spends one shared nonoffensive action, preserving
the offensive flag and personal channel expenditure. A Full Attack may then be
unavailable; a lawful Quick Attack may remain. This tariff is a test policy.

Payment occurs before checking recipients. Each actual recipient must be
conscious, have usable eyes and meet the authored range/normal clear-sight route.
Native closed rays, bodies, opaque terrain, smoke cutoff and ordinary cockpit
boundaries apply. This conservative route models a qualified sight-report channel;
it does not implement acoustic propagation or establish that all speech requires
sight. Clearance uses the authored report range; an actor's separate direct-sight
range remains an independent test input. Obstruction, range failure or an unavailable recipient grants no refund or
same-turn retry. The recipient spends no action.

Payloads copy only the sender's fresh direct sightings after movement. Cached or
received knowledge cannot be relayed. An empty packet still costs its action and
conveys no target data; a delivery counter alone is not evidence of a sighting.
The receiver's own body is excluded from its cache. Newer observation rounds win;
equal-round direct sight wins over a report, then stable sender ID breaks report
ties. Actual arrival order matters when samples have different observation rounds.

Accepted rows arrive immediately. A recipient whose turn already ended waits
until its next lawful turn, subject to TTL. Reports do not grant shared senses,
free target locks or knowledge of current enemy resources. Delivery diagnostics
remain developer output and are not fed to the decision policy.

## Interface, bounds and persistence

The existing four MCP tools, version 4.0.0 and schema-4 `research-1` envelope remain.

| Research action | Behavior |
|---|---|
| `hp.awareness.specification` | Scene/plan/query/template/observation contract and limits |
| `hp.awareness.templates` | Five conditional controls and optional complete scene |
| `hp.awareness.query` | Initial-scene observation/decision preview, zero actions/trials |
| `hp.awareness.prepare` | Bounded authoring receipts/work, zero trials |
| `hp.awareness.job.submit` | Immutable paired protected-worker job; ordinary status/cancel/resume/results |

The layer retains at most eight reactive actors, eight sender plans and seven
recipients per sender. It stores at most 96 report diagnostics plus the existing
96 policy decisions; real scheduled behavior continues after truncation. Trial
rounds, report-turn markers, memory rows, geometry, source/configuration identity,
payload, result, construction and work remain bounded. Work estimates account for
additional active knowledge/report phases. Fully disabled awareness adds no policy work
or runtime metadata and reproduces the complete frozen tactics trial result.

No new scheduler is forked. Native movement, actions, defenses, HP/Shimmer, body
clocks, end phases and complete-round objectives remain in the prior scheduler.
Paired seeded jobs retain existing source-safe checkpoints and persisted result
pages. Cancellation resumes complete saved batches/cases; unfinished trials
replay from their addressed seeds with fresh memory. Historical results are not
migrated. The installed worker must actually advertise `hp-awareness-1` and match
the executing source before a new job can queue/resume.

Run `python scripts/build_hp_awareness_examples.py` to regenerate five schemas
and nine complete requests. Run `python scripts/validate_hp_awareness.py
--external-schemas` for independent schema checks, focused regressions and actual
disposable Windows worker controls/repetition/protection/recovery. The gate is
additive in CI and guarded staging; every previous acceptance command remains.
See [development evidence](HP_AWARENESS_VALIDATION_2026-12-07.md).

## Remaining scope

No machine/remote sensor feeds, sensor fusion, hearing model, radio/relay networks,
language interpretation, spoofing/encryption/interception, stealth/illusion
conversion, negative-evidence inference or moving-target prediction. No powered/
Hardlight/spell/status reactive sources, aerial policy, utility/lookahead/team
search or racial/Prismind INT equivalence. Remaining M2 mechanics, full sensor and
communication coverage, mission sequences and final release acceptance stay open.

Publication is source review, not connected installation or canon approval.
Installation remains deferred. Production services/queues, credentials, PC
resource limits, saved records and the canon repository are unchanged.
