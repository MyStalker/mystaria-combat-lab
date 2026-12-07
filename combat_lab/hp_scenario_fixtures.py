"""Six conditional reusable map/objective fixtures, never certified canon builds."""
from copy import deepcopy
from .hp_environment_fixtures import scene as environment_scene,SOURCE as ENV_SOURCE
from .hp_defense import spatial
from .hp_scenario_schema import POLICY,PRESETS

SOURCE=dict(status='experimental',source='M3a conditional scenario fixture: map, speed, inventory and objective policy')

def column(x,y):return dict(x=x,y=y,floor=0,wall=1,opaque=True,smoke=False,cost=1)

def catalogue():
    return [dict(name=n,description=d) for n,d in zip(PRESETS,[
        'Open-map reach goal with a stationary control.',
        'Narrow corridor with a consecutive uncontested hold goal.',
        'Urban obstacles and a real detour to a reach goal.',
        'Fort gate and a timed protection goal; elimination control.',
        'Actual separate escort and subject move to extraction proximity.',
        'Retreat reach plus protection through a scheduled natural incident.'])]

def scene(name='open'):
    if name not in PRESETS:raise ValueError('unknown scenario template')
    environment=environment_scene(clearing=False);environment['hazards']=[]
    sp=spatial(environment['defense']);sp['world'].update(width=12,height=10,columns=[])
    for b in sp['bodies']:
        if b['body']!='mech':b['character_speed_feet']=30;b['provenance']=deepcopy(SOURCE)
    goal=[4,5,0];subjects=['pilot']
    if name=='corridor':
        sp['world']['columns']=[column(x,y) for x in range(12) for y in (4,6)]
        next(b for b in sp['bodies'] if b['body']=='foe2')['position']=[0,3,0]
        next(b for b in sp['bodies'] if b['body']=='mech')['position']=[0,5,0]
    elif name=='urban':sp['world']['columns']=[column(3,5),column(3,6),column(7,3)]
    elif name=='fort':sp['world']['columns']=[column(4,y) for y in range(10) if y!=5]
    sp['orders']=[dict(body='pilot',round=1,destination=goal,mode='walk')]
    zones=[dict(id='destination',cells=[goal],provenance=deepcopy(SOURCE))]
    objectives=[dict(id='reach_goal',team='blue',kind='reach',zone='destination',subjects=subjects)]
    if name=='corridor':objectives=[dict(id='hold_goal',team='blue',kind='hold',zone='destination',subjects=['pilot','foe2'],minimum=1,rounds=2)]
    elif name=='fort':
        sp['orders']=[];objectives=[dict(id='protect_goal',team='blue',kind='protect',subjects=['foe2'],rounds=2)]
    elif name=='escort':
        zones[0]['cells'].append([4,6,0]);sp['orders'].append(dict(body='foe2',round=1,destination=[4,6,0],mode='walk'))
        objectives=[dict(id='escort_goal',team='blue',kind='escort',zone='destination',subjects=['foe2'],escorts=['pilot'],proximity_feet=5)]
    elif name=='retreat':
        objectives.append(dict(id='survive_retreat',team='blue',kind='protect',subjects=['pilot'],rounds=2))
        environment['hazards']=[dict(id='falling_rubble',kind='collapse',round=2,cells=[goal],raw_impact=0,hazard_dc=100,
            debris='minor',density='thin',cover_cells=[],responses=[],provenance=deepcopy(ENV_SOURCE))]
    return dict(config_version=1,id=name+'_scenario',layout=name,environment=environment,zones=zones,objectives=objectives,
        policy={k:v['enum'][0] for k,v in POLICY['properties'].items()},provenance=deepcopy(SOURCE))

def plan(trials=2,name='open'):
    change=dict(op='set',path=['objectives'],value=[]) if name=='fort' else dict(op='set',path=['environment','defense','interception','projection','barrier','launcher','area','spatial','orders'],value=[])
    return dict(config_version=1,base=scene(name),cases=[dict(label='authored_goal',changes=[]),
        dict(label='elimination_control' if name=='fort' else 'stationary_control',changes=[change])],
        trials=trials,seed=20261207,max_rounds=2,trace_trials=1,max_work=50000000)

def resume_plan():
    p=plan(32);p['cases']=p['cases'][:1];p['max_rounds']=1;p['trace_trials']=0;return p
