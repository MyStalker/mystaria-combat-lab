"""Single-target attack comparison for the approved physical pilot."""

from hashlib import sha256
import json
import platform


CATEGORIES = ("certain", "easy", "average", "hard", "very_hard", "impossible")
MIN_ROLL = (1, 4, 8, 12, 17, 21)
MAX_TRIALS = 2_000_000
BATCH = 4096
PROVENANCE = {
    "output_schema": 1,
    "engine_version": "0.1.0",  # Frozen legacy model; adapter versions separately.
    "model": "single_target_attack_v1",
    "rules_status": "approved physical pilot subset with user-supplied fixture",
    "sampler": "sha256-counter-rejection-d20-v1",
    "python": platform.python_version(),
    "canon_repository": "MyStalker/mystaria-codex",
    "canon_ref_observed": "main",
    "canon_commit": "9c463417fca0c71f23554df568c2e332be762293",
    "canon_file_blobs": {
        "00_Mystaria_Canon_Index.md": "0fd26d3694bac6eb5c1b103c76bf10c271046d30",
        "10_Canon_Changelog.md": "062df0c7de9d6307c37c1b2dbaf7dd595540ca50",
        "22_Combat_Endurance_and_Shimmer_Guard.md": "4ecca27d953dba6a989e138239d6f097c8904f9e",
    },
}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def rolls(seed, start, stop):
    prefix = seed.to_bytes(4, "big")
    for trial in range(start, stop):
        block = prefix + trial.to_bytes(4, "big")
        attempt = 0
        while True:
            digest = sha256(block + attempt.to_bytes(4, "big")).digest()
            accepted = next((byte for byte in digest if byte < 240), None)
            if accepted is not None:
                yield 1 + accepted % 20
                break
            attempt += 1


def simulate(spec, checkpoint):
    trials = spec["trials"]
    difficulty = CATEGORIES.index(spec["difficulty"])
    thresholds = (MIN_ROLL[difficulty], MIN_ROLL[min(5, difficulty + 1)], MIN_ROLL[difficulty])
    hits = [0, 0, 0]
    power = spec["attack_power"]
    for start in range(0, trials, BATCH):
        stop = min(start + BATCH, trials)
        for roll in rolls(spec["seed"], start, stop):
            for i, threshold in enumerate(thresholds):
                hits[i] += roll >= threshold
        if not checkpoint(stop):
            return None

    attacks = {}
    for i, name in enumerate(("full_attack", "quick_attack", "power_attack")):
        numerator = power * (5 if i == 2 else 4)
        attacks[name] = {
            "action_cost": 1 if i == 1 else 2,
            "difficulty": CATEGORIES[min(5, difficulty + (i == 1))],
            "hits": hits[i],
            "analytic_hit_probability": (21 - thresholds[i]) / 20,
            "final_power": numerator / 4,
            "hits_meeting_fixture_threshold": hits[i] if numerator >= 4 * spec["power_threshold"] else 0,
            "self_pressure_points": int(i == 2),
        }
    simulation = {"input": spec, "attacks": attacks}
    return {
        **simulation,
        "simulation_sha256": sha256(canonical(simulation).encode()).hexdigest(),
        "provenance": PROVENANCE,
        "scope": "Paired attempts against an already eligible single target. "
                 "The test threshold is a fixture. No injury or retaliation is resolved.",
    }
