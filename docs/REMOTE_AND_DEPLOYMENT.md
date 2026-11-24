# Remote access, guarded local deployment and recovery

Reviewed against current OpenAI documentation on November 24, 2026. This Lab stays
on the user's Windows PC; no paid hosting or new tunnel/plugin is introduced.

## Remote Codex setup

OpenAI currently documents remote Windows workflows and mobile review/approval.
On the desktop app open **Settings → Connections → Control this Mac or PC → Set
up/Add**, scan its QR code with the phone, then choose that computer in the mobile
app's Remote view. Use the same account/workspace. Pairing may require someone at
the PC. The Lab and local Codex still need the PC awake, online and signed in.
Remote sessions do not keep working on a powered-off/asleep/disconnected PC.

From Remote, continue the existing repository task, steer it, inspect diffs/tests,
and answer the approval cards presented by the app. Availability and approval
scope depend on the installed version and workspace policy; do not assume a
mobile approval can override an OS or administrator denial. Test an actual small
local task from the phone before leaving, then invoke a tiny Lab tournament.

Sources:

- [OpenAI: Working on your phone](https://developers.openai.com/training/walkthroughs/working-on-your-phone)
- [OpenAI: Mastering remote engineering work from your phone](https://developers.openai.com/blog/mastering-codex-remote-for-engineering)
- [OpenAI: Using Codex with your ChatGPT plan](https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan)
- [OpenAI: Agent Security and local work sync](https://help.openai.com/en/articles/20001548-agent-security-and-local-work-sync-in-chatgpt)

Local Work sync and Codex Remote are distinct. Existing conversations do not become
local synced Work tasks simply because a policy changes. No remote pairing, mobile
approval or persistent permission setup is claimed until directly verified.

## Smallest practical authorization

Open the **existing Combat Lab repository** as the local Codex project. Give that
project the ability to read/write its source and Git metadata, run its validated
Python tests, and access GitHub for that repository. Source work does not need the
user's whole home folder or art directories.

For local deployment, the authorized Windows account also needs scoped access to:

| Resource | Required operation |
|---|---|
| Existing Lab checkout | Validate and switch to a reviewed main commit; retain old branches |
| Temporary staging worktree | Build/test release before installed source changes |
| LOCALAPPDATA/MystariaCombatLab/v1 | Read queue/heartbeat, additive research tables, deployment logs |
| Existing Lab launcher | Stop/start only its dedicated worker and tunnel |
| Existing tunnel executable/profile | Reuse through launcher; no key/profile readout |

The launcher necessarily uses its existing per-user encrypted credential internally;
Codex should not extract or print it. An authorized helper can reuse the launcher
without granting general access to credentials. Approve only the project and
well-understood deployment command when the app offers a scoped approval. Persistent
permissions are configured by the user/admin in the supported app/permission-profile
controls; a repository instruction cannot grant OS access. No global full-access
profile, ACL change, credential export or permanent ownership exception is installed.

[OpenAI configuration reference](https://developers.openai.com/codex/config-reference)
describes named filesystem/network permission profiles and workspace roots. Managed
requirements can restrict those settings. This release does not edit user/global
configuration, and does not claim settings in this restricted task can override its
policy. Native Git connectivity and process ownership must be checked in the actual
remote project session, not inferred from connector success.

## Guarded release installation

Use a reviewed **main commit**, not a moving branch name. From a validated source
checkout containing Upgrade 4.0, run under the authorized Windows account:

```powershell
powershell -NoProfile -ExecutionPolicy RemoteSigned -File .\scripts\deploy_research_4.ps1 -ExpectedMainCommit <reviewed-main-sha>
```

The existing shortcut locates the installed source. Supply -InstallPath only when
needed. -PreflightOnly checks origin, clean source and idle queue without changing
source/services. The helper's Python implementation is combat_lab/deployment.py.
It is not exposed as a combat rules expression or MCP command.

It checks the expected origin, refuses local edits and active/queued jobs, fetches
main and rejects a moved commit or divergent history. It creates a dedicated staged
worktree, runs the full Windows suite, example smoke, HP/historical checks, training
exports, specialty replay and research protected-worker verification. Only then does
it stop the dedicated services, create a preserved deployment branch at the reviewed
commit, restart the existing launcher, and compare worker version, capability,
source commit/hash, heartbeat and adapter discovery size.

Installation is staged rather than a filesystem-wide atomic directory swap. If
installation/startup/verification fails after stop, the same transaction attempts to
stop the failed release, restore the previous branch/commit, restart the previous
release, and verify its source/heartbeat. Deployment logs stay under
LOCALAPPDATA/MystariaCombatLab/v1/deployments. A recovery failure is surfaced, not
reported as success. Old branches and runtime records are retained. No resets,
force pushes, new tunnel, broad process kill or source-command execution endpoint.

After success, ordinary ChatGPT must actually invoke research capabilities and a
small job through the existing plugin. Engine/adapter must both be 4.0.0. Repeat
the same complete plan/seed under a fresh UUID and compare the digest. A local
launcher or GitHub CI result is not proof of connected tool availability.

## Historical implementation blocker (resolved for this deployment)

**Resolved:** the user ran the repaired owner-account helper and connected
verification confirmed release 077addb586f2e2162244a8fbf30b1f05d2ce2101, adapter/worker
4.0.0 and actual research jobs, without a schema refresh. Remote pairing was user
confirmed. The restrictions below still explain why this restricted task could
not perform the owner-account step itself.

Originally, the source installation matched pre-upgrade main, engine 0.13.1. The current shell
runs as CodexSandboxOffline, whereas the installed repository belongs to the user's
normal account. Guarded preflight stops at Git's ownership check. Direct read of
the live experiments.sqlite3 also returns Access Denied; native Git networking is
blocked in this session. Writable workspace access does not cover the installation
or live state, and sandbox escalation is unavailable under the current policy.

At that point the session could implement/test/publish through the GitHub connector,
but cannot install or restart the existing live service. Do not route around that
restriction using another shell, GUI command entry, ACL changes or credential
access. Shortest remedy: run the reviewed helper once from the normal Windows
account, or continue in an authorized Remote Codex project session with the scoped
paths/commands above. If not yet paired, pair the phone once at the PC first.
The live plugin must then be verified; do not assume refreshing schemas installs code.

## Troubleshooting and recovery

- Offline worker: use the existing launcher Status/Start; keep the host awake/online.
- Old worker version: install reviewed code and restart. Plugin refresh alone cannot fix it.
- Unknown research configuration: check adapter version through capabilities, not only worker metadata.
- Invalid formula: read its precise path; request expression.operations or specification section.
- Cancelled/failed research: job.resume reuses saved batches only with identical source/version.
- Source changed since submission: submit a new job with its saved immutable ruleset/plan.
- Active queue: wait for it to finish; the helper never cancels it to deploy.
- Dirty/divergent source: reconcile explicitly; no destructive reset/stash is automatic.
- Failed installation: inspect deployment log and previous commit; preserve runtime state.
- Existing 0.13.1 schema: the same envelope is used. Refresh only if actual invocation still
  proves the host is using an older pre-envelope schema; routine mechanics do not need it.

Recovery coverage includes injected stage/install/start/health failures in the same
transaction controller, plus existing native launcher/worker regression tests. Actual
rollback of this user's live services remains unverified while local access is blocked.
