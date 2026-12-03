# Structural machine combat — M4 review stage

`machine-combat-1` joins actual machine construction, biological M2 records and
the exact M1 resource ledger. It is a separate engine and `machine_job_v1` worker
type. The four outer MCP tools and historical engines remain unchanged.

Discover contracts with `machine.combat.specification` (`section` scene/script/plan),
execute bounded scripts with `machine.combat.resolve`, and submit bounded paired
worker fixtures with `machine.combat.job.submit`. Use ordinary `job.status`,
`job.cancel`, `job.resume` and paged `job.results` for those jobs. Queuing requires
an installed identical-source worker advertising the new extension; publication
alone does not install it.

## What executes

| System | Implemented behavior |
|---|---|
| Physical construction | Every actual component binds its independent material, Quality, finished Weight, MP and Load to the M4 numerical recipe. Structure, Frame and plating stay separate. Missing profiles reject. |
| Machine statistics | Mechanical STR/DEX, hardware Accuracy/Agility and Frame HP; no invented machine level, END, INT, AP, SP, TP or personal reserve. Actual operator or taught Prismind training applies once. |
| Operation | Paid active-round hardware costs, actual Torque/burden modifiers, independent combat computation, actual personal/Orb Bandwidth and real supply/discharge. Native weapon costs are paid per attack, including misses. |
| Integration | Actual effective operator INT, explicit requirement, partial output and steep fuel costs. Active remote piloting receives the approved half-cost factor too; autonomy gets neither pilot discount nor operator training. |
| Structural failure | Ordinary supported operation needs no roll; weapons add no duplicate operating Load. Deliberate overloaded functions use unmodified checks, spend action/MP on failure, remove a quarter of intact Frame HP and can trigger separate Stability. Unsupported static overload rejects. |
| Codex Stability | Confirmed critical or crossing strictly below half HP, once for simultaneous triggers, no recursion. Actual fill bands, worse-of-two high-fill roll, additional Codex penalties and real per-Codex Chamber bonuses. Failure halves each color proportionally, disables a body turn and may cause quarter-maximum HP loss. |
| Waste and refueling | Actual expenditure generates Hex. Real Filter and Cell capture what they can; overflow escapes without automatic shutdown. Rapid recharge takes an action, transfers actual available mana and releases existing Cell waste without fictitious transfer waste. |
| Shared Shimmer | Exactly one Hero reserve; machine and pilot retain separate ordinary HP. Maximum rebases to the larger eligible body while conserving an exact rational remaining fraction and broken/depleted state. No reserve for an unlinked autonomous machine. |
| Pilot protection | Intact enclosed shells give complete cover above half Frame HP; at/below half, direct attacks use personal defenses and the declared improved-cover test value. No duplicated HP packet. |
| Controllers | Direct/remote machine attacks spend the actual operator's actions and offensive allowance. Autonomous mode requires a real activation action and pays its real operating/computation costs. Occupied automatic operation retains the same shared reserve; remote protection expires at the end of the next operator turn unless a meaningful paid command renews it. |
| Prisminds | A caged mind uses a real hosting Orb, an actual instructor's purchased expertise and selected taught training; no phantom NPC turn, INT-equivalent combat bonus or spellcasting. Rogue NPC turns remain deferred. |
| Hardening | A real ordinary-durability Anchor, an actual spell utility permission, declared personal-mana upkeep and shared channel expenditure. Missing support, broken Anchor, failed Structure or Stability removes the conditional bonus. No invented collapse cascade or finalized Hardening tariff. |

The remote-piloting correction also fixes the earlier numerical constructor's
incorrect rejection of genuinely active remote piloting. Existing occupied and
autonomous receipts and historical engines retain their values.

## Explicit research boundaries

The source is current Codex main `c6b9a2032c4098a9393603ca92812d527730976a`;
exact owning reference blobs are in `machine-combat-canon-manifest.json`.
Latest Accuracy/Agility/Poise supersedes the older Technique wording. The
Strength-only Poise conversion remains an explicit test parameter.

The mandatory policy object records unresolved choices rather than hiding them:
prepaid round operation, integration scaling of final attack output, DEX damage
ratio, one offensive allowance per machine body/round, structural HP rounding,
sustained-then-burst check order, body-turn Stability clock, structural Stability
damage, structural-zero inoperability, serial Guard/Break routing, exact reserve
fractions, transition action costs, improved cover, unpaid active Evasion,
fractional environment-only Hex and the INT-only channel coefficient.

