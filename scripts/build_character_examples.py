"""Export the M2 numerical schemas/examples; no historical exports are rewritten."""
from pathlib import Path
from copy import deepcopy
import json
import sys

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.character_schema import schema
from combat_lab.character_fixtures import build,enhancement,action,actions_payload


def examples():
    skill=build(level=1);skill['build']['allocated']['skill']=2
    hybrid=build(level=25);hybrid['build']['enhancements']=[enhancement('dermal_interface',end=20),enhancement('end_item','enchantment',end=20)]
    sequence=actions_payload([action('quick_miss',roll=1),action('blocked_second_attack',effect='physical_control'),
                              action('full_control',turn=1,actions=2,effect='physical_control',roll=20,confirmation=20)])
    return dict(serpentari_skill=('character.construct',skill),hybrid_end_routes=('character.construct',hybrid),
                commitment_checks=('actions.evaluate',sequence))


def exports():
    result={f'schemas/character-v1-{section}.schema.json':schema(section) for section in ('construct','actions')}
    for i,(name,(action_name,payload)) in enumerate(examples().items(),1):
        result[f'examples/character-4.1-m2/{name}.json']=dict(experiment_id=f'00000000-0000-4000-8200-{i:012d}',
            experiment_type='hp_d20_duel_v1',seed=0,trials=1,
            configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action=action_name,payload=deepcopy(payload))))
    return {name:json.dumps(value,indent=2)+'\n' for name,value in result.items()}


if __name__=='__main__':
    for name,text in exports().items():
        path=ROOT/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text,encoding='utf-8')
