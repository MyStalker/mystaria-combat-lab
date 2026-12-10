"""Reusable objective scenarios; all victory predicates are explicit research data."""
from copy import deepcopy
from .research_schema import obj,arr,enum,NAME
from .engineering_schema import PROVENANCE
from .hp_spatial_schema import I,POSITION
from .hp_environment_schema import SCENE as ENVIRONMENT,PLAN as OLD_PLAN,LIMITS as OLD_LIMITS

ENGINE='hp-scenario-1'
TYPE='hp_scenario_job_v1'
MILESTONE='4.2-M3a-reusable-scenarios-and-objectives'
PRESETS=('open','corridor','urban','fort','escort','retreat')
LIMITS=dict(OLD_LIMITS,zones=16,zone_cells=128,objectives=8)
SUBJECTS=arr(NAME,16,1)
ZONE=obj(dict(id=NAME,cells=arr(POSITION,128,1),provenance=PROVENANCE))
GOAL={'oneOf':[
    obj(dict(id=NAME,team=NAME,kind=enum('reach'),zone=NAME,subjects=SUBJECTS)),
    obj(dict(id=NAME,team=NAME,kind=enum('escort'),zone=NAME,subjects=SUBJECTS,escorts=SUBJECTS,
        proximity_feet=dict(type='number',minimum=0,maximum=1000))),
    obj(dict(id=NAME,team=NAME,kind=enum('hold'),zone=NAME,subjects=SUBJECTS,minimum=I(1,16),rounds=I(1,100))),
    obj(dict(id=NAME,team=NAME,kind=enum('protect'),subjects=SUBJECTS,rounds=I(1,100)))]}
POLICY=obj(dict(timing=enum('completed_round_after_all_owed_body_end_phases_test'),
    priority=enum('required_subject_and_roster_failure_before_objective_success_test'),
    simultaneous=enum('both_failed_or_both_successful_draw_test'),
    occupancy=enum('whole_subject_footprint_inside_zone_enemy_any_intersection_test'),
    control=enum('operable_body_and_controller_unique_controller_hold_credit_test'),
    progress=enum('live_reach_escort_protect_and_consecutive_uncontested_hold_test'),
    presets=enum('source_qualified_research_fixtures_no_equipment_or_action_grants_test')))
SCENE=obj(dict(config_version=enum(1),id=NAME,layout=enum(*PRESETS),environment=ENVIRONMENT,
    zones=arr(ZONE,16),objectives=arr(GOAL,8),policy=POLICY,provenance=PROVENANCE))
PLAN=deepcopy(OLD_PLAN);PLAN['properties']['base']=SCENE
QUERY={'oneOf':[obj(dict(kind=enum('zone'),zone=NAME)),obj(dict(kind=enum('objectives')))]}
TEMPLATE=obj(dict(name=enum(*PRESETS)),required=[])

def schema(section='plan'):
    from .hp_environment_schema import schema as parent
    if section not in ('scene','plan','query','template'):raise ValueError('section: scene/plan/query/template')
    out=deepcopy(dict(scene=SCENE,plan=PLAN,query=QUERY,template=TEMPLATE)[section])
    out.update({'$schema':'https://json-schema.org/draft/2020-12/schema','$defs':parent()['$defs'],
        'description':'Bounded explicit current-HP objective scenarios over qualified environmental/defense scenes. Goals, zones, templates and terminal timing are research inputs, not new canon or tactical AI. No free equipment, recovery, movement, extraction/removal or capture permission.'})
    return out
