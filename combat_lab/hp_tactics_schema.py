"""Bounded observer-local reactive physical tactics; no implied sensor/AI canon."""
from copy import deepcopy
from .research_schema import obj,arr,enum,NAME,BOOL
from .engineering_schema import PROVENANCE
from .hp_spatial_schema import I,POSITION,WORLD
from .hp_scenario_schema import SCENE as SCENARIO,PLAN as OLD_PLAN,LIMITS as OLD_LIMITS

ENGINE='hp-tactics-1'
TYPE='hp_tactics_job_v1'
MILESTONE='4.3-M1a-local-vision-and-reactive-physical-policies'
PRESETS=('visible','hidden','waypoint','approach','retreat')
LIMITS=dict(OLD_LIMITS,reactive_actors=8,waypoints=16,decision_records=96,policy_geometry_steps=250000)
NUMBER=lambda lo,hi:dict(type='number',minimum=lo,maximum=hi)
ACTOR=obj(dict(actor=NAME,vision_range_feet=NUMBER(0,1000),vision_qualified=BOOL,
    movement=enum('hold','waypoints','approach_visible','retreat_visible'),movement_mode=enum('walk','dash','double_dash'),
    waypoints=arr(POSITION,16),weapon={'oneOf':[NAME,enum(None)]},attack_actions=I(1,2),
    target_rule=enum('nearest_visible','first_visible'),provenance=PROVENANCE))
PROFILE=obj(dict(width=I(1,4),depth=I(1,4),height=I(1,4),travel=enum('ground','flight')))
VISIBLE=obj(dict(id=NAME,team=NAME,position=POSITION,profile=PROFILE,targetable=BOOL))
DELIVERY=obj(dict(range_feet=NUMBER(0,1000000),smoke_sense=BOOL))
OWN=obj(dict(team=NAME,position=POSITION,profile=PROFILE,can_act=BOOL,speed_feet=NUMBER(0,1000000),half_movement=BOOL,
    actions_remaining=I(0,2),offensive_used=BOOL,weapon_available=BOOL,weapon_delivery={'oneOf':[DELIVERY,enum(None)]}))
OBSERVATION=obj(dict(actor=NAME,round=I(0,100),own=OWN,visible=arr(VISIBLE,15),world=WORLD,waypoint_index=I(0,16)))
POLICY=obj(dict(knowledge=enum('observer_own_state_visible_bodies_and_authored_public_static_map_only_test'),
    vision=enum('qualified_biological_normal_vision_native_closed_rays_smoke_and_bound_eyes_test'),
    decisions=enum('pure_observation_only_stable_policy_no_rng_future_or_hidden_sheet_test'),
    movement=enum('observed_geometry_candidates_native_actual_recheck_no_hidden_block_retry_test'),
    offense=enum('one_owned_zero_mp_physical_source_visible_target_no_postroll_retry_test'),
    timing=enum('movement_after_body_clocks_offense_after_native_start_controls_test')))
SCENE=obj(dict(config_version=enum(1),scenario=SCENARIO,actors=arr(ACTOR,8),policy=POLICY))
PLAN=deepcopy(OLD_PLAN);PLAN['properties']['base']=SCENE
QUERY={'oneOf':[obj(dict(kind=enum('observation'),actor=NAME)),
    obj(dict(kind=enum('decision'),actor=NAME,phase=enum('movement','offense')))]}
TEMPLATE=obj(dict(name=enum(*PRESETS)),required=[])

def schema(section='plan'):
    from .hp_scenario_schema import schema as parent
    if section not in ('scene','plan','query','template','observation'):raise ValueError('section: scene/plan/query/template/observation')
    out=deepcopy(dict(scene=SCENE,plan=PLAN,query=QUERY,template=TEMPLATE,observation=OBSERVATION)[section])
    out.update({'$schema':'https://json-schema.org/draft/2020-12/schema','$defs':parent()['$defs'],
        'description':'Observer-local biological normal vision and bounded reactive ground movement/zero-MP physical attacks over actual scenario combat. Public static map and visibility are explicit test policies. No machine sensors/team communication, spells, hidden knowledge, lookahead or new racial/Prismind intelligence equivalence.'})
    return out
