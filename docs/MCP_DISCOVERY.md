# MCP discovery and regular-ChatGPT schema verification — 0.13.1

This transport patch changes discovery and diagnostics only. All experiment names,
canonical/frozen simulation rules, strict executable versioned schemas, seeded
result digests, equipment policies, worker limits and stored records are preserved.

## Incident and evidence

The official `training-3.4-attack.json` request submitted through regular ChatGPT
was rejected at `configuration.oneOf`; checking its UUID found no stored experiment.
The installed worker and connected Work submissions already ran 0.13.0 at
`7313e47d5e21fd840893d46c1302ad7b385219d4`.

Replaying the official request through a standard JSON Schema validator against
the old 3.3 discovery export reproduced the **10,842-line error**. Old schema hash
(canonical JSON SHA256): `ac900705daeb6e2c66f019cd727270f1dba1a12ca48d6e2108d56d80ca2db053`.
It rejects `parameters.damage_identity` and generator version 3. The 3.4 export
accepts the same request and agrees with the 3.4 tools/list builder; its hash is
`866e060e8ad8ac797e42ecca6577503ab6df5cf012bc692df14c7ff47f1843d5`.
The compact submit schema grew from 224,394 bytes in 3.3 to 317,521 bytes in 3.4.
A fresh custom-server registration was also rejected by ChatGPT with a generic
settings error. That message does **not** establish a schema-size limit or the
precise platform rejection reason. The patch does not assert one.

Work-mode calls succeeded against the same simulator, but those calls did not
verify that regular ChatGPT had imported the new action schema. A stale description
is a warning signal, not sufficient proof of the actual cached JSON schema.

## Stable transport envelope

`submit_experiment.configuration` is now one small extensible object instead of
thousands of duplicated properties inside nested oneOf unions. It declares common
routing fields, parameters, matchups, generator version and traces. Full schema
files remain versioned and strict. `mcp.validate` still dispatches to the exact
existing backend validator **before any queue insertion**; unknown fields, invalid
versions, illegal spending/equipment and unsupported mechanics still reject.

Discovery openness is limited to versioned configuration transport. It neither
creates new combat policies nor disables server validation. Legacy arguments,
four tool names and old inputs are unchanged. New optional experiment fields can
be transported without expanding the host's discovery schema every release.
The **32 KiB catalog budget is a project regression budget**, not a claimed
ChatGPT platform limit. The current catalog is far below the former 3.4 size.

## Independent adapter diagnostics

Successful submit/status/results responses include `adapter_discovery`, separately
from `worker_runtime`. It reports adapter_version, discovery_version,
submission_schema_sha256, tools_list_sha256, byte counts and supported training
generator versions. These values describe the adapter responding to that request;
worker_runtime continues to describe the independent worker heartbeat/source.
They do not prove which schema the ChatGPT front end cached before calling it.
A status lookup of an existing UUID can obtain these diagnostics even when a cached
submission schema prevents creating a new experiment.

`scripts/inspect_mcp_discovery.py` performs actual MCP initialize and tools/list
requests through a selected local stdio adapter, with disposable database state.
Use `--adapter <exact-run_mcp.py-path-from-the-existing-tunnel-command>` when checking
the tunnel's configured source. Default selects this checkout. It starts no worker
or tunnel and prints no credentials. Compare its tools_list_sha256 with the live
status adapter_discovery fingerprint. A default-path local probe alone does not
prove which adapter a tunnel or regular ChatGPT connection uses.

## Required verification order

1. Publish and install the reviewed patch through the existing guarded deployment.
   Preserve the existing tunnel, credentials and queue records.
2. Query an existing experiment through the connected tools. Confirm
   adapter_discovery.adapter_version 0.13.1 and discovery_version transport-envelope-1.
   Worker version alone is insufficient. Record schema fingerprints.
3. Refresh the **existing regular ChatGPT connection's imported action definitions**.
   Confirm its imported configuration is a small object rather than the old oneOf
   tree, and its description includes 0.13.1 / Upgrade 3.4. Complete any displayed
   changed-action review/save step; no such control should be invented if absent.
4. Open a new regular conversation and explicitly select that connection. Submit
   the unmodified official example with experiment_type/seed/trials at the outer
   level and remaining fields in configuration. Use a fresh UUID.
5. Retrieve that UUID as queued/completed, then repeat with another UUID and compare
   simulation_sha256. Record adapter and worker versions and source identities.
   **Work-mode, in-process, local stdio or CI success alone is not this final check.**

If creation/refresh still fails, preserve the original connection. Capture only the
failed request's error code/message and request identifier from browser diagnostics;
do not share credentials, headers or tunnel profiles. Compare the selected tunnel
and configured adapter path. Plugin Creator's package editor cannot rewrite the
MCP actions of an App-backed plugin; its archive binding is not the action schema.
Do not bump a wrapper package version or recreate unrelated services as a cache fix.

Reference: OpenAI's custom-MCP connection documentation describes approved frozen
action snapshots and the need to refresh/review updates; the plugin testing guide
requires confirming changed metadata and testing a fresh conversation:

- https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt
- https://developers.openai.com/plugins/deploy/connect-chatgpt

## Validation boundaries

Automated coverage checks actual stdio discovery, schema export equality, the
small-catalog regression budget, all published examples, strict pre-queue rejection
of invalid nested values and adapter/worker version separation. Existing full
Windows regression, protected-worker and seed-42 checks remain required.
No final regular-chat success is claimed until steps 4–5 are observed.
