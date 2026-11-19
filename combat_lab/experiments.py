"""Dispatch without changing the frozen original attack model or old stored inputs."""
from .engine import simulate as attacks
from .magic_schema import TYPES as MAGIC_TYPES


def simulate(spec, checkpoint):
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


def total_trials(spec):
    return spec["trials"] * (len(spec["matchups"]) if spec.get("experiment_type") in ("warrior_duel_v1", *MAGIC_TYPES) else 1)
