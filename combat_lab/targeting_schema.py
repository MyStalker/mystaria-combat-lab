"""Optional targeting-v1 extension, projected through unchanged encounter schemas."""
from copy import deepcopy

from .duel_schema import obj, choice, number, label

KINDS = ("ordinary", "exposed", "armor_gap", "head_gap")
DELIVERY = ("physical", "fire", "water", "ice_stab", "freeze")


def present(spec):
    matchups = spec.get("matchups", [])
    if not isinstance(matchups,list):
        return False
    for m in matchups:
        if isinstance(m,dict):
            cs = m.get("combatants")
            if "targeting" in m or isinstance(cs,list) and any(isinstance(c,dict) and "targeting" in c for c in cs):
                return True
    return False


def validate(spec, validator):
    raw, projected = deepcopy(spec), deepcopy(spec)
    if not isinstance(projected.get("matchups"),list) or not 1<=len(projected["matchups"])<=16:
        raise ValueError("matchups must contain 1-16 configurations")
    for m in projected["matchups"]:
        if not isinstance(m,dict) or not isinstance(m.get("combatants"),list) or len(m["combatants"])!=2:
            raise ValueError("Each targeting matchup needs two combatants")
        policy = m.pop("targeting", None)
        fields = ("version", "accuracy", "ar", "mr", "status_mr", "evaluation", "knowledge")
        obj(policy, fields, fields)
        number(policy["version"], 1, 1, "targeting extension version", True)
        for key, options in {
            "accuracy": ("add_categories_once",), "ar": ("declared_location_test",),
            "mr": ("coverage_localized_test", "whole_body_test"),
            "status_mr": ("whole_body_after_contact_test",),
            "evaluation": ("expected_injury_then_status_test",),
            "knowledge": ("public_effective_sheet_test",),
        }.items():
            choice(policy[key], options, "targeting " + key)
        for c in m["combatants"]:
            if not isinstance(c,dict):
                raise ValueError("Combatant must be an object")
            t = c.pop("targeting", None)
            obj(t, ("strategy", "spell_delivery", "locations"), ("strategy", "spell_delivery", "locations"))
            choice(t["strategy"], ("ordinary", "precision"), "targeting strategy")
            choice(t["spell_delivery"], ("focused", "broad"), "spell delivery")
            if not isinstance(t["locations"], list) or len(t["locations"]) > 8:
                raise ValueError("Declare at most eight actual target locations")
            names = set()
            for loc in t["locations"]:
                fields = ("id", "kind", "visible", "accessible", "min_distance", "max_distance",
                          "trajectories", "fixture_ar", "fixture_armor_mr")
                obj(loc, fields, fields)
                label(loc["id"], "location id")
                if loc["id"] in names or loc["id"] == "ordinary":
                    raise ValueError("Location ids must be unique and not ordinary")
                names.add(loc["id"])
                choice(loc["kind"], KINDS[1:], "precision location")
                for k in ("visible", "accessible"):
                    if type(loc[k]) is not bool:
                        raise ValueError(k + " must be boolean")
                number(loc["min_distance"], 1, 100, "minimum addressable distance", True)
                number(loc["max_distance"], loc["min_distance"], 100, "maximum addressable distance", True)
                if not isinstance(loc["trajectories"], list) or not loc["trajectories"]:
                    raise ValueError("Declare compatible focused trajectories")
                for d in loc["trajectories"]:
                    choice(d, DELIVERY, "location trajectory")
                expected_ar = 0 if loc["kind"] == "exposed" else 25
                number(loc["fixture_ar"], expected_ar, expected_ar, "supported actual location AR")
                number(loc["fixture_armor_mr"], 0, 10000, "separate armor MR at this location")
                if loc["kind"] != "exposed" and not c.get("armor"):
                    raise ValueError("A structural armor gap requires real worn armor")
    _, normalized = validator(projected)
    for m, n in zip(spec["matchups"], normalized["matchups"]):
        n["targeting"] = deepcopy(m["targeting"])
        for c, nc in zip(m["combatants"], n["combatants"]):
            nc["targeting"] = deepcopy(c["targeting"])
    return raw, normalized
