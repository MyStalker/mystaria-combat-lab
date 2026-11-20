"""Strict magic fixtures. Incomplete rules require named policies, never guesses."""
from copy import deepcopy
from math import floor

from .duel_schema import (validate as validate_warrior, obj, choice, number, label,
                          WEAPONS, STRATEGIES)
from .magic_equipment import AR, CLASSES, resolve_armor
from .spellcasting import TUNINGS, UPGRADE_COST, implement_reserve

TYPES = ("caster_duel_v1", "caster_vs_warrior_v1", "elemental_coefficient_study_v1", "spellcasting_resource_study_v1")
CASTER_STRATEGIES = ("aggressive", "defensive", "mobile", "conserving", "status", "anti_warrior", "spellblade", "counter_caster")
POLICIES = {
    "spell_power": ("int_squared_plus_implement_test",),
    "spell_accuracy": ("fixed_category_test", "combat_speed_test"),
    "base_accuracy": ("certain", "easy", "average", "hard", "very_hard", "impossible"),
    "direct_damage": ("end_squared_plus_mr_squared_test", "status_only_test"),
    "mana_rounding": ("fractional_test", "ceil_test"),
    "medium_accounting": ("declared_level_one_aliquots_test",),
    "water_erosion": ("snapshot_uneroded_sr_restore_on_expiry_test",),
    "defense": ("power_subtraction_test",),
    "seizure": ("prepared_deny_only_test",),
    "shield_absorption": ("subtract_magic_defense_no_wear_test",),
    "mixed_actions": ("halve_then_per_action_test",),
    "mp_capacity": ("fixed_initial_test",),
    "line_of_sight": ("open_collinear_test",),
    "elemental_tick": ("end_target_turn_test",),
    "equipment_switch": ("one_action_stow_and_draw_test",),
}
WAKE_SKILLS = ("wakeforce", "longwake", "deepdraw", "mirrorwake", "reefcalling", "saltwake")


def implement(item, discipline):
    fields = ("quality", "tuning", "medium", "medium_units", "fixture_medium_capacity", "fixture_capacity_by_level")
    obj(item, fields, fields)
    number(item["quality"], 1, 5, "implement Quality", True)
    choice(item["medium"], ("flame",) if discipline == "pyromancy" else ("liquid_water",), "compatible real implement medium")
    obj(item["tuning"], TUNINGS, TUNINGS)
    for key, step in item["tuning"].items():
        number(step, -2, 3, "tuning " + key, True)
    if item["tuning"]["reach"]:
        raise ValueError("Reach tuning has no approved numeric effect; it cannot earn free points")
    reservoir = item["quality"] + item["tuning"]["reservoir"]
    if not 0 <= reservoir <= 5:
        raise ValueError("Reservoir tuning must remain within Medium Levels 0–V")
    earned = -sum(min(0, s) for s in item["tuning"].values())
    spent = sum(UPGRADE_COST[max(0, s)] for s in item["tuning"].values())
    if spent > earned:
        raise ValueError("Implement upgrades exceed genuinely earned tuning points")
    number(item["fixture_medium_capacity"], 0, 100000, "finite declared reservoir cast-unit capacity")
    ladder = item["fixture_capacity_by_level"]
    if not isinstance(ladder, list) or len(ladder) != 6:
        raise ValueError("Declare finite cast-unit capacities for reservoir Levels 0–V")
    for value in ladder:
        number(value, 0, 100000, "experimental reservoir capacity by level")
    if ladder[0] != 0 or any(a >= b for a, b in zip(ladder, ladder[1:])):
        raise ValueError("Reservoir capacity fixtures must start at zero and strictly increase; no no-op downgrades")
    if item["fixture_medium_capacity"] != ladder[reservoir]:
        raise ValueError("Reservoir capacity must reflect its actually tuned Medium Level")
    number(item["medium_units"], 0, item["fixture_medium_capacity"], "initial compatible medium stock")
    if reservoir == 0 and item["fixture_medium_capacity"] != 0:
        raise ValueError("A Level-0 reservoir cannot hold medium")
    if reservoir > 0 and item["fixture_medium_capacity"] < 1:
        raise ValueError("Positive reservoirs need a meaningful declared capacity")


