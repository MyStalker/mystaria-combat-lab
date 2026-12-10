"""Conditional linked team-coordination controls; weights and module Weight are not canon."""
from copy import deepcopy
from .hp_planning_fixtures import scene as planning_scene,planner
from .hp_tactics_fixtures import actor
from .hp_sensors_fixtures import kernel
from .hp_sensors_schema import POLICY as SENSOR_POLICY
from .hp_countersensors_schema import POLICY as COUNTER_POLICY
from .hp_links_schema import POLICY as LINK_POLICY
from .hp_links_fixtures import install
from .hp_defense import spatial
from .hp_team_schema import POLICY,PRESETS

SOURCE=dict(status='experimental',source='M2b linked focus/spread research control; weights conditional')
def defaults(shape):return {k:v['enum'][0] for k,v in shape['properties'].items()}

def catalogue():return [dict(name=n,description=d) for n,d in zip(PRESETS,[
    'foe marks the pilot; foe2, nearer the machine, switches to the marked pilot under a focus weight.',
    'Both attackers are nearest the pilot; foe2 spreads to the unmarked machine under a spread weight.',
    'The same focus weights without a signal: foe2 keeps its default nearest target.',
    'A wall between the attackers breaks Line of Light; no mark arrives and foe2 keeps its default.'])]

def scene(name='focus'):
    if name not in PRESETS:raise ValueError('unknown team template')
    planning=planning_scene('conserve');tactics=planning['awareness']['tactics'];sp=spatial(tactics['scenario']['environment']['defense'])
    k=kernel(planning);next(e for e in k['engineering']['entities'] if e['id']=='foe2')['team']='red'
    next(d for d in sp['deliveries'] if d['body']=='foe' and d['kind']=='physical')['range_feet']=60
    tactics['actors'].append(actor('foe','approach_visible','foe_attack'))
    lead=planner('foe');planning['planners'].append(lead)
    for p in planning['planners']:p['weights']['closing']=0
    spots=dict(pilot=[2,1,0],mech=[6,1,0],foe=[2,6,0],foe2=[6,6,0] if name!='spread' else [3,6,0])
    for body,pos in spots.items():next(b for b in sp['bodies'] if b['body']==body)['position']=pos
    if name=='blocked_signal':sp['world']['columns']=[dict(x=4,y=y,floor=0,wall=1,opaque=True,smoke=False,cost=1) for y in (5,6,7)]
    sensors=dict(config_version=1,planning=planning,sensors=[],investigate=[],policy=defaults(SENSOR_POLICY))
    counter=dict(config_version=1,sensors=sensors,countersensors=[],target_sizes=[],policy=defaults(COUNTER_POLICY))
    devices=[install(sensors,'foe','cipherlight_transceiver'),install(sensors,'foe2','cipherlight_transceiver')]
    links=dict(config_version=1,countersensors=counter,devices=devices,shares=[],investigate=[],policy=defaults(LINK_POLICY))
    weights=dict(focus=40,spread=0) if name!='spread' else dict(focus=0,spread=40)
    return dict(config_version=1,links=links,coordinators=[dict(actor='foe2',provenance=deepcopy(SOURCE),**weights)],
        signals=[] if name=='silent' else [dict(sender='foe',recipients=['foe2'],provenance=deepcopy(SOURCE))],policy=defaults(POLICY))

def plan(trials=2,name='focus'):
    return dict(config_version=1,base=scene(name),cases=[dict(label='coordinated',changes=[]),
        dict(label='independent',changes=[dict(op='set',path=['coordinators'],value=[]),dict(op='set',path=['signals'],value=[])])],
        trials=trials,seed=20261227,max_rounds=1,trace_trials=1,max_work=50000000)

def resume_plan():
    p=plan(8);p['trace_trials']=0;return p
