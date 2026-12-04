"""Opt-in physical grenade bursts and pre-existing Stonewall test profiles."""
from copy import deepcopy
from .research_schema import obj,arr,enum,NAME,BOOL
from .engineering_schema import PROVENANCE
from .hp_spatial_schema import SCENE as SPATIAL,PLAN as OLD_PLAN,POSITION,I,N

ENGINE='hp-area-1'
TYPE='hp_area_job_v1'
MILESTONE='4.2-M2a-grenade-bursts-stonewall'
from .hp_spatial_schema import LIMITS as OLD_LIMITS
LIMITS=dict(OLD_LIMITS,grenades=16,grenade_orders=32,walls=8,wall_cells=128,radius_cells=6)
GRENADE=obj(dict(id=NAME,body=NAME,quantity=I(1,8),held=BOOL,printed_accuracy=N,power=N,ap=N,
    variant=enum('anti_armor','anti_infantry'),radius_cells=I(1,6),range_feet=enum(30),
    qualification_confirmed=enum(True),provenance=PROVENANCE))
WALL=obj(dict(id=NAME,cells=arr(POSITION,128,1),hp=dict(type='number',minimum=1e-9,maximum=1e6),
    armor=N,provenance=PROVENANCE))
ORDER=obj(dict(body=NAME,round=I(1,100),grenade=NAME,center=POSITION,draw=BOOL))
POLICY=obj(dict(shape=enum('closed_voxel_center_sphere_test'),
    propagation=enum('solid_ray_snapshot_no_body_shielding_test'),
    wall_damage=enum('armor_then_coverage_half_then_floor_test'),
    wall_destruction=enum('remove_whole_nonbearing_wall_only_at_zero_test'),
    cockpit=enum('preblast_closed_intact_cover_breached_bonus_test'),
    grenade_check=enum('shared_roll_and_confirmation_current_hp_test'),
    anti_armor_half=enum('armor_then_half_then_floor_test'),
    timing=enum('after_paid_movement_before_utilities_test')))
SCENE=obj(dict(config_version=enum(1),spatial=SPATIAL,grenades=arr(GRENADE,16),walls=arr(WALL,8),
    orders=arr(ORDER,32),policy=POLICY))
PLAN=deepcopy(OLD_PLAN);PLAN['properties']['base']=SCENE
QUERY=obj(dict(grenade=NAME,center=POSITION))
ROLLS=arr(obj(dict(body=NAME,rolls=arr(I(1,20),2,2))),16,2)
DRAW=obj(dict(kind=enum('grenade_draw'),id=NAME,actor=NAME,round=I(1,1000000),grenade=NAME))
THROW=obj(dict(kind=enum('grenade_throw'),id=NAME,actor=NAME,round=I(1,1000000),grenade=NAME,
    center=POSITION,roll=I(1,20),confirmation=I(1,20),target_rolls=ROLLS))


def schema(section='plan'):
    from .hp_spatial_schema import schema as old_schema
    if section not in ('scene','plan','query'):raise ValueError('section: scene/plan/query')
    value=deepcopy(dict(scene=SCENE,plan=PLAN,query=QUERY)[section])
    value.update({'$schema':'https://json-schema.org/draft/2020-12/schema','$defs':old_schema()['$defs'],
        'description':'Conditional physical grenade inventory, scripted bursts and pre-existing nonbearing Stonewall durability; no spell, projector, formation or collision qualification.'})
    return value
