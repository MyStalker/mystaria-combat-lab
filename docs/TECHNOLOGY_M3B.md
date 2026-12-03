# 4.1-M3b: source-pinned technology profiles and the complete Vibro matrix

Development branch `engineering-4.1-m3b`, based on main
`943641e37d539c4fb39a88615289af37c6c65e51`. This independently reviewable compiler
builds ordinary validated `powered-1` scenes and plans. The installed M3a worker
can execute these **data plans** without changing its code. The new compiler's
nested API actions require a later reviewed matching adapter/worker installation.

## Authority and remaining gaps

Retrieved Codex main is `34b95fb1f219d1a4feb18ea4de9810a943b23896`. All fifteen
relevant source blobs were verified byte-for-byte against this head. Index,
changelog and combat source pins have been refreshed after recovering the compiler;
the owning engineering and equipment tables are unchanged. See
[source manifest](technology-canon-manifest.json). No canon is changed.

| Quantity | Source classification / behavior |
|---|---|
| QI Rapier / War pick / Dagger body Weight | Approved owning shape values 6 / 6 / 2 |
| Governing requirement | Finished burden consumes Weight **or** requires Handling; no duplicate biological Weight charge |
| Rapier inherent / AP QI–V | Working conversion 50/79/114/144/181 and 28/45/65/82/103 |
| War pick inherent / AP | Working conversion 58/91/131/166/208 and 33/51/75/94/118 |
| Dagger inherent / AP | Working conversion 39/63/92/116/145 and 22/36/52/66/82 |
| Honed | Same finished body Weight, DEX-specific contribution, precomputed subtraction of .7 × actual source WR; fractional rounding remains an explicit control |
| Hulking | Actual STR-mode war pick; 1.5× body Weight, doubled STR contribution and source-WR bonus; no generic STR gate or flat accuracy penalty |
| Hulking caps | QII/QV 8/16 references retained; QI/III/IV 6/11/13 are explicit experimental interpolation |
| Vibro bodies | Lightweight .75 damage/.5 Weight, Standard 1/1, Reinforced 1.5/1.5; AP fixed at construction under the declared working proportional rule |
| Additional hardware | Actual Drive, Codex, Hex-Cell, Filter and Sensor, counted once; no gratuitous Orb for basic local one-target memory |
| Structural support | Actual internal hardware plus declared active demand checked against separately rated supported capacity; unknown real forces remain conditional test inputs |
| Armor / material conversion | Sourced working Boughsteel/Adamantite rows; QI Boughsteel Weight follows the newer 6/12/24 owning reference; unresolved higher-tier/material values stay experimental |
| Training / economics | Full explicit M2 price/benefit policy, real SP/TP receipts; abstract costs and equal-stock placeholders do not certify manufacture or currency prices |

The caller receives the entire policy, source/configuration identity and actual
construction/training receipts. `canonical_legality_certified` remains false.
Mathematical feasibility is not complete recipe, material, tempering, Mastercraft,
Craft rank, anatomy or economic certification. The raw source WR never becomes
a second runtime damage source. Actual remaining biological point/TP budgets are
validated by the existing constructor; equipment labels do not grant attributes.

## Compiler and transport

Use the same four MCP tools and schema-4 `research-1` envelope:

| Nested action | Input / result |
|---|---|
| `technology.specification` | Optional section `case` or `matrix`; discover schema, source profiles, explicit experimental control and limits |
| `technology.construct` | One fully specified case, tuning and M2 training policy; returns a strict `powered-1` scene and full conditional receipts |
| `technology.matrix` | Explicit level/Quality rows, tuning, training, seed/trials, page size and offset; returns one admitted standard powered plan plus next offset |

Examples: [one case](../examples/technology-4.1-m3b/qualified_case.json) and
[matrix page request](../examples/technology-4.1-m3b/vibro_matrix.json).
`scripts/build_technology_examples.py` synchronizes two contracts and two compact
high-level envelopes. Expanded profiles are generated rather than copied into
large tool definitions. All study payloads still pass existing strict admission.

