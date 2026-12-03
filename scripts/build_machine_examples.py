"""Synchronized numerical machine recipes, nested requests and contract."""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.machine_construction import schema,example


def exports():
    result={'schemas/machine-construction-v1.schema.json':schema()}
    for i,name in enumerate(('boughsteel_frame','adamantite_structure','mastercraft_frame'),1):
        payload=example()
        if name=='adamantite_structure':payload['components'][0]['material']='Adamantite'
        if name=='mastercraft_frame':
            payload['components'][1]['quality']=6
            payload['mastercraft']=dict(orbcraft=5,anvilcant=5)
        result['examples/machine-4.1-m4/'+name+'.json']=dict(
            experiment_id=f'00000000-0000-4000-8500-{i:012d}',experiment_type='hp_d20_duel_v1',seed=0,trials=1,
            configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action='machine.evaluate',payload=payload)))
    return {name:json.dumps(data,indent=2)+'\n' for name,data in result.items()}


if __name__=='__main__':
    for name,data in exports().items():
        p=ROOT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(data,encoding='utf-8')
