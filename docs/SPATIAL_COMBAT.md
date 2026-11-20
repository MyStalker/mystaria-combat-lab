# Spatial shields, spell origins and area delivery — 0.7.0

`spatial_resolution_v1` is an opt-in, deterministic **scripted resolution** mode.
It extends the existing four-tool API and worker dispatcher. It does not replace
the autonomous one-dimensional duel modes. `trials` must be **1**; no seed loop,
Monte Carlo sampling, matchup statistics or tactical optimization runs here.

Examples: [Ice Wall](../examples/spatial-ice-wall.json),
[remote origin](../examples/spatial-remote-origin.json), and
[multi-target area](../examples/spatial-area-foundation.json).
The last example is the one integration resolution in the six unit-test groups.
The other examples are validated inputs, not additional combat runs.

## Source and status

Implementation source was the exact tree of Combat Lab main
`44583f835d2b64a4a01194171d195c6d43e6463b` (tree
`0ef1b6752ad131066fd89273298322086a900655`). The available local recovery commit
has different history but the **identical tree**. Native Git networking was
unavailable; GitHub connector publication uses the actual remote main parent.

Canon was retrieved from Mystaria Codex main
`b45375ac8d2dd095f49c704f1bee51debe856dee`: Canon Index first, then Canon
Changelog, Combat/Endurance, Physical Shield Profiles, Magical Media/Contests,
Wakecraft, Warlock Manacraft, Equipment/Economy and repository AGENTS.md.
The author's November 20 upgrade prompt is the controlling clarification for
Ice Wall and remote-origin behavior. **No Codex files are changed.**

Approved/author-directed mechanics implemented:

- Physical held shields, world-positioned magical solids, and anchored magical
  energy shields are separate classifications.
- Standard Ice Wall Defense is **Defensive Spell Power**, not its square.
  Protective Ice Wall has half that Defense. They have +1/+2 cover respectively
  and three wounds each. Configuration does not change casting price.
- One die resolves ordinary miss, obstruction contact, or body hit. Melee and
  ranged paths share the same finite geometry. Only contacts damage an object.
  Held shield and wall cover use the best eligible bonus, never their sum.
- Existing `P >= D / 2D / 3D` shield condition-loss thresholds are reused.
  Body injury retains the separate strict `.75 / 1.75 / 3` thresholds.
- Remote casting requires perceived, available, eligible medium, the specific
  spell's remote-origin permission, target perception and legal placement.
  Absorption is half Attack Range; reach is measured from the selected origin.
  Remote origin adds no accuracy penalty. One finite medium aliquot is consumed
  remotely instead of additionally consuming carried medium.
- Prepared Ice Wall spends the existing preparation actions and reserves MP,
  medium and Channel Limit. Its predefined next-attack-by/against trigger is
  outcome-independent. It expires at the beginning of the caster's next turn.
  Successful deployment pays the reserved casting costs. Unprepared casters
  receive no reaction. A prepared wall may face the triggering threat using
  explicitly supplied offset/size and otherwise legal placement/range.

Experimental policies, **not newly approved physical-shield canon**:

| Setting | Meaning |
| --- | --- |
| `shield_damage_policy: legacy` | Existing shield contact and only-on-breaking overflow |
| `piercing_blunt_test` | Piercing caps actual wounds at one and sends `max(0,P-D)` onward; Blunt applies existing 25% penetration to **final Defense**; Slashing uses ordinary Defense |
| `ceramic_conflict_policy: preserve_material` | First-wound ceramic collapse and remaining-capacity absorption take precedence over proposed Piercing overflow |
| `piercing_overflow_test` | Explicit alternative: ceramic still shatters, but Piercing uses `P-D`; condition collapse is not three separate inflicted wounds |
| `energy_to_solid_policy: unresolved` | Stop rather than invent magic-versus-solid damage |
| `physical_thresholds_test` | Explicitly test magical impact against physical condition thresholds |
| `absorb_no_wear_test` | Existing ceramic magical Rating multipliers (Glassweave 1.75, Nullporcelain 3), squared once, absorb Power without physical wear; excess still reaches the bearer |
| `avoidance.policy: speed_ratio_d20_test` | Score = supplied d20 × defender Combat Speed / supplied threat Speed; explicit partial/escape cutoffs and partial Power fraction are mandatory |
| `blast.policy: stop` | Intervening solid stops exposure under this test |
| `residual_on_break_test` | A destroyed obstruction transmits its calculated residual; an intact obstruction stops it |
| `wrap_fraction_test` | Caller supplies the fraction reaching a sheltered creature around the obstruction |

Ordinary body wound resolution is a `base_impact_test` equivalent, as in existing
Lab diagnostics; weapon-form severity remains unresolved. `delivery_only`
returns post-cover Power and does not invent injuries or status application.
It uses the explicitly selected solid-contact policy to test the obstruction.

## Configuration and geometry

