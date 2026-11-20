"""Curated schema-2 diagnostic fixtures, not approved/equal-budget character builds."""
from copy import deepcopy
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
from magic_fixtures import spec as magic_spec
from combat_lab.elemental_schema import POLICIES, MEDIA, TACTICS
from combat_lab.elemental_status import ELEMENTS


def policies():
    return {**{k: v[0] for k, v in POLICIES.items()},
            "hex": {"policy": "declared_drain_test", "onset": "above_sr_test", "personal_drain": 1,
                    "intense_personal_drain": 2, "leywell_drain_each": 1, "intense_leywell_drain_each": 2,
                    "dry_injury_stages": 1, "dry_every_turns": 2,
                    "drain_order": "personal_then_all_leywells_then_dry_injury_test"},
            "acid": {"policy": "fraction_of_intact_ar_test", "ar_fraction_at_one": .15,
                     "ar_fraction_at_four": .30, "recovery": "restore_on_expiry_test"}}


def effect(element, slots=2, mode="mixed"):
    return {"id": "elemental_edge", "element": element, "slots": slots, "mode": mode,
            "fixture_mp_cost": 1, "leywell_mp": 20, "leywell_tier": max(2, slots),
            "medium_kind": MEDIA[element], "medium_units": 30}


def extend(s):
    s = deepcopy(s)
    s["schema_version"] = 2
    for m in s["matchups"]:
        m["starting_distance"] = 5
        m["elemental_policies"] = policies()
        for c in m["combatants"]:
            c["magic_defense"]["fixture_element_resistance"] = dict.fromkeys(ELEMENTS, 1)
            c["elemental"] = {"personal_mp": 0 if c.get("caster") else 20, "wake_tactic": "water_only",
                              "cleanse": False, "strategy": "adaptive", "lightning_mode": "at_four", "sharpness_slots": 0}
            c["weapon"]["fixture_slot_capacity"] = 6
    return s


def base(trials=200):
    s = extend(magic_spec(trials, "wakecraft"))
    for c in s["matchups"][0]["combatants"]:
        c["armor"] = {"class": "light", "quality": 2, "material": "boughsteel"}
    return s


def arm(m, element, slots=2):
    m["combatants"][1]["weapon"]["enchantments"] = [effect(element, slots)]
    m["assumptions"].update(activation="start_turn_when_expired_test", fire_tick="end_target_turn_test")


def smoke():
    s = base()
    s["experiment_type"] = "spellcasting_resource_study_v1"
    template = s["matchups"][0]
    s["matchups"] = []
    for name in ("wake_unenchanted", "wake_sharpness", "wake_ice_weapon", "freeze_shatter",
                 "cleanse_defense", "lightning_discharge", "air_multi_element", "pyro_fire_control"):
        m = deepcopy(template)
        m["name"] = name
        c, w = m["combatants"]
        if name == "wake_sharpness":
            w["elemental"]["sharpness_slots"] = 2
        elif name == "wake_ice_weapon":
            arm(m, "ice")
        elif name == "freeze_shatter":
            c["elemental"]["wake_tactic"] = "shatter"
            # Same finite caster framework, stronger legal physical backup.
            c["attributes"]["str"] = 40
            w["attributes"].update(str=20, dex=40)
        elif name == "cleanse_defense":
            arm(m, "fire")
            c["elemental"]["cleanse"] = True
        elif name == "lightning_discharge":
            arm(m, "lightning")
            w["elemental"]["lightning_mode"] = "at_one"
        elif name == "air_multi_element":
            arm(m, "air")
            w["strategy"] = "dual"
            w["offhand"] = deepcopy(w["weapon"])
            w["offhand"]["enchantments"] = [effect("fire")]
        elif name == "pyro_fire_control":
            c["caster"]["discipline"] = "pyromancy"
            c["caster"]["implements"][0]["medium"] = "flame"
            arm(m, "fire")
        s["matchups"].append(m)
    return s


def matchups_for(tactic):
    s = base()
    s["experiment_type"] = "elemental_coefficient_study_v1"
    template = s["matchups"][0]
    s["matchups"] = []
    for opponent in ("none", "sharpness", *ELEMENTS):
        m = deepcopy(template)
        m["name"] = tactic + "_vs_" + opponent
        m["combatants"][0]["elemental"]["wake_tactic"] = tactic
        if opponent == "sharpness":
            m["combatants"][1]["elemental"]["sharpness_slots"] = 2
        elif opponent != "none":
            arm(m, opponent)
        s["matchups"].append(m)
    return s


