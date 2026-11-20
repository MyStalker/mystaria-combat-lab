"""Optional flame-1 experiment; never a gameplay-canon default."""
from copy import deepcopy
from .duel_schema import obj, choice, number

MODES = ("ordinary_fire", "blue_flame", "white_flame")


def present(spec):
    ms = spec.get("matchups", [])
    return isinstance(ms, list) and any(isinstance(m, dict) and
        isinstance(m.get("combatants"), list) and any(isinstance(c, dict) and "pyromancy" in c
        for c in m["combatants"]) for m in ms)


def validate(spec, validator):
    if spec.get("schema_version") != 2:
        raise ValueError("flame-1 requires elemental schema_version 2")
    raw, projected = deepcopy(spec), deepcopy(spec)
    for m in projected["matchups"]:
        if not isinstance(m,dict) or not isinstance(m.get("combatants"),list) or len(m["combatants"]) != 2:
            raise ValueError("Each flame-1 matchup requires two combatants")
        for c in m["combatants"]:
            if not isinstance(c,dict):
                raise ValueError("Flame-1 combatant must be an object")
            if "pyromancy" not in c:
                continue
            p = c.pop("pyromancy")
            fields = ("version", "strategy", "mr_scope", "evaluation", "knowledge",
                      "blue_mr_bypass", "white_mr_bypass", "blue_burning_multiplier", "white_burning_multiplier")
            obj(p, fields, fields)
            number(p["version"], 1, 1, "flame extension version", True)
            choice(p["strategy"], (*MODES, "adaptive_flame"), "Pyromancy flame strategy")
            choice(p["mr_scope"], ("armor_only_test",), "experimental MR bypass scope")
            choice(p["evaluation"], ("expected_injury_discounted_burning_test",), "experimental flame evaluation")
            choice(p["knowledge"], ("public_effective_sheet_test",), "flame knowledge")
            for k in ("blue_mr_bypass", "white_mr_bypass", "blue_burning_multiplier"):
                number(p[k], 0, 1, "experimental " + k)
            number(p["white_burning_multiplier"], 0, 0, "White Flame never delivers or refreshes Burning")
            if not c.get("caster") or c["caster"].get("discipline") != "pyromancy":
                raise ValueError("flame-1 is available only to a Pyromancy caster")
    _, normalized = validator(projected)
    for m, n in zip(spec["matchups"], normalized["matchups"]):
        for c, nc in zip(m["combatants"], n["combatants"]):
            if "pyromancy" in c:
                nc["pyromancy"] = deepcopy(c["pyromancy"])
    return raw, normalized
