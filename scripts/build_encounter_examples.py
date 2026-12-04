"""Only new team/sequence contracts and full stable-envelope requests."""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.encounter_schema import schema
from combat_lab.encounter_fixtures import plan,clone_foe
from combat_lab.shared_burning_fixtures import scene


def rescue_plan():
    p=plan();p['max_rounds']=4;d=p['base'];d['scene']=scene(mode='remote',power=250);clone_foe(d['scene'],'foe2','red')
    for i,st in enumerate(d['strategies']):d['strategies'][i]=dict(kind='hold',actor=st['actor'],body=st['body'])
    d['strategies'][2]=dict(kind='condition',actor='foe',body='foe',source='fire',binding_part=None,targets=['mech'],actions=2,allow_friendly=False,target_state='living',access_confirmed=True)
    d['utilities']=[dict(kind='condition_counter',actor='pilot',counter='douse',target='mech',access_confirmed=True,success_confirmed=True)]
    return p


def exports():
    data={'schemas/encounter-v1-'+s+'.schema.json':schema(s) for s in ('scenario','plan')}
    cases=[('asymmetric_teams','encounter.job.submit',dict(plan=plan(outnumbered=True))),
        ('consecutive_waves','encounter.job.submit',dict(plan=plan(waves=True))),
        ('qualified_rescue','encounter.job.submit',dict(plan=rescue_plan())),
        ('prepare_waves','encounter.prepare',dict(plan=plan(waves=True),offset=0,limit=1))]
    for i,(name,action,payload) in enumerate(cases,1):
        data['examples/encounters-4.1/'+name+'.json']=dict(experiment_id=f'00000000-0000-4000-8c00-{i:012d}',experiment_type='hp_d20_duel_v1',seed=0,trials=1,
            configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action=action,payload=payload)))
    return {p:json.dumps(v,indent=2)+'\n' for p,v in data.items()}


if __name__=='__main__':
    for path,text in exports().items():
        p=ROOT/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding='utf-8')
