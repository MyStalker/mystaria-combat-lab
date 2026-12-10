"""Newline-delimited MCP stdio adapter. All simulation work runs elsewhere."""

from contextlib import closing
import json
import sqlite3
import sys
import time
from uuid import UUID

from . import VERSION, store
from .engine import CATEGORIES, MAX_TRIALS, canonical
from .experiments import total_trials
from .magic_schema import TYPES as MAGIC_TYPES
from .spatial_schema import TYPE as SPATIAL_TYPE
from .hp_d20_schema import TYPES as HP_TYPES

from .mcp_discovery import CONFIGURATION, diagnostics as discovery_diagnostics

PROTOCOLS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
MAX_LINE = 262144  # bounded space for 16 fully declared magic configurations
EXPERIMENT_ID = {"type": "string", "format": "uuid", "maxLength": 36,
                 "description": "Client-created UUID. Reuse for an identical submission retry."}


def integer(minimum, maximum, description):
    return {"type": "integer", "minimum": minimum, "maximum": maximum,
            "description": description}


FIELDS = {
    "experiment_id": EXPERIMENT_ID,
    "seed": integer(0, 2**32 - 1, "Unsigned 32-bit seed."),
    "trials": integer(1, MAX_TRIALS, "Legacy paired attempts, or sequences/encounters per matchup for versioned experiments. HP attack studies count repeated-attack sequences."),
    "difficulty": {"type": "string", "enum": CATEGORIES,
                   "description": "Resolved Naked-d20 category before Quick Attack."},
    "attack_power": integer(1, 10**9, "Lawful final physical Attack Power before the maneuver."),
    "power_threshold": integer(1, 2 * 10**9, "Experiment-only Power benchmark, not an injury threshold."),
}


def tool(name, description, fields, read_only):
    return {
        "name": name, "description": description,
        "inputSchema": {"type": "object", "properties": fields,
                        "required": list(fields), "additionalProperties": False},
        "annotations": {"readOnlyHint": read_only, "idempotentHint": True,
                        "openWorldHint": False, "destructiveHint": name == "cancel_experiment"},
    }


TOOLS = {
    entry["name"]: entry for entry in (
        tool("submit_experiment", "Queue a paired Full, Quick and Power Attack comparison "
             "against an already eligible single target.", FIELDS, False),
        tool("experiment_status", "Read the state, progress and worker availability.",
             {"experiment_id": EXPERIMENT_ID}, True),
        tool("experiment_results", "Read the completed comparison and versioned provenance.",
             {"experiment_id": EXPERIMENT_ID}, True),
        tool("cancel_experiment", "Cancel a queued or running experiment.",
             {"experiment_id": EXPERIMENT_ID}, False),
    )
}

# The host imports a bounded envelope, rather than a deep union containing all
# historical engine schemas. validate() below still checks the full versioned
# input before store.submit; this is not permissive simulation validation.
_submit_schema=TOOLS['submit_experiment']['inputSchema']
_submit_schema['properties']=dict(FIELDS,experiment_type={
    'type':'string','enum':['attack_comparison_v1','warrior_duel_v1',*MAGIC_TYPES,SPATIAL_TYPE,*HP_TYPES]},
    configuration=CONFIGURATION)
