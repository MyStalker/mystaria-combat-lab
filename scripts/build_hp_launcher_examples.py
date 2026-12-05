"""Synchronized strict contracts and complete four-tool requests."""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.hp_launcher_schema import schema
from combat_lab.hp_launcher_fixtures import scene,cover_plan


def exports():
    def encode(value):return json.dumps(value,sort_keys=True,indent=2)+'\n'
    out={'schemas/hp-launcher-v1-'+s+'.schema.json':encode(schema(s)) for s in ('scene','plan','query')}
    rows=[('prepare','hp.launcher.prepare',dict(plan=cover_plan())),
        ('ready_preview','hp.launcher.query',dict(scene=scene('repeating'),query=dict(launcher='launcher',slot=0,center=[6,4,0]))),
        ('ready_stonewall','hp.launcher.job.submit',dict(plan=cover_plan()))]
    for i,(name,action,payload) in enumerate(rows):
        out['examples/hp-launcher-4.2/'+name+'.json']=encode(dict(experiment_id=f'ae000000-0000-4000-8000-{i+1:012d}',
            experiment_type='hp_d20_duel_v1',seed=0,trials=1,
            configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action=action,payload=payload))))
    return out


if __name__=='__main__':
    for name,text in exports().items():
        p=ROOT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding='utf-8')
