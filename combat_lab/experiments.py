"""Dispatch without changing the frozen original attack model or old stored inputs."""
from .engine import simulate as attacks
from .magic_schema import TYPES as MAGIC_TYPES


def _simulate(spec, checkpoint):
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
    return result


def total_trials(spec):
    return spec["trials"] * (len(spec["matchups"]) if spec.get("experiment_type") in ("warrior_duel_v1", *MAGIC_TYPES) else 1)
