"""Small high-level requests; expanded studies are compiled, not hand copied."""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.technology_research import schema,example_case,example_study


def exports():
    result={f'schemas/technology-research-v1-{section}.schema.json':schema(section) for section in ('case','matrix')}
    for i,(name,action,payload) in enumerate((('qualified_case','technology.construct',example_case()),
        ('vibro_matrix','technology.matrix',example_study())),1):
        result[f'examples/technology-4.1-m3b/{name}.json']=dict(experiment_id=f'00000000-0000-4000-8400-{i:012d}',
            experiment_type='hp_d20_duel_v1',seed=0,trials=1,configuration=dict(schema_version=4,ruleset='research-1',
            request=dict(api_version=1,action=action,payload=payload)))
    return {name:json.dumps(value,indent=2)+'\n' for name,value in result.items()}


if __name__=='__main__':
    for name,text in exports().items():
        p=ROOT/name;p.parent.mkdir(exist_ok=True,parents=True);p.write_text(text,encoding='utf-8')
