"""Strict bounded duel configuration; missing canon is never silently filled in."""
from copy import deepcopy
import math

from .duel_equipment import WEAPONS, ARMOR_AR, SHIELD_MATERIAL
from .effects import REGISTRY

ATTRIBUTES = ("str", "dex", "end", "int", "spd")
STRATEGIES = ("aggressive", "defensive", "balanced", "mobile", "reach", "heavy", "dual")
ENCHANTMENTS = tuple(REGISTRY)
MAX_ENCOUNTERS = 2_000_000
MAX_WORK = 200_000_000  # trials * matchups * max rounds; also wall-clock bounded by worker


def obj(value, allowed, required=()):
    if not isinstance(value, dict) or set(value) - set(allowed) or set(required) - set(value):
        raise ValueError("Object fields must match: " + ", ".join(allowed))


def number(value, low, high, name, integer=False):
    if type(value) not in ((int,) if integer else (int, float)) or not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f"{name} must be {'an integer' if integer else 'a finite number'} in [{low}, {high}]")


def choice(value, options, name):
    if value not in options:
        raise ValueError(f"Unsupported {name}: {value!r}; choose {options}")


def label(value, name):
    if not isinstance(value, str) or not 1 <= len(value) <= 80:
        raise ValueError(f"{name} must contain 1-80 characters")


def attrs(value, low=1, high=10000, integer=False):
    obj(value, ATTRIBUTES, ATTRIBUTES)
    for key, val in value.items():
        number(val, low, high, key, integer)


