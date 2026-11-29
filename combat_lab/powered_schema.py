"""Powered-1: shared construction/resources and executable stationary attacks."""
from copy import deepcopy
from .research_schema import obj, arr, enum, NAME, BOOL, PATCH, schema as research_schema
from .character_schema import CONSTRUCT
from .engineering_schema import PAYLOAD as ENGINEERING, N, COMPONENT, COLORS

ENGINE = 'powered-1'
MILESTONE = '4.1-M3a'
TYPE = 'powered_job_v1'
LIMITS = dict(characters=16, weapons=32, events=256, cases=8, trials=10000,
              rounds=200, encounters=20000, work=50000000, construction_steps=2000000,
              effect_steps=32768, trace_events=96, trace_bytes=65536,
              result_bytes=8388608, payload_bytes=240000)
E = {'$ref':'#/$defs/expression'}
SHARE = obj(dict(pool=NAME,color=enum(*COLORS),share=dict(type='number',minimum=0,maximum=1)))
EFFECT = obj(dict(kind=enum('remember','armor_loss','er_loss'),when=E,value=E))
PARAMETER = obj(dict(name=NAME,value=N))
WEAPON = obj(dict(id=NAME,actor=NAME,profile=NAME,equipment=NAME,assembly=NAME,inherent_component=NAME,
    support=arr(NAME,128),required_classes=arr(NAME,16,1),parameters=arr(PARAMETER,32),
    tariff=E,draws=arr(SHARE,4),waste_pool={'oneOf':[NAME,enum(None)]},
    waste_color=enum(*COLORS),hex_per_mp=N,accepted_colors=arr(enum(*COLORS),6,1),
    operating_requirements=E,accuracy_bonus=E,ap=E,raw=E,damage=E,after_hit=arr(EFFECT,8),
    memory_component={'oneOf':[NAME,enum(None)]},memory_limit=dict(type='integer',minimum=0,maximum=5),
    replacement=enum('refuse','oldest'),unpowered_profile={'oneOf':[NAME,enum(None)]},
    insufficient=enum('reject','unpowered')))
LOADOUT = obj(dict(actor=NAME,equipment=NAME,assemblies=arr(NAME,32,1)))
POOL_COMPONENT = obj(dict(pool=NAME,component=NAME))
POLICY = obj(dict(seconds_per_round=dict(type='integer',minimum=1,maximum=60),
    guard_overflow=enum('carry_test','discard_test'),
    capacitor_expiry=enum('reject_stale'),containment_overflow=enum('reject_transaction_test'),
    resource_clock=enum('shared_round_test')))
SCENE = obj(dict(config_version=enum(1),mode=enum('stationary'),
    characters=arr(CONSTRUCT,LIMITS['characters'],2),engineering=ENGINEERING,
    loadouts=arr(LOADOUT,64),pool_components=arr(POOL_COMPONENT,128),
    weapons=arr(WEAPON,LIMITS['weapons'],1),policy=POLICY))
CLOCK = dict(type='integer',minimum=1,maximum=1000000)
OVERCHARGE = dict(type='integer',minimum=0,maximum=3)
ATTACK = obj(dict(kind=enum('attack'),id=NAME,round=CLOCK,actor=NAME,target=NAME,weapon=NAME,
    actions=enum(1,2),power=enum('powered','unpowered'),overcharge=OVERCHARGE,
    firing_mode=enum('single','burst','concentrated_auto'),
    full_channel_limit=dict(type='integer',minimum=0,maximum=100000),minimum_one_mp_eligible=BOOL,
    roll=dict(type='integer',minimum=1,maximum=20),confirmation=dict(type='integer',minimum=1,maximum=20)))
CHARGE = obj(dict(kind=enum('charge'),id=NAME,round=CLOCK,actor=NAME,
    source=NAME,target=NAME,color=enum(*COLORS),amount=N))
SCRIPT = obj(dict(config_version=enum(1),scene=SCENE,events=arr({'oneOf':[ATTACK,CHARGE]},LIMITS['events'])))
STRATEGY = obj(dict(actor=NAME,weapon=NAME,actions=enum(1,2),power=enum('powered','unpowered'),
    overcharge=OVERCHARGE,firing_mode=enum('single','burst','concentrated_auto'),
    full_channel_limit=dict(type='integer',minimum=0,maximum=100000),minimum_one_mp_eligible=BOOL))
BASE = obj(dict(scene=SCENE,combatants=arr(NAME,2,2),strategies=arr(STRATEGY,2,2)))
PLAN = obj(dict(config_version=enum(1),base=BASE,cases=arr(obj(dict(label=NAME,changes=PATCH)),LIMITS['cases'],1),
    trials=dict(type='integer',minimum=2,maximum=LIMITS['trials']),
    seed=dict(type='integer',minimum=0,maximum=4294967295),
    max_rounds=dict(type='integer',minimum=1,maximum=LIMITS['rounds']),
    trace_trials=dict(type='integer',minimum=0,maximum=2),
    max_work=dict(type='integer',minimum=1,maximum=LIMITS['work'])))


def schema(section='script'):
    if section not in ('scene','script','plan'):
        raise ValueError('section: scene/script/plan')
    result=deepcopy(dict(scene=SCENE,script=SCRIPT,plan=PLAN)[section])
    result.update({'$schema':'https://json-schema.org/draft/2020-12/schema',
        '$defs':{'expression':research_schema('expression')['$defs']['expression']},
        'description':'Powered-1 stationary research; executable validators additionally enforce construction/resource identity, scoped formulas, permissions, budgets, clock, source and resume invariants. No spatial or complete catalogue legality is inferred.'})
    return result
