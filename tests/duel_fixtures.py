from copy import deepcopy


def fighter(name="Warrior", weapon="arming_sword", style="aggressive"):
    return {"name": name, "level": 10, "attributes": {"str": 40, "dex": 30, "end": 32, "int": 18, "spd": 30},
            "hero": True, "weapon": {"id": weapon, "material": "boughsteel", "quality": 2, "fixture_slot_capacity": 2},
            "movement_tiles": 5, "strategy": style}


def spec(trials=100):
    return {"experiment_type": "warrior_duel_v1", "schema_version": 1, "seed": 42, "trials": trials,
            "trace_trials": 0, "matchups": [{"name": "symmetric_swords", "combatants": [fighter("A"), fighter("B")],
                "starting_distance": 5, "max_rounds": 100, "swap_sides": True,
                "assumptions": {"form_injury": "base_impact_test", "movement_action_cost": 0,
                                "initiative_refresh": "fixed_initial"}}]}


def effect(name="berserker", mode="full", slots=2):
    value = {"id": name, "mode": mode, "slots": slots, "fixture_mp_cost": 3, "leywell_mp": 20, "leywell_tier": 2}
    if name == "burning_edge":
        value["fuel_available"] = True
    return value


def variants():
    s = spec(200)
    base = s["matchups"][0]
    base["name"] = "enchanted_sword_vs_shield"
    base["assumptions"]["technique_cutoffs"] = [.2, .8, 1.25, 2.5, 5]
    base["assumptions"]["activation"] = "start_turn_when_expired_test"
    base["assumptions"]["fire_tick"] = "end_target_turn_test"
    a, b = base["combatants"]
    a["weapon"]["enchantments"] = [effect()]
    b["shield"] = {"class": "medium", "material": "boughsteel", "quality": 2}
    b["strategy"] = "balanced"
    heavy = deepcopy(base)
    heavy["name"] = "sword_vs_heavy"
    heavy["combatants"][1] = fighter("Heavy", "maul", "heavy")
    reach = deepcopy(base)
    reach["name"] = "sword_vs_reach"
    reach["combatants"][1] = fighter("Reach", "greatsword", "reach")
    dual = deepcopy(base)
    dual["name"] = "dual_vs_shield"
    dual["combatants"][0]["strategy"] = "dual"
    dual["combatants"][0]["offhand"] = {"id": "dagger", "material": "boughsteel", "quality": 2}
    dual["combatants"][0]["weapon"]["enchantments"] = [effect("mantis_blade")]
    fire = deepcopy(base)
    fire["name"] = "fire_vs_sword"
    fire["combatants"][0]["weapon"]["enchantments"] = [effect("burning_edge", slots=1)]
    fire["combatants"][1].pop("shield")
    armor = deepcopy(base)
    armor["name"] = "armored_generalists"
    for c in armor["combatants"]:
        c["armor"] = {"class": "light", "material": "boughsteel", "quality": 1,
                      "fixture_speed_multiplier": .9, "fixture_str_requirement": 15}
    mobile = deepcopy(base)
    mobile["name"] = "mobile_vs_defensive"
    mobile["combatants"][0]["strategy"] = "mobile"
    mobile["combatants"][1]["strategy"] = "defensive"
    s["matchups"] = [base, heavy, reach, dual, fire, armor, mobile]
    return s
