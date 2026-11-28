# 4.1-M1 validation and review handoff

This records development verification on Linux/Python 3.12, before publication.
It is not a Windows deployment or a connected 4.1 experiment result.

## Completed verification

| Check | Result |
|---|---|
| `python scripts/validate_engineering.py` | 28 new tests pass; schema and both generated examples match exports |
| Independent Draft 2020-12 validation | Exported schema and both examples validate with `jsonschema`; no new runtime dependency |
| Full unit/regression discovery | 399 entries: 391 pass, six skip, two existing Linux/Windows errors |
| Unmodified baseline full discovery | 371 entries: 363 pass, six skip, same two errors |
| Published historical examples | 53 JSON examples and MCP export validate |
| Training manifests | All 252 roster/purchase fixtures; both manifest hashes; three exact seeded repeats per result set pass |
| Specialty regressions | All six 3.4 examples repeat identically; frozen 3.2 and 3.3 digests pass |
| Actual stdio discovery | Four tools; 5,842 bytes; tool-list and submission schema hashes unchanged |
| Compilation | New modules and scripts compile |
| Diff / publication scan | Run against explicitly staged files before publication |

Unchanged submission schema SHA256:
`cc8ff11e9401d868d35ca5e8669cdcd97062b47f44a4b63e6741947a7a9c9b7b`.
Unchanged tool-list SHA256:
`245ffef0efb54cfe537f63204b3a50b4650da49ba8cccf07a7ab9d7011e00724`.

The two full-suite errors are `test_duel.MCPTests.test_launcher_waits_for_new_sqlite_schema`
and loading `test_launcher`. Both import native `ctypes.WinDLL`, absent on Linux.
Neither launcher nor those tests were changed. The repository's Windows CI remains
the authoritative check for those tests and the native protected worker.

The 28 new tests cover shared-component accounting; Weight versus Handling;
explicit requirement values/failures; independent structure ratings; module cycles,
longest shared submodule paths and unknown IDs; unsafe expressions and bounded work;
atomic rollback, misses as declared expenditures, exhaustion, transfer conservation,
multicolor shared capacity, rate reset, Hex overflow and servicing; fractional MP;
shared pools across controllers; separate personal mana/consumables; QV autonomy,
active-pilot and documented Integration arithmetic; real finite daily refueling;
strict malformed/unsupported requests; actual MCP stdio calls; preservation of
historical database rows/checkpoints; unchanged standard capabilities/discovery;
trace/result bounds; generated schema/example synchronization.

QV deterministic fixtures reproduce 30 MP/autonomous round (three full rounds),
9 MP/full-Integration active pilot round (ten full rounds), and 48 travel + 108
combat = 156 daily MP, with 66 real supplied MP over two recharge steps. The
underqualification arithmetic fixtures supply sufficient experimental Discharge;
they do not certify that an ordinary QV Codex can discharge 72 MP in one turn.
No complete machine, actual combat win rate, Hex lifecycle, action timing or
travel-speed validation is asserted by those arithmetic fixtures.

## Review and deployment boundary

Only this focused numerical milestone is implemented. Current character conversion,
cybernetic legality, powered-weapon hooks, actual machine construction/control,
stationary group combat, encounter checkpoints, spatial combat and tactics remain
the separately reviewed milestones in `ENGINEERING_ROADMAP.md`.

Before this milestone can be installed, review its code/schema and obtain successful
Windows CI including full regressions, example smoke, HP/d20, training exports,
specialty replay, discovery, protected research acceptance and deployment recovery
tests. No persistence schema or worker dispatcher changed in M1; portable tests
preserve old records and checkpoint identities, and existing exact-source resume
guards remain in force. Do not report a live migration or resume verification
without exercising the installed Windows worker after an authorized deployment.

No branch merge, live service stop/start, worker reinstall, connection replacement,
authentication change, resource-limit change or Codex write is authorized by this
handoff. The next implementation milestone is 4.1-M2 (current character construction
and common action legality), followed by real powered equipment and mecha bindings.
