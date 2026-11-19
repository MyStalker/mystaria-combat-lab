"""Rebuild reviewable diagnostic input files; does not submit/manage experiments.

All character sheets and medium-unit capacities are explicitly experimental.
These files never assert equal legal racial/SP/equipment development.
"""
from copy import deepcopy
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(ROOT),str(ROOT/"tests")]
from combat_lab.magic_schema import validate
from magic_fixtures import spec, scenarios, coefficient_study, implement
from duel_fixtures import effect


def progression_matrix():
    s=spec(200)
    s["experiment_type"]="spellcasting_resource_study_v1"
    base=s["matchups"][0]
    s["matchups"]=[]
    for level,quality in ((1,1),(25,2),(50,4),(100,5)):
        for material,discipline in ((None,"pyromancy"),("boughsteel","wakecraft"),
                                    ("glassweave","pyromancy"),("nullporcelain","wakecraft")):
            m=deepcopy(base)
            m["name"]=f"fixture_L{level}_Q{quality}_{discipline}_{material or 'MR0_unarmored'}"
            for index,c in enumerate(m["combatants"]):
                c["level"]=level
                points=2*(level-1)
                allocation=dict.fromkeys(("str","dex","end","int","spd"),0)
                allocation["int" if index==0 else "str"]=points//2
                allocation["end"]=points-points//2
                c.pop("attributes")
                c["progression"]={"starting_base":dict.fromkeys(allocation,20),"allocated":allocation,
                    "racial_multipliers":dict.fromkeys(allocation,1),"equipment_bonus":dict.fromkeys(allocation,0)}
                c["build_label"]="Illustrative equal-point sheets; race/SP/wealth parity UNVERIFIED"
                c["weapon"]["quality"]=quality
            caster=m["combatants"][0]
            caster["armor"]={"class":"light","quality":quality,"material":"boughsteel"}
            c=caster["caster"]
            c["discipline"]=discipline
            c["implements"]=[implement(quality,discipline,units=100)]
            c["natural_end"]=20+(2*(level-1)-2*(level-1)//2)+level//5
            c["initial_mp"]=c["natural_end"]
            warrior=m["combatants"][1]
            if material:
                warrior["armor"]={"class":"heavy","quality":quality,"material":material}
            warrior["weapon"]["fixture_slot_capacity"]=quality
            warrior["weapon"]["enchantments"]=[effect("berserker",mode="mixed",slots=quality)]
            m["assumptions"]["activation"]="start_turn_when_expired_test"
            s["matchups"].append(m)
    return s


def main():
    samples={"mage-pyromancer.json":spec(2000),"mage-wakecrafter.json":spec(2000,"wakecraft"),
             "mage-symmetric.json":spec(2000,symmetric=True),"mage-coefficients.json":coefficient_study(2000),
             "mage-scenarios.json":scenarios(200),"mage-progression-and-defense.json":progression_matrix()}
    for name,sheet in samples.items():
        validate(sheet)
        (ROOT/"examples"/name).write_text(json.dumps(sheet,indent=2)+"\n",encoding="utf-8")
    print("Validated and rebuilt "+str(len(samples))+" diagnostic configuration files.")


if __name__=="__main__":main()
