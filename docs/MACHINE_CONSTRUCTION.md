# Numerical machine construction — M4 substage

`machines-1` provides read-only sourced construction arithmetic through the
existing four-tool transport. It is a numerical M4 substage, not completed M4
machine combat, cybernetic installation, or a declaration of legal manufacture.

Current authority is Codex `34b95fb1f219d1a4feb18ea4de9810a943b23896`, especially
`40_Kobold_Technology_and_Orbcraft.md`, blob
`24f6d37ca8080a39f96c1725501c36ca538a6ef9`.

| Nested action | Input | Output |
|---|---|---|
| `machine.specification` | `{}` | Complete numerical construction schema and explicit limits/gaps |
| `machine.evaluate` | Recipe from the schema | Per-component profiles, mixed-material Weight, Frame HP, Load capacity/demand, locomotion, control and operating-cost diagnostics |
| `machine.structure_check` | `construction`, `kind`, `roll`, `override`, `rounding` | Flat Structure Check diagnostic; no hidden state mutation or resource payment |

Structure, Frame, plating, manipulation and propulsion remain separate. Structure
and Frame material and Quality are independent.
Frame HP uses exact rational size/material/design multiplication and floors once;
in particular the handheld one-sixth factor cannot round an exact 50 HP down to 49.
The source's actual reference
tables are used; there is no universal material strength formula. Boughsteel,
Springsteel, Adamantite and Reprise Bronze have sourced Structure/Frame profiles;
Nullporcelain supplies its sourced plating ER. Trufula, Glassweave, Skyvein and
other missing family profiles reject instead of acquiring invented benefits.
Such materials can occur as explicitly rated experimental hardware components,
with all associated qualifications disclosed as conditional.

VI requires matching Orbcraft V and Anvilcant V declarations and uses actual VI
profiles, including the separate VI plating table. Junk Frame HP remains
unresolved and rejects. Actual
component Quality is preserved; the reported composite is an unrounded arithmetic
mean of the explicitly declared functional recipe. This does not certify optional
component membership, anatomy, accommodation, Mounts, material stock, tempering,
manufacturing time or legal prices. Fabrication gadget capacity is reported, not
treated as a geometry or integration certificate.

The working vehicle Actuator/Articulation and propulsion catalogues include
specialties, actual MP and Load. Unknown nonvehicle cost scaling rejects.
Task-specialized DEX never becomes whole-machine Evasion. Pilot attributes are
not added to mechanical attributes. Controller efficiency is calculated per
declared mode: actual Integration, the separate active-piloting factor, and
independent combat computation are distinct. Invalid double charging or
autonomous operator discounts reject. This receipt does not schedule controllers
or confer additional actions, training, personal mana or Shimmer.

Finished Weight enters each independent Load comparison once. The explicit
`sum_declared_peak_test` aggregation sums each component's larger sustained or
burst requirement for the burst comparison. This is an experimental simultaneous
duty policy; no unresolved universal aggregation rule is canonized. Limiter
diagnostics are separate from an explicit override. Structure Check thresholds
are unmodified d20 10/15/automatic failure in the approved brackets. Failure
reports quarter-intact-HP loss and loss of temporary Hardening, with explicitly
selected whole-HP rounding. Additional catastrophic cascades and Codex Stability
are unsupported, never invented. The structure diagnostic does not claim that
reported action/MP costs have been paid by a combat resolver.

Hardening's multiplier is explicit within the approved maximum of two; its
unresolved spell prerequisites and upkeep are not certified. There is no automatic
green repair, passive recovery, free refueling, or linked Shimmer reserve.

`scripts/build_machine_examples.py` synchronizes the schema and three executable
requests. `scripts/validate_machines.py` runs deterministic checks and obtains the
three receipts through an actual disposable stdio adapter. No Windows services,
queue, databases, credentials, pacing or worker limits are changed.
