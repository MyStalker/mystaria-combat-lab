"""Generate complete schema-4 requests and independent search contracts."""
import json,sys
from copy import deepcopy
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.component_search_schema import schema
from combat_lab.component_search_fixtures import plan
from combat_lab.component_search import kernel


def training_plan():
    p=plan();b=kernel(p['base'])['characters'][0]['build'];current=dict(label='current',allocated=deepcopy(b['allocated']),ranks=deepcopy(b['ranks']))
    accurate=deepcopy(current);accurate['label']='accuracy_reinvestment';accurate['ranks'].update(accuracy=3,physical_damage=1)
    p['dimensions']=[dict(kind='character_training',label='training',actor='pilot',values=[current,accurate])]
    return p


def resume_plan():
    p=plan(32);p['validation_trials']=2;p['max_rounds']=1
    p['dimensions']=p['dimensions'][:1];p['dimensions'][0]['values']=p['dimensions'][0]['values'][:1]
    return p


def exports():
    def encode(x):return json.dumps(x,sort_keys=True,indent=2)+'\n'
    out={'schemas/component-search-v1-'+s+'.schema.json':encode(schema(s)) for s in ('plan','dimension')}
    waves=plan(waves=True);waves['dimensions']=waves['dimensions'][:1];waves['max_rounds']=4
    rows=[('prepare', 'component.search.prepare',plan()),('materials_fuel','component.search.job.submit',plan()),
        ('training','component.search.job.submit',training_plan()),('waves','component.search.job.submit',waves)]
    for i,(name,action,p) in enumerate(rows):
        payload=dict(plan=p)
        if action.endswith('prepare'):payload.update(offset=0,limit=1)
        request=dict(experiment_id=f'9c000000-0000-4000-8000-{i+1:012d}',experiment_type='hp_d20_duel_v1',seed=0,trials=1,
            configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action=action,payload=payload)))
        out['examples/component-search-4.1/'+name+'.json']=encode(request)
    return out


if __name__=='__main__':
    for name,text in exports().items():
        p=ROOT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding='utf-8')
