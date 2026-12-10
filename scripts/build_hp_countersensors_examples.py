"""Complete stable outer requests for countersensor concealment controls."""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.hp_countersensors_schema import schema,PRESETS
from combat_lab.hp_countersensors_fixtures import scene,plan

def controls():return {name:plan(name=name) for name in PRESETS}

def exports():
    encode=lambda value:json.dumps(value,sort_keys=True,indent=2)+'\n'
    out={'schemas/hp-countersensors-v1-'+section+'.schema.json':encode(schema(section)) for section in ('scene','plan','query','template','observation')}
    rows=[('prepare','hp.countersensors.prepare',dict(plan=plan())),
        ('observation_preview','hp.countersensors.query',dict(scene=scene(),query=dict(kind='observation',actor='foe2'))),
        ('decision_preview','hp.countersensors.query',dict(scene=scene(),query=dict(kind='decision',actor='foe2',phase='movement'))),
        ('template','hp.countersensors.templates',dict(name='echo_concealed'))]
    rows += [(name+'_control','hp.countersensors.job.submit',dict(plan=p)) for name,p in controls().items()]
    for i,(name,action,payload) in enumerate(rows):
        out['examples/hp-countersensors-4.3/'+name+'.json']=encode(dict(experiment_id=f'bd000000-0000-4000-8000-{i+1:012d}',experiment_type='hp_d20_duel_v1',seed=0,trials=1,
            configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action=action,payload=payload))))
    return out

if __name__=='__main__':
    for name,text in exports().items():
        p=ROOT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding='utf-8')
