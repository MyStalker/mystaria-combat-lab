"""Bounded sight memory and qualified action-paid biological reports; test policies."""
from copy import deepcopy
from .research_schema import obj,arr,enum,NAME,BOOL
from .engineering_schema import PROVENANCE
from .hp_spatial_schema import I
from .hp_tactics_schema import SCENE as TACTICS,PLAN as OLD_PLAN,OBSERVATION as LOCAL,VISIBLE,LIMITS as OLD_LIMITS

ENGINE='hp-awareness-1'
TYPE='hp_awareness_job_v1'
MILESTONE='4.3-M1b-bounded-sight-memory-and-paid-ally-reports'
PRESETS=('memory','expiry','report','blocked_report','blind_sender')
LIMITS=dict(OLD_LIMITS,memory_per_actor=15,report_senders=8,report_recipients=7,report_records=96)
MEMORY=obj(dict(**deepcopy(VISIBLE['properties']),observed_round=I(0,100),source=NAME,source_kind=enum('own_sight','ally_report')))
OBSERVATION=obj(dict(local=deepcopy(LOCAL),memories=arr(MEMORY,15)))
REPORT=obj(dict(sender=NAME,recipients=arr(NAME,7,1),range_feet=dict(type='number',minimum=0,maximum=1000),
    qualification_confirmed=BOOL,provenance=PROVENANCE))
POLICY=obj(dict(ttl_rounds=I(0,10),investigate=arr(NAME,8),
    memory=enum('last_observed_snapshot_no_tracking_or_negative_evidence_test'),
    reporting=enum('one_action_current_direct_sight_only_no_relay_no_refund_test'),
    route=enum('qualified_conscious_biological_mouth_eyes_and_clear_normal_sight_range_test'),
    timing=enum('own_phase_samples_and_postmove_preoffense_report_immediate_arrival_test'),
    seeking=enum('approach_policy_may_investigate_unexpired_hostile_last_position_only_test'),
    attacking=enum('current_own_direct_vision_only_no_report_or_memory_attack_permission_test')))
SCENE=obj(dict(config_version=enum(1),tactics=TACTICS,reports=arr(REPORT,8),policy=POLICY))
PLAN=deepcopy(OLD_PLAN);PLAN['properties']['base']=SCENE
QUERY={'oneOf':[obj(dict(kind=enum('observation'),actor=NAME)),
    obj(dict(kind=enum('decision'),actor=NAME,phase=enum('movement','offense')))]}
TEMPLATE=obj(dict(name=enum(*PRESETS)),required=[])

def schema(section='plan'):
    from .hp_tactics_schema import schema as parent
    if section not in ('scene','plan','query','template','observation'):raise ValueError('section: scene/plan/query/template/observation')
    out=deepcopy(dict(scene=SCENE,plan=PLAN,query=QUERY,template=TEMPLATE,observation=OBSERVATION)[section])
    out.update({'$schema':'https://json-schema.org/draft/2020-12/schema','$defs':parent()['$defs'],
        'description':'Bounded last-seen biological sight memory and explicitly qualified action-paid line-of-sight ally reports. TTL, knowledge, route, timing and action cost are research policies. No machine sensor hardware, blind attack permission, omniscient tracking, relays, reasoning INT or new canon.'})
    return out
