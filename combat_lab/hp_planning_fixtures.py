"""Conditional geometric planner controls; utility values are not canon ratings."""
from copy import deepcopy
from .hp_awareness_fixtures import scene as awareness_scene
from .hp_tactics_fixtures import scene as tactics_scene,actor
from .hp_defense import spatial
from .hp_planning_schema import POLICY,PRESETS

SOURCE=dict(status='experimental',source='M2a authored candidate/weight/goal and conventional source research control')

def planner(identifier='foe2'):
    return dict(actor=identifier,offsets=[[sign*n,0] if axis==0 else [0,sign*n] for n in (1,2,4) for axis in (0,1) for sign in (-1,1)],
        modes=['walk','dash','double_dash'],goal_zone=None,commitment='full_when_available',
        weights=dict(attack=100,full_bonus=20,goal=20,closing=2,move_actions=5,movement=1,smoke=5),provenance=deepcopy(SOURCE))

def catalogue():return [dict(name=n,description=d) for n,d in zip(PRESETS,[
    'Reach a public authored goal using whole-footprint anchors.',
    'Choose a reachable position that permits a real physical attack.',
    'Spend one Dash action to reach a Quick Attack opportunity.',
    'Hold a useful firing position and retain Full Attack commitment.',
    'Hidden targets never become planner candidates.',
    'Fresh offense accounts for a real intervening ally-report action.'])]

def scene(name='firing_position'):
    if name not in PRESETS:raise ValueError('unknown planning template')
    awareness=awareness_scene();tactics=awareness['tactics'];sp=spatial(tactics['scenario']['environment']['defense'])
    sp['world']['columns']=[];sp['orders']=[];awareness['policy']['investigate']=[]
    tactics['actors']=[actor(movement='approach_visible')];p=planner()
    delivery=next(d for d in sp['deliveries'] if d['body']=='foe2' and d['kind']=='physical')
    delivery['range_feet']=5
    if name=='goal':
        awareness['tactics']=tactics=tactics_scene('waypoint');sp=spatial(tactics['scenario']['environment']['defense'])
        tactics['actors'][0].update(movement='approach_visible',waypoints=[])
        p=planner('pilot');p.update(goal_zone='destination',offsets=[[1,0],[2,0],[3,0]])
    elif name=='dash_attack':
        next(b for b in sp['bodies'] if b['body']=='foe2')['character_speed_feet']=5
        next(b for b in sp['bodies'] if b['body']=='foe')['position']=[5,6,0]
    elif name=='conserve':delivery['range_feet']=60;p['weights']['closing']=0
    elif name=='hidden':sp['world']['columns']=[dict(x=4,y=y,floor=0,wall=1,opaque=True,smoke=False,cost=1) for y in (5,6)]
    elif name=='report_budget':
        awareness=awareness_scene('report');tactics=awareness['tactics'];sp=spatial(tactics['scenario']['environment']['defense'])
        tactics['actors'][0]=actor(movement='approach_visible');awareness['policy']['investigate']=[]
        awareness['reports'][0].update(sender='foe2',recipients=['pilot'])
        p.update(offsets=[]);p['weights']['closing']=0
    return dict(config_version=1,awareness=awareness,planners=[p],policy={k:v['enum'][0] for k,v in POLICY['properties'].items()})

def plan(trials=2,name='firing_position'):
    return dict(config_version=1,base=scene(name),cases=[dict(label='planning',changes=[]),
        dict(label='reactive',changes=[dict(op='set',path=['planners'],value=[])])],trials=trials,seed=20261208,
        max_rounds=2 if name=='goal' else 1,trace_trials=1,max_work=50000000)

def resume_plan():
    p=plan(32,name='conserve');p['base']['planners']=[];p['base']['awareness']['tactics']['actors'][0]['movement']='hold'
    p['cases']=p['cases'][:1];p.update(max_rounds=1,trace_trials=0);return p
