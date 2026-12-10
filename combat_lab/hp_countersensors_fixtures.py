"""Conditional countersensor controls; module Weight, recipe and tariff are not canon."""
from copy import deepcopy
from .hp_sensors_fixtures import scene as sensor_scene,kernel
from .hp_countersensors_schema import POLICY,PRESETS
from .character_fixtures import equipment
from .powered_fixtures import component,assembly

SOURCE=dict(status='experimental',source='M1d countersensor fixture; Weight, recipe, tariff and size conditional')

def catalogue():return [dict(name=n,description=d) for n,d in zip(PRESETS,[
    'A QV handheld mana countersensor on a personal-size body (tier 4) defeats a QIII Mana Sensor; no contact or investigation.',
    'A QIII handheld mana countersensor (tier 2) loses to the QIII Mana Sensor; the contact and investigation remain.',
    'A QIV handheld countersensor (tier 3) equals the QIII sensor; the declared equal-tier policy decides.',
    'An acoustic countersensor does not defeat a Mana Sensor sample.',
    'A QV handheld acoustic countersensor defeats a QIII Echosounder.'])]

def install(sensors,owner='foe',modality='mana',quality=5,cid='cloak',size='handheld'):
    """Add one actual owned, equipped countersensor module and return its binding."""
    k=kernel(sensors['planning']);prefix=f'{owner}_{cid}'
    # Unsourced Weight: borrows the .25 QI handheld supporting-module reference.
    part=component(prefix+'_module','countersensor',.25*max(1,quality));part.update(quality=quality,size=size,provenance=deepcopy(SOURCE))
    k['engineering']['components'].append(part)
    rig=assembly(prefix+'_assembly',owner,'weight',[part['id']]);rig['modules']=[dict(id=part['id']+'_unit',component_ids=[part['id']],children=[])]
    k['engineering']['assemblies'].append(rig)
    b=next(c for c in k['characters'] if c['build']['id']==owner)['build'];b['equipment'].append(equipment(prefix+'_equipment','weight',part['finished_weight']))
    k['loadouts'].append(dict(actor=owner,equipment=prefix+'_equipment',assemblies=[rig['id']]))
    return dict(id=cid,owner=owner,modality=modality,component=part['id'],assembly=rig['id'],equipment=prefix+'_equipment',qualification_confirmed=True,provenance=deepcopy(SOURCE))

def scene(name='mana_concealed'):
    if name not in PRESETS:raise ValueError('unknown countersensor template')
    sensors=sensor_scene('echo_contact' if name=='echo_concealed' else 'mana_contact')
    quality=dict(mana_concealed=5,mana_outmatched=3,equal_tier=4,wrong_modality=5,echo_concealed=5)[name]
    modality='mana' if name in ('mana_concealed','mana_outmatched','equal_tier') else 'acoustic'
    device=install(sensors,'foe',modality,quality)
    return dict(config_version=1,sensors=sensors,countersensors=[device],target_sizes=[dict(body='foe',size='personal',provenance=deepcopy(SOURCE))],
        policy={k:v['enum'][0] for k,v in POLICY['properties'].items()})

def plan(trials=2,name='mana_concealed'):
    return dict(config_version=1,base=scene(name),cases=[dict(label='countersensors',changes=[]),
        dict(label='exposed',changes=[dict(op='set',path=['countersensors'],value=[])])],
        trials=trials,seed=20261211,max_rounds=1,trace_trials=1,max_work=50000000)

def resume_plan():
    p=plan(32);s=p['base']['sensors'];s['investigate']=[];s['planning']['planners']=[]
    s['planning']['awareness']['tactics']['actors'][0]['movement']='hold'
    p['cases']=p['cases'][:1];p['trace_trials']=0;return p
