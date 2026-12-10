"""Complete stable outer requests for bounded geometric action-plan controls."""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.hp_planning_schema import schema,PRESETS
from combat_lab.hp_planning_fixtures import scene,plan

def controls():return {name:plan(name=name) for name in PRESETS}

def exports():
    encode=lambda value:json.dumps(value,sort_keys=True,indent=2)+'\n'
    out={'schemas/hp-planning-v1-'+section+'.schema.json':encode(schema(section)) for section in ('scene','plan','query','template','observation')}
    rows=[('prepare','hp.planning.prepare',dict(plan=plan())),
        ('observation_preview','hp.planning.query',dict(scene=scene(),query=dict(kind='observation',actor='foe2'))),
        ('decision_preview','hp.planning.query',dict(scene=scene(),query=dict(kind='decision',actor='foe2',phase='movement'))),
        ('template','hp.planning.templates',dict(name='goal'))]
    rows += [(name+'_control','hp.planning.job.submit',dict(plan=p)) for name,p in controls().items()]
    for i,(name,action,payload) in enumerate(rows):
        out['examples/hp-planning-4.3/'+name+'.json']=encode(dict(experiment_id=f'bb000000-0000-4000-8000-{i+1:012d}',experiment_type='hp_d20_duel_v1',seed=0,trials=1,
            configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action=action,payload=payload))))
    return out

if __name__=='__main__':
    for name,text in exports().items():
        p=ROOT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding='utf-8')
