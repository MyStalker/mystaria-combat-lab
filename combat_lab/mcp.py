"""Newline-delimited MCP stdio adapter. All simulation work runs elsewhere."""

from contextlib import closing
import json
import sqlite3
import sys
from uuid import UUID

from . import VERSION, store
from .engine import CATEGORIES, MAX_TRIALS, canonical
from .experiments import total_trials
from .magic_schema import TYPES as MAGIC_TYPES
from .spatial_schema import TYPE as SPATIAL_TYPE, CONFIG as SPATIAL_CONFIG
from .hp_d20_schema import TYPES as HP_TYPES, CONFIG as HP_CONFIG

from .hp_d20_v2_schema import CONFIG as HP_V2_CONFIG
from .training_schema import CONFIG as TRAINING_CONFIG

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

# Keep the four tool names and all legacy arguments. Old clients continue to send
# exactly their original six fields. New clients select a versioned configuration.
TOOLS["submit_experiment"]["description"] = (
    "Queue the original paired attack comparison, warrior_duel_v1 or versioned caster_duel_v1, "
    "caster_vs_warrior_v1, elemental_coefficient_study_v1 or spellcasting_resource_study_v1 batch. "
    "For duels provide experiment_type and configuration; omit legacy difficulty/Power fields. "
    "Duel assumptions are mandatory; results distinguish conditional experiments from canon.")
_submit_schema = TOOLS["submit_experiment"]["inputSchema"]
_submit_schema["properties"] = dict(FIELDS, **{
    "experiment_type": {"type": "string", "enum": ["attack_comparison_v1", "warrior_duel_v1", *MAGIC_TYPES]},
    "configuration": {"type": "object", "properties": {
        "schema_version": integer(1, 2, "Duel schema 1; opt-in elemental schema 2 for magic experiment types."),
        "matchups": {"type": "array", "minItems": 1, "maxItems": 16,
                     "items": {"type": "object", "additionalProperties": True},
                     "description": "Each: name, two combatants, starting_distance, max_rounds, swap_sides, assumptions; magic types also require explicit magic policies, caster resources and magic_defense fixtures. Optional targeting-v1 requires precision-1 or newer. Optional per-caster pyromancy flame-1 fields and exact-zero typed-SR MR weight require a flame-1 worker; see docs/THREE_FLAME_PYROMANCY.md and schemas/pyromancy-v1.schema.json. See docs/PRECISION_TARGETING.md, schemas/targeting-v1.schema.json and docs/MAGIC_EXPERIMENTS.md."},
        "trace_trials": integer(0, 2, "Optional bounded debug traces per matchup.")},
        "required": ["schema_version", "matchups"], "additionalProperties": False}
})
_submit_schema["required"] = ["experiment_id", "seed", "trials"]
_submit_schema["properties"]["experiment_type"]["enum"].append(SPATIAL_TYPE)
_submit_schema["properties"]["configuration"] = {"oneOf": [
    _submit_schema["properties"]["configuration"], SPATIAL_CONFIG]}
TOOLS["submit_experiment"]["description"] += (
    " spatial_resolution_v1 is an opt-in deterministic spatial script (trials must be 1), "
    "requiring a spatial-1 worker; see docs/SPATIAL_COMBAT.md. It does not run a matchup batch.")
_submit_schema["properties"]["experiment_type"]["enum"].extend(HP_TYPES)
_submit_schema["properties"]["configuration"]["oneOf"].append({"oneOf": [HP_CONFIG, HP_V2_CONFIG, TRAINING_CONFIG]})
TOOLS["submit_experiment"]["description"] += (
    " hp_d20_attack_study_v1 and hp_d20_duel_v1 require hp-d20-1 and configuration "
    "schema_version 1, ruleset hp-d20-1, and explicit physical fixtures. These are "
    "experimental ordinary-HP exhaustion tests, preserving the legacy wound engine; "
    "see docs/HP_D20.md and schemas/hp-d20-v1.schema.json.")

TOOLS['submit_experiment']['description'] += (
    ' Upgrade 2 uses the same experiment names with schema_version 2 and ruleset hp-d20-2, '
    'requiring hp-d20-2 worker capability. Full Both-stat damage, natural-20 confirmed criticals '
    'and experimental per-turn Coordination are isolated from frozen hp-d20-1; see docs/HP_D20_2.md.')

TOOLS['submit_experiment']['description'] += (
    ' Upgrade 3: select schema_version 3 and ruleset training-1 on the same HP experiment names, '
    'with explicit parameters and legal Attribute/SP/TP ledgers. Requires training-1 worker. '
    'Hero reserves/Break, finite candidate magic and isolated Sleep diagnostics are supported; '
    'see docs/TRAINING_ECONOMY.md. All other conversions and numeric coefficients are experimental.')
TOOLS['submit_experiment']['description'] += (
    ' Upgrade 3.1 / engine 0.10.1: each parameters.training_schedule statistic accepts an optional '
    'price_ladder with contiguous bands and explicit original_ladder or quadratic_bands continuation. '
    'Custom ladders require a training-prices-1 worker. Omission preserves legacy prices. The approved evasion_3_1 preset is in '
    'examples/training-3.1-duel.json; every evasion rank grants +1. See docs/TRAINING_PRICES.md.')

