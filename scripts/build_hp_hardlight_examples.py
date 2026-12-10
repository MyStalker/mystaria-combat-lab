"""Reproducible nested contracts and complete existing four-tool envelopes."""
from pathlib import Path
from copy import deepcopy
import json, sys
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.hp_hardlight_schema import schema
from combat_lab.hp_hardlight_fixtures import scene,plan

def controls():
    mixed=plan();mixed['base']['orders'][0]['controls'][0]['selections'][0]['form']='heavy'
    switch=plan();switch['base']['orders'].append(dict(body='pilot',round=2,controls=[dict(rig='loadout',selections=[dict(projector='hl_shield',form=None),dict(projector='hl_weapon',form='greatsword')])]))
    return dict(medium=plan(),mixed=mixed,reconfigure=switch)

def exports():
    encode=lambda v:json.dumps(v,sort_keys=True,indent=2)+'\n'
    out={'schemas/hp-hardlight-v1-'+section+'.schema.json':encode(schema(section)) for section in ('scene','plan','query')}
    rows=[('prepare','hp.hardlight.prepare',dict(plan=plan())),
          ('preview','hp.hardlight.query',dict(scene=scene(),query=dict(kind='loadout',rig='loadout',selections=[dict(projector='hl_armor',form='medium'),dict(projector='hl_shield',form='medium'),dict(projector='hl_weapon',form='sword')])))]
    rows += [(name+'_control','hp.hardlight.job.submit',dict(plan=p)) for name,p in controls().items()]
    for i,(name,action,payload) in enumerate(rows):
        out['examples/hp-hardlight-4.2/'+name+'.json']=encode(dict(experiment_id=f'b5000000-0000-4000-8000-{i+1:012d}',experiment_type='hp_d20_duel_v1',seed=0,trials=1,configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action=action,payload=payload))))
    return out

if __name__=='__main__':
    for name,text in exports().items():
        p=ROOT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding='utf-8')
