"""Projected fields and programmable cover contracts with complete requests."""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.hp_projection_schema import schema
from combat_lab.hp_projection_fixtures import scene,plan


def exports():
    def encode(v):return json.dumps(v,sort_keys=True,indent=2)+'\n'
    out={'schemas/hp-projection-v1-'+s+'.schema.json':encode(schema(s)) for s in ('scene','plan','query')}
    rows=[('prepare','hp.projection.prepare',dict(plan=plan())),('preview','hp.projection.query',dict(scene=scene(),query=dict(kind='field',barrier='ward'))),
        ('cover_preview','hp.projection.query',dict(scene=scene(),query=dict(kind='cover',body='foe',weapon='foe_attack',target='foe2'))),
        ('projection_preview','hp.projection.query',dict(scene=scene(),query=dict(kind='projection',barrier='ward',target='foe2'))),
        ('paid_control','hp.projection.job.submit',dict(plan=plan()))]
    for i,(name,action,payload) in enumerate(rows):
        out['examples/hp-projection-4.2/'+name+'.json']=encode(dict(experiment_id=f'b0000000-0000-4000-8000-{i+1:012d}',experiment_type='hp_d20_duel_v1',seed=0,trials=1,
            configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action=action,payload=payload))))
    return out


if __name__=='__main__':
    for name,text in exports().items():
        p=ROOT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding='utf-8')