See [the full executable schema](../schemas/spatial-v1.schema.json). For API
submission, put everything except `experiment_type`, `seed` and `trials` inside
`configuration`, alongside the existing top-level UUID. No old input migration
is needed: legacy and magic schema 1/2 inputs remain on their existing paths.

All distances and coordinates in this extension use **feet**, consistently.
Positions are `[x,y,z]`; normals are unit `[x,y]` vectors. A magical solid is a
finite vertical rectangle with center, normal, half-width and half-height.
It obstructs crossing attack/movement segments from **either** side. Attacks
originating behind it get no cover unless the actual segment crosses it.
Wall edges count as coverage; target/source endpoints do not count as attack
cover. Movement cannot land on or cross a solid wall. Arbitrary meshes, curved
surfaces, body silhouettes and volumetric fluid propagation are not modeled.

Entities carry existing physical `sheet` records. Existing fighter validation,
attributes, progression, burden, Combat Speed, wound modifiers and physical
armor penetration are reused. Full armor table shorthand is also accepted.
Independent MR is separately supplied as `extra_mr`. Optional `caster` uses
existing finite resource/implement validation. Its historic `spell_reach_tiles`
field remains required for compatibility, but does not supply this layer's
explicit legal range in feet. `attack_range` must be a caller-verified legal
spell range; attack events may shorten but cannot extend it.

Every carried held shield requires one `physical` barrier condition entry.
Its Defense comes from the existing equipment Rating table, squared once.
`max_wounds: 2` is restricted to QI Boughsteel Junk with final Defense ×0.9.
Supported held materials match the existing five-material engine table;
unimplemented specialty material powers are not inferred. Explicit arcs and
legal shield turning are experiment fixtures, not canonical arc selection.
Guard availability, handling, net Extreme Pressure and simultaneous-group
one-interception limits constrain held shield use. `visible` plus
`may_turn_shield` allows facing a legally interceptable incoming blast.

Energy shields have no wound fields in their input/output contract and reject
the physical contact function. They follow their bearer/torso and subtract
eligible protective Power independently of physical cover, using the existing
explicit `power_subtraction_test` policy. A hit does not deplete the shield.
Duration and arc are supplied; numerical duration/arc formulas are not inferred.

An area attack targets a location (`center`, `radius`) and declares each affected
entity plus its avoidance die. Exposure is resolved independently as full,
partial or escaped, rather than ordinary hit rolls against everyone. Radius is
checked geometrically. Cover rays begin at the **blast center**, which can
differ from the spell's travel origin. One blast contacts each barrier at most
once, at full incident Power, even when several sheltered targets are listed.
Geometry/condition is snapshotted before exposures, avoiding target-order
dependence in whether an initially intervening wall is encountered.

`impact_barrier` optionally models a projectile contacting an actual intervening
surface on its way to the declared blast center. The explicit blast policy then
controls propagation past that surface. This is a test hook, not an automatic
collision/ricochet/detonation solver. Choose center/geometry consistent with the
experiment; surface thickness and wrap-path length remain unmodeled.

## Scope, verification and deployment

Scripts use explicit `start_turn`, `move`, `face`, `cast_wall`, `prepare_wall`
and `attack` events. Movement/facing require caller-declared lawful timing;
initiative/pathfinding and group tactical decisions are not automated here.
Basic spell delivery pays the existing nominal-one-MP cast framework. Input
`power` is an **already calculated legal final Power fixture**, not a new
Power-versus-MP formula. Area pricing and qualified Ice Wall rank/SP prerequisites
remain external author-verified fixtures; `qualified` does not create a skill.

Existing Flame/Wakecraft/status/enchantment duel engines are unchanged. This
layer exposes delivered Power but does **not** run their multi-turn status
lifecycles, adaptive flame selection, Black counteractions, allied energy-field
passage or autonomous group combat. Those adapters are future work; do not claim
full AoE matchup win rates from the present deterministic foundation.

The exact avoidance score, cutoffs, partial fraction, arcs, blast propagation,
magic-versus-solid wear and ceramic/Piercing conflict alternatives are explicitly
unapproved numerical/test choices. No 50% partial-damage default is installed.

Local verification: six assertion groups, one dispatched multi-target scripted
resolution, no simulation submissions. After a narrow review adjustment only
the affected groups alone were rerun (four, then two). All passed. All 27 existing/new examples
validated, without executing them. See [verification notes](SPATIAL_VERIFICATION.md).

The review branch's CI deliberately runs only these six groups, JSON validation
and publication checks, overriding broad simulator scripts for this task's test
budget. Normal CI on other branches is preserved. No live services, resource
limits, queue, records or credentials are changed/restarted. A **spatial-1**
worker is required; stale workers reject these inputs. After review and merge,
install the reviewed source, finish active jobs, restart through the existing
launcher and refresh the existing plugin. Publication alone is not deployment.
