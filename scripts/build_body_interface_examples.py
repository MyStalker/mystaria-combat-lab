"""Export exact interface contracts and complete, conditional request examples."""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.implant_schema import schema
from combat_lab.body_interface_fixtures import scene,construction_request,script,plan,turn,use,cast,operate


def exports():
    data={'schemas/body-interface-v1-'+x+'.schema.json':schema(x) for x in ('construct','scene','script','plan')}
    active=dict(config_version=1,scene=scene(),events=[turn(),use(),turn(end=True)])
    advanced=dict(config_version=1,scene=scene(power=500),events=[turn('foe'),cast(),turn('foe',end=True),turn(),operate(),turn(end=True)])
    direct=dict(config_version=1,scene=scene(mode='remote'),events=[turn('foe'),cast(target='pilot'),turn('foe',end=True)])
    cases=[('implant_constructor','implants.construct',construction_request()),('native_function','body.interface.resolve',active),
        ('occupied_sleep','body.interface.resolve',script()),('advanced_sleep_control','body.interface.resolve',advanced),
        ('direct_pilot_sleep','body.interface.resolve',direct),('bounded_study','body.interface.job.submit',dict(plan=plan()))]
    for i,(name,action,payload) in enumerate(cases,1):
        data['examples/body-interface-4.1/'+name+'.json']=dict(experiment_id=f'00000000-0000-4000-8900-{i:012d}',experiment_type='hp_d20_duel_v1',seed=0,trials=1,
            configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action=action,payload=payload)))
    return {p:json.dumps(v,indent=2)+'\n' for p,v in data.items()}


if __name__=='__main__':
    for name,data in exports().items():
        p=ROOT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(data,encoding='utf-8')
