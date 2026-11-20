"""Reproducible controlled targeting fixtures; no claim of SP/wealth parity."""
from copy import deepcopy
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT),str(ROOT/"tests")]
from scripts.build_elemental_examples import extend
from magic_fixtures import spec as magic_spec, implement


def location(kind="armor_gap", **changes):
    return {"id":kind,"kind":kind,"visible":True,"accessible":True,
        "min_distance":1,"max_distance":5,"trajectories":["physical","fire","water","ice_stab"],
        "fixture_ar":0 if kind=="exposed" else 25,"fixture_armor_mr":0,**changes}


def policy(mr="coverage_localized_test"):
    return {"version":1,"accuracy":"add_categories_once","ar":"declared_location_test","mr":mr,
        "status_mr":"whole_body_after_contact_test","evaluation":"expected_injury_then_status_test",
        "knowledge":"public_effective_sheet_test"}


def base(level=25,quality=2,material="nullporcelain",discipline="pyromancy",tactic="water_only"):
    s = extend(magic_spec(10000,discipline))
    s["trace_trials"] = 1
    m = s["matchups"][0]
    m["targeting"] = policy()
    m["max_rounds"] = 100
    for i,c in enumerate(m["combatants"]):
        c["level"] = level
        points = 2*(level-1)
        allocated = dict.fromkeys(("str","dex","end","int","spd"),0)
        allocated["int" if i==0 else "str"] = points//2
        allocated["end"] = points-points//2
        c.pop("attributes")
        c["progression"] = {"starting_base":dict.fromkeys(allocated,20),"allocated":allocated,
            "racial_multipliers":dict.fromkeys(allocated,1),"equipment_bonus":dict.fromkeys(allocated,0)}
        c["build_label"] = "Equal allocated points; illustrative race; SP/wealth parity UNVERIFIED"
        c["weapon"].update(quality=quality,enchantments=[])
        c["elemental"]["strategy"] = "baseline"
        c["targeting"] = {"strategy":"ordinary","spell_delivery":"focused","locations":[]}
    caster,soldier = m["combatants"]
    caster["armor"] = {"class":"light","quality":quality,"material":"boughsteel"}
    soldier["armor"] = {"class":"heavy","quality":quality,"material":material}
    caster["targeting"]["locations"] = [location("exposed"),location("head_gap")]
    soldier["targeting"]["locations"] = [location(),location("head_gap")]
    end = 20+points-points//2+level//5
    cs = caster["caster"]
    cs.update(natural_end=end,initial_mp=end,implements=[implement(quality,discipline,units=end)],
        loose_medium_units=max(0,end-min(end,[0,6,20,60,180,540][quality])),
        defensive_response="none",fallback="wait",mp_reserve=0)
    caster["elemental"]["wake_tactic"] = tactic
    return s


def primary():
    s = base()
    template = s["matchups"][0]
    s["matchups"] = []
    for name in ("ordinary", "precision_policy_A", "precision_policy_B", "precision_no_opening"):
        m = deepcopy(template)
        m["name"] = name
        if name != "ordinary":
            m["control"] = "ordinary"
            m["combatants"][0]["targeting"]["strategy"] = "precision"
        if name == "precision_policy_B":
            m["targeting"]["mr"] = "whole_body_test"
        if name == "precision_no_opening":
            m["combatants"][1]["targeting"]["locations"] = []
        s["matchups"].append(m)
    return s


def secondary():
    s = base()
    s["experiment_type"] = "spellcasting_resource_study_v1"
    s["matchups"] = []
    for material in ("nullporcelain","glassweave","boughsteel"):
        for discipline,tactic in (("pyromancy","water_only"),("wakecraft","water_only")):
            template = base(material=material,discipline=discipline,tactic=tactic)["matchups"][0]
            for precise in (False,True):
                m = deepcopy(template)
                prefix = material+"_"+discipline
                m["name"] = prefix+("_both_precision" if precise else "_ordinary")
                if precise:
                    m["control"] = prefix+"_ordinary"
                    for c in m["combatants"]:
                        c["targeting"]["strategy"] = "precision"
                s["matchups"].append(m)
    return s


def progression():
    s = base()
    s["experiment_type"] = "spellcasting_resource_study_v1"
    s["matchups"] = []
    for level,quality in ((50,4),(100,5)):
        for discipline,tactic in (("pyromancy","water_only"),("wakecraft","ice_only")):
            for precise in (False,True):
                m = base(level,quality,discipline=discipline,tactic=tactic)["matchups"][0]
                prefix = f"L{level}_Q{quality}_{discipline}"
                m["name"] = prefix+("_precision" if precise else "_ordinary")
                if precise:
                    m["control"] = prefix+"_ordinary"
                    for c in m["combatants"]:
                        c["targeting"]["strategy"] = "precision"
                s["matchups"].append(m)
    return s


if __name__ == "__main__":
    from combat_lab.magic_schema import validate
    for name,build in (("precision-pyromancer-nullporcelain.json",primary),
                       ("precision-materials-and-wakecraft.json",secondary),
                       ("precision-progression.json",progression)):
        value = build()
        validate(value)
        (ROOT/"examples"/name).write_text(json.dumps(value,indent=2)+"\n",encoding="utf-8")
        print(name+": validated")
