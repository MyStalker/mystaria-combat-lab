# Hardlight and workflow candidate — December 7, 2026

Base main: `a4330e9cce02e94d0598693368e25ff0c629738e`, complete tree
`13256e4f6ad9751bff536cb1a3715c982ce7bab1`. Current canon main was fetched as
`a57b746bc108051b45ab2623d7d34b2eefcdc4cb`; the owning Orbcraft blob is unchanged
at `24f6d37ca8080a39f96c1725501c36ca538a6ef9`. Navigation, changelog, repository
instructions and combat/media references were also retrieved. See the manifest.

Executed candidate engine SHA256:
`bcdaf5cb5b79f04c8193ac68f940b48d59282047c5efccb41d51053fb99442e1`.
Only additive API/worker routing changes touch existing production modules;
all prior simulation engine modules and archived examples/digests are preserved.
The candidate also carries the unmerged PR #37 workflow implementation.

## Observed portable verification

`python scripts/validate_hp_hardlight.py --external-schemas` passed:
33 focused regressions, three independent Draft 2020-12 contracts and five
complete synchronized requests. These cover actual hardware, complete fuel and
grips, 30-turn full-loadout and 90-turn fractional single-projector exhaustion,
native weapon/AP and HP/Guard overflow, shield renewal/anti-refresh controls,
competing discharge, atomic failures, fresh trials, query immutability, queue
identity, checkpoint cancellation/resume and retained result pages.

The 22 CI-routing/evidence tests pass, including the additional required Hardlight
acceptance command. The full existing unit suite is executed as a separate
candidate check; its final observed outcome is recorded in the PR description.
Portable results do not certify the Windows Job Object or connected installation.

Direct developer-harness controls used seed **20261207**, two trials in each of
two cases, **four actual encounters per control**. These are tiny correctness
controls in an isolated cloud workspace, not Combat Lab balance experiments or
claims of execution on the author's PC. Their observed simulation digests are:

| Control | Digest |
|---|---|
| Three Medium projectors | `dbaa051c2ed8733926379f456768aff01152972b7c607f1ae3c98b4084f4e4c8` |
| Mixed armor/other classes | `514694ba39707f3cada1ba4f3f97cd9434a571a29bd5e72f86d3e332cffe354a` |
| Coordinated second-turn reconfiguration | `f74d4e74deb16f31fd444ed5e19450b8e68b9efb5072b248f1b50a030f431bde` |

The unit suite independently repeats a complete seeded plan and checks equal
digests. The native acceptance script is prepared to repeat all three controls
and verify real protected execution, immutable resume and adapter restart history.

## Native and deployment boundary

GitHub run `47662137842` has failed on three attempts before a runner/step starts;
the latest observed plan job was `146855962675`. No tests ran in those attempts.
The available connector does not return its annotation detail. The reason is
unconfirmed; no account, billing, security or permission settings were changed.

Complete native Windows regression and protected-worker acceptance are mandatory
before merge. Real parallel-lane timings and main exact-tree evidence reuse also
remain unverified. The PR records the latest candidate run and publication/tree
identity; publication alone is not acceptance or deployment.

The existing PC connection most recently returned HTTP 429 at the gateway. No
live job, restart, installation, database change or CPU/RAM/VRAM policy change was
performed. Installation remains deferred to one final guarded bundle. Shield
ordering, floor/refresh, coverage, recipes and broader qualifications remain the
explicit tests described in HP_HARDLIGHT.md; no numerical canon was approved here.
