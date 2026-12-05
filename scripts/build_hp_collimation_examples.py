"""Current-HP one-way wall contracts and complete research requests."""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.hp_collimation_schema import schema
from combat_lab.hp_collimation_fixtures import scene,plan


def exports():
    def encode(v):return json.dumps(v,sort_keys=True,indent=2)+'\n'
    out={'schemas/hp-collimation-v1-'+s+'.schema.json':encode(schema(s)) for s in ('scene','plan','query')}
    rows=[('status_prepare','hp.collimation.prepare',dict(plan=plan())),('weapon_prepare','hp.collimation.prepare',dict(plan=plan(status=False))),
        ('wall_preview','hp.collimation.query',dict(scene=scene(),query=dict(kind='wall',barrier='ward'))),
        ('link_preview','hp.collimation.query',dict(scene=scene(),query=dict(kind='projection',barrier='ward',placement='screen'))),
        ('crossing_preview','hp.collimation.query',dict(scene=scene(),query=dict(kind='crossing',body='foe',delivery='condition',source='fire',target='foe2',placement='screen'))),
        ('status_cover_preview','hp.collimation.query',dict(scene=scene(cover=True),query=dict(kind='status_cover',source='fire',target='foe2'))),
        ('status_control','hp.collimation.job.submit',dict(plan=plan())),('weapon_control','hp.collimation.job.submit',dict(plan=plan(status=False)))]
    for i,(name,action,payload) in enumerate(rows):
        out['examples/hp-collimation-4.2/'+name+'.json']=encode(dict(experiment_id=f'b2000000-0000-4000-8000-{i+1:012d}',experiment_type='hp_d20_duel_v1',seed=0,trials=1,
            configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action=action,payload=payload))))
    return out


if __name__=='__main__':
    for name,text in exports().items():
        p=ROOT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding='utf-8')