TOOLS['submit_experiment']['description'] += (
    ' Upgrade 3.2 / engine 0.11.0 requires flexible-specialization-1 for optional '
    'parameters.attack_roll_policy (natural_1_20), hp_training caps/level benefits, '
    'weapon_rating_multiplier, temporary_modifiers or build_generation. All are schema 3 / training-1. '
    'build_generation replaces matchups with version 1 and up to 16 declarations: name, level '
    '(1,5,10,25,50,75,100), population, left/right build specifications, intentional_counter, limit. '
    'Each build declares specializations (one or two accuracy/damage/evasion/health/armor, or generalist), '
    'primary_share, support_fraction, all five attribute_weights and equipment_profile. '
    'See docs/FLEXIBLE_SPECIALIZATION.md and examples/training-3.2-generated.json. '
    'Results expose generated inputs, actual investment, partial HP ranks and expanded diagnostics. '
    'Omitted policies preserve historical reproduction; no final HP cap or scaling is selected.')


TOOLS['submit_experiment']['description'] += (
    ' Upgrade 3.3 / engine 0.12.0 requires foundational-progression-1 for optional base_stats, '
    'weapon_progression, per-stat benefit curves, racial_rebase, monster_modifiers, hp_purchase_history, '
    'tp_budget_limit, attribute_comparisons or build_generation version 2. Schema remains 3 / training-1. '
    'Version 2 requires starting_base (neutral 5 each), tp_budget_policy natural_skill/equal_available, '
    'and matchups; it buys the primary specialty first and reports identities, leftovers and duplicates. '
    'Per-build starting attributes, explicit allocation, equipment and manual fighters are supported. '
    'Benefit kinds static/linear_level/linear_capped/anchors/bands are independent of prices. '
    'Monster fixtures require encounter_kind monster and optional hp_only/damage_only/combined guidelines/custom factors. '
    'See docs/FOUNDATIONAL_PROGRESSION.md, schemas/training-v1.schema.json and examples/training-3.3-*.json. '
    'Examples cover attack, duel, generated builds, all thirteen racial fixtures and attribute marginal diagnostics. '
    'All coefficients are experimental; frozen engines and version-1 generation preserve historical digests.'
    ' Upgrade 3.4 / engine 0.13.0 requires specialty-weapons-1 for optional weapon.specialty, mode.attribute_scaling, '
    'mode.construction_ap, parameters.damage_identity or build_generation version 3. Same schema 3 / training-1. '
    'Identity conventional/hulking/precision has explicit independent requirements, experimental modifiers, stationary restrictions '
    'and mandatory omitted_mechanics. No canonical specialty bonus or legacy SPD conversion is inferred. '
    'Version 3 adds philosophy reinforced/attribute_led/training_led/hybrid/generalist, ordered equipment_candidates and '
    'opt-in final_spending with enabled, allowed_statistics, max_purchases. See docs/SPECIALTY_WEAPONS.md and '
    'examples/training-3.4-*.json; versions 1 and 2 retain historical behavior.')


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
    }
    capability = db.execute("SELECT version FROM worker_capabilities WHERE id = 1").fetchone()
    output["worker_capability"] = capability["version"] if capability and output["worker_online"] else None
    if output['worker_online'] and output['worker_capability'] in ('flexible-specialization-1','foundational-progression-1','specialty-weapons-1'):
        runtime=db.execute('SELECT engine_version,source_json FROM worker_runtime WHERE id=1').fetchone()
        if runtime:
            output['worker_runtime']=dict(engine_version=runtime['engine_version'],
                source=json.loads(runtime['source_json']),capabilities=[
                    'natural_1_20','hp_training_caps','hp_training_level_scaling',
                    'independent_training_prices','generated_builds','expanded_diagnostics'])
            if output['worker_capability'] in ('foundational-progression-1','specialty-weapons-1'):
                output['worker_runtime']['capabilities'].extend(['independent_base_stats','low_starting_attributes',
                    'racial_rebasing','level_scaled_training','weapon_progression','monster_modifiers',
                    'identity_first_builds','attribute_economy','duplicate_build_detection'])
            if output['worker_capability']=='specialty-weapons-1':
                output['worker_runtime']['capabilities'].extend(['specialty_weapon_policies','independent_weapon_requirements',
                    'attribute_damage_scaling','construction_fixed_ap','complementary_builds_v3','opt_in_final_spending','equipment_rejection_diagnostics'])
    if job["error"]:
        output["error"] = job["error"]
    if name == "experiment_results" and job["result"]:
        output["result"] = json.loads(job["result"])
    return output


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
            payload = call(db, params.get("name"), params.get("arguments", {}))
        except ValueError as error:
            payload = {"error": str(error)}
            is_error = True
        except sqlite3.Error:
            payload = {"error": "Experiment storage unavailable"}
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
