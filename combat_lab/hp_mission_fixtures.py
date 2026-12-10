"""Conditional mission-sequence controls; builds, positions, stores and tariffs are not canon."""
from copy import deepcopy
from .hp_planning_fixtures import scene as planning_scene
from .hp_tactics_fixtures import actor
from .hp_sensors_fixtures import kernel
from .hp_sensors_schema import POLICY as SENSOR_POLICY
from .hp_countersensors_schema import POLICY as COUNTER_POLICY
from .hp_links_schema import POLICY as LINK_POLICY
from .hp_team_schema import POLICY as TEAM_POLICY
from .hp_defense import spatial
from .hp_mission_schema import POLICY,PRESETS

SOURCE=dict(status='experimental',source='M3 mission fixture; builds, positions, stores and repair tariff conditional')
APPROVED=dict(status='approved',source='Author direction December 10, 2026; Combat canon sleep and knockout rules')
NAMES={'foe':'raider','foe2':'scout'}
SPATIAL=['links','countersensors','sensors','planning','awareness','tactics','scenario','environment','defense',
    'interception','projection','barrier','launcher','area','spatial']

def defaults(shape):return {k:v['enum'][0] for k,v in shape['properties'].items()}

def rename(value):
    """Relabel fixture identities so the allied body is not called a foe."""
    if isinstance(value,dict):return {rename(k):rename(v) for k,v in value.items()}
    if isinstance(value,list):return [rename(v) for v in value]
    if isinstance(value,str) and ' ' not in value:return '_'.join(NAMES.get(t,t) for t in value.split('_'))
    return value

def catalogue():return [dict(name=n,description=d) for n,d in zip(PRESETS,[
    'Ambush, a 24-mile road day, a night of sleep, a second ambush and the 24-mile road home.',
    'Ambush, a service stop that refuels the mech, collects its Hex and field-repairs it, a second ambush and the road home.',
    'Ambush, 24 miles of very difficult ground (four days of daytime recovery), a second ambush and a difficult road home.',
    'Two ambushes back to back with no recovery, then the road home.'])]

def team_scene():
    """pilot, a remote mech and scout (blue) against one raider (red), scripted party fire."""
    planning=planning_scene('conserve');planning['planners']=[]
    tactics=planning['awareness']['tactics'];sp=spatial(tactics['scenario']['environment']['defense'])
    tactics['actors']=[actor('foe','approach_visible','foe_attack'),actor('foe2','approach_visible','foe2_foe_attack')]
    for d in sp['deliveries']:
        if d['kind']=='physical':d['range_feet']=60
    for s in sp['encounter']['strategies']:
        if s['body'] in ('pilot','mech'):
            weapon='pilot_attack' if s['body']=='pilot' else 'mounted'
            body=s['body'];s.clear();s.update(kind='physical',actor='pilot',body=body,weapon=weapon,targets=['foe'],actions=2,allow_friendly=False,target_state='living',access_confirmed=True)
    b=next(c for c in kernel(planning)['characters'] if c['build']['id']=='pilot')['build']
    b['permissions'].append(dict(id='mending',kind='spell',source='innate',source_id='mending',effects=['utility'],provenance=deepcopy(SOURCE)))
    b['profiles'].append(dict(id='mending_power',kind='magical',accuracy_basis='magical_accuracy',accuracy_bonus=0,inherent_damage=60,
        attribute_damage=0,fixed_ap=0,permission_ids=['mending'],provenance=deepcopy(SOURCE)))
    sensors=dict(config_version=1,planning=planning,sensors=[],investigate=[],policy=defaults(SENSOR_POLICY))
    counter=dict(config_version=1,sensors=sensors,countersensors=[],target_sizes=[],policy=defaults(COUNTER_POLICY))
    links=dict(config_version=1,countersensors=counter,devices=[],shares=[],investigate=[],policy=defaults(LINK_POLICY))
    return rename(dict(config_version=1,links=links,coordinators=[],signals=[],policy=defaults(TEAM_POLICY)))

def body_index(team,body):
    node=team
    for k in SPATIAL:node=node[k]
    return next(i for i,b in enumerate(node['bodies']) if b['body']==body)

def move(team,body,position):return dict(op='set',path=SPATIAL+['bodies',body_index(team,body),'position'],value=position)

def encounter(label,changes=None):return dict(kind='encounter',label=label,changes=changes or [])
def travel(label,miles=24,condition='default_road',direction='outbound'):return dict(kind='travel',label=label,miles=miles,condition=condition,direction=direction)
def rest(label='night',medical=False):return dict(kind='rest',label=label,medical_attention=medical,provenance=deepcopy(APPROVED))

def service(label='service'):
    return dict(kind='service',label=label,refuel=['mech_codex','implant_power'],hex_collection=['mech_hex','implant_waste'],
        repairs=[dict(repairer='pilot',profile='mending_power',machine='mech',applications=4,mp_per_application=1,color='red',provenance=deepcopy(SOURCE))])

def scene(name='patrol'):
    if name not in PRESETS:raise ValueError('unknown mission template')
    team=team_scene();second=encounter('second_ambush',[move(team,'raider',[4,7,0])])
    steps={'patrol':[encounter('ambush'),travel('road_out'),rest(),second,travel('road_home',direction='return')],
        'service_stop':[encounter('ambush'),service(),second,travel('road_home',direction='return')],
        'hard_road':[encounter('ambush'),travel('rough_ground',condition='very_difficult'),second,travel('road_home',condition='difficult',direction='return')],
        'forced_march':[encounter('ambush'),second,travel('road_home',direction='return')]}[name]
    return dict(config_version=1,base=team,party=['mech','pilot','scout'],steps=steps,
        fuel=dict(medium='frozen_vital_essence',stores=[dict(color='red',amount=120),dict(color='white',amount=60)],provenance=deepcopy(SOURCE)),
        policy=defaults(POLICY))

def plan(trials=2,name='patrol'):
    base=scene(name);recovery=[i for i,s in enumerate(base['steps']) if s['kind'] in ('rest','service')]
    other=[dict(op='remove',path=['steps',i]) for i in reversed(recovery)] if recovery else [dict(op='set',path=['steps'],value=base['steps'][:1])]
    return dict(config_version=1,base=base,cases=[dict(label='mission',changes=[]),dict(label='no_recovery' if recovery else 'first_encounter_only',changes=other)],
        trials=trials,seed=20261210,max_rounds=4,trace_trials=1,max_work=200000000)

def resume_plan():
    p=plan(8,'forced_march');p['cases']=p['cases'][1:];p.update(trace_trials=0,max_rounds=2);return p
