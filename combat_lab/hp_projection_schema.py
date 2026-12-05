"""Projected ally/object fields and programmable directional cover; old modes frozen."""
from copy import deepcopy
from .research_schema import obj,arr,enum,NAME,BOOL
from .engineering_schema import PROVENANCE
from .hp_barrier_schema import SCENE as OLD_SCENE,PLAN as OLD_PLAN,LIMITS as OLD_LIMITS,MODE
from .hp_spatial_schema import I,POSITION

ENGINE='hp-projection-1'
TYPE='hp_projection_job_v1'
MILESTONE='4.2-M2d-projected-fields-programmable-cover'
LIMITS=dict(OLD_LIMITS,cover_features=32,cover_cells=256,cover_tiers=8,cover_expression_steps=4096,cover_bonus=20)
ACTIVATE=obj(dict(kind=enum('activate'),barrier=NAME,target=NAME,willing_confirmed=enum(True),mode=MODE))
DEACTIVATE=obj(dict(kind=enum('deactivate'),barrier=NAME))
SWITCH=obj(dict(kind=enum('mode'),barrier=NAME,mode=MODE,free=BOOL))
ORDER=obj(dict(body=NAME,round=I(1,100),actions=arr({'oneOf':[ACTIVATE,DEACTIVATE,SWITCH]},2,1)))
COVER=obj(dict(tiers=arr(obj(dict(id=NAME,bonus={'$ref':'#/$defs/expression'},provenance=PROVENANCE)),8),
    features=arr(obj(dict(id=NAME,tier=NAME,cells=arr(POSITION,64,1),axis=I(0,2),incoming_sign=enum(-1,0,1),
        partial_obstacle_confirmed=enum(True),provenance=PROVENANCE)),32),
    ranged=arr(obj(dict(body=NAME,weapon=NAME,qualification_confirmed=enum(True),provenance=PROVENANCE)),64)))
POLICY=obj(dict(anchors=enum('self_willing_ally_or_allied_unoccupied_one_voxel_object_test'),
    light=enum('closed_center_rays_smoke_transparent_solids_transmit_light_test'),
    continuity=enum('every_committed_movement_path_cell_and_event_no_reattach_test'),
    cover=enum('qualified_partial_overlay_selected_ray_best_bonus_test'),
    cover_movement=enum('partial_overlay_does_not_change_existing_movement_test'),
    cover_roll=enum('direct_ranged_hit_and_confirmation_only_no_armor_or_agility_stat_test')))
SCENE=obj(dict(config_version=enum(1),barrier=OLD_SCENE,orders=arr(ORDER,32),cover=COVER,policy=POLICY))
PLAN=deepcopy(OLD_PLAN);PLAN['properties']['base']=SCENE
QUERY={'oneOf':[obj(dict(kind=enum('field'),barrier=NAME)),
    obj(dict(kind=enum('projection'),barrier=NAME,target=NAME)),
    obj(dict(kind=enum('cover'),body=NAME,weapon=NAME,target=NAME))]}
EVENTS={}
for name,shape in (('projection_activate',ACTIVATE),('projection_deactivate',DEACTIVATE),('projection_mode',SWITCH)):
    value=deepcopy(shape);value['properties'].update(kind=enum(name),id=NAME,actor=NAME,round=I(1,1000000))
    value['required']+=['id','actor','round'];EVENTS[name]=value


def schema(section='plan'):
    from .hp_barrier_schema import schema as old_schema
    if section not in ('scene','plan','query'):raise ValueError('section: scene/plan/query')
    value=deepcopy(dict(scene=SCENE,plan=PLAN,query=QUERY)[section])
    value.update({'$schema':'https://json-schema.org/draft/2020-12/schema','$defs':old_schema()['$defs'],
        'description':'Handheld projected self/willing ally/allied object fields and bounded programmable directional cover. Cover numbers/overlay geometry are explicit tests; no hostile anchors, status/area interception, walls or shield-order claim.'})
    return value
