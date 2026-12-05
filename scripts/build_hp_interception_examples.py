"""Typed status/hybrid and physical-burst contracts with complete requests."""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.hp_interception_schema import schema
from combat_lab.hp_interception_fixtures import scene,area_scene_control,plan


def exports():
    def encode(v):return json.dumps(v,sort_keys=True,indent=2)+'\n'
    out={'schemas/hp-interception-v1-'+s+'.schema.json':encode(schema(s)) for s in ('scene','plan','query')}
    rows=[('status_prepare','hp.interception.prepare',dict(plan=plan())),('area_prepare','hp.interception.prepare',dict(plan=plan(area=True))),
        ('packet_preview','hp.interception.query',dict(scene=scene(),query=dict(kind='packet',source='fire'))),
        ('status_cover_preview','hp.interception.query',dict(scene=scene(),query=dict(kind='status_cover',source='fire',target='foe2'))),
        ('area_preview','hp.interception.query',dict(scene=area_scene_control(),query=dict(kind='area',grenade='blast',center=[4,5,0]))),
        ('status_control','hp.interception.job.submit',dict(plan=plan())),('area_control','hp.interception.job.submit',dict(plan=plan(area=True)))]
    for i,(name,action,payload) in enumerate(rows):
        out['examples/hp-interception-4.2/'+name+'.json']=encode(dict(experiment_id=f'b1000000-0000-4000-8000-{i+1:012d}',experiment_type='hp_d20_duel_v1',seed=0,trials=1,
            configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action=action,payload=payload))))
    return out


if __name__=='__main__':
    for name,text in exports().items():
        p=ROOT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding='utf-8')
