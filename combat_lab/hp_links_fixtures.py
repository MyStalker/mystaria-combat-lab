"""Conditional Cipherlight contact-link controls; module Weight and recipes are not canon."""
from copy import deepcopy
from .hp_sensors_fixtures import scene as sensor_scene,kernel,install as install_sensor
from .hp_countersensors_fixtures import install as install_cloak
from .hp_countersensors_schema import POLICY as COUNTER_POLICY
from .hp_defense import spatial
from .hp_links_schema import POLICY,PRESETS,RANGES,SIZE_FACTORS
from .character_fixtures import equipment
from .powered_fixtures import component,assembly

SOURCE=dict(status='experimental',source='M1e Cipherlight link fixture; module Weight, recipe and tariff conditional')

def catalogue():return [dict(name=n,description=d) for n,d in zip(PRESETS,[
    'A QIV Mana Sensor operator relays a smoke-hidden contact by QI handheld Cipherlight Transceiver; the receive-only ally steps toward it without attacking.',
    'An opaque wall breaks Line of Light between sender and receiver; nothing is relayed.',
    'A QI miniature Transmitter (25 ft) cannot reach the receiver 30 ft away; nothing is relayed.',
    'A QVI handheld mana countersensor (tier 5) conceals the target from the sender; the relay carries no contact.'])]

def install(sensors,actor,kind,quality=1,size='handheld',lid='link'):
    """Add one actual owned, equipped Cipherlight module and return its device binding."""
    k=kernel(sensors['planning']);prefix=f'{actor}_{lid}'
    sends=kind in ('cipherlight_transmitter','cipherlight_transceiver')
    # Unsourced Weight: borrows the .25 QI handheld supporting-module reference.
    part=component(prefix+'_module',kind,.25*max(1,quality)*SIZE_FACTORS[size],dict(range_feet=RANGES[quality]*SIZE_FACTORS[size]) if sends else None)
    part.update(quality=quality,size=size,provenance=deepcopy(SOURCE))
    k['engineering']['components'].append(part)
    rig=assembly(prefix+'_assembly',actor,'weight',[part['id']]);rig['modules']=[dict(id=part['id']+'_unit',component_ids=[part['id']],children=[])]
    k['engineering']['assemblies'].append(rig)
    b=next(c for c in k['characters'] if c['build']['id']==actor)['build'];b['equipment'].append(equipment(prefix+'_equipment','weight',part['finished_weight']))
    k['loadouts'].append(dict(actor=actor,equipment=prefix+'_equipment',assemblies=[rig['id']]))
    return dict(id=lid+'_'+actor,actor=actor,component=part['id'],assembly=rig['id'],equipment=prefix+'_equipment',qualification_confirmed=True,provenance=deepcopy(SOURCE))

def scene(name='linked_contact'):
    if name not in PRESETS:raise ValueError('unknown link template')
    sensors=sensor_scene('mana_contact');planning=sensors['planning']
    tactics=planning['awareness']['tactics'];sp=spatial(tactics['scenario']['environment']['defense'])
    # foe2 keeps its approach policy but loses its own sensor: it can only listen.
    k=kernel(planning);old=sensors['sensors'][0]
    k['engineering']['components']=[c for c in k['engineering']['components'] if c['id'] not in (old['sensor'],old['orb'])]
    k['engineering']['assemblies']=[a for a in k['engineering']['assemblies'] if a['id']!=old['assembly']]
    k['loadouts']=[l for l in k['loadouts'] if l['equipment']!=old['equipment']]
    b=next(c for c in k['characters'] if c['build']['id']=='foe2')['build'];b['equipment']=[e for e in b['equipment'] if e['id']!=old['equipment']]
    sensors['sensors']=[];sensors['investigate']=[]
    pilot=deepcopy(tactics['actors'][0]);pilot.update(actor='pilot',movement='hold',weapon=None,attack_actions=1)
    tactics['actors'].append(pilot)
    for body,pos in [('pilot',[0,0,0]),('mech',[3,0,0]),('foe2',[0,6,0]),('foe',[7,6,0])]:next(x for x in sp['bodies'] if x['body']==body)['position']=pos
    if name=='blocked_link':sp['world']['columns'].append(dict(x=0,y=3,floor=0,wall=1,opaque=True,smoke=False,cost=1))
    sensors['sensors'].append(install_sensor(planning,'pilot','mana',4,'scope'))
    cloaks=[install_cloak(sensors,'foe','mana',6)] if name=='concealed_source' else []
    counter=dict(config_version=1,sensors=sensors,countersensors=cloaks,target_sizes=[dict(body='foe',size='personal',provenance=deepcopy(SOURCE))],
        policy={k:v['enum'][0] for k,v in COUNTER_POLICY['properties'].items()})
    sender=install(sensors,'pilot','cipherlight_transmitter' if name=='out_of_range' else 'cipherlight_transceiver',1,'miniature' if name=='out_of_range' else 'handheld')
    receiver=install(sensors,'foe2','cipherlight_receiver')
    return dict(config_version=1,countersensors=counter,devices=[sender,receiver],shares=[dict(sender='pilot',recipients=['foe2'],provenance=deepcopy(SOURCE))],
        investigate=['foe2'],policy={k:v['enum'][0] for k,v in POLICY['properties'].items()})

def plan(trials=2,name='linked_contact'):
    return dict(config_version=1,base=scene(name),cases=[dict(label='linked',changes=[]),
        dict(label='unlinked',changes=[dict(op='set',path=['shares'],value=[]),dict(op='set',path=['investigate'],value=[])])],
        trials=trials,seed=20261214,max_rounds=1,trace_trials=1,max_work=50000000)

def resume_plan():
    # Two reactive actors fit only 8 paired trials per case in max_work, so the
    # cancel/resume checkpoint is the completed first case of two.
    p=plan(8);b=p['base'];b['investigate']=[];s=b['countersensors']['sensors'];s['planning']['planners']=[]
    s['planning']['awareness']['tactics']['actors'][0]['movement']='hold'
    p['trace_trials']=0;return p
