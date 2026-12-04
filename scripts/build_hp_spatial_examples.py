"""Complete existing four-tool envelopes for current-HP spatial acceptance."""
from copy import deepcopy
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.hp_spatial_schema import schema
from combat_lab.hp_spatial_fixtures import plan,scene,wall_case,flying_scene


def open_blocked_plan():
    p=plan();p['cases'].append(dict(label='blocked',changes=wall_case(p)));return p


def flight_plan():
    p=plan();p['base']=flying_scene();p['seed']=42
    for st in p['base']['encounter']['strategies']:
        actor=st['actor'];body=st['body'];st.clear();st.update(kind='hold',actor=actor,body=body)
    return p


def resume_plan():
    p=plan(32);p['max_rounds']=1;p['trace_trials']=0;return p


def exports():
    def encode(value):return json.dumps(value,sort_keys=True,indent=2)+'\n'
    out={'schemas/hp-spatial-v1-'+section+'.schema.json':encode(schema(section)) for section in ('scene','plan','query')}
    rows=[('prepare','hp.spatial.prepare',dict(plan=open_blocked_plan())),
        ('path','hp.spatial.query',dict(scene=scene(),query=dict(kind='path',body='mech',destination=[3,1,0],mode='walk'))),
        ('open_blocked','hp.spatial.job.submit',dict(plan=open_blocked_plan())),
        ('powered_flight','hp.spatial.job.submit',dict(plan=flight_plan()))]
    for i,(name,action,payload) in enumerate(rows):
        out['examples/hp-spatial-4.2/'+name+'.json']=encode(dict(experiment_id=f'ac000000-0000-4000-8000-{i+1:012d}',
            experiment_type='hp_d20_duel_v1',seed=0,trials=1,
            configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action=action,payload=payload))))
    return out


if __name__=='__main__':
    for name,text in exports().items():
        p=ROOT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding='utf-8')