Shape, construction and target are independent inputs. Untested STR-Honed and
DEX-only Hulking combinations reject. The main matrix includes an additional
conventional war pick to give Hulking an actual same-shape control, rather than
silently changing a rapier's governing attribute.

Attribute allocation is budget-preserving. Four armor/material controls use the
same defender allocation qualified for the heaviest actual suit. END and Agility
specialists are separate declared archetypes. If a selected race/budget cannot
qualify, compilation fails rather than inventing capacity or lowering requirements.
The default attacker race is Untouched Serpentari and defender is Kharak; this is
a declared experiment, not an all-race population claim.

Training purchases use real nondecreasing prices, HP allowance, ranks and TP.
Hulking is planned around its cap before purchase; leftover TP can buy other
statistics without refunding an existing ledger. Caps apply to both powered and
unpowered choices. Optional `handling_floor` allocation moves actual invested DEX
points to END while preserving qualification and the total attribute budget. It
does not automatically turn Handling burden into extra Weight capacity. Armor
selection admits only a suit that fits the actual remaining shared capacity.

## Complete required study and computation limits

The default matrix explicitly selects level/Quality pairs 5/I, 25/II, 50/III,
75/IV and 100/V. These are research choices, **not** character-level equipment
gates. At each row it compares conventional Rapier and War pick, Honed Rapier,
Hulking War pick, and Lightweight/Standard/Reinforced Vibro Rapiers, against:
unarmored, light armor, Heavy Boughsteel, Heavy Adamantite, END specialist and
Agility specialist. Vibro has AP multipliers 2, 1.75 and 1.5. This yields
**390 distinct cases**. The 2× mechanic is approved behavior; alternatives are
experiments and not new default canon.

The standard 100 paired-seat trials per case yield 39,000 encounters. Each page
holds at most six cases and automatically stops earlier when the existing 50M
work or 240K request limit requires a smaller batch. Complete coverage, unique
labels, next offsets, constructor budgets and actual powered admission are tested.
No engine limit, worker priority/pacing, memory ceiling, transport schema or
parallelism is increased. Study pages stay within 20,000 encounters and 200 rounds;
compiler pages share a strict 2M expression budget and 4 MiB response ceiling.

Plans keep identical seeds/trial indices for paired comparisons, immutable
snapshots and existing cancellation/checkpoint/resume. Worker receipts, resource
costs and representative traces are available through existing result pages.
Actual geometry, ranged attenuation, sweep/area coverage, target formations,
machine control and mission recovery remain later stages.

## Validation

Fifteen new deterministic/integration tests cover all 390 constructions, complete
bounded pagination, source shape/attribute restrictions, real hardware/Quality/
supply ratings, independent budgets, shared Weight, Honed/strict Hulking,
actual reinvestment, no fictitious unarmored equipment, explicit structural
failure, target memory/AP variants, unsafe/unknown input rejection, deterministic
compiled-plan replay, read-only API behavior and frozen four-tool discovery.

`scripts/validate_technology.py` checks exact exports and invokes the compiler
through an actual disposable stdio adapter. Existing native protected-worker and
deployment recovery checks remain gates; the guarded installer conditionally
runs the new validator. Historical sources, examples and digests are retained.

Historical connected matrix results are recorded separately in PR #17. This
development task does not start another balance matrix. Only deterministic
construction fixtures and small bounded integration checks are used here.

This compiler is a recovered M3b substage, not completion of the complete powered
catalogue. Sonic/status lifecycles, Disruptor barrier interfaces, special ammunition,
Mastercraft VI weapon qualification, martial spell/enchantment operating reserves
and genuinely spatial weapon families remain unsupported here. Their names must
not be interpreted as executable capabilities from this compiler.
