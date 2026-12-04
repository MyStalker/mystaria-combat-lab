"""Current-HP bounded geometry, separate from historical wound-based spatial-1."""
from copy import deepcopy
from .research_schema import obj,arr,enum,NAME,BOOL,PATCH,schema as expressions
from .engineering_schema import PROVENANCE
from .encounter_schema import SCENARIO

ENGINE='hp-spatial-1'
TYPE='hp_spatial_job_v1'
MILESTONE='4.2-M1-position-movement-range-visibility'
LIMITS=dict(width=32,height=32,levels=8,voxels=8192,body_voxels=16,orders=96,cases=4,trials=1000,rounds=100,
    encounters=4000,construction_steps=2000000,geometry_steps=250000,work=50000000,
    payload_bytes=240000,result_bytes=8388608,trace_events=96,trace_bytes=65536)
I=lambda low,high:dict(type='integer',minimum=low,maximum=high)
N=dict(type='number',minimum=0,maximum=1e6)
POSITION=arr(I(0,31),3,3)
MODE=enum('walk','dash','double_dash')
COLUMN=obj(dict(x=I(0,31),y=I(0,31),floor=I(0,7),wall=I(0,8),opaque=BOOL,smoke=BOOL,cost=I(1,4)))
WORLD=obj(dict(width=I(1,32),height=I(1,32),levels=I(1,8),tile_feet=enum(5),columns=arr(COLUMN,1024)))
BODY=obj(dict(body=NAME,position=POSITION,width=I(1,4),depth=I(1,4),height=I(1,4),
    travel=enum('ground','flight'),character_speed_feet=N,flight_qualified=BOOL,provenance=PROVENANCE))
DELIVERY=obj(dict(body=NAME,kind=enum('physical','condition','counter','wake','support'),source=NAME,
    range_feet=N,requires_sight=BOOL,smoke_sense=BOOL,
    smoke_sense_permission={'oneOf':[NAME,enum(None)]},provenance=PROVENANCE))
ORDER=obj(dict(body=NAME,round=I(1,100),destination=POSITION,mode=MODE))
POLICY=obj(dict(grid=enum('five_foot_orthogonal_voxels_test'),
    rays=enum('closed_supercover_first_clear_nearest_test'),
    movement=enum('one_controller_walk0_dash1_double2_test'),
    movement_timing=enum('turn_start_before_utilities_test'),
    dash=enum('double_then_double_hp_prototype_test'),
    statuses=enum('one_half_for_either_controller_or_body_test'),
    step_height=enum('one_vertical_cell_per_ground_step_test'),
    defeated_bodies=enum('retain_solid_footprints_test'),
    occupied_bodies=enum('pilot_follows_actual_occupied_shell_test'),
    remote_links=enum('rated_clear_solid_path_at_action_endpoints_test'),
    flight_upkeep=enum('pay_each_actual_airborne_body_turn_test'),
    airborne_failure=enum('reject_missing_fall_resolution_test'),
    knowledge=enum('scripted_known_map_no_tactical_ai_test')))
SCENE=obj(dict(config_version=enum(1),encounter=SCENARIO,world=WORLD,bodies=arr(BODY,16,2),
    deliveries=arr(DELIVERY,64,1),orders=arr(ORDER,96),policy=POLICY))
PLAN=obj(dict(config_version=enum(1),base=SCENE,cases=arr(obj(dict(label=NAME,changes=PATCH)),4,1),
    trials=I(2,1000),seed=I(0,4294967295),max_rounds=I(1,100),trace_trials=I(0,1),max_work=I(1,50000000)))
QUERY={'oneOf':[
    obj(dict(kind=enum('path'),body=NAME,destination=POSITION,mode=MODE)),
    obj(dict(kind=enum('delivery','visibility'),body=NAME,delivery=enum('physical','condition','counter','wake','support'),source=NAME,target=NAME))]}
MOVE=obj(dict(kind=enum('move'),id=NAME,actor=NAME,body=NAME,round=I(1,1000000),destination=POSITION,mode=MODE))


def schema(section='plan'):
    if section not in ('scene','plan','query'):raise ValueError('section: scene/plan/query')
    value=deepcopy(dict(scene=SCENE,plan=PLAN,query=QUERY)[section])
    value.update({'$schema':'https://json-schema.org/draft/2020-12/schema',
        '$defs':{'expression':expressions('expression')['$defs']['expression']},
        'description':'Current HP/d20 map geometry and paid movement over frozen encounter-1. Grid, movement allowance, qualified speeds/footprints/ranges and ray ordering are explicit test inputs; no area/tactical engine claim.'})
    return value
