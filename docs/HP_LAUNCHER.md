# Current-HP consumable launcher delivery

`hp-launcher-1` / `hp_launcher_job_v1` is the 4.2-M2b delivery substage over
unchanged `hp-area-1`. It adds QI mechanical launcher fixtures, real ready
positions and reload transactions. The existing grenade resolver still owns
printed Accuracy, critical confirmation, smoke, damage, armor/AP, statuses,
Guard/HP, friendly exposure and shared Stonewall durability.

This substage verifies conditional numerical delivery. It does not certify a
complete catalogue, powered launcher fuel, manufacturing recipes or anatomy.
The source-approved working QI models are:

| Model | Launcher Weight | Ready positions | Delivery range |
|---|---:|---:|---:|
| Auxiliary | 1.5 added, plus actual mount | 1 | 60 ft |
| Dedicated | 4 | 1 | 120 ft |
| Repeating | 7 | 4, individually selectable | 90 ft |

Loaded firing costs one action and the actual controller's one offensive
commitment. Reloading one empty position costs one nonoffensive action. A
repeating model does not grant extra attacks, simultaneous firing, free reloads
or a new Full Attack mode. A one-action shot retains the existing Quick -2.
Launchers increase neither grenade damage, Accuracy, AP nor coverage.

## Interface

| Nested action | Result |
|---|---|
| `hp.launcher.specification` | Strict scene/plan/query contracts, bounds and unsupported scope |
| `hp.launcher.query` | Read-only preview from a real loaded position to a declared center |
| `hp.launcher.prepare` | Validate inventory, equipped hardware, scripts and conservative work; zero trials |
| `hp.launcher.job.submit` | Paired seeded encounters on the existing protected worker |
| Existing `job.status/results/cancel/resume` | Progress in `launcher_encounters`, pages and exact-source checkpoint recovery |

Three exported contracts live in `schemas/hp-launcher-v1-*`. Three complete
requests in `examples/hp-launcher-4.2/` show preparation, ready preview and the
open/Stonewall control. Replace example UUIDs for new submissions. Preparation
and preview create no jobs or command history and spend no actions. Preview
describes current geometry and readiness; it does not promise a future shot's
legality or action availability.

## Hardware and qualification

Every model references a real owned `grenade_launcher` component, assembly and
equipped item. The shared construction/loadout validator charges the actual
burden and enforces item requirements. This scoped fixture requires QI
Boughsteel, exact working model Weight/range/capacity and no hidden damage,
accuracy or native-fuel overrides. Unknown conversions reject explicitly.

An auxiliary model additionally requires a real owned host weapon, its actual
handling qualification and one unshared `gadget_mount` with capacity one. Host,
mount and launcher occupy distinct real modules in the same equipped assembly,
with host-to-mount-to-launcher structural connections. Added components and mount
Weight are included in the real host item's burden; shared host construction is
not charged twice. The mount's complete recipe/Weight remains a declared input.
Standalone models cannot smuggle additional powered components into their
mechanical fixture or supply unused host/mount aliases.

Only independent biological operators are included. Machine hands, occupied
cockpit use, higher Qualities, special-material conversion, complete grip/anatomy
qualification and powered launchers remain unsupported. The explicit manual
mechanical fixture policy spends no native MP/Hex; it is not a ruling that all
launchers are free of operating fuel. Exact powered launcher fuel/Hex is still
unresolved canon.

## One conserved ammunition stock

Each grenade's `quantity` means total remaining physical items, including a held
hand grenade and every ready launcher position. Loading reserves one existing
item; it does not create a second inventory or consume an item prematurely.
The number of held and loaded items cannot exceed that stock.

Hand drawing and launcher reloading can take only unreserved items. A shot clears
the selected ready position and consumes exactly one grenade, even on a miss or
an empty blast. Another ready position is preserved. Hand throws and launcher
shots share the same stock and the same offensive budget.

The explicit hand-availability test rejects launcher use while the operator is
holding a hand grenade. This conservative fixture rule is not a new universal
equipment or racial anatomy ruling. Binding, Sleep and incapacity use the actual
body's existing gates; a declared ready magazine does not waive them.

Failed delivery or insufficient actions preserve the ready round, stock and
unspent offensive commitment. A real resolver exception rolls back the whole
shot's ammunition, actions and damage. Firing uses a transient range/ready
adapter to the frozen grenade resolver; it cannot permanently increase hand
throw range or leave a fictitious held grenade afterward.

## Geometry, turns and recovery

The existing map, closed rays, actual footprint, smoke and pre-blast solid/cockpit
snapshot apply. Each physical body receives at most one application per blast,
including allies. Destroying a wall still cannot expose a previously protected
body to the same blast. Partial-wall damage and shared HP remain unchanged.

Launcher scripts execute after paid movement and before utilities, on the real
operator's turn. Up to two ordered reload/fire attempts share its actual action
and attack budgets. Hand and launcher scripts cannot both claim the same body
turn. No tactical choice, blind fire, spatial waves or mission behavior is inferred.

The new bounds are eight launchers, 32 turn scripts and at most 64 attempts per
scene. The map/entity/trial/round limits remain. Preparation combines existing
path/delivery/blast estimates with all launcher shots inside one 250,000-step
geometry ceiling and existing total work/result/page limits. Failed shots do not
reset geometry work. Fresh trials own independent stock and ready positions.

Snapshots retain scene, source, configuration, seed and actual paired checkpoint
identity. A changed source/configuration rejects resume. Cancellation, restart
history, progress, paging and the below-normal single worker use existing storage
and protections. No database replacement or additional process is introduced.

## Validation and rollout

`scripts/validate_hp_launcher.py` verifies synchronized contracts/examples, focused
tests and actual disposable Windows protected-worker execution. CI also runs
independent Draft 2020-12 validation and the complete historical/native gates.
See [validation evidence](HP_LAUNCHER_VALIDATION_2026-12-05.md).

PR #29 is merged at `25a4b541812300f1917013d2db62b2126f581f27`. This next major
delivery extension is a separate review unit. All installation stays deferred
to the final guarded bundle. Version 4.0.0, primary `research-1` and the exact
four outer MCP tools remain unchanged.

Source-specific spell and other weapon areas, projected shields, displacement,
collision, partial structures, spatial waves/objectives and observer-limited
tactics remain later work, along with the recorded 4.1 qualification gaps.

## Reviewed continuation

PR #30 is merged at `3c044b74de60f39e29ddf8a55f23473984749e87`.
The hp-launcher-1 engine remains frozen. Separately opt into
[hp-barrier-1](HP_BARRIER.md) for the restricted self-projector/direct-weapon
foundation. Launcher-area interception remains unsupported in that substage.
