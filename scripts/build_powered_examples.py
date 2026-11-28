"""Export only the new powered milestone contracts and small review fixtures."""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.powered_schema import schema
from combat_lab.powered_fixtures import script,comparison_plan


def exports():
    values={f'schemas/powered-v1-{s}.schema.json':schema(s) for s in ('scene','script','plan')}
    for i,(name,action,payload) in enumerate((('contact_trace','powered.resolve',script()),
        ('qi_prototype_screen','powered.job.submit',dict(plan=comparison_plan()))),1):
        values[f'examples/powered-4.1-m3/{name}.json']=dict(experiment_id=f'00000000-0000-4000-8300-{i:012d}',
            experiment_type='hp_d20_duel_v1',seed=0,trials=1,
            configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action=action,payload=payload)))
    return {name:json.dumps(value,indent=2)+'\n' for name,value in values.items()}


if __name__=='__main__':
    for name,text in exports().items():
        p=ROOT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding='utf-8')
