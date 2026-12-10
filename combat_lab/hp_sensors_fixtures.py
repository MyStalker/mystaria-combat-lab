"""Conditional handheld sensor contact controls; hardware Weight/recipes are not canon."""
from copy import deepcopy
from .hp_planning_fixtures import scene as planning_scene
from .hp_defense import spatial
from .hp_sensors_schema import POLICY,PRESETS,RANGES
from .character_fixtures import equipment
from .powered_fixtures import component,assembly

SOURCE=dict(status='experimental',source='M1c handheld sensor fixture; Mana Sensor Weight, recipe and tariff conditional')
WEIGHT_SCALE={1:1,2:1.5,3:2,4:2.5,5:3,6:3}

def catalogue():return [dict(name=n,description=d) for n,d in zip(PRESETS,[
    'A Quality III Mana Sensor finds a smoke-hidden body; the actor steps toward the contact without attacking.',
    'An opaque wall stops the same Mana Sensor sample; no contact or investigation.',
    'A Quality III Echosounder reports the smoke-hidden body as an identity-free contact.',
    'A Quality II Echosounder maps obstacles only and reports no hidden body contact.'])]

def kernel(planning):
    return spatial(planning['awareness']['tactics']['scenario']['environment']['defense'])['encounter']['scene']['shared']['body']['kernel']

def install(planning,actor='foe2',family='mana',quality=3,sid='sensor'):
    """Add one actual owned, equipped handheld sensor assembly and return its device binding."""
    k=kernel(planning);prefix=f'{actor}_{sid}'
    # Approved QI handheld references (Orb/Acoustic Sensor .25, Sonic Projector .75)
    # times the handheld supporting-module Quality multiplier; Mana Sensor Weight
    # is unsourced and borrows the Acoustic Sensor reference conditionally.
    scale=WEIGHT_SCALE[quality]
    parts=[component(prefix+'_sensor','mana_sensor' if family=='mana' else 'acoustic_sensor',.25*scale,dict(range_feet=RANGES[family][quality])),
        component(prefix+'_orb','orb',.25*scale)]
    if family=='echo':parts.append(component(prefix+'_projector','sonic_projector',.75*scale))
    for p in parts:p['quality']=quality;p['provenance']=deepcopy(SOURCE)
    k['engineering']['components']+=parts
    rig=assembly(prefix+'_assembly',actor,'weight',[p['id'] for p in parts])
    rig['modules']=[dict(id=p['id']+'_module',component_ids=[p['id']],children=[]) for p in parts]
    rig['connections']=[dict(source=parts[0]['id']+'_module',target=parts[1]['id']+'_module',kind='data')]+(
        [dict(source=parts[2]['id']+'_module',target=parts[1]['id']+'_module',kind='data')] if family=='echo' else [])
    k['engineering']['assemblies'].append(rig)
    b=next(c for c in k['characters'] if c['build']['id']==actor)['build'];b['equipment'].append(equipment(prefix+'_equipment','weight',sum(p['finished_weight'] for p in parts)))
    k['loadouts'].append(dict(actor=actor,equipment=prefix+'_equipment',assemblies=[rig['id']]))
    return dict(id=sid,actor=actor,family=family,assembly=rig['id'],equipment=prefix+'_equipment',sensor=parts[0]['id'],
        projector=parts[2]['id'] if family=='echo' else None,orb=parts[1]['id'],qualification_confirmed=True,provenance=deepcopy(SOURCE))

def scene(name='mana_contact'):
    if name not in PRESETS:raise ValueError('unknown sensor template')
    planning=planning_scene('conserve');tactics=planning['awareness']['tactics'];sp=spatial(tactics['scenario']['environment']['defense'])
    for body,pos in [('foe2',[0,6,0]),('foe',[7,6,0]),('pilot',[0,1,0]),('mech',[1,1,0])]:next(b for b in sp['bodies'] if b['body']==body)['position']=pos
    if name=='mana_wall':sp['world']['columns']=[dict(x=3,y=y,floor=0,wall=1,opaque=True,smoke=False,cost=1) for y in range(8)]
    else:sp['world']['columns']=[dict(x=x,y=y,floor=0,wall=0,opaque=False,smoke=True,cost=1) for x in range(1,6) for y in (5,6,7)]
    family='echo' if name.startswith('echo') else 'mana'
    device=install(planning,'foe2',family,2 if name=='echo_low_quality' else 3)
    return dict(config_version=1,planning=planning,sensors=[device],investigate=['foe2'],policy={k:v['enum'][0] for k,v in POLICY['properties'].items()})

def plan(trials=2,name='mana_contact'):
    return dict(config_version=1,base=scene(name),cases=[dict(label='sensors',changes=[]),
        dict(label='sight_only',changes=[dict(op='set',path=['sensors'],value=[]),dict(op='set',path=['investigate'],value=[])])],
        trials=trials,seed=20261210,max_rounds=1,trace_trials=1,max_work=50000000)

def resume_plan():
    # Active sensor sampling over the planning resume control (no planner, Hold).
    p=plan(32);b=p['base'];b['investigate']=[];b['planning']['planners']=[]
    b['planning']['awareness']['tactics']['actors'][0]['movement']='hold'
    p['cases']=p['cases'][:1];p['trace_trials']=0;return p
