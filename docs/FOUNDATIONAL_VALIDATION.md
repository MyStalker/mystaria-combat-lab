# Upgrade 3.3 validation record

Validation performed on Windows, November 23, 2026 (author's local date), with
Python 3.15 in a disposable development checkout based on Lab main
`b8fcd83c3db10131cea994761761d90e8533c193`.
Approved experimental Codex documentation is published at
`f6ed9c8f37d7919a412832a850091287736eabb0`.

| Check | Observed result |
|---|---|
| Full automated suite | 338 tests passed |
| New foundation suite | 15 tests passed; numeric contracts, legal budgets and attribution |
| Published examples/schema + protected caster smoke | 47 JSON examples validated; both caster smoke jobs completed |
| Protected HP/training worker | All 18 example families completed twice with fresh UUIDs; exact in-process/worker digests and adapter-restart persistence agreed |
| Worker safety | Below-normal priority; four tools; running cancellation; old history retained; existing memory/pacing code unchanged |
| Historical training exports | 252 legal roster fixtures; 144 baseline and 108 calibration conditions validated; exact sampled historical repeats |
| Legacy seed 42 | `14cc883cde7fb886d082f3e0375f13e4bbb600c485bee84fe8faeac08a0180cd` preserved |
| Frozen HP/d20, HP/d20-2, training through 3.2 | Existing exact golden digests preserved |
| Numerical optimization | Not performed; candidates remain experimental |

The new tests include base/attribute coefficients, rebasing order/minimum/no double
subtraction, all thirteen racial fixtures, benefit curves/maximums/current-level
progression, partial HP caps and early purchase retention, interpolation/endpoints,
monster stage/mode isolation, primary-first scarce-budget allocation, legal earned
and available TP, explicit builds, duplicates, five-attribute marginal effects,
lawful alternate damage routes, natural-roll probability enumeration, sampled
analytic agreement and deterministic repeats.

The exact five new seed-42 simulation digests and executed source SHA256 are in
`training-3.3-regression.json`. Each fixture uses 20 trials per matchup. These are
small reproducibility/implementation checks, not reliable final win-rate estimates.

**Deployment boundary:** The connected production worker was separately observed
through ChatGPT reporting engine **0.11.0**, capability **flexible-specialization-1**,
commit `b8fcd83c3db10131cea994761761d90e8533c193` and source SHA256
`0649e48305c3b5dd733be0a45a282fc47dc2c96625b675defeb6aa53c65fc691`.
This record does not claim that publication, CI or a disposable worker installed
0.12.0 on the existing production installation. Use guarded deployment, refresh
the existing plugin and run the five examples twice through ChatGPT before
claiming live Upgrade 3.3 verification.

The local task environment permits writes only in its workspace and temporary
directories; the existing installation is outside those writable roots. Native
Git networking also failed with `getaddrinfo() thread failed to start`; source
retrieval/publication uses the GitHub connector with expected-parent checks.
No credentials, private configuration, runtime history or unrelated Battleboards
are included in the published changes.
