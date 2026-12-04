"""Only the new Burning contracts and complete research-envelope examples."""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.shared_burning_schema import schema
from combat_lab.shared_burning_fixtures import scene,script,plan,turn,condition,counter


def exports():
    data={'schemas/shared-burning-v1-'+s+'.schema.json':schema(s) for s in ('scene','script','plan')}
    personal=dict(config_version=1,scene=scene(mode='remote',power=80),events=[turn('foe'),condition(source='fire',target='pilot'),turn('foe',end=True),turn(),turn(end=True),turn(rnd=2),turn(rnd=2,end=True),turn(rnd=3),turn(rnd=3,end=True)])
    douse=dict(config_version=1,scene=scene(),events=[turn('foe'),condition(source='fire'),turn('foe',end=True),turn(),counter(name='douse'),turn(end=True)])
    downgrade=dict(config_version=1,scene=scene(power=250),events=[turn('foe'),condition(source='fire'),turn('foe',end=True),turn(),counter(name='fire_rescue'),turn(end=True),turn(rnd=2),turn(rnd=2,end=True,roll_bodies=['mech'])])
    guard=dict(config_version=1,scene=scene(power=500),events=[turn('foe'),condition(source='fire'),turn('foe',end=True)]+[e for rnd in range(1,5) for e in (turn(rnd=rnd),turn(rnd=rnd,end=True,roll_bodies=['mech']))])
    cases=[('personal_cadence',personal),('shared_burning',script()),('qualified_douse',douse),('severity_downgrade',downgrade),('guard_absorption',guard),('bounded_study',dict(plan=plan()))]
    for i,(name,payload) in enumerate(cases,1):
        data['examples/shared-burning-4.1/'+name+'.json']=dict(experiment_id=f'00000000-0000-4000-8b00-{i:012d}',experiment_type='hp_d20_duel_v1',seed=0,trials=1,
            configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action='shared.burning.job.submit' if name=='bounded_study' else 'shared.burning.resolve',payload=payload)))
    return {p:json.dumps(v,indent=2)+'\n' for p,v in data.items()}


if __name__=='__main__':
    for path,text in exports().items():
        p=ROOT/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding='utf-8')
