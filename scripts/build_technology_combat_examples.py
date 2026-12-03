"""Reproducible schemas/examples for the isolated powered-effects extension."""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.technology_combat_schema import schema
from combat_lab.technology_combat_fixtures import script,payload_script,plan


def exports():
    out={'schemas/technology-combat-v1-'+s+'.schema.json':schema(s) for s in ('scene','script','plan')}
    cases=[('sonic_status','technology.combat.resolve',script()),
        ('paid_payload','technology.combat.resolve',payload_script()),
        ('disruptor_fields','technology.combat.resolve',script('disruptor_breach')),
        ('bounded_study','technology.combat.job.submit',dict(plan=plan()))]
    for i,(name,action,payload) in enumerate(cases,1):
        out['examples/technology-combat-4.1/'+name+'.json']=dict(
            experiment_id=f'00000000-0000-4000-8700-{i:012d}',experiment_type='hp_d20_duel_v1',seed=0,trials=1,
            configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action=action,payload=payload)))
    return {p:json.dumps(v,indent=2)+'\n' for p,v in out.items()}


if __name__=='__main__':
    for name,data in exports().items():
        p=ROOT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(data,encoding='utf-8')
