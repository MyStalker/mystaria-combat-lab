# Minimal shield upgrade verification

No Monte Carlo, matchup studies, balance optimization, live MCP submissions or
statistical comparisons were performed. No production worker was restarted.

| Group | Assertions | Result |
| --- | --- | --- |
| 1 | 1,000 defensive Power → standard 1,000 / protective 500; three wounds; existing MP/channel/action payment; solid movement obstruction | PASS |
| 2 | Single-die miss/contact/body routing, melee segment, finite geometry, behind-wall direction and best-cover nonstacking | PASS |
| 3 | Piercing one-wound cap/overflow, Blunt final Defense ×0.75, ordinary Slashing, breaking overflow, Junk capacity and explicit ceramic conflict | PASS |
| 4 | White energy protection subtracts Power independently; physical damage-form contacts rejected; no physical wounds; torso facing | PASS |
| 5 | Medium and target perception, actual availability/eligibility, spell-specific permission, half-range absorption, origin-based reach, changed wall direction | PASS |
| 6 | API validation and dispatch, explicit 30% partial fixture, full/partial/escaped multi-target exposure, prepared directional wall, legally turned held shield, finite remote casting resources | PASS |

First run: **6 tests, 0.019 seconds**. Narrow follow-up after geometry, schema,
energy serialization and blast handling review: **4 affected tests, 0.005 seconds**.
Final endpoint/directional-impact review: **2 affected tests, 0.004 seconds**.
No failures. Only group 6 invokes the experiment dispatcher, once per test run;
all remaining assertions call deterministic mechanical helpers. None of these runs
opens SQLite, submits a job or creates a worker. CI may repeat the same bounded
checks on the review branch; it does not run the old simulation smoke scripts.

`python scripts/validate_examples.py` validated **27 JSON inputs** and the
exported MCP schema; it was run **without --smoke**. The two additional spatial
examples added after the first validation are validated before publication and
are not executed. Repository publication and whitespace checks are separate
static checks, not combat scenarios.

Full historical regression and protected-worker batch scripts were deliberately
not run because they perform trials beyond the author's explicit scope. Existing
offensive, status and duel execution code is untouched. This is a focused
mechanical verification, not a claim of comprehensive regression coverage.