_submit_schema['required']=['experiment_id','seed','trials']
TOOLS['submit_experiment']['description']=(
    'Submit a seeded Combat Lab experiment through the existing protected worker. '
    'Adapter 4.0.0 supports programmable research-1 and preserves Upgrade 3.4. '
    'For research commands use experiment_type hp_d20_duel_v1, seed 0, trials 1 and configuration '
    '{schema_version:4,ruleset:research-1,request:{api_version:1,action:capabilities,payload:{}}}. '
    'Use action specification next for complete schemas, operations and examples; action job.submit queues bounded research. '
    'The existing outer discovery schema remains unchanged; no refresh for formula/equipment/event changes. '
    'Use hp_d20_attack_study_v1 or hp_d20_duel_v1 with configuration schema_version 3, ruleset training-1, '
    'explicit parameters and either matchups or build_generation. Generator version 3 supports conventional, '
    'Hulking and Precision experimental policies, independent STR/DEX/support requirements, fixed construction AP, '
    'damage_identity, build philosophies, equipment candidates/budgets and opt-in final supporting-stat spending. '
    'Versioned backend schemas strictly validate every nested field before queueing; discovery uses a stable envelope. '
    'Move experiment_type, seed and trials from examples/training-3.4-*.json to outer arguments; all remaining fields '
    'belong in configuration. Use a fresh UUID per new run and reuse it only for identical submission retries. '
    'Frozen hp-d20-1/schema 1, hp-d20-2/schema 2, training generators 1/2 and all existing legacy magic/spatial '
    'experiment names remain supported. Legacy attack_comparison_v1 uses difficulty, attack_power and power_threshold '
    'instead of configuration; versioned modes omit those fields. Spatial scripts require trials 1. '
    'No missing specialty rule is inferred; all numerical specialty policies remain experimental. '
    'See docs/MCP_DISCOVERY.md, docs/SPECIALTY_WEAPONS.md and complete versioned schemas. '
    'experiment_status returns adapter_discovery schema fingerprints separately from worker_runtime.')


def validate(name, args):
    if name == "submit_experiment" and isinstance(args, dict):
        mode = args.get("experiment_type", "attack_comparison_v1")
        if mode in HP_TYPES:
            if isinstance(args.get('configuration'),dict) and args['configuration'].get('ruleset') == 'training-1':
                from .training_schema import validate as validate_hp
            elif isinstance(args.get('configuration'),dict) and args['configuration'].get('ruleset') == 'hp-d20-2':
                from .hp_d20_v2_schema import validate as validate_hp
            else:
                from .hp_d20_schema import validate as validate_hp
            from .duel_schema import obj
            obj(args, ("experiment_id", "seed", "trials", "experiment_type", "configuration"),
                ("experiment_id", "seed", "trials", "experiment_type", "configuration"))
            if not isinstance(args["configuration"], dict):
                raise ValueError("configuration must be an HP/d20 object")
            allowed = {"schema_version", "ruleset", "matchups", "trace_trials"}
            if args['configuration'].get('ruleset') == 'training-1':
                allowed.update(('parameters','build_generation','attribute_comparisons'))
            if set(args["configuration"]) - allowed:
                raise ValueError("Unknown HP/d20 configuration fields; unsupported mechanics are not approximated")
            validate_hp({"experiment_type": mode, "seed": args["seed"], "trials": args["trials"], **args["configuration"]})
            if not isinstance(args["experiment_id"], str) or len(args["experiment_id"]) > 36:
                raise ValueError("experiment_id must be a UUID string")
            return str(UUID(args["experiment_id"]))
        if mode == SPATIAL_TYPE:
            from .spatial_schema import validate as validate_spatial, check, CONFIG
            from .duel_schema import obj
            obj(args, ("experiment_id", "seed", "trials", "experiment_type", "configuration"),
                ("experiment_id", "seed", "trials", "experiment_type", "configuration"))
            check(args["configuration"], CONFIG)
            validate_spatial({"experiment_type": mode, "seed": args["seed"], "trials": args["trials"], **args["configuration"]})
            if not isinstance(args["experiment_id"], str) or len(args["experiment_id"]) > 36:
                raise ValueError("experiment_id must be a UUID string")
            return str(UUID(args["experiment_id"]))
        if mode in ("warrior_duel_v1", *MAGIC_TYPES):
            from copy import deepcopy
            from .duel_schema import validate as validate_duel, obj
            obj(args, ("experiment_id", "seed", "trials", "experiment_type", "configuration"),
                ("experiment_id", "seed", "trials", "experiment_type", "configuration"))
            if not isinstance(args["configuration"], dict):
                raise ValueError("configuration must be an object")
            obj(args["configuration"], ("schema_version", "matchups", "trace_trials"), ("schema_version", "matchups"))
            if mode in MAGIC_TYPES:
                from .magic_schema import validate as validate_duel
            validate_duel(deepcopy({"experiment_type": mode, "seed": args["seed"], "trials": args["trials"], **args["configuration"]}))
            if not isinstance(args["experiment_id"], str) or len(args["experiment_id"]) > 36:
                raise ValueError("experiment_id must be a UUID string")
            return str(UUID(args["experiment_id"]))
        if mode != "attack_comparison_v1":
            raise ValueError("Unknown experiment_type")
        args = {k: v for k, v in args.items() if k != "experiment_type"}
    fields = FIELDS if name == "submit_experiment" else TOOLS[name]["inputSchema"]["properties"]
    if not isinstance(args, dict) or args.keys() != fields.keys():
        raise ValueError("Arguments must match the tool's required fields")
    for key, schema in fields.items():
        value = args[key]
        if schema["type"] == "integer":
            if type(value) is not int or not schema["minimum"] <= value <= schema["maximum"]:
                raise ValueError(f"{key} must be an integer in the documented range")
        elif not isinstance(value, str) or len(value) > 36:
            raise ValueError(f"{key} must be a valid string")
        elif "enum" in schema and value not in schema["enum"]:
            raise ValueError(f"{key} must be a supported category")
    return str(UUID(args["experiment_id"]))


