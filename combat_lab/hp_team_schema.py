"""Linked same-team target coordination; weights and signalling are research policies."""
from copy import deepcopy
from .research_schema import obj,arr,enum,NAME
from .engineering_schema import PROVENANCE
from .hp_spatial_schema import I,POSITION
from .hp_links_schema import SCENE as LINKS,PLAN as OLD_PLAN,LIMITS as OLD_LIMITS
from .hp_planning_schema import OBSERVATION as PLANNED

ENGINE='hp-team-1'
TYPE='hp_team_job_v1'
MILESTONE='4.3-M2b-linked-team-target-coordination'
PRESETS=('focus','spread','silent','blocked_signal')
LIMITS=dict(OLD_LIMITS,coordinators=8,signals=8,signal_recipients=7,intents_per_observation=8,signal_records=96)
INTENT=obj(dict(position=POSITION,observed_round=I(0,100)))
COORDINATOR=obj(dict(actor=NAME,focus=I(0,1000),spread=I(0,1000),provenance=PROVENANCE))
SIGNAL=obj(dict(sender=NAME,recipients=arr(NAME,7,1),provenance=PROVENANCE))
POLICY=obj(dict(content=enum('sender_recorded_attack_or_planned_attack_target_current_position_only_test'),
    channel=enum('actual_cipherlight_sender_range_and_line_of_light_same_round_no_storage_test'),
    selection=enum('default_plan_versus_one_marked_or_unmarked_restricted_plan_higher_adjusted_score_default_on_tie_test'),
    tariff=enum('zero_action_zero_in_encounter_mp_test'),
    identity=enum('target_position_only_no_identity_hp_or_roll_forecast_test')))
OBSERVATION=obj(dict(planning=PLANNED,intents=arr(INTENT,8)))
SCENE=obj(dict(config_version=enum(1),links=LINKS,coordinators=arr(COORDINATOR,8),signals=arr(SIGNAL,8),policy=POLICY))
PLAN=deepcopy(OLD_PLAN);PLAN['properties']['base']=SCENE
QUERY={'oneOf':[obj(dict(kind=enum('observation'),actor=NAME)),obj(dict(kind=enum('decision'),actor=NAME,phase=enum('movement','offense')))]}
TEMPLATE=obj(dict(name=enum(*PRESETS)),required=[])

def schema(section='plan'):
    from .hp_links_schema import schema as parent
    if section not in ('scene','plan','query','template','observation'):raise ValueError('section: scene/plan/query/template/observation')
    out=deepcopy(dict(scene=SCENE,plan=PLAN,query=QUERY,template=TEMPLATE,observation=OBSERVATION)[section])
    out.update({'$schema':'https://json-schema.org/draft/2020-12/schema','$defs':parent()['$defs'],
        'description':'Same-team geometric planners weigh the current target positions their allies announce over actual Cipherlight modules. Focus and spread weights, content, timing, tariff and selection are research policies. No identities, HP or roll forecasts, lookahead, attack permission beyond own current sight, or new canon.'})
    return out
