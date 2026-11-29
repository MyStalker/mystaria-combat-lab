"""Dispatch without changing the frozen original attack model or old stored inputs."""
from .engine import simulate as attacks
from .magic_schema import TYPES as MAGIC_TYPES
from .hp_d20_schema import TYPES as HP_TYPES


def _simulate(spec, checkpoint):
    if spec.get('experiment_type')=='powered_job_v1':
        from .powered_jobs import simulate as powered
        return powered(spec,checkpoint)
    if spec.get("experiment_type")=="research_job_v1":
        from .research_jobs import simulate as research
        return research(spec,checkpoint)
    if spec.get("experiment_type") in HP_TYPES:
        if spec.get('ruleset') == 'training-1':
            from .training_batch import simulate as hp
        elif spec.get('ruleset') == 'hp-d20-2':
            from .hp_d20_v2_batch import simulate as hp
        else:
            from .hp_d20_batch import simulate as hp
        return hp(spec, checkpoint)
    if spec.get("experiment_type") == "spatial_resolution_v1":
        from .spatial_engine import simulate as spatial
        return spatial(spec, checkpoint)
    if spec.get("experiment_type") in MAGIC_TYPES and spec.get("schema_version") == 2:
        from .elemental_batch import simulate as elemental
        return elemental(spec, checkpoint)
    if spec.get("experiment_type") == "warrior_duel_v1":
        from .duel_batch import simulate as duels
        return duels(spec, checkpoint)
    if spec.get("experiment_type") in MAGIC_TYPES:
        from .magic_batch import simulate as magic
        return magic(spec, checkpoint)
    if "experiment_type" in spec:
        raise ValueError("Unknown experiment type")
    return attacks(spec, checkpoint)


def simulate(spec, checkpoint):
    result = _simulate(spec, checkpoint)
    from .targeting_schema import present
    if result is not None and present(spec):
        from hashlib import sha256
        from .engine import canonical
        result["ruleset"] += "/targeting-1"
        result["provenance"].update(engine_version="0.5.0",output_schema=4,
            targeting_status="CONDITIONAL public-effective-sheet targeting; MR coverage policies are not canon",
            targeting_status_mr="Ongoing elemental pools retain whole-body SR; localized MR affects direct impact only")
        payload = {k:v for k,v in result.items() if k not in ("provenance","performance","simulation_sha256")}
        result["simulation_sha256"] = sha256(canonical(payload).encode()).hexdigest()
    from .pyromancy_schema import present as flame_present
    zero_sr = any(m.get("magic",{}).get("typed_sr",{}).get("mr_weight") == 0 for m in spec.get("matchups",[]))
    if result is not None and (flame_present(spec) or zero_sr):
        from hashlib import sha256
        from .engine import canonical
        from . import VERSION
        from pathlib import Path
        import json
        result["ruleset"] += "/flame-1"
        result["provenance"].update(engine_version=VERSION, output_schema=5,
            flame_status="CONDITIONAL armor-only MR penetration; White Flame and typed SR candidates are NOT canon",
            flame_evaluation="Public current state; marginal three-turn Burning forecast discounted by 0.5 per target turn with constant current SR; stable Ordinary/Blue/White then surface/location order ties",
            flame_resource_scope="Identical legal 1-MP spell and medium payment; no additional action or physical attack bonus")
        result["provenance"]["flame_canon_reference"] = json.loads((Path(__file__).resolve().parent.parent / "docs/flame-canon-manifest.json").read_text(encoding="utf-8"))
        for m in result["matchups"]:
            for c in m["combatants"]:
                stats = c["metric_totals"]
                attempts = sum(stats.get("flame_"+mode+"_attempts",0) for mode in ("ordinary_fire","blue_flame","white_flame"))
                if attempts:
                    c["flames"] = {}
                    for mode in ("ordinary_fire","blue_flame","white_flame"):
                        p = "flame_"+mode+"_"
                        n = stats.get(p+"attempts",0)
                        c["flames"][mode] = {"attempts":n,"selection_fraction":n/attempts,
                            "hits":stats.get(p+"hits",0),"hit_rate":stats.get(p+"hits",0)/n if n else None,
                            "direct_wounds":stats.get(p+"direct_wounds",0),"magnitude":stats.get(p+"magnitude",0),
                            "armor_mr_bypassed_total":stats.get(p+"armor_mr_bypassed",0)}
        payload = {k:v for k,v in result.items() if k not in ("provenance","performance","simulation_sha256")}
        result["simulation_sha256"] = sha256(canonical(payload).encode()).hexdigest()
    return result


def total_trials(spec):
    if spec.get('ruleset')=='training-1' and 'build_generation' in spec:
        return spec['trials']*len(spec['build_generation']['matchups'])
    return spec["trials"] * (len(spec["matchups"]) if spec.get("experiment_type") in ("warrior_duel_v1", *MAGIC_TYPES, *HP_TYPES) else 1)
