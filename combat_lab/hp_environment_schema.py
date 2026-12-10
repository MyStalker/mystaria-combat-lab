"""Strict opt-in environmental incidents; no automatic structural collapse model."""
from copy import deepcopy
from .research_schema import obj, arr, enum, NAME
from .engineering_schema import PROVENANCE
from .hp_spatial_schema import I, POSITION
from .hp_defense_schema import SCENE as DEFENSE, PLAN as OLD_PLAN, LIMITS as OLD_LIMITS

ENGINE='hp-environment-1'
TYPE='hp_environment_job_v1'
MILESTONE='4.2-M2k-environmental-incidents-and-buried'
LIMITS=dict(OLD_LIMITS,hazards=16,responses=16,clear_orders=64,hazard_cells=128)
NUMBER=lambda low,high:dict(type='number',minimum=low,maximum=high)
FALL=obj(dict(id=NAME,kind=enum('fall'),round=I(1,100),body=NAME,
    distance_feet=NUMBER(0,10000),deep_water=dict(type='boolean'),provenance=PROVENANCE))
RESPONSE=obj(dict(body=NAME,destination=POSITION,provenance=PROVENANCE))
COLLAPSE=obj(dict(id=NAME,kind=enum('collapse'),round=I(1,100),cells=arr(POSITION,128,1),
    raw_impact=NUMBER(0,1000000),hazard_dc=NUMBER(-100,100),
    debris=enum('none','minor','substantial','room','building','monumental'),density=enum('thin','medium','dense'),
    cover_cells=arr(POSITION,128),responses=arr(RESPONSE,16),provenance=PROVENANCE))
HAZARD={'oneOf':[FALL,COLLAPSE]}
CLEAR=obj(dict(round=I(1,100),actor=NAME,target=NAME,kind=enum('struggle','rescue'),
    actions=I(1,2),material_access_confirmed=dict(type='boolean'),provenance=PROVENANCE))
POLICY=obj(dict(timing=enum('once_per_round_before_first_spatial_move_then_paid_clearing_after_native_start_test'),
    threshold=enum('impact_then_new_burial_current_hp_floor_and_reductions_only_test'),
    avoidance=enum('one_reflex_actual_ground_route_speed_sorted_body_no_teleport_test'),
    cover=enum('qualified_actual_cover_voxels_half_impact_and_buildup_no_automatic_barrier_test'),
    rubble=enum('retained_incident_geometry_separate_from_restraint_no_automatic_solid_map_test'),
    break_choice=enum('decline','use_dormant_status_break'),
    pressure=enum('native_net_pressure_cap_three_no_new_counterpressure_source_test')))
SCENE=obj(dict(config_version=enum(1),defense=DEFENSE,hazards=arr(HAZARD,16),clearing=arr(CLEAR,64),policy=POLICY))
PLAN=deepcopy(OLD_PLAN);PLAN['properties']['base']=SCENE
QUERY={'oneOf':[obj(dict(kind=enum('fall'),distance_feet=NUMBER(0,10000),deep_water=dict(type='boolean'))),
    obj(dict(kind=enum('hazard'),hazard=NAME)),obj(dict(kind=enum('burial'),body=NAME))]}

def schema(section='plan'):
    from .hp_defense_schema import schema as parent
    if section not in ('scene','plan','query'):raise ValueError('section: scene/plan/query')
    out=deepcopy(dict(scene=SCENE,plan=PLAN,query=QUERY)[section])
    out.update({'$schema':'https://json-schema.org/draft/2020-12/schema','$defs':parent()['$defs'],
        'description':'Source-qualified scheduled fall impacts and natural collapse incidents with physical Buried and paid clearing over combined defenses. Incident distance/DC/cover/impact and unresolved sequencing are explicit inputs/tests. No automatic flight failure, aimed drops, structural support solver or hourly recovery.'})
    return out
