"""Conditional sight-memory and paid-report controls; no new communication canon."""
from copy import deepcopy
from .hp_tactics_fixtures import scene as tactics_scene,actor
from .hp_defense import spatial
from .hp_awareness_schema import POLICY,PRESETS

SOURCE=dict(status='experimental',source='M1b TTL and paid qualified line-of-sight biological report fixture')

def catalogue():
    return [dict(name=n,description=d) for n,d in zip(PRESETS,[
        'Investigate a target last seen before it moves behind a wall.',
        'Expired last-seen data cannot drive investigation.',
        'An action-paid direct ally report supplies a remembered destination.',
        'A blocked actual report route supplies no remembered target.',
        'A sender with no actual sightings cannot invent target data.'])]

def scene(name='memory'):
    if name not in PRESETS:raise ValueError('unknown awareness template')
    tactics=tactics_scene();sp=spatial(tactics['scenario']['environment']['defense'])
    p=tactics['actors'][0];p.update(movement='approach_visible',weapon=None)
    policy={k:v['enum'][0] for k,v in POLICY['properties'].items() if 'enum' in v};policy.update(ttl_rounds=2,investigate=['foe2'])
    reports=[]
    if name in ('memory','expiry'):
        next(b for b in sp['bodies'] if b['body']=='mech')['position']=[2,5,0]
        sp['world']['columns']=[dict(x=x,y=3,floor=0,wall=1,opaque=True,smoke=False,cost=1) for x in range(7)]
        sp['orders']=[dict(body='foe',round=2,destination=[7,2,0],mode='walk')]
        if name=='expiry':policy['ttl_rounds']=0
    else:
        p['vision_range_feet']=0
        tactics['actors'].append(actor('pilot','hold',None))
        for body,pos in [('pilot',[1,2,0]),('mech',[2,3,0]),('foe',[6,2,0]),('foe2',[1,6,0])]:
            next(b for b in sp['bodies'] if b['body']==body)['position']=pos
        reports=[dict(sender='pilot',recipients=['foe2'],range_feet=60,qualification_confirmed=True,provenance=deepcopy(SOURCE))]
        if name=='blocked_report':sp['world']['columns']=[dict(x=1,y=4,floor=0,wall=1,opaque=True,smoke=False,cost=1)]
        if name=='blind_sender':tactics['actors'][1]['vision_range_feet']=0
    return dict(config_version=1,tactics=tactics,reports=reports,policy=policy)

def plan(trials=2,name='memory'):
    changes=[dict(op='set',path=['policy','investigate'],value=[]),dict(op='set',path=['reports'],value=[])]
    return dict(config_version=1,base=scene(name),cases=[dict(label='awareness',changes=[]),dict(label='local_only',changes=changes)],
        trials=trials,seed=20261208,max_rounds=3 if name in ('memory','expiry') else 2,trace_trials=1,max_work=50000000)

def resume_plan():
    p=plan(32);p['base']['tactics']['actors'][0]['movement']='hold';p['base']['policy']['investigate']=[]
    p['cases']=p['cases'][:1];p['max_rounds']=1;p['trace_trials']=0;return p
