"""Bounded fixed one-way wall contracts; dimensions remain experiment inputs."""
from copy import deepcopy
from .research_schema import obj,arr,enum,NAME,BOOL
from .engineering_schema import PROVENANCE
from .hp_spatial_schema import I
from .hp_barrier_schema import MODE
from .hp_interception_schema import SCENE as OLD_SCENE,PLAN as OLD_PLAN,LIMITS as OLD_LIMITS

ENGINE='hp-collimation-1'
TYPE='hp_collimation_job_v1'
MILESTONE='4.2-M2f-collimated-direct-packet-walls'
LIMITS=dict(OLD_LIMITS,collimated_walls=1,wall_placements=8,wall_tiles=16)
PLACEMENT=obj(dict(id=NAME,axis=I(0,2),boundary=I(1,31),low=arr(I(0,31),2,2),span=arr(I(1,16),2,2),
    protected_sign=enum(-1,1),provenance=PROVENANCE))
WALL=obj(dict(barrier=NAME,collimator=NAME,assembly=NAME,qualification_confirmed=enum(True),provenance=PROVENANCE))
ACTIVATE=obj(dict(kind=enum('activate'),barrier=NAME,placement=NAME,mode=MODE))
DEACTIVATE=obj(dict(kind=enum('deactivate'),barrier=NAME))
SWITCH=obj(dict(kind=enum('mode'),barrier=NAME,mode=MODE,free=BOOL))
ORDER=obj(dict(body=NAME,round=I(1,100),actions=arr({'oneOf':[ACTIVATE,DEACTIVATE,SWITCH]},2,1)))
POLICY=obj(dict(geometry=enum('closed_axis_aligned_voxel_faces_selected_native_direct_ray_test'),
    dimensions=enum('explicit_bounded_placement_catalogue_not_size_derived_canon_test'),
    link=enum('every_face_tile_center_45ft_closed_light_ray_smoke_rules_test'),
    endpoint_bodies=enum('exclude_emitter_and_bodies_touching_face_from_link_occlusion_test'),
    movement=enum('fixed_world_face_every_committed_route_cell_no_reattach_test'),
    timing=enum('after_movement_and_upkeep_before_ordnance_or_utilities_test'),
    stacking=enum('single_wall_no_personal_fields_or_multiwall_order_test'),
    packets=enum('qualified_direct_weapon_and_status_only_no_area_packets_test')))
SCENE=obj(dict(config_version=enum(1),interception=OLD_SCENE,walls=arr(WALL,1,1),placements=arr(PLACEMENT,8,1),orders=arr(ORDER,32),policy=POLICY))
PLAN=deepcopy(OLD_PLAN);PLAN['properties']['base']=SCENE
QUERY={'oneOf':[obj(dict(kind=enum('wall'),barrier=NAME)),obj(dict(kind=enum('projection'),barrier=NAME,placement=NAME)),
    obj(dict(kind=enum('crossing'),body=NAME,delivery=enum('physical','condition'),source=NAME,target=NAME,placement=NAME)),
    obj(dict(kind=enum('cover'),body=NAME,weapon=NAME,target=NAME)),obj(dict(kind=enum('packet'),source=NAME)),
    obj(dict(kind=enum('status_cover'),source=NAME,target=NAME))]}
EVENTS={}
for name,shape in (('wall_activate',ACTIVATE),('wall_deactivate',DEACTIVATE),('wall_mode',SWITCH)):
    value=deepcopy(shape);value['properties'].update(kind=enum(name),id=NAME,actor=NAME,round=I(1,1000000))
    value['required']+=['id','actor','round'];EVENTS[name]=value


def schema(section='plan'):
    from .hp_interception_schema import schema as old_schema
    if section not in ('scene','plan','query'):raise ValueError('section: scene/plan/query')
    value=deepcopy(dict(scene=SCENE,plan=PLAN,query=QUERY)[section])
    value.update({'$schema':'https://json-schema.org/draft/2020-12/schema','$defs':old_schema()['$defs'],
        'description':'One actual handheld projector with paid Collimator hardware, fixed one-way permeable world face, qualified direct weapon/status packets and programmable cover. Shape/link/edge policies are experiments. No personal field, area packets, multiwall/shield ordering or final dimension calibration.'})
    return value