def call(db, name, args):
    if not isinstance(name, str) or name not in TOOLS:
        raise ValueError("Unknown tool")
    if name == "submit_experiment" and isinstance(args,dict) and isinstance(args.get("configuration"),dict) and args["configuration"].get("ruleset")=="research-1":
        from .research_api import handle
        return handle(db,args)
    experiment_id = validate(name, args)
    if name == "submit_experiment":
        if args.get("experiment_type") in ("warrior_duel_v1", *MAGIC_TYPES, SPATIAL_TYPE, *HP_TYPES):
            spec = {"experiment_type": args["experiment_type"], "seed": args["seed"], "trials": args["trials"], **args["configuration"]}
        else:
            spec = {key: val for key, val in args.items() if key not in ("experiment_id", "experiment_type")}
        store.submit(db, experiment_id, spec)
    elif name == "cancel_experiment":
        with db:
            db.execute("UPDATE jobs SET state = 'cancelled' WHERE id = ? "
                       "AND state IN ('queued', 'running')", (experiment_id,))
    job = db.execute("SELECT * FROM jobs WHERE id = ?", (experiment_id,)).fetchone()
    if job is None:
        raise ValueError("Experiment does not exist")
    output = {
        "experiment_id": experiment_id, "state": job["state"],
        "completed_trials": job["progress"], "trials": total_trials(json.loads(job["spec"])),
        "worker_online": store.online(db),
        "adapter_discovery": discovery_diagnostics(TOOLS,VERSION),
    }
    capability = db.execute("SELECT version FROM worker_capabilities WHERE id = 1").fetchone()
    output["worker_capability"] = capability["version"] if capability and output["worker_online"] else None
    if output['worker_online'] and output['worker_capability'] in ('flexible-specialization-1','foundational-progression-1','specialty-weapons-1','research-1'):
        runtime=db.execute('SELECT engine_version,source_json FROM worker_runtime WHERE id=1').fetchone()
        if runtime:
            output['worker_runtime']=dict(engine_version=runtime['engine_version'],
                source=json.loads(runtime['source_json']),capabilities=[
                    'natural_1_20','hp_training_caps','hp_training_level_scaling',
                    'independent_training_prices','generated_builds','expanded_diagnostics'])
            if output['worker_capability'] in ('foundational-progression-1','specialty-weapons-1','research-1'):
                output['worker_runtime']['capabilities'].extend(['independent_base_stats','low_starting_attributes',
                    'racial_rebasing','level_scaled_training','weapon_progression','monster_modifiers',
                    'identity_first_builds','attribute_economy','duplicate_build_detection'])
            if output['worker_capability'] in ('specialty-weapons-1','research-1'):
                output['worker_runtime']['capabilities'].extend(['specialty_weapon_policies','independent_weapon_requirements',
                    'attribute_damage_scaling','construction_fixed_ap','complementary_builds_v3','opt_in_final_spending','equipment_rejection_diagnostics'])
    if output.get('worker_capability')=='research-1' and 'worker_runtime' in output:
        output['worker_runtime']['capabilities'].extend(['programmable_formulas','event_hooks','equipment_properties','exact_tp_substitution','tournaments','sweeps','optimization','checkpoints','resumable_research'])
    if job["error"]:
        output["error"] = job["error"]
    if name == "experiment_results" and job["result"]:
        output["result"] = json.loads(job["result"])
    return output


