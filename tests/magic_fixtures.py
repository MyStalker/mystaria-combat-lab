"""Declared diagnostic sheets, NOT verified equal-development builds or canon."""
from copy import deepcopy

from duel_fixtures import fighter, spec as warrior_spec, effect
from combat_lab.spellcasting import TUNINGS
from combat_lab.magic_schema import POLICIES


def policies(coefficient=.7):
    return {**{k: values[0] for k, values in POLICIES.items()}, "base_accuracy": "average",
            "attribute_power_multiplier": 1, "elemental_coefficient": coefficient,
            "typed_sr": {"policy": "end_plus_mr_squared_test", "mr_weight": .65}}


def implement(quality=2, discipline="pyromancy", units=20):
    ladder = [0, 6, 20, 60, 180, 540]
    return {"quality": quality, "tuning": dict.fromkeys(TUNINGS, 0),
            "medium": "flame" if discipline == "pyromancy" else "liquid_water", "medium_units": min(units, ladder[quality]),
            "fixture_medium_capacity": ladder[quality], "fixture_capacity_by_level": ladder}


def magic_fighter(name="Mage", discipline="pyromancy", strategy="aggressive"):
    c = warrior("Backup carrier")
    c["name"] = name
    c["attributes"].update(str=20, int=40)
    c["caster"] = {"discipline": discipline, "qualification": "effective_sheet_fixture",
        "source_profile": "ordinary_mana_generating_fixture", "natural_end": 32, "equipment_soul_strain": 0,
        "initial_mp": 28, "implements": [implement(discipline=discipline)], "loose_medium_units": 8,
        "spell_reach_tiles": 5, "strategy": strategy, "defensive_response": "ward", "fallback": "weapon", "mp_reserve": 4,
        "training": {"status": "effective_sheet_fixture", "sp_invested": 0}}
    return c


def warrior(name="Warrior"):
    c = fighter(name)
    c["build_label"] = "Declared level-10 diagnostic effective sheet; SP/wealth parity unverified"
    c["magic_defense"] = {"fixture_extra_mr": 0, "fixture_element_resistance": {"fire": 1, "water": 1}}
    return c


def spec(trials=100, discipline="pyromancy", symmetric=False):
    s = warrior_spec(trials)
    s["experiment_type"] = "caster_duel_v1" if symmetric else "caster_vs_warrior_v1"
    m = s["matchups"][0]
    m["name"] = "diagnostic_" + discipline
    m["combatants"] = [magic_fighter("Caster A", discipline), magic_fighter("Caster B", discipline) if symmetric else warrior()]
    m["magic"] = policies()
    m["assumptions"]["technique_cutoffs"] = [.2,.8,1.25,2.5,5]
    return s


def coefficient_study(trials=200):
    s = spec(trials)
    s["experiment_type"] = "elemental_coefficient_study_v1"
    base = s["matchups"][0]
    s["matchups"] = []
    for discipline in ("pyromancy", "wakecraft"):
        for coefficient in (.6,.7,.8):
            m = deepcopy(base)
            m["name"] = f"{discipline}_{coefficient:.0%}"
            m["combatants"][0] = magic_fighter(discipline=discipline)
            m["combatants"][1]["weapon"]["enchantments"] = [effect("berserker", mode="mixed", slots=1)]
            m["assumptions"]["activation"] = "start_turn_when_expired_test"
            m["magic"]["elemental_coefficient"] = coefficient
            s["matchups"].append(m)
    return s


def scenarios(trials=200):
    s = spec(trials)
    s["experiment_type"] = "spellcasting_resource_study_v1"
    base = s["matchups"][0]
    s["matchups"] = []
    for strategy in ("aggressive", "defensive", "mobile", "conserving", "status", "anti_warrior", "spellblade", "counter_caster"):
        m = deepcopy(base)
        m["name"] = "strategy_" + strategy
        m["combatants"][0]["caster"]["strategy"] = strategy
        if strategy == "counter_caster":
            m["combatants"][1] = magic_fighter("Opposed Pyromancer")
            m["combatants"][0]["caster"]["defensive_response"] = "seize_compatible"
        s["matchups"].append(m)
    m = deepcopy(base)
    m["name"] = "wake_vs_pyro"
    m["combatants"] = [magic_fighter("Wake", "wakecraft"), magic_fighter("Pyro")]
    s["matchups"].append(m)
    for material in ("glassweave", "nullporcelain"):
        m = deepcopy(base)
        m["name"] = "mage_vs_" + material
        m["combatants"][1]["armor"] = {"class": "heavy", "quality": 2, "material": material}
        m["combatants"][1]["shield"] = {"class": "medium", "quality": 2, "material": material}
        s["matchups"].append(m)
    m = deepcopy(base)
    m["name"] = "fire_spell_and_burning_edge"
    m["combatants"][1]["weapon"]["enchantments"] = [effect("burning_edge", mode="mixed", slots=1)]
    m["assumptions"].update(activation="start_turn_when_expired_test", fire_tick="end_target_turn_test")
    s["matchups"].append(m)
    return s
