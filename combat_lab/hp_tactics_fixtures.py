"""Conditional local-vision and native physical policy controls, not canon builds."""
from copy import deepcopy
from .hp_scenario_fixtures import scene as scenario_scene
from .hp_defense import spatial
from .hp_tactics_schema import POLICY,PRESETS

SOURCE=dict(status='experimental',source='M1a local vision, known map, movement and conventional source fixture')

def actor(identifier='foe2',movement='hold',weapon='foe2_foe_attack'):
    return dict(actor=identifier,vision_range_feet=60,vision_qualified=True,movement=movement,movement_mode='walk',
        waypoints=[],weapon=weapon,attack_actions=1,target_rule='nearest_visible',provenance=deepcopy(SOURCE))

def catalogue():
    return [dict(name=n,description=d) for n,d in zip(PRESETS,[
        'Visible conventional target selected from normal vision.',
        'Opaque obstruction hides the same target and prevents a policy shot.',
        'Own movement follows an authored public waypoint to a scenario goal.',
        'Actor approaches a visible threat one orthogonal step at a time.',
        'Actor retreats from a visible threat into an authored safe zone.'])]

def scene(name='visible'):
    if name not in PRESETS:raise ValueError('unknown tactics template')
    scenario=scenario_scene();sp=spatial(scenario['environment']['defense']);sp['orders']=[];scenario['objectives']=[]
    sp['world'].update(width=8,height=8,levels=1)
    p=actor()
    if name=='hidden':sp['world']['columns']=[dict(x=4,y=y,floor=0,wall=1,opaque=True,smoke=False,cost=1) for y in (5,6)]
    elif name=='waypoint':
        p=actor('pilot','waypoints',None);p['waypoints']=[[4,5,0]]
        scenario['objectives']=[dict(id='reach',team='blue',kind='reach',zone='destination',subjects=['pilot'])]
    elif name=='approach':
        p['movement']='approach_visible'
        next(d for d in sp['deliveries'] if d['body']=='foe2' and d['kind']=='physical')['range_feet']=5
    elif name=='retreat':
        p.update(movement='retreat_visible',weapon=None)
        next(b for b in sp['bodies'] if b['body']=='foe2')['position']=[4,6,0]
        scenario['zones'][0]['cells']=[[1,6,0]]
        scenario['objectives']=[dict(id='safe',team='blue',kind='reach',zone='destination',subjects=['foe2'])]
    if not scenario['objectives']:scenario['zones']=[]
    return dict(config_version=1,scenario=scenario,actors=[p],policy={k:v['enum'][0] for k,v in POLICY['properties'].items()})

def plan(trials=2,name='visible'):
    return dict(config_version=1,base=scene(name),cases=[dict(label='reactive',changes=[]),
        dict(label='scripted_hold',changes=[dict(op='set',path=['actors'],value=[])])],
        trials=trials,seed=20261207,max_rounds=4 if name in ('approach','retreat') else 2,trace_trials=1,max_work=50000000)

def resume_plan():
    p=plan(32);p['cases']=p['cases'][:1];p['max_rounds']=1;p['trace_trials']=0;return p
