"""Additive shared-condition contracts; installed body-interface-1 stays frozen."""
from copy import deepcopy
from .research_schema import obj,arr,enum,NAME,BOOL,schema as expression_schema
from .engineering_schema import COLORS
from .implant_schema import SCENE as BODY,EVENT as BODY_EVENT,PLAN as BODY_PLAN,LIMITS
from .machine_combat_schema import N,ROLL,CLOCK,NULL_NAME

ENGINE='shared-status-1'
TYPE='shared_status_job_v1'
MILESTONE='4.1-M4-shared-restraint-and-sonic'
PARTS=enum('arm','leg','mouth','eyes')
SPELL=obj(dict(kind=enum('spell'),id=NAME,actor=NAME,profile=NAME,permission=NAME,
    pool=NAME,color=enum(*COLORS),cost=dict(type='integer',minimum=1,maximum=100000),
    fuel=enum('personal_mp','frayed_stitches'),charged_age_seconds=dict(type='number',minimum=0,maximum=45),
    status=enum('freeze','binding','sonic'),delivery=enum('pure','hybrid'),damage_type=enum('physical','energy'),
    medium=NULL_NAME,qualification_confirmed=BOOL))
MOUNTED=obj(dict(kind=enum('mounted'),id=NAME,body=NAME,weapon=NAME,status=enum('sonic'),
    delivery=enum('pure','hybrid'),power=N,qualification_confirmed=BOOL))
SOURCE={'oneOf':[SPELL,MOUNTED]}
COUNTER=obj(dict(id=NAME,actor=NAME,permission=NAME,component=NULL_NAME,stock=NULL_NAME,
    cost=dict(type='integer',minimum=0,maximum=100),effect=enum('reduce','escape','hearing'),
    status=enum('freeze','binding','sonic'),qualification_confirmed=BOOL))
REQUIREMENT=obj(dict(kind=enum('weapon','control','recharge','support','wake','function','spell','counter'),
    id=NAME,body_parts=arr(PARTS,4),operator_parts=arr(PARTS,4),speech=BOOL,sight=BOOL,qualification_confirmed=BOOL))
POLICY=obj(dict(sharing=enum('occupied_copy_no_exit_cleanse_test'),
    binding_sources=enum('one_actual_source_until_cleared_test'),
    shared_counter=enum('same_packet_current_occupancy_test'),
    controller_checks=enum('worst_blind_once_body_pressure_test'),
    blind_location=enum('confirmed_stationary_location_test'),
    initiative_pressure=enum('retain_base_initiative_test'),
    counter_action=enum('one_action_paid_attempt_test'),
    hearing_restore=enum('clear_sonic_and_stun_test'),
    frayed_clock=enum('round_start_six_seconds_test'),
    emergency_status_break=enum('unsupported_no_automatic_break'),
    unoccupied_sonic=enum('reject_unresolved_susceptibility')))
SCENE=obj(dict(config_version=enum(1),body=BODY,sources=arr(SOURCE,32),
    counters=arr(COUNTER,32),requirements=arr(REQUIREMENT,128),sonic_qualified=arr(NAME,16),policy=POLICY))
ATTACK=obj(dict(kind=enum('condition_attack'),id=NAME,round=CLOCK,actor=NAME,source=NAME,target=NAME,
    actions=enum(1,2),roll=ROLL,confirmation=ROLL,access_confirmed=BOOL,
    binding_part={'oneOf':[PARTS,enum(None)]},stability_rolls=arr(ROLL,2,2)))
COUNTER_EVENT=obj(dict(kind=enum('condition_counter'),id=NAME,round=CLOCK,actor=NAME,counter=NAME,
    target=NAME,access_confirmed=BOOL,success_confirmed=BOOL))
EVENT={'oneOf':deepcopy(BODY_EVENT['oneOf'])+[ATTACK,COUNTER_EVENT]}
SCRIPT=obj(dict(config_version=enum(1),scene=SCENE,events=arr(EVENT,256)))
PLAN=deepcopy(BODY_PLAN);BASE=PLAN['properties']['base'];BASE['properties']['scene']=SCENE
OLD_STRATEGY=deepcopy(BASE['properties']['strategies']['items'])
CONDITION_STRATEGY=obj(dict(actor=NAME,body=NAME,source=NAME,actions=enum(1,2),
    binding_part={'oneOf':[PARTS,enum(None)]}))
BASE['properties']['strategies']['items']={'oneOf':[OLD_STRATEGY,CONDITION_STRATEGY]}
PLAN['properties']['outcome_policy']=enum('persistent_incapacitation_terminal_test');PLAN['required'].append('outcome_policy')


def schema(section='script'):
    if section not in ('scene','script','plan'):raise ValueError('section: scene/script/plan')
    s=deepcopy(dict(scene=SCENE,script=SCRIPT,plan=PLAN)[section]);s.update({
        '$schema':'https://json-schema.org/draft/2020-12/schema',
        '$defs':{'expression':expression_schema('expression')['$defs']['expression']},
        'description':'Shared Freeze/Binding/Sonic with actual fuel, capabilities and counters. Geometry, complete Craft qualification, counter success and shared routing/clock/outcome policies remain explicit tests; emergency status Break is unsupported.'})
    return s
