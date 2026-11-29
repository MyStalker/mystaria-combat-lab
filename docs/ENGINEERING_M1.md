# 4.1 milestone 1: numerical engineering foundation

Merged in PR #14 and installed with M2/M3a; see
[connected verification](engineering-connected-verification.json).
Engine release remains 4.0.0; this opt-in numerical extension
identifies itself as `engineering-1`, milestone `4.1-M1`, config version 1.
It does not change the historical `research-1` ruleset or provide 4.1 combat.
See [the audit and roadmap](ENGINEERING_ROADMAP.md) for the complete dependency map,
canon gaps, remaining milestones and release gates.

## Discovery and examples

Use the existing `submit_experiment` envelope, with a fresh UUID, outer seed 0
and trials 1. Set `configuration` to:

```json
{
  "schema_version": 4,
  "ruleset": "research-1",
  "request": {"api_version": 1, "action": "engineering.specification", "payload": {}}
}
```

This returns the complete strict numerical input schema and limitations.
`engineering.evaluate` accepts that schema directly as its request payload.
`specification` and `capabilities` also list these actions. No outer MCP schema,
tool count or existing transport fingerprint changes. This extension must be
installed through a reviewed future release before connected use is possible.

Ready examples are in `examples/engineering-4.1-m1/`:

| File | Purpose | Expected result |
|---|---|---|
| `construction.json` | Diagnostic assembly, shared controller in two modules | 6 finished Weight, 18 consumed stock units, 6 DEX Handling, zero shared Weight charge; no catalogue certification |
| `qv-fuel-day.json` | Approved illustrative QV arithmetic, full Integration active pilot | 48 travel MP + 108 combat MP = 156; 66 supplied MP, two recharge steps (45 + 21), zero fuel left |

The QV example supplies explicit costs and accounting steps. It neither derives
an Integration curve nor constructs a complete legal mech. It deliberately tests
fuel only: Hex production/containment, real action costs, travel speed, actual
combat results and full assembly qualifications remain for later milestones.
Eight hours of routine travel is represented by sixteen half-hour draws of 3 MP;
travel is not charged at combat-round rates. No automatic refill occurs between
the declared battle-round draws.

Numerical evaluations are deterministic, read-only calculations like existing
`build.construct`. They are **not queued experiments or saved result records**.
They return their complete configuration, hash and executed source provenance.
No Monte Carlo seed/CI/win rate is meaningful for this mode. Existing job
identifiers, tables, checkpoints and resume rules are untouched.

## Construction contract

Every payload explicitly provides `entities`, `components`, `assemblies`, `pools`
and `transactions`, including empty lists where appropriate. Only `mode:numerical`
is supported. IDs are bounded unique path-safe names. References must resolve.

Components declare material, Quality (0 Junk, 1–6), size, classification,
`finished_weight`, `stock_consumed`, `abstract_cost`, named numerical ratings and
source provenance. The validator does not infer material conversions, recipes,
Magical Tempering, Mastercraft permissions or catalogue qualification. Such
mechanics must be encoded as explicit sourced requirements until their dedicated
constructors are implemented. An arbitrary caller-declared `approved` label is
not an independent engine certification of canon.

An assembly selects component IDs, named modules/submodules, structural/power/data/
fluid connections and requirements. Sharing a member across modules or assemblies
does not duplicate inventory, cost or owner burden. Shared hardware must have the
same owner and governing burden; split custody/contradictory burden is unsupported.
Module nesting is acyclic and at most 16 deep. Connections declare topology only;
they do not yet execute power routing or infer bandwidth, Load or flow ratings.

`governing:weight` charges shared equipped Weight. `handling` reports the finished
burden as the assembly's DEX Handling requirement and charges zero shared Weight.
`installed` reports its real installed physical Weight separately, with no automatic
support qualification. Handling requirements are per assembly, never summed into
an extra universal DEX gate. Genuine recoil, structural, magical, mount, processing,
compatibility and other requirements remain independent, explicitly declared checks.

Requirements use the unchanged bounded safe expression language, returning a
Boolean. Scoped references include:

