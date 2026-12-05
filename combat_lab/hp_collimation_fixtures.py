"""Conditional Collimator hardware and fixed-face direct-packet controls."""
from copy import deepcopy
from .hp_interception_fixtures import scene as status_scene
from .hp_projection_fixtures import scene as weapon_scene
from .hp_barrier_fixtures import SOURCE
from .powered_fixtures import component,assembly


def scene(orders=True,status=True,source='fire',delivery='hybrid',cover=False,inner=None):
    inner=deepcopy(inner) if inner is not None else status_scene(source=source,delivery=delivery,orders=False,cover=cover)
    p=inner['projection'];p['orders']=[];spatial=p['barrier']['launcher']['area']['spatial'];e=spatial['encounter'];k=e['scene']['shared']['body']['kernel']
    next(b for b in spatial['bodies'] if b['body']=='pilot')['position']=[2,2,0]
    c=component('wall_collimator','collimator',.25,dict(range_multiplier=1.5));k['engineering']['components'].append(c)
    a=assembly('collimator_attachment','pilot','weight',[c['id']]);a['modules']=[dict(id='collimator_module',component_ids=[c['id']],children=[])]
    k['engineering']['assemblies'].append(a)
    next(x for x in k['loadouts'] if x['equipment']=='barrier_equipment')['assemblies'].append(a['id'])
    next(x for b in k['characters'] if b['build']['id']=='pilot' for x in b['build']['equipment'] if x['id']=='barrier_equipment')['burden']+=.25
    if not status:
        template=weapon_scene(orders=False)['barrier']['launcher']['area']['spatial']['encounter']
        e['strategies']=[deepcopy(next(t for t in template['strategies'] if t['body']==s['body'])) if s['body']=='foe' else s for s in e['strategies']]
        inner['packets']=[];p['barrier']['barriers'][0]['mode']='kinetic'
    mode=p['barrier']['barriers'][0]['mode']
    return dict(config_version=1,interception=inner,walls=[dict(barrier='ward',collimator=c['id'],assembly=a['id'],qualification_confirmed=True,provenance=deepcopy(SOURCE))],
        placements=[dict(id='screen',axis=0,boundary=5,low=[5,0],span=[1,1],protected_sign=-1,provenance=deepcopy(SOURCE))],
        orders=[dict(body='pilot',round=1,actions=[dict(kind='activate',barrier='ward',placement='screen',mode=mode)])] if orders else [],
        policy=dict(geometry='closed_axis_aligned_voxel_faces_selected_native_direct_ray_test',dimensions='explicit_bounded_placement_catalogue_not_size_derived_canon_test',
            link='every_face_tile_center_45ft_closed_light_ray_smoke_rules_test',endpoint_bodies='exclude_emitter_and_bodies_touching_face_from_link_occlusion_test',
            movement='fixed_world_face_every_committed_route_cell_no_reattach_test',timing='after_movement_and_upkeep_before_ordnance_or_utilities_test',
            stacking='single_wall_no_personal_fields_or_multiwall_order_test',packets='qualified_direct_weapon_and_status_only_no_area_packets_test'))


def plan(trials=2,status=True):
    return dict(config_version=1,base=scene(status=status),cases=[dict(label='wall',changes=[]),dict(label='inactive',changes=[dict(op='set',path=['orders'],value=[])])],
        trials=trials,seed=20261205,max_rounds=2,trace_trials=1,max_work=50000000)


def resume_plan():
    p=plan(32);p['cases']=p['cases'][:1];p['max_rounds']=1;p['trace_trials']=0;return p