def caster(value, fighter):
    fields = ("discipline", "qualification", "source_profile", "natural_end", "equipment_soul_strain", "initial_mp",
              "implements", "loose_medium_units", "spell_reach_tiles", "strategy", "defensive_response", "fallback",
              "mp_reserve", "training")
    obj(value, fields, fields)
    choice(value["discipline"], ("pyromancy", "wakecraft"), "discipline")
    choice(value["qualification"], ("effective_sheet_fixture",), "casting qualification")
    choice(value["source_profile"], ("ordinary_mana_generating_fixture",), "mana source; racial/external exceptions unsupported")
    number(value["natural_end"], 1, 10000, "natural effective END")
    number(value["equipment_soul_strain"], 0, 10000, "other equipment Soul Strain")
    number(value["initial_mp"], 0, 10000, "actual initial usable MP")
    number(value["mp_reserve"], 0, 10000, "strategy MP reserve")
    number(value["loose_medium_units"], 0, 100000, "finite accessible Level-I aliquots")
    number(value["spell_reach_tiles"], 1, 100, "experimental basic-spell reach fixture", True)
    choice(value["strategy"], CASTER_STRATEGIES, "caster strategy")
    choice(value["defensive_response"], ("none", "ward", "seize_compatible"), "prepared response")
    choice(value["fallback"], ("weapon", "wait"), "exhaustion fallback")
    if not isinstance(value["implements"], list) or len(value["implements"]) > 2:
        raise ValueError("At most two ordinary one-hand implements are supported")
    for item in value["implements"]:
        implement(item, value["discipline"])
    strain, bonus = implement_reserve(value["implements"])
    capacity = max(0, floor(value["natural_end"]) - value["equipment_soul_strain"] - strain + bonus)
    if value["initial_mp"] > capacity:
        raise ValueError("Initial MP exceeds natural reserve less Soul Strain plus legitimate implement capacity")
    if fighter.get("offhand"):
        raise ValueError("Caster dual physical weapons plus casting equipment is unsupported")
    if fighter.get("shield") and len(value["implements"]) > 1:
        raise ValueError("Two implements and a shield require more than two hands")
    if value["strategy"] == "spellblade":
        w = WEAPONS[fighter["weapon"]["id"]]
        if len(value["implements"]) > 1 or fighter.get("shield") or w.weight == "heavy" or w.scaling == "both":
            raise ValueError("Spellblade requires one one-handed weapon and at most one implement, no shield")
    training = value["training"]
    obj(training, ("sp_invested", "wakecraft_ranks", "status"), ("sp_invested", "status"))
    number(training["sp_invested"], 0, 10000, "declared training SP", True)
    choice(training["status"], ("effective_sheet_fixture",), "training status")
    if value["discipline"] == "pyromancy" and "wakecraft_ranks" in training:
        raise ValueError("Pyromancy has no approved numeric skill tree; Wakecraft ranks are inapplicable")
    if "wakecraft_ranks" in training:
        obj(training["wakecraft_ranks"], WAKE_SKILLS)
        for key, rank in training["wakecraft_ranks"].items():
            number(rank, 0, 5, "Wakecraft rank", True)
            if rank:
                raise ValueError("Only innate Hydrokinesis is supported in combat; trained Wakecraft active techniques require separate rules")
        if training["sp_invested"] != 0:
            raise ValueError("Innate Hydrokinesis costs zero SP; other investments are not implemented")


