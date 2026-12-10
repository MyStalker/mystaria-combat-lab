"""Bounded geometric utility plans; weights are research preferences, not canon."""
from copy import deepcopy
from .research_schema import obj,arr,enum,NAME
from .engineering_schema import PROVENANCE
from .hp_spatial_schema import I,POSITION,MODE
from .hp_awareness_schema import SCENE as AWARENESS,PLAN as OLD_PLAN,OBSERVATION as KNOWLEDGE,LIMITS as OLD_LIMITS

ENGINE='hp-planning-1'
TYPE='hp_planning_job_v1'
MILESTONE='4.3-M2a-bounded-geometric-action-plans'
PRESETS=('goal','firing_position','dash_attack','conserve','hidden','report_budget')
LIMITS=dict(OLD_LIMITS,planners=8,offsets=12,candidate_plans=37,top_choices=3,goal_anchors=1024)
WEIGHTS=obj({k:I(0,1000) for k in ('attack','full_bonus','goal','closing','move_actions','movement','smoke')})
PLANNER=obj(dict(actor=NAME,offsets=arr(arr(I(-31,31),2,2),12),modes=arr(MODE,3,1),
    goal_zone={'oneOf':[NAME,enum(None)]},commitment=enum('fixed','quick','full_when_available'),weights=WEIGHTS,provenance=PROVENANCE))
POLICY=obj(dict(horizon=enum('own_ground_move_and_one_physical_opportunity_static_observed_bodies_test'),
    scoring=enum('authored_geometric_weights_no_enemy_sheets_damage_or_roll_forecast_test'),
    ties=enum('score_then_lower_move_cost_distance_position_mode_target_test'),
    goals=enum('public_zone_whole_footprint_anchor_distance_only_test'),
    execution=enum('one_native_move_recheck_fresh_postpreparation_offense_no_hidden_retry_test'),
    fallback=enum('prior_awareness_when_no_current_hostile_or_public_goal_test')))
OBSERVATION=obj(dict(awareness=KNOWLEDGE,goal_anchors=arr(POSITION,1024)))
SCENE=obj(dict(config_version=enum(1),awareness=AWARENESS,planners=arr(PLANNER,8),policy=POLICY))
PLAN=deepcopy(OLD_PLAN);PLAN['properties']['base']=SCENE
QUERY={'oneOf':[obj(dict(kind=enum('observation'),actor=NAME)),obj(dict(kind=enum('decision'),actor=NAME,phase=enum('movement','offense')))]}
TEMPLATE=obj(dict(name=enum(*PRESETS)),required=[])

def schema(section='plan'):
    from .hp_awareness_schema import schema as parent
    if section not in ('scene','plan','query','template','observation'):raise ValueError('section: scene/plan/query/template/observation')
    out=deepcopy(dict(scene=SCENE,plan=PLAN,query=QUERY,template=TEMPLATE,observation=OBSERVATION)[section])
    out.update({'$schema':'https://json-schema.org/draft/2020-12/schema','$defs':parent()['$defs'],
        'description':'Observation-only bounded geometric movement/physical-opportunity plans over native combat. Utility weights, candidate offsets, static-target horizon and public goals are research policies. No hidden sheets, damage/roll prediction, enemy replies, machine sensors, racial INT or new canon.'})
    return out
