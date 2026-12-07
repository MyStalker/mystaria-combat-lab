"""Complete existing MCP envelopes for explicit combined-defense experiments."""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.hp_defense_schema import schema
from combat_lab.hp_defense_fixtures import scene,plan

def controls():
    return dict(amplified_burst=plan(output='amplifier'),launcher=plan(kind='launcher'),
        dual_hybrid=plan(kind='hybrid',output='dual_field'),direct_weapon=plan(kind='weapon'))

def exports():
    encode=lambda value:json.dumps(value,sort_keys=True,indent=2)+'\n'
    out={'schemas/hp-defense-v1-'+section+'.schema.json':encode(schema(section)) for section in ('scene','plan','query')}
    rows=[('prepare','hp.defense.prepare',dict(plan=plan())),
        ('area_preview','hp.defense.query',dict(scene=scene(),query=dict(kind='area',grenade='blast',center=[2,5,0]))),
        ('field_preview','hp.defense.query',dict(scene=scene(output='economizer'),query=dict(kind='field',barrier='ward'))),
        ('launcher_preview','hp.defense.query',dict(scene=scene(kind='launcher'),query=dict(kind='launcher',launcher='launcher',slot=0,center=[2,5,0])))]
    rows += [(name+'_control','hp.defense.job.submit',dict(plan=p)) for name,p in controls().items()]
    for i,(name,action,payload) in enumerate(rows):
        out['examples/hp-defense-4.2/'+name+'.json']=encode(dict(experiment_id=f'b6000000-0000-4000-8000-{i+1:012d}',experiment_type='hp_d20_duel_v1',seed=0,trials=1,
            configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action=action,payload=payload))))
    return out

if __name__=='__main__':
    for name,text in exports().items():
        p=ROOT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding='utf-8')
