"""Synchronized structural-combat contracts and fully reviewable request data."""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.machine_combat_schema import schema
from combat_lab.machine_combat_fixtures import scene,script,full_output_scene,turn,operate,attack,plan


def exports():
    data={'schemas/machine-combat-v1-'+x+'.schema.json':schema(x) for x in ('scene','script','plan')}
    fuel=dict(config_version=1,scene=full_output_scene(),events=[turn(),operate(),attack(roll=1),turn(end=True)])
    autonomous=dict(config_version=1,scene=full_output_scene('autonomous'),events=[turn(),operate(activate=True),turn(end=True),turn('mech'),attack(actor='mech',roll=1),turn('mech',end=True)])
    overloaded=dict(config_version=1,scene=scene(),events=[turn(),operate(override=True,sustained_roll=9),turn(end=True)])
    overloaded['scene']['machines'][0]['recipe']['cargo_weight']=12
    remote=dict(config_version=1,scene=scene('remote'),events=[turn(),operate(),attack(actions=1,roll=1),turn(end=True),turn(rnd=2),turn(rnd=2,end=True)])
    cases=[('occupied_vs_warrior','machine.combat.resolve',script()),('qv_fuel','machine.combat.resolve',fuel),
        ('autonomous_fuel','machine.combat.resolve',autonomous),('structural_failure','machine.combat.resolve',overloaded),
        ('remote_link_expiry','machine.combat.resolve',remote),('bounded_study','machine.combat.job.submit',dict(plan=plan()))]
    for i,(name,action,payload) in enumerate(cases,1):
        data['examples/machine-combat-4.1/'+name+'.json']=dict(experiment_id=f'00000000-0000-4000-8800-{i:012d}',experiment_type='hp_d20_duel_v1',seed=0,trials=1,
            configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action=action,payload=payload)))
    return {p:json.dumps(v,indent=2)+'\n' for p,v in data.items()}


if __name__=='__main__':
    for name,data in exports().items():
        p=ROOT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(data,encoding='utf-8')