def validate(spec):
    from .pyromancy_schema import present as flame_present, validate as flame_validate
    if flame_present(spec):
        return flame_validate(spec, validate)
    from .targeting_schema import present, validate as targeting_validate
    if present(spec):
        return targeting_validate(spec, validate)
    if spec.get("schema_version") == 2:
        from .elemental_schema import validate as validate_elemental
        return validate_elemental(spec)
    raw = deepcopy(spec)
    obj(spec, ("experiment_type", "schema_version", "seed", "trials", "matchups", "trace_trials"),
        ("experiment_type", "schema_version", "seed", "trials", "matchups"))
    choice(spec["experiment_type"], TYPES, "magic experiment type")
    if not isinstance(spec["matchups"], list) or not 1 <= len(spec["matchups"]) <= 16:
        raise ValueError("matchups must contain 1–16 configurations")
    projected = deepcopy(spec)
    projected["experiment_type"] = "warrior_duel_v1"
    for m, p in zip(spec["matchups"], projected["matchups"]):
        obj(m, ("name", "combatants", "starting_distance", "max_rounds", "swap_sides", "assumptions", "magic"),
            ("name", "combatants", "starting_distance", "max_rounds", "swap_sides", "assumptions", "magic"))
        policy = p.pop("magic")
        obj(policy, (*POLICIES, "attribute_power_multiplier", "elemental_coefficient", "typed_sr"),
            (*POLICIES, "attribute_power_multiplier", "elemental_coefficient", "typed_sr"))
        for key, choices in POLICIES.items():
            choice(policy[key], choices, key)
        number(policy["attribute_power_multiplier"], .01, 10, "experimental attribute Power multiplier")
        number(policy["elemental_coefficient"], 0, 10, "experimental spell elemental coefficient")
        obj(policy["typed_sr"], ("policy", "mr_weight"), ("policy", "mr_weight"))
        choice(policy["typed_sr"]["policy"], ("end_plus_mr_squared_test", "sum_of_squares_test"), "experimental typed-SR equation")
        number(policy["typed_sr"]["mr_weight"], 0, 10, "experimental nonnegative MR contribution")
        if not isinstance(m["combatants"], list) or len(m["combatants"]) != 2:
            raise ValueError("Each matchup needs two combatants")
        casters = 0
        for c, cp in zip(m["combatants"], p["combatants"]):
            obj(c, ("name", "level", "attributes", "progression", "hero", "player_character", "weapon", "offhand",
                    "shield", "armor", "strategy", "movement_tiles", "caster", "magic_defense", "build_label"),
                ("name", "level", "hero", "weapon", "strategy", "movement_tiles", "magic_defense", "build_label"))
            from .duel_schema import weapon as validate_weapon
            validate_weapon(deepcopy(c["weapon"]))
            for slot in ("armor", "shield", "offhand"):
                if c.get(slot) is not None and (not isinstance(c[slot], dict) or not c[slot]):
                    raise ValueError(slot + " must be a supported object or null")
            if c.get("shield"):
                obj(c["shield"], ("class", "quality", "material"), ("class", "quality", "material"))
            # Remove ONLY new, explicitly recognized extension fields. The old
            # strict validator then checks all remaining physical fields.
            casting = cp.pop("caster", None)
            defense = cp.pop("magic_defense", None)
            build = cp.pop("build_label", None)
            label(build, "declared effective-sheet build label (not a parity claim)")
            if defense is None:
                raise ValueError("magic_defense fixture must explicitly declare extra MR and typed resistance")
            obj(defense, ("fixture_extra_mr", "fixture_element_resistance"), ("fixture_extra_mr", "fixture_element_resistance"))
            number(defense["fixture_extra_mr"], 0, 10000, "experimental extra MR")
            obj(defense["fixture_element_resistance"], ("fire", "water"), ("fire", "water"))
            for resistance in defense["fixture_element_resistance"].values():
                number(resistance, .001, 1000, "experimental typed resistance multiplier")
            if casting is not None:
                caster(casting, c)
                casters += 1
                # Physical fallback uses an existing deterministic legal style.
                choice(c["strategy"], STRATEGIES, "physical fallback strategy")
            a = cp.get("armor")
            if a:
                obj(a, ("class", "quality", "material"), ("class", "quality", "material"))
                choice(a["class"], CLASSES, "full armor class")
                choice(a["material"], tuple(AR), "supported full armor material")
                number(a["quality"], 1, 5, "armor Quality", True)
                resolved = resolve_armor(deepcopy(a))
                # Validate handling and all other fields using a supported old
                # profile proxy; restore the ACTUAL approved armor afterwards.
                cp["armor"] = {**resolved, "material": "boughsteel", "quality": a["quality"] if a["class"] == "heavy" else 1}
            # Old Fire restriction is explicitly replaced by typed SR handling;
            # use Boughsteel proxy for shield-validation only, restore original.
            if cp.get("shield"):
                if cp["shield"]["material"] not in ("boughsteel", "glassweave", "nullporcelain", "adamantite"):
                    raise ValueError("Unsupported shield elemental material pathway")
                cp["shield"]["material"] = "boughsteel"
        if spec["experiment_type"] == "caster_vs_warrior_v1" and casters != 1:
            raise ValueError("caster_vs_warrior_v1 requires exactly one caster")
        if spec["experiment_type"] == "caster_duel_v1" and casters != 2:
            raise ValueError("caster_duel_v1 requires two casters")
        if not casters:
            raise ValueError("Magic experiment types require at least one caster")
    _, normalized = validate_warrior(projected)
    # Restore vetted extensions without changing the caller's original input.
    normalized["experiment_type"] = spec["experiment_type"]
    for m, n in zip(spec["matchups"], normalized["matchups"]):
        n["magic"] = deepcopy(m["magic"])
        for c, nc in zip(m["combatants"], n["combatants"]):
            nc["caster"] = deepcopy(c.get("caster"))
            nc["magic_defense"] = deepcopy(c["magic_defense"])
            nc["build_label"] = c["build_label"]
            nc["armor"] = resolve_armor(deepcopy(c["armor"])) if c.get("armor") else None
            nc["shield"] = deepcopy(c.get("shield"))
    return raw, normalized