The Prismind policy explicitly tests inherited instructor Integration for output
while retaining autonomous computation/native fuel without an operator discount.
This fuel/output combination is conditional research, not a finalized Prismind
operating rule. It grants neither the tier's intellectual INT equivalent nor
personal magic, mana, progression points or an extra caged-mind turn.

Recharge separately requires confirmed physical access or an actual compatible
power connection; remote-control authority alone never grants fuel delivery.
Conditional Hardening support also requires confirmation of its unmodeled lawful
Craft/material/range qualification. These are explicit stationary facts, not
geometry or spell-eligibility certificates produced by the engine.

Whole-particle escape/exposure rounding and medical Hex consequences are not
claimed by the fractional ledger fixture. Occupied-shell/direct-pilot status
sharing, generic spells/martial spells, full active weapon families, shields,
hatch-grapple resolution, actual cockpit/attachment geometry, independently
supported weapon modes, implant installation, nested suits, multi-machine
Shimmer, rogue Prismind NPCs, squad/turret orders and group/mission scheduling
remain unsupported. Full physical manufacture, costs and learned Craft eligibility
are not certified by numerical feasibility.

Do not count the quantity `damage` as HP removed: it is the resolved damage
packet before Guard/overkill. `damage_applied` and metric totals report actual HP,
reserve or Anchor loss attributable to the event. Emergency reserve destruction
from a negating Break is not counted as outgoing damage. Stability damage is
reported separately in the trace as well.

Hardening strength, Power/material requirements and upkeep ladders remain open.
The script interface can execute a conditional declared support fixture, but it
does not grant a new spell, cheap casting cost or manufacture qualification.
Ordinary weapon fire never triggers an additional Structure Check; propulsion
burst operation is a separately selected precomputed function. Static Weight
beyond natural capacity after Hardening loss blocks further operation rather
than inventing damage, collapse or restoration.

## Studies, persistence and limits

The paired study adapter models two declared combat bodies and their real
controllers. The required `prepaid_round_and_uncontested_activation_test`
preparation policy pays operating time before initiative and gives an autonomous
machine a genuine paid activation opportunity. It does not model a surprise
attack, all possible pilot actions, group commands or an expedition. These small
fixtures are engineering validation, not comprehensive balance verdicts.

Entity IDs, controller allocation, HP, one reserve, broken state, resource colors,
Hex, Hardening and body-turn clocks are preserved throughout each encounter.
Completed 16-trial batches have immutable configuration fingerprints; both job
and batch identity reject mismatched resume. Worker source must match exactly.
Restart reuses complete encounter batches rather than reconstructing a partially
spent encounter with full resources. Full persistent encounter sequences are M5.

Bounds: 16 total entities, four machines, 32 weapons, 256 script events, four
cases, 1,000 even trials/case, 4,000 encounters, 100 rounds, two traced trials,
50 million conservative work units and 8-MiB stored results. Script output and
result pages are capped at 1 MiB. Admission includes transactional copying and
uses one shared construction-expression allowance. Fresh trials reuse validated
construction and reset only encounter state. No new worker parallelism or GPU.

## Verification and release

`scripts/build_machine_combat_examples.py` generates three contracts and six
complete request examples. `scripts/validate_machine_combat.py` runs focused
tests and actual disposable Windows stdio/worker checks: five scripts, paid QV
fuel references, repeated seed, cancellation/resume, paged receipts, adapter
restart/history and the actual worker's executable, PID, source and native
priority/process/memory protections. CI additionally validates Draft 2020-12
schemas/examples independently. The guarded installer conditionally adds this
validator for new sources and preserves old rollback gates.

The illustrative loaded QV fixture has genuine declared cargo and an Adamantite
Structure capable of supporting the full-output burden. It spends 6.5 operating
MP plus 2.5 weapon MP when piloted at 100% Integration, or 25 operating/computation
plus 5 weapon MP autonomously. The unladen fixture correctly uses its actual
propulsion efficiency rather than forcing the 9/30 reference onto every build.
Weapon tariff, stock Weight and broad legal recipe remain explicit test inputs.

This is a completed structural-combat/control substage for review, not completed
M4 cybernetics/status/control qualification, M5, integrated HP spatial combat or
tactics/expeditions. An exceptional review and later guarded installation are
required before claiming new capabilities on the user's connected Lab.
