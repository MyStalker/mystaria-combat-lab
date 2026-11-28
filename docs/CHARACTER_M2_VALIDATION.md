# 4.1-M2 development validation and handoff

This records pre-publication Linux/Python 3.12 verification. Windows CI and
installed-runtime validation are distinct; no installation is performed.

| Check | Result |
|---|---|
| `python scripts/validate_character.py` | 35 deterministic tests pass; both schemas and three examples synchronized |
| Independent Draft 2020-12 checks | Both schemas and all examples validate with `jsonschema`; no runtime dependency added |
| Full unit suite | 434 entries: 426 pass, six skip, two pre-existing Windows-native launcher import errors on Linux |
| M1 suite | All 28 tests pass; its schemas/examples remain unchanged |
| Historical examples | All 53 validate with the original MCP schema |
| Training exports | 252 legal roster/purchase fixtures, manifest hashes and sampled exact seeded repeats pass |
| Specialty replay | All six 3.4 examples repeat identically; frozen 3.2/3.3 digests pass |
| Actual stdio discovery | Four tools, 5,842 bytes, unchanged tool-list and submission schema fingerprints |
| Canon source pin | All 17 retrieved source blobs match the new manifest |
| Repository checks | Explicit staging, diff whitespace and tracked-content scan required before publication |

The two known Linux errors remain loading `test_launcher` and
`test_duel.MCPTests.test_launcher_waits_for_new_sqlite_schema`: both import
`ctypes.WinDLL`, unavailable on Linux. No launcher, worker or those tests changed.
The M1 baseline on this environment has the same errors; its prior Windows CI
passed all 410 tests. M2's Windows CI must establish its native result.

## New test coverage

The 35 tests exercise level-one and interpolated Skill income, independent SP/TP
ledgers, current racial arrays and milestones, custom/non-Hero provenance, negative
attribute extensions, approved HP/damage boundaries, universal Accuracy, Agility
and derived Poise, scoped initiative/direct-defense/profile modifiers, separate
END routes, shared enhancement ceiling, qualification-only bonuses, freed Weight,
independent Armor/ER/AP/damage, current-level owned-rank benefits and partial HP
caps, explicit price policies, approved Mana Capacity ladder and racial exceptions,
Quick/Full/miss/one-offense budgets, personal throughput and external exemption,
minimum-one eligibility, control/feint defenses, actual capability bindings and
geometry confirmation, actual critical confirmation modifiers, actor-specific
budgets, strict invalid requests, bounded work/output, old checkpoint preservation,
actual stdio invocation, deterministic snapshots and input isolation.

These are numerical fixtures, not Monte Carlo or installed-worker experiments.
Permission/geometry/source data are explicitly declared; full spell catalogue,
equipment anatomy/slots, engineering qualifications and fuel are not certified.
`commitment_legal` is deliberately narrower than complete operational legality.

## Decisions kept experimental

- Poise's Strength-only conversion: control uses floor(STR/20); no author-final conversion is asserted.
- Training prices/benefits: one explicit equal Accuracy/Agility control, not a new canonical menu.
- Enchanted END and Health allowance: caller chooses natural-only or HP-eligible END basis; cybernetic END excluded in both.
- Qualification allowance composition: higher of qualified DEX and actual DEX plus Handling allowance; source descriptions are not blindly added together.
- Attack damage contributions, inherent ratings, fixed AP, genuine requirements and permitted effects: supplied sourced profiles; names never infer missing rules.

Racial starting Skill does not automatically create SP/TP under the retrieved
global rule. Separate explicit sourced exceptional grants represent any
character-specific entitlement without changing that rule. No canon files or
saved character ledgers were changed.

## Review boundary and next milestone

M2 is a separate stacked PR based on `engineering-4.1-foundation`, whose M1 PR
remains unmerged. This preserves independent review and does not authorize merging
either PR. Engine release remains 4.0.0 with opt-in numerical milestone identity.

Required native checks are the existing full Windows unit suite, protected-worker
example smoke, HP/d20, training exports, specialty replay, actual stdio discovery,
research protected-worker acceptance and deployment recovery tests, plus both M1
and M2 validators. An eventual deployment requires author review, exact reviewed
source, guarded installation and actual connected verification.

M3 will bind real powered profiles/resources/target memory to these construction
and commitment interfaces. Actual machine/control/implant catalogue legality,
stationary teams and persistent sequences remain M4/M5. Spatial and optional
tactical execution remain 4.2/4.3. No corrected Vibro balance results are claimed.
