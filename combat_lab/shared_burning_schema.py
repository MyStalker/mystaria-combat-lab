"""Additive ongoing-body fire contracts; historical shared-status stays frozen."""
from copy import deepcopy
from .research_schema import obj,arr,enum,NAME,BOOL,schema as expression_schema
from .shared_status_schema import SCENE as SHARED,SPELL as OLD_SPELL,MOUNTED as OLD_MOUNTED,COUNTER as OLD_COUNTER,REQUIREMENT,EVENT as OLD_EVENT,PLAN as OLD_PLAN,LIMITS
from .machine_combat_schema import ROLL

ENGINE='shared-burning-1'
TYPE='shared_burning_job_v1'
MILESTONE='4.1-M4-ongoing-body-burning'
SPELL=deepcopy(OLD_SPELL)
for k,v in dict(status=enum('burning'),fuel=enum('personal_mp'),color=enum('red'),damage_type=enum('energy')).items():SPELL['properties'][k]=v
SPELL['properties']['family']=enum('ordinary_fire_test');SPELL['required'].append('family')
MOUNTED=deepcopy(OLD_MOUNTED);MOUNTED['properties']['status']=enum('burning')
MOUNTED['properties']['family']=enum('ordinary_fire_test');MOUNTED['required'].append('family')
COUNTER=deepcopy(OLD_COUNTER);COUNTER['properties']['status']=enum('burning');COUNTER['properties']['effect']=enum('reduce','extinguish')
POLICY=obj(dict(upgrade_clock=enum('preserve_test','reset_test'),same_turn_contact=enum('next_proper_turn_test'),
    occupied_ticks=enum('independent_bodies_one_shared_reserve_test'),tick_order=enum('entity_id_order_test'),
    end_phase=enum('ticks_before_remote_expiry_test'),water=enum('qualified_water_clears_accumulation_test'),
    tick_damage=enum('final_ceil_maximum_ordinary_hp_third'),attribution=enum('receiver_packet_totals_only_test')))
SCENE=obj(dict(config_version=enum(1),shared=SHARED,sources=arr({'oneOf':[SPELL,MOUNTED]},32),
    counters=arr(COUNTER,32),requirements=arr(REQUIREMENT,64),burning_qualified=arr(NAME,16),policy=POLICY))
TICK_ROLL=obj(dict(body=NAME,rolls=arr(ROLL,2,2)))
EVENT=deepcopy(OLD_EVENT)
for branch in list(EVENT['oneOf']):
    if 'turn_end' in branch['properties']['kind'].get('enum',[]):
        end=deepcopy(branch);branch['properties']['kind']=enum('turn_start');end['properties']['kind']=enum('turn_end')
        end['properties']['tick_stability']=arr(TICK_ROLL,4);end['required'].append('tick_stability');EVENT['oneOf'].append(end)
SCRIPT=obj(dict(config_version=enum(1),scene=SCENE,events=arr(EVENT,256)))
PLAN=deepcopy(OLD_PLAN);BASE=PLAN['properties']['base'];BASE['properties']['scene']=SCENE
PLAN['properties']['outcome_policy']=enum('proper_end_ticks_then_terminal_incapacitation_test')


def schema(section='script'):
    if section not in ('scene','script','plan'):raise ValueError('section: scene/script/plan')
    s=deepcopy(dict(scene=SCENE,script=SCRIPT,plan=PLAN)[section]);s.update({
        '$schema':'https://json-schema.org/draft/2020-12/schema',
        '$defs':{'expression':expression_schema('expression')['$defs']['expression']},
        'description':'Paid ordinary Burning, proper body ticks and qualified water. Occupancy routing, upgrade phase and counter qualification are explicit tests; emergency status Break and terrain remain unsupported.'})
    return s
