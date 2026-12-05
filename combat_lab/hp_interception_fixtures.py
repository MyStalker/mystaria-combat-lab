"""Typed condition and physical blast controls with explicit research policies."""
from copy import deepcopy
from .hp_projection_fixtures import scene as projection_scene
from .hp_barrier_fixtures import SOURCE
from .hp_area_fixtures import scene as area_scene


def policy():
    return dict(status_order='native_delivery_and_critical_then_br_before_threshold_test',hybrid='one_charge_independent_damage_raw_and_status_buildup_test',
        area_origin='burst_center_outside_target_footprint_test',area_miss='frozen_half_damage_miss_passes_without_interception_test',
        area_timing='all_recipient_fields_and_payments_before_any_blast_damage_test',area_cover='no_inferred_partial_cover_or_spell_save_bonus_test',
        controls='after_movement_upkeep_controls_then_ordnance_test',ongoing='no_retroactive_tick_or_counter_interception_test')


def scene(source='fire',delivery='hybrid',orders=True,cover=True):
    p=projection_scene(orders=orders,cover=cover);spatial=p['barrier']['launcher']['area']['spatial'];scenario=spatial['encounter'];body=scenario['scene']
    for names in (body['burning_qualified'],body['shared']['sonic_qualified']):
        if 'foe2' not in names:names.append('foe2')
    sources=body['sources']+body['shared']['sources'];actual=next(s for s in sources if s['id']==source);actual['delivery']=delivery
    mode='energy' if source in ('fire','freeze') else 'kinetic';p['barrier']['barriers'][0]['mode']=mode
    if orders:p['orders'][0]['actions'][0]['mode']=mode
    st=next(s for s in scenario['strategies'] if s['body']=='foe');st.pop('weapon');st.update(kind='condition',source=source,binding_part='arm' if source=='binding' else None)
    delivery_profile=deepcopy(next(x for x in spatial['deliveries'] if x['body']=='foe' and x['kind']=='physical'))
    delivery_profile.update(kind='condition',source=source);spatial['deliveries'].append(delivery_profile)
    return dict(config_version=1,projection=p,packets=[dict(source=source,status_type='energy' if source in ('fire','freeze') else 'physical',
        cover_eligible=True,crossing_qualified=True,provenance=deepcopy(SOURCE))],policy=policy())


def area_scene_control(orders=True,variant='anti_armor'):
    d=scene(orders=orders);d['packets']=[];p=d['projection'];p['barrier']['barriers'][0]['mode']='kinetic'
    if orders:p['orders'][0]['actions'][0]['mode']='kinetic'
    a=p['barrier']['launcher']['area'];e=a['spatial']['encounter']
    st=next(s for s in e['strategies'] if s['body']=='foe');st.clear();st.update(kind='hold',actor='foe',body='foe')
    g=deepcopy(area_scene(held=True,orders=False)['grenades'][0]);g.update(body='foe',variant=variant,ap=0 if variant=='anti_infantry' else 10)
    a['grenades']=[g];a['orders']=[dict(body='foe',round=1,grenade=g['id'],center=[4,5,0],draw=False)] if orders else []
    return d


def plan(trials=2,area=False):
    return dict(config_version=1,base=area_scene_control() if area else scene(),cases=[dict(label='guarded',changes=[]),
        dict(label='inactive',changes=[dict(op='set',path=['projection','orders'],value=[])])],
        trials=trials,seed=20261205,max_rounds=2,trace_trials=1,max_work=50000000)


def resume_plan():
    p=plan(32);p['cases']=p['cases'][:1];p['max_rounds']=1;p['trace_trials']=0;return p


def sonic_scene(orders=False):
    d=scene(orders=orders);p=d['projection'];spatial=p['barrier']['launcher']['area']['spatial'];e=spatial['encounter'];body=e['scene'];k=body['shared']['body']['kernel']
    next(c for c in k['engineering']['components'] if c['id']=='mech_weapon')['classification']='sonic_projector'
    body['sources']=[s for s in body['sources'] if s['id']!='flame']
    body['shared']['sources'].append(dict(kind='mounted',id='sonic',body='mech',weapon='mounted',status='sonic',delivery='hybrid',power=80,qualification_confirmed=True))
    st=next(s for s in e['strategies'] if s['body']=='foe');st.clear();st.update(kind='hold',actor='foe',body='foe')
    st=next(s for s in e['strategies'] if s['body']=='mech');st.clear();st.update(kind='condition',actor='pilot',body='mech',source='sonic',targets=['foe2'],actions=1,allow_friendly=True,target_state='living',access_confirmed=True,binding_part=None)
    delivery=deepcopy(next(x for x in spatial['deliveries'] if x['body']=='mech'));delivery.update(kind='condition',source='sonic');spatial['deliveries'].append(delivery)
    p['barrier']['barriers'][0]['mode']='kinetic'
    if orders:p['orders'][0]['actions'][0]['mode']='kinetic'
    d['packets']=[dict(source='sonic',status_type='physical',cover_eligible=True,crossing_qualified=True,provenance=deepcopy(SOURCE))]
    return d


def launcher_scene_control(orders=True):
    from .powered_fixtures import component,assembly
    from .character_fixtures import equipment
    from .hp_launcher_fixtures import SOURCE as LAUNCHER_SOURCE
    d=area_scene_control(orders=orders);l=d['projection']['barrier']['launcher'];a=l['area'];k=a['spatial']['encounter']['scene']['shared']['body']['kernel']
    a['grenades'][0]['held']=False;a['orders']=[]
    k['engineering']['components'].append(component('burst_launcher','grenade_launcher',4,dict(range_feet=120,capacity=1)))
    k['engineering']['assemblies'].append(assembly('burst_gear','foe','weight',['burst_launcher']))
    next(c['build'] for c in k['characters'] if c['build']['id']=='foe')['equipment'].append(equipment('burst_equipment','weight',4))
    k['loadouts'].append(dict(actor='foe',equipment='burst_equipment',assemblies=['burst_gear']))
    l['launchers']=[dict(id='launcher',body='foe',model='dedicated',component='burst_launcher',assembly='burst_gear',equipment='burst_equipment',
        host_weapon=None,mount=None,compatible_host_confirmed=False,slots=['blast'],qualification_confirmed=True,provenance=deepcopy(LAUNCHER_SOURCE))]
    l['orders']=[dict(body='foe',round=1,actions=[dict(kind='fire',launcher='launcher',slot=0,center=[4,5,0])])] if orders else []
    return d