def progression(value, level):
    obj(value, ("starting_base", "allocated", "racial_multipliers", "equipment_bonus"),
        ("starting_base", "allocated", "racial_multipliers", "equipment_bonus"))
    attrs(value["starting_base"])
    attrs(value["allocated"], 0, 198, True)
    attrs(value["racial_multipliers"], .01, 10)
    attrs(value["equipment_bonus"], 0, 10000)
    if sum(value["allocated"].values()) != 2 * (level - 1):
        raise ValueError("Allocated progression must total 2 * (level - 1); milestone gains are automatic")
    return {key: max(1, (value["starting_base"][key] + value["allocated"][key] + level // 5)
                     * value["racial_multipliers"][key] + value["equipment_bonus"][key]) for key in ATTRIBUTES}


def weapon(item):
    obj(item, ("id", "material", "quality", "enchantments", "fixture_slot_capacity", "stat_enchantment"), ("id", "material", "quality"))
    choice(item["id"], tuple(x for x in WEAPONS if x != "shield_bash"), "weapon")
    choice(item["material"], ("boughsteel", "trufula", "adamantite"), "weapon material")
    number(item["quality"], 1, 5, "weapon quality", True)
    effects = item.setdefault("enchantments", [])
    if not isinstance(effects, list) or len(effects) > 1:
        raise ValueError("One powered effect per weapon is supported; simultaneous activation is unresolved")
    if "stat_enchantment" in item:
        se = item["stat_enchantment"]
        obj(se, ("mode", "fixture_bonuses", "fixture_soul_strain", "included_in_sheet"),
            ("mode", "fixture_bonuses", "fixture_soul_strain", "included_in_sheet"))
        choice(se["mode"], ("blank", "mixed"), "stat enchantment mode")
        attrs(se["fixture_bonuses"], 0, 1000)
        number(se["fixture_soul_strain"], 0, 1000, "fixture Soul Strain")
        if se["included_in_sheet"] is not True:
            raise ValueError("Stat enchantment bonuses must already be included in effective sheet attributes or progression.equipment_bonus")
        if se["mode"] == "blank" and effects:
            raise ValueError("Blank is attribute-only and cannot carry a powered effect")
    if "fixture_slot_capacity" in item:
        number(item["fixture_slot_capacity"], 1, 6, "experimental item slot capacity", True)
    if effects and "fixture_slot_capacity" not in item:
        raise ValueError("Powered effects require explicit fixture_slot_capacity; slot economy remapping is unresolved")
    for effect in effects:
        obj(effect, ("id", "slots", "mode", "fixture_mp_cost", "leywell_mp", "leywell_tier", "fuel_available"),
            ("id", "slots", "mode", "fixture_mp_cost", "leywell_mp", "leywell_tier"))
        choice(effect["id"], ENCHANTMENTS, "enchantment")
        choice(effect["mode"], ("mixed", "full"), "effect mode (Blank is supplied sheet attributes only)")
        number(effect["slots"], 1, 6, "enchantment slots", True)
        if effect["slots"] > item["fixture_slot_capacity"]:
            raise ValueError("Effect exceeds declared experimental item slot capacity")
        if "stat_enchantment" in item and (item["stat_enchantment"]["mode"] != "mixed" or effect["mode"] != "mixed"):
            raise ValueError("Only Mixed may combine a powered effect and permanent attribute bonuses")
        number(effect["leywell_tier"], 1, 6, "Leywell tier", True)
        number(effect["leywell_mp"], 0, effect["leywell_tier"] * 10, "Leywell MP", True)
        number(effect["fixture_mp_cost"], 1, 60, "experimental per-activation MP cost", True)
        if effect["id"] == "burning_edge" and effect.get("fuel_available") is not True:
            raise ValueError("Burning Edge requires a declared real fuel/pathway fixture")
        if effect["id"] != "burning_edge" and "fuel_available" in effect:
            raise ValueError("fuel_available is only used by Burning Edge")


def fighter(value):
    obj(value, ("name", "level", "attributes", "progression", "hero", "player_character", "weapon", "offhand",
                "shield", "armor", "strategy", "movement_tiles"),
        ("name", "level", "hero", "weapon", "strategy", "movement_tiles"))
    label(value["name"], "combatant name")
    number(value["level"], 1, 100, "level", True)
    for key in ("hero", "player_character"):
        if key in value and type(value[key]) is not bool:
            raise ValueError(key + " must be boolean")
    value.setdefault("player_character", False)
    if ("attributes" in value) == ("progression" in value):
        raise ValueError("Supply exactly one of effective attributes or progression")
    if "progression" in value:
        value["attributes"] = progression(value["progression"], value["level"])
        value.pop("progression")
    attrs(value["attributes"])
    choice(value["strategy"], STRATEGIES, "strategy")
    number(value["movement_tiles"], 1, 50, "experimental ordinary movement tiles", True)
    weapon(value["weapon"])
    value.setdefault("offhand", None)
    value.setdefault("shield", None)
    value.setdefault("armor", None)
    if value["offhand"] and value["shield"]:
        raise ValueError("An offhand weapon and a shield cannot occupy the same hand")
    if value["offhand"]:
        weapon(value["offhand"])
        for item in (value["weapon"], value["offhand"]):
            if WEAPONS[item["id"]].weight == "heavy" or WEAPONS[item["id"]].scaling == "both":
                raise ValueError("Dual heavy/two-handed handling is not sufficiently defined; use legal one-handed weapons")
    if value["shield"]:
        if WEAPONS[value["weapon"]["id"]].weight == "heavy" or WEAPONS[value["weapon"]["id"]].scaling == "both":
            raise ValueError("Two-handed/heavy main weapon plus shield is unsupported")
        s = value["shield"]
        obj(s, ("class", "quality", "material"), ("class", "quality", "material"))
        choice(s["class"], ("light", "medium", "heavy"), "shield class")
        choice(s["material"], tuple(SHIELD_MATERIAL), "shield material")
        number(s["quality"], 1, 5, "shield quality", True)
    if value["armor"]:
        a = value["armor"]
        obj(a, ("class", "quality", "material", "fixture_speed_multiplier", "fixture_str_requirement"),
            ("class", "quality", "material", "fixture_speed_multiplier", "fixture_str_requirement"))
        choice(a["class"], ("light", "medium", "heavy"), "armor class")
        number(a["quality"], 1, 5, "armor quality", True)
        choice(a["material"], tuple(ARMOR_AR), "armor material")
        if a["class"] != "heavy" and (a["quality"] != 1 or a["material"] != "boughsteel"):
            raise ValueError("Only QI Boughsteel Light/Medium AR or approved Full Heavy AR ladders are supported")
        number(a["fixture_speed_multiplier"], .05, 2, "experimental armor mobility")
        number(a["fixture_str_requirement"], 0, 10000, "experimental final armor support STR")
    if value["strategy"] == "dual" and not (value["offhand"] or value["shield"] and value["shield"]["class"] != "heavy"):
        raise ValueError("Dual strategy requires an eligible second weapon or Light/Medium shield")
    for item in (value["weapon"], value["offhand"]):
        for e in (item or {}).get("enchantments", []):
            if e["id"] == "mantis_blade" and not value["offhand"]:
                raise ValueError("Mantis Blade requires two actual melee weapons")


def validate(spec):
    from .targeting_schema import present, validate as targeting_validate
    if present(spec):
        return targeting_validate(spec, validate)
    original = deepcopy(spec)
    obj(spec, ("experiment_type", "schema_version", "seed", "trials", "matchups", "trace_trials"),
        ("experiment_type", "schema_version", "seed", "trials", "matchups"))
    choice(spec["experiment_type"], ("warrior_duel_v1",), "experiment type")
    if type(spec["schema_version"]) is not int or spec["schema_version"] != 1:
        raise ValueError("schema_version must be 1")
    number(spec["seed"], 0, 2**32 - 1, "seed", True)
    number(spec["trials"], 1, MAX_ENCOUNTERS, "trials per matchup", True)
    number(spec.setdefault("trace_trials", 0), 0, 2, "trace trials", True)
    if not isinstance(spec["matchups"], list) or not 1 <= len(spec["matchups"]) <= 16:
        raise ValueError("matchups must contain 1-16 configurations")
    work = 0
    paired_modes = set()
    for m in spec["matchups"]:
        obj(m, ("name", "combatants", "starting_distance", "max_rounds", "swap_sides", "assumptions"),
            ("name", "combatants", "starting_distance", "max_rounds", "swap_sides", "assumptions"))
        label(m["name"], "matchup name")
        if not isinstance(m["combatants"], list) or len(m["combatants"]) != 2:
            raise ValueError("Each matchup needs two combatants")
        for c in m["combatants"]:
            fighter(c)
        number(m["starting_distance"], 1, 100, "starting separation", True)
        number(m["max_rounds"], 1, 1000, "round limit", True)
        if type(m["swap_sides"]) is not bool:
            raise ValueError("swap_sides must be boolean")
        paired_modes.add(m["swap_sides"])
        if m["swap_sides"] and spec["trials"] % 2:
            raise ValueError("Side-swapped experiments require an even trial count (two encounters per seed cluster)")
        a = m["assumptions"]
        obj(a, ("form_injury", "movement_action_cost", "initiative_refresh", "technique_cutoffs", "fire_tick",
                "activation", "weapon_handling"),
            ("form_injury", "movement_action_cost", "initiative_refresh"))
        choice(a["form_injury"], ("unresolved", "base_impact_test"), "form injury policy")
        number(a["movement_action_cost"], 0, 1, "experimental ordinary movement action cost", True)
        choice(a["initiative_refresh"], ("fixed_initial", "round_start"), "experimental initiative refresh")
        choice(a.setdefault("weapon_handling", "halt_on_shortfall"), ("halt_on_shortfall", "shortfall_only_test"), "weapon shortfall policy")
        if "technique_cutoffs" in a:
            cuts = a["technique_cutoffs"]
            if not isinstance(cuts, list) or len(cuts) != 5:
                raise ValueError("Experimental Technique mapping needs five increasing positive cutoffs")
            for edge in cuts:
                number(edge, .001, 1000, "Technique cutoff")
            if cuts != sorted(set(cuts)):
                raise ValueError("Technique cutoffs must be strictly increasing")
        effects = [e for c in m["combatants"] for w in (c["weapon"], c["offhand"]) if w for e in w["enchantments"]]
        if effects:
            choice(a.get("activation"), ("start_turn_when_expired_test",), "explicit experimental enchantment activation schedule")
        if any(e["id"] == "burning_edge" for e in effects):
            choice(a.get("fire_tick"), ("end_target_turn_test",), "explicit experimental Fire timing")
            # Typed MR and material pathways are not replaced with a guessed formula.
            if any(c["armor"] and c["armor"]["material"] != "boughsteel" or
                   c["shield"] and c["shield"]["material"] != "boughsteel" for c in m["combatants"]):
                raise ValueError("Fire against special-material equipment needs unresolved typed SR/pathway rules")
        work += spec["trials"] * m["max_rounds"]
    if spec["trials"] * len(spec["matchups"]) > MAX_ENCOUNTERS or work > MAX_WORK:
        raise ValueError("Experiment exceeds two-million encounters or 200-million round work budget")
    if len(paired_modes) > 1:
        raise ValueError("All matchups in a comparison must use the same swap_sides setting for valid common-random-number pairing")
    return original, spec