| Scope | Values |
|---|---|
| `assembly.*` | `finished_weight`, `stock_consumed`, `abstract_cost` |
| `component.ID.*` | `quality`, `finished_weight`, `stock_consumed`, `abstract_cost` |
| `component.ID.rating.NAME` | Explicit component ratings such as Sustained/Burst capacity, mounts, Frame HP or processing |
| `owner.NAME` | Explicit supplied qualification context, not an automatically derived character attribute |

Receipts show every unique contribution and requirement expression, actual referenced
values, pass/failure and source label. `feasible` means supplied checks passed;
`catalogue_legality_certified` is always false in this milestone. Failed requirements
are returned as construction diagnostics; malformed/unsafe requests reject.

Composite Quality is the unrounded arithmetic mean of the explicitly selected
functional component IDs. The caller must resolve optional/nonfunctional membership;
no rounding, missing-component policy, passive bonus or Mastercraft eligibility is
inferred. Individual component ratings remain visible.

All prices are abstract experimental units. Consumed stock and finished Weight
are separate accounting quantities, with no mass/recipe conversion inferred.

## Entity and resource contract

Entities have stable IDs, teams, biological/mechanical/hybrid kinds, declared
controller bindings and explicit pool access. Multiple entities may reference one
pool. Its single global balance is never duplicated. Each pool has an owner who
must reference it. Controller ownership grants no actions, training, attributes or
Shimmer. Controller cycles and automatically heroic mechanical entities reject.
Control modes are identity metadata only until the control resolver is implemented.

Resource kinds are personal mana, Codex, Leywell, capacitor, Hex-Cell and consumable.
MP/Hex/count units cannot be implicitly converted. Each pool has finite shared
Capacity, per-accounting-step Discharge and Recharge, compatible colors and initial
contents. Multiple colors share one Capacity. `neutral` supports uncolored resources.
Independent supplies are explicitly selected; there is no automatic fallback.

A transaction declares an actor, unique ID, nondecreasing integer `step`, reason
and one or more operations. The actor must have explicit access to every pool.
Steps reset rate limits only; they do not restore balances or grant actions.

| Operation | Behavior |
|---|---|
| `consume` | Debit selected balance and Discharge; optionally deposit explicit generated waste in actual compatible Hex-Cells |
| `transfer` | Debit source and credit destination; same units/color, source Discharge and destination Recharge; no consumption or automatic Hex |
| `refuel` | Explicit labeled external input, bounded by Capacity/Recharge; logged as supplied fuel, never free implicit generation |
| `service` | Explicit labeled Hex removal, bounded by balance/Discharge; does not restore fuel or repair equipment |

All operations in a transaction validate on a copy before commit. Insufficient
fuel, rate headroom or waste containment rolls back **every** cost, including earlier
operations. Failed transactions include a reason and no committed ledger entries.
Unknown fields/IDs, incompatible access/color/units and invalid dimensions reject
the configuration before execution. Overflow currently refuses the transaction;
release/leak/filter/failure consequences are unsupported, not silently ignored.

Every committed debit/credit shows before/after, amount, color, pool and cause.
Totals distinguish consumption, transfer, external input, generated waste and
servicing by unit; transfers never inflate spent MP. Exact decimal-input arithmetic
prevents binary floating-point residue causing premature exhaustion. Serialized
receipts use ordinary JSON numbers. These transactions do not yet enforce an
action's canonical tariff, Channel Limit, Hex-per-MP conversion or weapon fallback;
the powered-action binding belongs to 4.1-M3. A declared miss still debits its
explicit transaction, but this is not a simulated Vibro miss test.

## Bounds and verification

Limits: 32 entities, 128 unique components, 32 assemblies, 128 pools, 128 transactions,
16 operations per transaction, 16 requirements/64 modules per assembly, 16 nested
module levels, 32 ratings/context entries, 200,000 shared expression steps and
240,000 payload bytes, 4,096 worst-case ledger entries and 1 MiB result bytes.
Component definitions are stored once in the construction receipt; assembly
receipts reference those IDs. Existing outer request size/worker limits are preserved.
No GPU, new parallelism or worker process is introduced.

Run `python scripts/validate_engineering.py` for portable tests and byte-for-byte
schema/example synchronization. Regenerate only this milestone's exports with
`python scripts/build_engineering_examples.py`.

Full Windows regressions, protected-worker and recovery checks remain release
gates. The current environment's Linux results cannot establish Windows worker
health, installation, migration behavior or connected deployment.
