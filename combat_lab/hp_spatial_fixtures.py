"""Explicit small-map qualification controls, not full racial/weapon profiles."""
from copy import deepcopy
from .encounter_fixtures import scenario as encounter_scene
from .machine_construction import part_profile

SOURCE=dict(status='experimental',source='4.2-M1 qualified footprint/range/speed research control')


def scene(mode='remote',orders=True):
    e=encounter_scene()
    if mode!='remote':
        from .shared_burning_fixtures import scene as body_scene
        from .encounter_fixtures import clone_foe
        e['scene']=body_scene(mode=mode,power=80);clone_foe(e['scene'],'foe2','red')
        if mode=='autonomous':e['strategies'][0]['actor']='mech'
    positions=dict(mech=[1,1,0],pilot=[1,1,0] if mode=='occupied' else [1,5,0],foe=[6,1,0],foe2=[6,5,0])
    bodies=[dict(body=b,position=p,width=1,depth=1,height=1,travel='ground',
        character_speed_feet=0 if b=='mech' else 30,flight_qualified=False,provenance=deepcopy(SOURCE)) for b,p in positions.items()]
    deliveries=[dict(body=st['body'],kind=st['kind'],source=st['weapon'],range_feet=80,requires_sight=True,
        smoke_sense=False,smoke_sense_permission=None,provenance=deepcopy(SOURCE)) for st in e['strategies']]
    return dict(config_version=1,encounter=e,world=dict(width=10,height=8,levels=3,tile_feet=5,columns=[]),
        bodies=bodies,deliveries=deliveries,
        orders=[dict(body='mech',round=2 if mode=='autonomous' else 1,destination=[3,1,0],mode='walk')] if orders else [],
        policy=dict(grid='five_foot_orthogonal_voxels_test',rays='closed_supercover_first_clear_nearest_test',
            movement='one_controller_walk0_dash1_double2_test',movement_timing='turn_start_before_utilities_test',dash='double_then_double_hp_prototype_test',
            statuses='one_half_for_either_controller_or_body_test',step_height='one_vertical_cell_per_ground_step_test',
            defeated_bodies='retain_solid_footprints_test',occupied_bodies='pilot_follows_actual_occupied_shell_test',
            remote_links='rated_clear_solid_path_at_action_endpoints_test',
            flight_upkeep='pay_each_actual_airborne_body_turn_test',airborne_failure='reject_missing_fall_resolution_test',
            knowledge='scripted_known_map_no_tactical_ai_test'))


def column(x,y,**values):
    return dict(dict(x=x,y=y,floor=0,wall=0,opaque=False,smoke=False,cost=1),**values)


def wall_case(p):
    return [dict(op='set',path=['world','columns'],value=[column(4,y,wall=3,opaque=True) for y in range(p['base']['world']['height'])])]


def plan(trials=2):
    return dict(config_version=1,base=scene(),cases=[dict(label='open',changes=[])],
        trials=trials,seed=20261204,max_rounds=2,trace_trials=1,max_work=50000000)


def flying_scene():
    s=scene();k=s['encounter']['scene']['shared']['body']['kernel'];m=k['machines'][0]
    for p in m['recipe']['components']:
        if p['id']=='chassis':p['material']='Adamantite'
        if p['id']=='engine':p['variant']='rotor'
        profile=part_profile(p);c=next(c for c in k['engineering']['components'] if c['id']==p['id'])
        c.update(material=p['material'],quality=p['quality'],finished_weight=profile['weight'])
        ratings={r['name']:r['value'] for r in c['ratings']}
        for key in ('sustained','burst','mp'):ratings[key]=profile[key]
        c['ratings']=[dict(name=n,value=v) for n,v in ratings.items()]
    next(b for b in s['bodies'] if b['body']=='mech')['travel']='flight'
    s['orders'][0]['destination']=[3,1,2]
    for st in s['encounter']['strategies']:
        if st['actor'] in ('foe','foe2'):
            actor=st['actor'];body=st['body'];st.clear();st.update(kind='hold',actor=actor,body=body)
    return s
