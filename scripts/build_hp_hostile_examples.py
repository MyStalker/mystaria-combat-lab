"""Contested projector contracts and eight complete research requests."""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.hp_hostile_schema import schema
from combat_lab.hp_hostile_fixtures import scene,plan


def resistance_plan():
    p=plan(8);p['cases']=p['cases'][:1];p['max_rounds']=1;return p


def exports():
    def encode(v):return json.dumps(v,sort_keys=True,indent=2)+'\n'
    out={'schemas/hp-hostile-v1-'+s+'.schema.json':encode(schema(s)) for s in ('scene','plan','query')}
    rows=[('status_prepare','hp.hostile.prepare',dict(plan=plan())),('weapon_prepare','hp.hostile.prepare',dict(plan=plan(status=False))),
        ('field_preview','hp.hostile.query',dict(scene=scene(),query=dict(kind='field',barrier='ward'))),
        ('hostile_save_preview','hp.hostile.query',dict(scene=scene(),query=dict(kind='hostile_check',barrier='ward',target='foe',reflex_rolls=[1,20]))),
        ('status_cover_preview','hp.hostile.query',dict(scene=scene(),query=dict(kind='status_cover',source='fire',target='foe2'))),
        ('status_control','hp.hostile.job.submit',dict(plan=plan())),('weapon_control','hp.hostile.job.submit',dict(plan=plan(status=False))),
        ('resistance_control','hp.hostile.job.submit',dict(plan=resistance_plan()))]
    for i,(name,action,payload) in enumerate(rows):
        out['examples/hp-hostile-4.2/'+name+'.json']=encode(dict(experiment_id=f'b3000000-0000-4000-8000-{i+1:012d}',experiment_type='hp_d20_duel_v1',seed=0,trials=1,
            configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action=action,payload=payload))))
    return out


if __name__=='__main__':
    for name,text in exports().items():
        p=ROOT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding='utf-8')
