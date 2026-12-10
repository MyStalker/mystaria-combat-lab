"""Complete stable outer requests for source-qualified environmental incidents."""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.hp_environment_schema import schema
from combat_lab.hp_environment_fixtures import scene,plan

def controls():return dict(collapse=plan(),fall=plan(kind='fall'))

def exports():
    encode=lambda value:json.dumps(value,sort_keys=True,indent=2)+'\n'
    out={'schemas/hp-environment-v1-'+section+'.schema.json':encode(schema(section)) for section in ('scene','plan','query')}
    rows=[('prepare','hp.environment.prepare',dict(plan=plan())),
        ('fall_preview','hp.environment.query',dict(scene=scene(),query=dict(kind='fall',distance_feet=510,deep_water=True))),
        ('collapse_preview','hp.environment.query',dict(scene=scene(),query=dict(kind='hazard',hazard='ceiling'))),
        ('burial_preview','hp.environment.query',dict(scene=scene(),query=dict(kind='burial',body='pilot')))]
    rows += [(name+'_control','hp.environment.job.submit',dict(plan=p)) for name,p in controls().items()]
    for i,(name,action,payload) in enumerate(rows):
        out['examples/hp-environment-4.2/'+name+'.json']=encode(dict(experiment_id=f'b7000000-0000-4000-8000-{i+1:012d}',experiment_type='hp_d20_duel_v1',seed=0,trials=1,
            configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action=action,payload=payload))))
    return out

if __name__=='__main__':
    for name,text in exports().items():
        p=ROOT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding='utf-8')
