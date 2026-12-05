# Projected fields and programmable directional cover

`hp-projection-1` / `hp_projection_job_v1`, milestone 4.2-M2d, adds real
projected ally/object anchors and programmable cover to frozen `hp-barrier-1`.
The ordinary direct weapon HP/armor/ER/critical/Guard resolver remains in use.
No historical engine, canon reference or installed service is changed.

## Interface and contracts

| Action | Behavior |
|---|---|
| `hp.projection.specification` | Scene/plan/query contracts, limits and unsupported scope |
| `hp.projection.query` | Read-only `field`, `projection` or `cover` preview |
| `hp.projection.prepare` | Validate actual hardware, anchors, map and bounded work; zero trials |
| `hp.projection.job.submit` | Protected-worker paired projected-field/cover encounters |
| Existing `job.status/results/cancel/resume` | Source/configuration-checked history and recovery; `projection_encounters` progress |

Three exported schemas and five complete requests live in
`schemas/hp-projection-v1-*` and `examples/hp-projection-4.2/`. Replace example
UUIDs for new submissions. Preparation and every preview spend no actions or
resources and create no jobs or research command history.

The scene wraps a frozen self-barrier hardware manifest. Its `body` remains the
actual projector owner; the outer control supplies the protected `target`.
Inner control orders must be empty. The outer explicit projection policy governs
target selection; this does not broaden old `hp.barrier.*` behavior.

## Projected protection

Owners remain independent one-voxel biological characters with the actual
equipped handheld projector, mount, dedicated Codex, filter and Hex-Cell already
qualified by the self-barrier layer. Existing Quality BR and fractional costs
are unchanged; recipe, Weight and anatomy qualifications remain conditional.

An anchor may be self, a confirmed willing same-team character, or an allied
unoccupied one-voxel machine object. Occupied shell/pilot interfaces, inert map
objects, other sizes and hostile targets reject. A hostile anchor requires its
separate offensive/save procedure and outgoing suppression; neither is inferred
from friendly projection.

The handheld projection range is the sourced 30 feet, independent of Quality.
Actual footprint positions and continuous Line of Light qualify projection.
This stage uses the existing closed center rays, body obstruction and tile-smoke
test model. Transparent solids transmit projection light under an explicit
policy; they still block ordinary physical delivery. Projection does not grant
the operator remote sight, new target knowledge or new sensor capabilities.

Activation takes one owner action and pays the full first upkeep. Voluntary
deactivation takes one action; changing an active target requires deactivation
and a new activation. Existing free/paid owner-turn mode switching remains.
One technological field may protect a target at a time, even if multiple real
projectors are equipped by different owners. Failed initial link, overlap or
payment checks leave actions and fuel unspent.

Automatic upkeep occurs on the projector owner's turn, not the protected ally's
turn. It continues without new conscious commands while the relevant bodies
remain eligible. Matching incoming successful direct weapon hits debit the
projector owner's actual supply and apply BR before ordinary armor/ER. A miss
created by cover pays no interception charge. Insufficient full fuel/discharge
passes the whole attack; no partial protection or debit. Friendly outgoing
attacks remain unaffected. No shield HP or new Agility bonus is introduced.

Link checks run at committed event boundaries and at every intermediate cell of
each actual movement route, including an unrelated body's movement through the
beam. Losing range/light ends the field, even when the final endpoint has a
clear link again. Returning does not reattach; a new successful activation is
required. This route-cell model and ending on source/target defeat are explicit
test policies. No attack opportunity or movement restriction is added.

## Programmable cover

Cover is configured using named tiers, qualified partial-obstacle map overlays
and an explicit list of actual ranged weapons eligible for the modifier. It is
not guessed from weapon names or granted to every attack. A feature supplies
actual map cells, an axis and incoming direction. Its cells must intersect the
selected exposed attack ray outside the source and target footprints. Off-ray,
reverse-direction, unqualified and melee packets gain no bonus. Multiple
features contribute the highest applicable bonus, never their sum.

These overlays represent qualified partial obstacles or apertures below the
whole-voxel solid model. They do not change existing movement or certify detailed
anatomical exposure. A real full solid wall rejects a normal direct attack;
it is never replaced by a large cover bonus. Partial overlays cannot be declared
inside a full solid obstruction. Cover destruction and finer structural geometry
remain separate work.

Each tier's `bonus` is an existing bounded `expressions-1` expression. Permitted
references are `distance_feet`, `smoke_tiles`, `target.agility` and `round`.
No randomness, named formula lookup, I/O or arbitrary code is allowed. The result
must be an integer from 0 through 20. A shared 4,096-step evaluation budget bounds
each cover query. Invalid references and constant results reject construction;
context-dependent invalid results reject atomically when evaluated.

Example conditional bonus:

```json
{"op":"if","args":[{"op":"ge","args":[{"ref":"distance_feet"},20]},6,4]}
```

This gives a test bonus of 6 at 20 feet or farther and 4 nearer. Fixture tiers
2/4/6 and this expression are research settings, not approved canonical d20
cover values or a conversion of the archived hit-difficulty ladder.

The selected bonus applies only to this incoming ranged hit and critical
confirmation DC. It leaves stored Agility, initiative, Reflex, Poise, armor,
ER, damage, AP and Pressure unchanged. Natural 1/20 and the common confirmation
procedure remain. Smoke is a separate attack modifier. Cover and actual barrier
interception occur once within the same outer atomic transaction; an exception
or uncommitted attack cannot leave interception fuel or cover metrics behind.

## Bounds, records and rollout

Existing map, body, encounter, round, payload, trace and result/page limits remain.
New cover bounds are eight tiers, 32 features, 64 cells per feature and 256 total
feature cells. Preparation conservatively admits the combined base geometry,
continuous projected links and cover queries, plus expression/control work.
Fresh trials have independent targets, inactive fields and original fuel.

Results retain source/configuration/seed identity, actual control receipts,
cover configuration hash, target states and cover/interception metrics. Paired
checkpoints reject source/configuration changes. The same four outer MCP tools,
version 4.0.0, primary `research-1`, below-normal single worker and 4/6-GiB memory
target/ceiling remain. Raw live experiment history is not part of publication.

See [validation evidence](HP_PROJECTION_VALIDATION_2026-12-05.md) and
`hp-projection-canon-manifest.json`. PR #31 is merged at
`00a0a97c343bfc9bf59c791b21cba43e45369308`. This major extension is a separate
review unit. Installation remains held for one final guarded bundle.

Status/hybrid/area interception, hostile anchors, Collimated walls, Hardlight,
conventional-shield ordering, complete hardware/size qualification and broader
spatial/tactical work remain incomplete. No full Orbcraft balance claim is made.

## Reviewed continuation

PR #32 is merged at `621818ea675b76e4a98f6453d9f14b8223fbade4`.
The separate [typed interception stage](HP_INTERCEPTION.md) adds qualified
conditions and physical bursts without broadening this frozen direct-weapon
interface. General spell areas, hostile anchors, walls and shield ordering remain open.
