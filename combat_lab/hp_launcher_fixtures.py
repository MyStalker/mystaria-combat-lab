"""Small sourced QI delivery fixtures; not complete engineering recipes."""
from copy import deepcopy
from .hp_area_fixtures import scene as area_scene,wall
from .character_fixtures import equipment
from .powered_fixtures import component,assembly
from .hp_launcher import MODELS

SOURCE=dict(status='experimental',source='QI mechanical launcher test; no fuel, anatomy or full recipes')


def scene(model='dedicated',loaded=True,orders=True):
    area=area_scene(orders=False);area['grenades'][0]['quantity']=6
    k=area['spatial']['encounter']['scene']['shared']['body']['kernel']
    char=next(c for c in k['characters'] if c['build']['id']=='pilot')['build']
    weight,reach,capacity=MODELS[model]
    cid='launcher_body';aid='launcher_gear';eid='launcher_equipment'
    k['engineering']['components'].append(component(cid,'grenade_launcher',weight,dict(range_feet=reach,capacity=capacity)))
    host=None;mount=None
    if model=='auxiliary':
        host='pilot_attack';mount='launcher_mount';aid='pilot_gear';eid='weapon'
        a=next(a for a in k['engineering']['assemblies'] if a['id']==aid)
        k['engineering']['components'].append(component(mount,'gadget_mount',.25,dict(capacity=1)))
        a['component_ids']+=[cid,mount];a['composite_component_ids']+=[cid,mount]
        a['modules']+=[dict(id='host_module',component_ids=['pilot_weapon'],children=[]),
            dict(id='mount_module',component_ids=[mount],children=[]),dict(id='launcher_module',component_ids=[cid],children=[])]
        a['connections']+=[dict(source='host_module',target='mount_module',kind='structure'),dict(source='mount_module',target='launcher_module',kind='structure')]
        next(e for e in char['equipment'] if e['id']==eid)['burden']+=weight+.25
    else:
        k['engineering']['assemblies'].append(assembly(aid,'pilot','weight',[cid]))
        char['equipment'].append(equipment(eid,'weight',weight))
        k['loadouts'].append(dict(actor='pilot',equipment=eid,assemblies=[aid]))
    launcher=dict(id='launcher',body='pilot',model=model,component=cid,assembly=aid,equipment=eid,
        host_weapon=host,mount=mount,compatible_host_confirmed=model=='auxiliary',slots=['blast' if loaded else None]+[None]*(capacity-1),
        qualification_confirmed=True,provenance=deepcopy(SOURCE))
    action=dict(kind='fire',launcher='launcher',slot=0,center=[6,4,0])
    actions=[action] if loaded else [dict(kind='reload',launcher='launcher',slot=0,grenade='blast'),action]
    return dict(config_version=1,area=area,launchers=[launcher],orders=[dict(body='pilot',round=1,actions=actions)] if orders else [],
        policy=dict(supply='quantity_includes_held_and_ready_reservations_test',mechanism='manual_mechanical_fixture_no_native_fuel_test',
            hands='no_held_hand_grenade_during_launcher_use_test',timing='after_paid_movement_before_utilities_test'))


def plan(trials=2):
    return dict(config_version=1,base=scene(),cases=[dict(label='ready_dedicated',changes=[])],
        trials=trials,seed=20261205,max_rounds=2,trace_trials=1,max_work=50000000)


def cover_plan():
    p=plan();a=p['base']['area'];a['grenades'][0]['radius_cells']=3
    p['base']['orders'][0]['actions'][0]['center']=[4,4,0]
    p['cases'].append(dict(label='shared_stonewall',changes=[dict(op='set',path=['area','walls'],value=[wall([[5,y,z] for y in range(8) for z in range(3)],hp=1)])]))
    return p


def resume_plan():
    p=plan(32);p['max_rounds']=1;p['trace_trials']=0;return p
