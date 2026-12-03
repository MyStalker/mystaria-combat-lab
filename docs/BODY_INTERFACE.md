# Installed body interfaces and occupied Sleep - M4 review stage

`body-interface-1` is an opt-in extension over the unchanged structural-combat
kernel. It adds sourced implant records, paid native utility functions and the
occupied-shell Sleep interaction. It does not complete all of M4, all statuses,
medical Hex or tactical spellcasting. Publication is not installation.

## Interface

| Nested action | Result |
|---|---|
| `implants.specification` | Strict construction contract |
| `implants.construct` | Actual inventory to M2 body, equipment and implant receipts |
| `body.interface.specification` | `construct`, `scene`, `script` or `plan` schema |
| `body.interface.resolve` | Bounded explicit-turn transaction/status script |
| `body.interface.job.submit` | Bounded paired physical study using real implanted bodies/controllers |

The existing four outer tools and transport envelope stay unchanged. Jobs use
`interface_job_v1`, ordinary job status/cancel/resume/paged-results actions,
immutable source/configuration fingerprints and existing 16-trial checkpoints.
Admission requires the matching installed worker extension. A published branch
or an adapter capability listing alone does not prove installed execution.

## Construction and supported profiles

Each system binds one actual owned assembly and one declared anatomical site.
Paired components belong inside one system. Real functional components determine
composite Quality; the mandatory floor rounding is an explicit research policy.
The actual parts retain independent material, Quality and finished Weight. Active
functional components and dermal plating must participate in composite Quality.
Repeated assembly/site/component identities cannot supply duplicate systems.
Anatomical confirmation is a caller-supplied qualification fact, not a medical or
complete catalogue certificate. Every actual VI part requires declared matching
Orbcraft V and Anvilcant V Mastercraft qualification.

| Profile | Sourced passive behavior |
|---|---|
| Wired Reflexes | DEX +3/6/10/14/18/22; Initiative +1/2/3/4/5/6; no separate free Reflex bonus or actions |
| Reinforced Skeleton | STR ladder above and equal extra Weight qualification; extra qualification is not extra attack output |
| Lightweight Skeleton | DEX ladder above and equal extra Handling qualification |
| Cerebral Coprocessor | INT ladder above; hacking range 10/30/100/300/1000/3000 ft, subject to real access and checks |
| Dermal Armor | One explicitly qualified attribute choice; protection and plating Weight are one quarter of its actual equivalent machine plating profile |
| Restorative | No attribute enhancement or enhancement-source charge; does not automatically execute medical treatment |

The passive bonus applies once per qualifying finished system, after racial
multipliers. Modules do not each grant that bonus. Stat-enhancing implants share
the existing 15-source ceiling with enchantments. The compiler rejects unrelated
predeclared cybernetic stat records rather than counting unbound enhancement
claims. Existing racial/equipment restrictions still apply.

Cybernetic END increases applicable mana/strain capacity, Evasion and Weight
qualification, without increasing ordinary HP or Health training allowance.
Moontouched retain zero usable natural MP. Enhanced Skill generates no SP or TP.
Machine Integration capability is rebound to the actual constructed controller's
effective INT; it is never inferred as a new machine attribute. Existing physical
inventory and declared mana contents remain real; increased capacity does not
generate fuel.

The biological policy explicitly declares displacement and inoculation HP
fractions, combined additively and floored once after constructed ordinary HP.
This is an experimental parameterization, not an approved medical ladder. It
does not reprice Health training. A zero fraction in a fixture is an explicit
conditional control, not proof that an implant causes no biological cost.
Actual physical implant burden is an explicit Weight accounting test pending
reconciliation of replacement anatomy and personal Weight.

**Chronic interface Hex Rejection remains unmodeled, not zero.** The mandatory
`unresolved_not_simulated` declaration prevents a complete implant-balance or
safe-duration claim. Passive MP upkeep and ordinary equipment Soul Strain are
zero under the approved rule; they do not erase chronic interface rejection.
Pain Editor, Auxiliary Heart, Synthetic Musculature and medical injectors reject
until their missing cap/routing/recovery/cost and actual medical interfaces exist.

