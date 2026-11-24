# Fresh ordinary ChatGPT handoff — Combat Lab 4.0

Continue Mystaria balance research through the existing Mystaria Combat Lab plugin.
Read current MyStalker/mystaria-combat-lab main instructions and
PROGRAMMABLE_RESEARCH.md. Mystaria canon remains in MyStalker/mystaria-codex.
No numerical candidate has been approved as final canon.

First check actual runtime, because publication does not install the PC. Use
submit_experiment, a fresh UUID, experiment_type hp_d20_duel_v1, seed 0, trials 1,
and configuration:

```json
{"schema_version":4,"ruleset":"research-1","request":{"api_version":1,"action":"capabilities","payload":{}}}
```

Both adapter and worker should report 4.0.0 and worker_online true. If not, complete
the guarded local deployment in REMOTE_AND_DEPLOYMENT.md. Do not infer success from
GitHub or descriptions. Connected verification is complete on release 077addb586f2e2162244a8fbf30b1f05d2ce2101.
Both adapter/worker returned 4.0.0 and actual research jobs completed without a
schema refresh. See research-4-connected-verification.json for persistent IDs.

Then use the same envelope with action specification to retrieve action shapes,
full control ruleset and standard six builds. Optional section expression/ruleset/
build/plan gives the machine schema. expression.operations lists operations.

Workflow:

1. ruleset.create returns the explicit experimental control and its immutable hash.
2. ruleset.clone/patch/validate defines new formulas, HP returns, training prices,
   equipment properties, Deflection and bounded conditional event effects.
3. checkpoint.set saves a named control with expected_revision (0 when new).
4. build.construct previews a fighter with full allocations, exact rank prices,
   equipment substitution/refunded TP and effective/partial benefits.
5. job.submit takes a plan: tournament/sweep/optimize/balance, selected levels,
   trials, seed, max_rounds and max_encounters. Pairings/batches are automatic.
6. job.status/cancel/resume manages work. job.results defaults to compact universal
   ladders. Views builds/matchups are paginated; full is optional.
7. job.compare compares with a saved baseline; within-job variants include deltas.

Baseline: ruleset.create's 3.4-corrected-control, 75+4×END, current-level purchased
HP curve capped at +30/rank, 150% natural-HP purchase cap, conventional gear and
six existing archetype allocation intentions. Its builder is research-1, not an
exact generator-3 replay. Frozen generators 1–3 and old rulesets still work via
historical training-1 submissions. DEX damage contributions are halved and Precision's
damage specialty bonus ratio is 0.5 in the new control, independently configurable.

Initial HP study compares control, flat 3.5, gentle 4/3.5/3 and moderate 4/3/2 at
L25/L100. Its developmental tables/uncertainty are in RESEARCH_ACCEPTANCE.md and
research-4-acceptance.json; the same ladders were confirmed by two identical connected runs.
The study is not final balance selection and not a replay of older generator-3
matchup percentages. Deflection is fully data-defined in examples/research-4/deflection.json.

Use universal win-rate ladders as the primary report: per-level average against
all other included archetypes, baseline percentage-point delta, sample/uncertainty,
draws/timeouts and duration. Render as horizontal bars when helpful. Supplement
with important counters and policies; avoid retrieving huge raw output for routine
reporting. Optimizers select on training seeds and report independent validation.
Never silently apply a promising candidate to canon.

Limits: stationary pair combat; programmable resources have no new spatial AI,
pathfinding, facing, group/shield geometry or automatic named-Craft conversion.
Those existing engines remain separate. Formula/curve/equipment/status arithmetic
inside this engine is configurable. Rules contain no arbitrary source execution.

Remote continuation requires the PC awake/online/signed in and a paired mobile
Remote connection. Pair via Desktop Settings → Connections → Control this Mac or
PC → Set up/Add if needed. Use only project-scoped source/state/deployment permissions;
no art directories or unrestricted home access. The owner-account helper installation is complete. Future source deployments may
still require an authorized local/Remote project session; ordinary programmable
mechanics use the Lab tools without source deployment.