BUSY_RETRY_SECONDS = 30


def busy_retry(operation, seconds=None):
    """Retry a tool call while the shared queue is briefly locked.

    The worker and other adapter sessions share one SQLite queue. A writer may
    hold it past the 5-second busy timeout (for example while it commits behind
    a slow reader). Every tool call is safe to repeat: failed writes roll back,
    research mutations are idempotent by command UUID and submits by
    experiment_id. Other storage errors are reported at once.
    """
    deadline = time.monotonic() + (BUSY_RETRY_SECONDS if seconds is None else seconds)
    while True:
        try:
            return operation()
        except sqlite3.OperationalError as error:
            message = str(error).lower()
            if not ('locked' in message or 'busy' in message) or time.monotonic() >= deadline:
                raise
            time.sleep(0.25)


def response(request, db):
    if not isinstance(request, dict) or request.get("jsonrpc") != "2.0":
        return rpc_error(None, -32600, "Invalid request")
    if "id" not in request:
        return None
    request_id = request["id"]
    if type(request_id) not in (str, int):
        return rpc_error(None, -32600, "Invalid request ID")
    method = request.get("method")
    params = request.get("params", {})
    if not isinstance(params, dict):
        return rpc_error(request_id, -32602, "Invalid params")
    if method == "initialize":
        offered = params.get("protocolVersion")
        result = {
            "protocolVersion": offered if offered in PROTOCOLS else PROTOCOLS[0],
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "mystaria-combat-lab", "version": VERSION},
        }
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": list(TOOLS.values())}
    elif method == "tools/call":
        is_error = False
        try:
            payload = busy_retry(lambda: call(db, params.get("name"), params.get("arguments", {})))
        except ValueError as error:
            payload = {"error": str(error)}
            is_error = True
        except sqlite3.Error as error:
            payload = {"error": "Experiment storage unavailable", "detail": type(error).__name__ + ": " + str(error)[:120]}
            is_error = True
        result = {
            "content": [{"type": "text", "text": canonical(payload)}],
            "isError": is_error,
        }
        if not is_error:
            result["structuredContent"] = payload
    else:
        return rpc_error(request_id, -32601, "Method not found")
    return {"jsonrpc": "2.0", "id": request_id, "result": result}


def rpc_error(request_id, code, message):
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


def reject_constant(value):
    raise ValueError(f"Non-JSON constant: {value}")


def main():
    with closing(store.connect(store.data_dir())) as db:
        while line := sys.stdin.buffer.readline(MAX_LINE + 1):
            if len(line) > MAX_LINE:
                # Close this session rather than reading an unbounded oversized message.
                print(canonical(rpc_error(None, -32600, "Request too large")), flush=True)
                return
            try:
                request = json.loads(line.decode("utf-8"), parse_constant=reject_constant)
            except (ValueError, RecursionError):
                reply = rpc_error(None, -32700, "Parse error")
            else:
                reply = response(request, db)
            if reply is not None:
                print(canonical(reply), flush=True)


if __name__ == "__main__":
    main()