def coefficients():
    s = base()
    s["experiment_type"] = "elemental_coefficient_study_v1"
    template = s["matchups"][0]
    s["matchups"] = []
    for discipline in ("wakecraft", "pyromancy"):
        for coefficient in (.6, .7, .8):
            m = deepcopy(template)
            m["name"] = f"{discipline}_{coefficient}"
            m["magic"]["elemental_coefficient"] = coefficient
            c = m["combatants"][0]
            c["caster"]["discipline"] = discipline
            c["caster"]["implements"][0]["medium"] = "flame" if discipline == "pyromancy" else "liquid_water"
            m["combatants"][1]["elemental"]["sharpness_slots"] = 2
            s["matchups"].append(m)
    return s


def defenses():
    s = base()
    s["experiment_type"] = "spellcasting_resource_study_v1"
    template = s["matchups"][0]
    s["matchups"] = []
    for material in ("boughsteel", "glassweave", "nullporcelain", "hearthiron"):
        for clean in (False, True):
            m = deepcopy(template)
            m["name"] = material + ("_cleanse" if clean else "_control")
            if clean:
                m["control"] = material + "_control"
            c, w = m["combatants"]
            c["elemental"].update(cleanse=clean, wake_tactic="ice_only")
            w["armor"] = {"class": "light", "quality": 5, "material": material}
            if material == "hearthiron":
                w["armor"].update(fixture_str_requirement=20, fixture_speed_multiplier=.8, fixture_mr=0)
            arm(m, "fire")
            s["matchups"].append(m)
    for strategy in ("defensive", "heavy", "mobile"):
        m = deepcopy(template)
        m["name"] = "shield_" + strategy
        m["combatants"][1]["strategy"] = strategy
        m["combatants"][1]["shield"] = {"class": "medium", "quality": 2, "material": "glassweave"}
        m["combatants"][0]["elemental"]["wake_tactic"] = "shatter"
        s["matchups"].append(m)
    for resistance in (2, 4):
        m = deepcopy(template)
        m["name"] = "resistance_" + str(resistance)
        m["combatants"][1]["magic_defense"]["fixture_element_resistance"] = dict.fromkeys(ELEMENTS, resistance)
        s["matchups"].append(m)
    return s


def tactics():
    s=base(); s["experiment_type"]="spellcasting_resource_study_v1"
    template=s["matchups"][0]; s["matchups"]=[]
    for tactic in ("water_only","water_to_freeze","shatter","mixed"):
        for strategy in ("baseline","adaptive"):
            m=deepcopy(template); m["name"]=tactic+"_"+strategy
            m["combatants"][0]["elemental"].update(wake_tactic=tactic,strategy=strategy,cleanse=True)
            arm(m,"fire")
            if strategy=="adaptive": m["control"]=tactic+"_baseline"
            s["matchups"].append(m)
    for mode in ("build","at_one","at_four"):
        m=deepcopy(template); m["name"]="lightning_"+mode; arm(m,"lightning")
        m["combatants"][1]["elemental"]["lightning_mode"]=mode
        if mode!="build": m["control"]="lightning_build"
        s["matchups"].append(m)
    return s


def main():
    from build_magic_examples import progression_matrix
    examples = {"elemental-smoke.json": smoke(), "elemental-coefficients.json": coefficients(),
                "elemental-defense.json": defenses(), "elemental-progression.json": extend(progression_matrix()),
                "elemental-tactics.json": tactics()}
    pyro=matchups_for("water_only")
    for m in pyro["matchups"]:
        m["name"]=m["name"].replace("water_only", "pyromancy")
        m["combatants"][0]["caster"]["discipline"]="pyromancy"
        m["combatants"][0]["caster"]["implements"][0]["medium"]="flame"
    examples["elemental-pyromancer.json"]=pyro
    for tactic in TACTICS:
        examples["elemental-" + tactic.replace("_", "-") + ".json"] = matchups_for(tactic)
    from combat_lab.elemental_schema import validate
    for name, spec in examples.items():
        validate(spec)
        (ROOT / "examples" / name).write_text(json.dumps(spec, indent=2)+"\n", encoding="utf-8")
    print(f"Wrote {len(examples)} validated schema-2 examples")


if __name__ == "__main__":
    main()
