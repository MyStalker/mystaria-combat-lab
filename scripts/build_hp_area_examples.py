"""Strict current four-tool requests; all ratings are numerical test inputs."""
from copy import deepcopy
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.hp_area_schema import schema
from combat_lab.hp_area_fixtures import scene,plan,wall


def cover_plan():
    p=plan();p['base']['grenades'][0]['radius_cells']=3
    p['base']['orders'][0]['center']=[4,4,0]
    p['cases'].append(dict(label='stonewall',changes=[dict(op='set',path=['walls'],value=[wall([[5,y,z] for y in range(8) for z in range(3)],hp=1)])]))
    return p


def resume_plan():
    p=plan(32);p['max_rounds']=1;p['trace_trials']=0;return p


def exports():
    def encode(value):return json.dumps(value,sort_keys=True,indent=2)+'\n'
    out={'schemas/hp-area-v1-'+section+'.schema.json':encode(schema(section)) for section in ('scene','plan','query')}
    rows=[('prepare','hp.area.prepare',dict(plan=cover_plan())),
        ('preview','hp.area.query',dict(scene=scene(),query=dict(grenade='blast',center=[6,4,0]))),
        ('open_stonewall','hp.area.job.submit',dict(plan=cover_plan()))]
    for i,(name,action,payload) in enumerate(rows):
        out['examples/hp-area-4.2/'+name+'.json']=encode(dict(experiment_id=f'ad000000-0000-4000-8000-{i+1:012d}',
            experiment_type='hp_d20_duel_v1',seed=0,trials=1,
            configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action=action,payload=payload))))
    return out


if __name__=='__main__':
    for name,text in exports().items():
        p=ROOT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding='utf-8')
