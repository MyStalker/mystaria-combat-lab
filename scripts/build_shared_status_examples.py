"""Synchronized shared-condition contracts and complete research requests."""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.shared_status_schema import schema
from combat_lab.shared_status_fixtures import scene,script,plan,turn,condition,counter,operate


def exports():
    data={'schemas/shared-status-v1-'+s+'.schema.json':schema(s) for s in ('scene','script','plan')}
    binding=dict(config_version=1,scene=scene(mode='remote'),events=[turn('foe'),condition(source='binding',target='pilot'),turn('foe',end=True),turn(),counter(name='escape',target='pilot'),turn(end=True)])
    sonic=scene(power=500);next(s for s in sonic['sources'] if s['id']=='sonic')['delivery']='pure'
    stun=dict(config_version=1,scene=sonic,events=[turn(),operate(),condition('sonic',source='sonic',actor='pilot',target='foe'),turn(end=True),turn('foe'),condition('stunned'),turn('foe',end=True),turn('foe',2),condition('recovered',rnd=2),turn('foe',2,True)])
    acoustic=scene(power=124);s=next(s for s in acoustic['sources'] if s['id']=='freeze');s.update(status='sonic',damage_type='physical')
    next(c for c in acoustic['body']['kernel']['engineering']['components'] if c['id']=='sensor')['classification']='acoustic_sensor'
    sensor=dict(config_version=1,scene=acoustic,events=[turn('foe'),condition(),turn('foe',end=True),turn(),operate(),turn(end=True)])
    hearing=dict(config_version=1,scene=sonic,events=[turn(),operate(),condition('sonic',source='sonic',actor='pilot',target='foe'),turn(end=True),turn('foe'),condition('stunned'),turn('foe',end=True),turn(rnd=2),counter(name='hearing',target='foe',rnd=2),turn(rnd=2,end=True)])
    cases=[('shared_freeze_rescue',script()),('frayed_binding',binding),('sonic_stun',stun),('acoustic_sensor',sensor),('hearing_restore',hearing),('bounded_study',dict(plan=plan()))]
    for i,(name,payload) in enumerate(cases,1):
        data['examples/shared-status-4.1/'+name+'.json']=dict(experiment_id=f'00000000-0000-4000-8a00-{i:012d}',experiment_type='hp_d20_duel_v1',seed=0,trials=1,
            configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action='shared.status.job.submit' if name=='bounded_study' else 'shared.status.resolve',payload=payload)))
    return {p:json.dumps(v,indent=2)+'\n' for p,v in data.items()}


if __name__=='__main__':
    for path,text in exports().items():
        p=ROOT/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding='utf-8')
