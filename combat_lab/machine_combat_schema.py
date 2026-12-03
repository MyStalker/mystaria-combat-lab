"""Isolated structural combat contracts; the historical engines stay frozen."""
from copy import deepcopy
from .research_schema import obj,arr,enum,NAME,BOOL,PATCH,schema as research_schema
from .character_schema import CONSTRUCT
from .engineering_schema import PAYLOAD,COLORS
from .machine_construction import CONFIG
from .powered_schema import LOADOUT,SHARE

ENGINE='machine-combat-1'
TYPE='machine_job_v1'
MILESTONE='4.1-M4-structural-combat'
LIMITS=dict(entities=16,machines=4,weapons=32,events=256,cases=4,trials=1000,
    rounds=100,encounters=4000,construction_steps=2000000,work=50000000,
    payload_bytes=240000,result_bytes=8388608,trace_events=96,trace_bytes=65536)
N=dict(type='number',minimum=0,maximum=1e7)
ROLL=dict(type='integer',minimum=1,maximum=20)
CLOCK=dict(type='integer',minimum=1,maximum=1000000)
NULL_NAME={'oneOf':[NAME,enum(None)]}
CODEX=obj(dict(pool=NAME,component=NAME,design=enum('standard','reservoir','pulse','rapid_cycle'),
    colored=BOOL,base_weight=N,chamber=NULL_NAME))
WASTE=obj(dict(pool=NAME,component=NAME,filter=NULL_NAME))
HARDENING=obj(dict(anchor=NAME,supporter=NAME,permission=NAME,pool=NAME,color=enum(*COLORS),
    upkeep=dict(type='number',minimum=.000001,maximum=100000)))
MACHINE=obj(dict(id=NAME,assembly=NAME,recipe=CONFIG,operator=NAME,occupant=NULL_NAME,
    closed_cockpit=BOOL,training_source=enum('operator','prismind','none'),mind=NULL_NAME,
    orb=NULL_NAME,sensor=NAME,remote_component=NULL_NAME,remote_distance=N,remote_path=BOOL,
    draws=arr(SHARE,8,1),codexes=arr(CODEX,8,1),waste=WASTE,
    hardening={'oneOf':[HARDENING,enum(None)]}))
MIND=obj(dict(id=NAME,component=NAME,teacher=NAME,uncaged=enum(False),
    known_training=arr(enum('accuracy','agility','physical_damage','armor','energy_resistance'),5)))
WEAPON=obj(dict(id=NAME,owner=NAME,component=NAME,profile=NULL_NAME,
    attribute_basis=enum('str','dex','both','none'),damage_type=enum('physical','energy'),
    inherent=N,ap=N,mp=N,required_str=N,required_dex=N))
ROLE=obj(dict(pool=NAME,role=enum('personal','hardware','enchantment_native_only')))
POLICY=obj(dict(operating_clock=enum('prepaid_round_test'),
    body_attack_clock=enum('one_offensive_per_body_round_test'),
    integration_output=enum('final_attack_raw_test'),
    prismind_policy=enum('inherited_output_no_discount_test'),
    dex_damage_ratio=dict(type='number',minimum=0,maximum=1),
    poise_strength_divisor=dict(type='number',minimum=1,maximum=1000),
    structure_rounding=enum('floor_test','ceil_test'),
    combined_checks=enum('sustained_then_burst_stop_test'),
    stability_clock=enum('next_body_turn_test'),
    stability_damage=enum('structural_bypass_test'),
    structure_zero=enum('inoperable_even_if_linked_test'),
    static_overload=enum('reject_unresolved_operation'),
    guard_break=enum('target_hp_plus_shared_reserve_test'),
    guard_rebase=enum('exact_fraction_test'),guard_overflow=enum('carry_test','discard_test'),
    transition_actions=enum(1,2),improved_cover=dict(type='integer',minimum=0,maximum=10),
    unpaid_evasion=enum('zero_active_defense_test'),
    hex_accounting=enum('fractional_environment_only_test'),
    channel_per_int=dict(type='number',minimum=.000001,maximum=10)))
SCENE=obj(dict(config_version=enum(1),mode=enum('stationary'),characters=arr(CONSTRUCT,12,1),
    engineering=PAYLOAD,loadouts=arr(LOADOUT,64),machines=arr(MACHINE,4,1),minds=arr(MIND,4),
    weapons=arr(WEAPON,32,1),pool_roles=arr(ROLE,128),policy=POLICY))
TURN=obj(dict(kind=enum('turn_start','turn_end'),id=NAME,round=CLOCK,actor=NAME))
OPERATE=obj(dict(kind=enum('operate','activate'),id=NAME,round=CLOCK,actor=NAME,machine=NAME,
    burst=BOOL,override=BOOL,sustained_roll=ROLL,burst_roll=ROLL,stability_rolls=arr(ROLL,2,2)))
ATTACK=obj(dict(kind=enum('attack'),id=NAME,round=CLOCK,actor=NAME,body=NAME,target=NAME,weapon=NAME,
    actions=enum(1,2),roll=ROLL,confirmation=ROLL,stability_rolls=arr(ROLL,2,2),
    access_confirmed=BOOL,anchor=NULL_NAME))
TRANSITION=obj(dict(kind=enum('control'),id=NAME,round=CLOCK,actor=NAME,machine=NAME,
    mode=enum('occupied','remote','autonomous','prismind','standby'),
    occupied=BOOL,access_confirmed=BOOL))
RECHARGE=obj(dict(kind=enum('recharge'),id=NAME,round=CLOCK,actor=NAME,machine=NAME,
    source=NAME,target=NAME,color=enum(*COLORS),amount=dict(type='number',minimum=.000001,maximum=1e7),access_confirmed=BOOL))
SUPPORT=obj(dict(kind=enum('support'),id=NAME,round=CLOCK,actor=NAME,machine=NAME,qualified=BOOL))
EVENT={'oneOf':[TURN,OPERATE,ATTACK,TRANSITION,RECHARGE,SUPPORT]}
SCRIPT=obj(dict(config_version=enum(1),scene=SCENE,events=arr(EVENT,256)))
STRATEGY=obj(dict(actor=NAME,body=NAME,weapon=NAME,actions=enum(1,2),override=BOOL))
BASE=obj(dict(scene=SCENE,combatants=arr(NAME,2,2),strategies=arr(STRATEGY,2,2)))
PLAN=obj(dict(config_version=enum(1),base=BASE,cases=arr(obj(dict(label=NAME,changes=PATCH)),4,1),
    setup_policy=enum('prepaid_round_and_uncontested_activation_test'),
    trials=dict(type='integer',minimum=2,maximum=1000),seed=dict(type='integer',minimum=0,maximum=4294967295),
    max_rounds=dict(type='integer',minimum=1,maximum=100),trace_trials=dict(type='integer',minimum=0,maximum=2),
    max_work=dict(type='integer',minimum=1,maximum=50000000)))


def schema(section='script'):
    if section not in ('scene','script','plan'):raise ValueError('section: scene/script/plan')
    out=deepcopy(dict(scene=SCENE,script=SCRIPT,plan=PLAN)[section])
    out.update({'$schema':'https://json-schema.org/draft/2020-12/schema',
        '$defs':{'expression':research_schema('expression')['$defs']['expression']},
        'description':'Sourced stationary structural combat. Runtime also checks component, controller, training, reserve, resource and work identity. Experimental policies are mandatory; complete recipes, spatial access and occupied status routing are not certified.'})
    return out
