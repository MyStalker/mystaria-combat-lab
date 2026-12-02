# Read-only runtime evidence

`runtime.status` uses the existing schema-4 research envelope and an empty
payload. It reports the adapter's actual Python executable, source directory,
PID/version/source identity, the worker's last heartbeat evidence, source
agreement and all queue state counts. Pending IDs/progress are bounded by the
existing eight-pending-job ceiling. It performs no job or service mutation.

The new worker heartbeat adds its actual executable/source directory/PID and an
observed Windows protection report. This queries the process's current Job
Object and priority: below-normal class, active-process ceiling, enabled flags
and memory ceiling. The application's 4-GiB admission/pacing target is labeled
as configuration, separately from the observed 6-GiB OS ceiling. No limit or
pacing code is changed. No credentials, tunnel profile, environment dump or
arbitrary command/source execution is exposed.

Older workers have no such runtime evidence. The action returns `runtime:null`
for them; neither executable paths nor protection are inferred from a commit
label. The old worker must not be restarted merely to obtain this field. A
reviewed authorized deployment and idle-queue gate remain required.

The queue view is a point-in-time observation, not a deployment authorization or
race-free idle lock. The existing guarded installer still rechecks the queue
immediately before cutover and preserves rollback. Observed protection is cached
with the worker's source identity at startup; it is not continuous external
process monitoring.

Five portable tests cover unknown old-worker evidence, exact queue preservation,
process identity/protection failure reporting, read-only strict dispatch, and
rejection of missing or mismatched deployment evidence. The guarded installer
requires the observed process/protection evidence only for source checkouts that
contain this module; old rollback sources retain their original verification.
The protected Windows powered validator also checks the actual disposable worker
PID, executable, source directory, source match, idle queue and native Job Object
limits before its existing bounded cancellation/replay/persistence checks.
Native CI success is development evidence; it is not installed live verification.

Example request: [runtime status](../examples/runtime-4/runtime_status.json).
