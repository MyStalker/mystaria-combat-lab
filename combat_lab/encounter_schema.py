"""Strict stationary team/wave contracts; all historical duel contracts stay frozen."""
from copy import deepcopy
from .research_schema import obj,arr,enum,NAME,BOOL,PATCH,schema as expression_schema
from .shared_burning_schema import SCENE,EVENT,LIMITS as OLD_LIMITS
from .machine_combat_schema import N

ENGINE='encounter-1'
TYPE='encounter_job_v1'
MILESTONE='4.1-M5-stationary-teams-and-carryover'
LIMITS=dict(OLD_LIMITS,phases=4,utilities=16,strategies=16)
TARGETS=dict(targets=arr(NAME,16,1),actions=enum(1,2),allow_friendly=BOOL,target_state=enum('living','capable'),access_confirmed=BOOL)
STRATEGY={'oneOf':[
    obj(dict(kind=enum('hold'),actor=NAME,body=NAME)),
    obj(dict(kind=enum('physical'),actor=NAME,body=NAME,weapon=NAME,**deepcopy(TARGETS))),
    obj(dict(kind=enum('condition'),actor=NAME,body=NAME,source=NAME,binding_part={'oneOf':[enum('arm','leg','mouth','eyes'),enum(None)]},**deepcopy(TARGETS)))]}
UTILITY={'oneOf':[]}
for branch in EVENT['oneOf']:
    if branch['properties']['kind']['enum'] in (['condition_counter'],['wake'],['support']):
        value=deepcopy(branch)
        for key in ('id','round'):value['properties'].pop(key);value['required'].remove(key)
        UTILITY['oneOf'].append(value)
PHASE=obj(dict(label=NAME,combatants=arr(NAME,16,2)))
POLICY=obj(dict(initiative=enum('one_actual_controller_initiative_test'),objectives=enum('round_end_roster_defeat_test'),
    initiative_ties=enum('paired_team_then_entity_id_test'),
    idle_autonomy_clock=enum('operator_owned_body_clock_test'),
    preparation=enum('paid_autonomy_next_round_test'),targeting=enum('ordered_confirmed_targets_no_reroll_test'),
    carryover=enum('same_state_no_free_recovery_test'),intermission=enum('utility_only_proper_rounds_test')))
SCENARIO=obj(dict(config_version=enum(1),scene=SCENE,teams=arr(NAME,2,2),phases=arr(PHASE,4,1),
    strategies=arr(STRATEGY,16,2),utilities=arr(UTILITY,16),intermission_rounds=dict(type='integer',minimum=0,maximum=2),policy=POLICY))
CHANGES=deepcopy(PATCH);CHANGES['maxItems']=64
CASE=obj(dict(label=NAME,changes=CHANGES))
PLAN=obj(dict(config_version=enum(1),base=SCENARIO,cases=arr(CASE,4,1),trials=dict(type='integer',minimum=2,maximum=1000),
    seed=dict(type='integer',minimum=0,maximum=4294967295),max_rounds=dict(type='integer',minimum=1,maximum=100),
    trace_trials=dict(type='integer',minimum=0,maximum=2),max_work=dict(type='integer',minimum=1,maximum=LIMITS['work'])))


def schema(section='plan'):
    if section not in ('scenario','plan'):raise ValueError('section: scenario/plan')
    s=deepcopy(dict(scenario=SCENARIO,plan=PLAN)[section]);s.update({
        '$schema':'https://json-schema.org/draft/2020-12/schema',
        '$defs':{'expression':expression_schema('expression')['$defs']['expression']},
        'description':'Bounded stationary teams and consecutive waves; actual shared controllers and persistent resources. Ordering, roster defeat and carryover policies are explicit tests; no spatial or tactical AI claim.'})
    return s