## Paid native functions

QIII+ Wired Reflexes perception and Cerebral Coprocessor hacking availability use
actual rated hardware, positive native MP, actual compatible accessible supply,
normal INT Integration, a real Hex-Cell and optional Filter. No mech piloting
half-cost factor applies. Shared Filters benchmark the highest connected Codex
Quality; direct feed uses powered module Quality. Filter/Cell overflow escapes into the environment
without automatic shutdown or an invented fraction injected into the wearer.
Chronic rejection and medical exposure remain separate unresolved interfaces.

One paid use per actual component per round takes one action under a mandatory
test policy. Aliased function IDs cannot bypass that clock. Functions and active
piloted machines share actual personal Bandwidth in either activation order.
Failed access, qualification, Bandwidth or supply commits no resource/action
change. No enchantment-native reserve can fund native functions. The receipt
confirms paid availability and Integration output fraction, not a successful
hack, automatic target access, omniscience, faster physical motion or an attack.

## Occupied-shell Sleep

Actual offensive Sleep permissions/profiles pay real personal MP, use INT-only
declared Channel Limit and share the caster's actions/one offensive allowance.
Misses still spend the lawful commitment and mana. Pure incapacitating Sleep
uses half offensive Power then the threefold pure-status buildup factor; hybrid
status uses half Power for buildup while its direct damage remains ordinary
lawful profile damage. Confirmed critical buildup doubles once. Final spell
tariffs, empowerment and complete learned spell qualification are not inferred.

Shell contact uses the occupied machine's effective status HP for the application,
including the Hero floor where applicable, and applies the eligible condition to
machine and occupant. Direct attacks on an exposed pilot use that person's
defenses/status HP and do not copy a second packet to the shell. Complete cockpit
cover still blocks direct pilot attacks. Unoccupied mechanical Sleep applications
reject rather than inventing biological susceptibility.

Severity I gives -2 AC and -2 applicable d20 checks without incapacitation. The
actual remote/direct controller's check penalty follows their machine checks;
the mandatory worst-applicable-once test prevents doubling the same shared
penalty. Severity II prevents the affected person/body from commanding, casting,
activating or attacking. Genuine independent autonomous operation is distinct
from an impaired controller. Switching modes or leaving never cleanses existing
Sleep. Existing controller clocks still expire remote protection normally.

Pre-damage status basis, copied application bookkeeping, ten-round one-minute
duration, round-phase expiry and clearing linked buildup on legitimate waking
are explicit test policies. Damage wakes an already sleeping affected body;
actual allied physical shaking requires access and an action. Conscious isolated
self-cure is unavailable. Active conditions do not disappear when an unused
three-round accumulation window expires. Emergency status Shimmer Break and
other shared status families remain unsupported.

## Verification and remaining work

Four schema exports and six complete requests are generated by
`scripts/build_body_interface_examples.py`. `scripts/validate_body_interface.py`
runs focused tests and actual disposable Windows stdio/worker checks, real native
protections, seeded repeat, cancellation/resume, paged receipts and adapter
restart/history. CI adds independent Draft 2020-12 validation. The guarded
installer adds this validator only when it exists in the candidate source;
earlier rollback sources retain their earlier gates.

Limits reuse the structural engine's 240,000-byte request, 16 entities, four
machines, 32 functions/spells each, 256 events, four cases, 1,000 even trials per
case, 4,000 encounters, 100 rounds, two traced trials, 50-million work ceiling,
two-million shared construction-expression steps and 8-MiB stored results.
Scripts/reports and pages remain bounded. No new worker parallelism or GPU.

Paired studies currently execute the existing physical strategies with real
implants, biological test parameters and derived controller output. They do not
silently choose Sleep spells or hacking/perception policies. Those new actions
are explicitly scripted until broader scheduling/tactics exists.

Full medical/chronic/displacement qualification, remaining status families,
emergency status Break, additional implant functions, complete weapon/control
combinations, groups/sequences, spatial HP combat and observation-limited
tactics remain future work. This substantial engine change uses a separate
review PR stacked on structural combat. No merge or deployment is automatic.
