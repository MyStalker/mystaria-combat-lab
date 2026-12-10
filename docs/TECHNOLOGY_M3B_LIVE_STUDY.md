# Connected Vibro study: 390 conditional cases

Completed on November 29, 2026 through the existing protected Windows worker and MCP connection. This is a curated research record, not a new simulator release or final balance canon.

- **39,000 encounters:** 390 cases, 100 paired-seat trials per case, 65 sequential bounded jobs.
- **Eight additional low-fuel encounters:** two powered attacks per encounter, then permitted physical fallback; no partial debit on failed fuel transactions.
- **Levels / Quality:** 5/I, 25/II, 50/III, 75/IV, 100/V, explicitly selected research pairs rather than level gates.
- **Controls:** conventional Rapier and War pick, Honed Rapier, Hulking War pick, Lightweight/Standard/Reinforced Vibro Rapiers.
- **Targets:** unarmored, light armor, Heavy Boughsteel, Heavy Adamantite, END specialist and Agility specialist.
- **Vibro AP:** approved 2x and experimental 1.75x / 1.5x.

The [390-row CSV](technology-m3b-vibro-results.csv) retains actual win/loss/draw/timeout counts, paired-seat confidence intervals, hit/damage metrics and mana expenditure. The [JSON report](technology-m3b-live-study.json) retains complete study controls, canon blob pins, all 66 job IDs and simulation digests, and representative construction/training receipts and attack traces at every tested level. All matrix totals validate, with no draws, timeouts or blocked encounters.

Actual installed source was `fc018e79036a966ead692796c94a7136c6559e1c`, engine SHA256 `f28e3f858a35efa2b6b50afefd49cd40f274ae14113d0bfdc5cdfb257d282434`, extension `powered-1`. Runtime labels remain `4.0.0` / `research-1`. Worker CPU for the matrix was 57.6875 seconds; summed job elapsed was 249.4095 seconds, excluding connector latency and gaps. Peak reported working set was 36,990,976 bytes. No resource limits, launcher, tunnel, authentication or installation were changed.

Saved traces at each level verify normal AP on first contact, doubled AP on subsequent attacks without exponential stacking, target memory, and mana/Hex expenditure on misses. The matrix ended before fuel exhaustion; the separate eight-encounter fixture verified actual worker fallback with .5 MP initial fuel. Its 76 attempts included 16 powered attempts and 60 physical fallback attempts, consuming exactly 4 MP across the eight encounters.

The original `af207adc-cc40-4fce-8f72-5a9b70cf4102` record is retained unchanged. Full construction/training receipts and two representative trial traces per case can be paged through the existing `job.results` interface using the saved job IDs.

## Numerical boundaries

QI source shape Weight and the governing Weight/Handling distinction follow owning references; inherent/AP/WR and armor conversions are working candidates. Higher-Quality body Weight interpolation, Honed fractions, intermediate Hulking caps, training prices/benefits, stock/cost assumptions and active loads remain declared experimental controls. The active-load test inputs were zero; these runs do not certify real force demands or complete manufacturing/material/tempering/Mastercraft/anatomical legality. All receipts keep canonical legality false.

Armor controls use the same qualified defender allocation; END and Agility specialists are separate builds. Hulking uses an actual STR-mode War pick plus its conventional same-shape control. The population is explicitly one attacker race and one defender race. No generalized racial balance claim is made. The 95% intervals are descriptive estimates from 50 independent paired-seat clusters per case; no multiple-comparison correction or significance test is claimed.

## Implementation and publication status

The local `engineering-4.1-m3b` implementation adds a source-pinned compiler, strict case/matrix schemas, read-only nested API actions, exports/examples, and 15 deterministic/integration tests. The new tests and seven portable validation scripts passed; the Linux full suite had only the two existing Windows-only import errors and six skips. Windows CI for the new code remains pending.

The development environment disconnected before final staging and publication checks. **M3b simulator code and exports have not been published or deployed.** This documentation-only change preserves verified live results; it does not claim that the compiler API is installed. The installed M3a worker executed ordinary validated data plans. Final code review/publication and Windows CI must resume when workspace access returns. Machinery/cybernetics, scheduled groups/sequences, 4.2 spatial combat and 4.3 tactics remain later milestones.
