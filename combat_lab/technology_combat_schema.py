"""Strict contracts for the isolated technology-combat-1 resolver."""
from copy import deepcopy
from .research_schema import obj, arr, enum, NAME, BOOL, PATCH
from .engineering_schema import N, COLORS
from .powered_schema import SCENE as KERNEL, ATTACK as OLD_ATTACK, CHARGE, CLOCK
from .powered_schema import schema as powered_schema

ENGINE = 'technology-combat-1'
TYPE = 'technology_job_v1'
MILESTONE = '4.1-M3b-effects'
LIMITS = dict(cases=4, trials=1000, rounds=100, encounters=4000,
    work=50000000, construction_steps=2000000, payload_bytes=240000,
    result_bytes=8388608, trace_events=96, trace_bytes=65536, events=256)
POLICY = obj(dict(hybrid_threshold=enum('pre_hit_test','post_hit_test'),
    active_expiry=enum('retain_active_buildup_test'),
    burning_upgrade=enum('reset_test','retain_test'),
    turn_clock=enum('scheduled_turns_including_stun_test'),
    field_critical=enum('double_test','ordinary_test'),
    field_contest=enum('roll_plus_power_test'),
    field_suppression=enum('until_next_round_test'),
    channel_per_int=dict(type='number',minimum=0,maximum=10),
    trapped=enum('reject_attack_test'),
    ammo_waste=enum('one_hex_per_mp_test')))
TECH = obj(dict(weapon=NAME, mode=enum('direct','sonic_hybrid','sonic_pure','disruptor_breach','disruptor_interference'),
    power_component=NAME, power=N, native_enhancement=BOOL,
    required_parts=arr(enum('arm','leg','mouth','eyes'),4)))
ROLE = obj(dict(pool=NAME,role=enum('personal','hardware','enchantment_native_only')))
FIELD = obj(dict(id=NAME,owner=NAME,component=NAME,kind=enum('magical_barrier','projected_field'),
    hp=N,integrity=N,reinforcement=N))
UTILITY = obj(dict(id=NAME,actor=NAME,permission=NAME,component=NAME,
    effect=enum('reduce','extinguish','restore_hearing'),status=enum('burning','freeze','binding','sonic'),
    pool=NAME,color=enum(*COLORS),cost=dict(type='number',minimum=0,maximum=1000000)))
SCENE = obj(dict(config_version=enum(1),kernel=KERNEL,
    technology=arr(TECH,32,1),pool_roles=arr(ROLE,128),fields=arr(FIELD,32),
    utilities=arr(UTILITY,32),policy=POLICY))
AMMO = obj(dict(kind=enum('red_impact','blue_precision','black_destructive','inferno','frost','entanglement','ruin','lifeburst'),
    investment=enum(1,2,3,4),funding=NAME,color=enum(*COLORS),stock=NAME))
AMMO['properties']['binding_part']=enum('arm','leg','mouth','eyes')
ATTACK = deepcopy(OLD_ATTACK)
ATTACK['properties'].update(ammunition=AMMO,field=NAME)
TURN = obj(dict(kind=enum('turn_start','turn_end'),id=NAME,round=CLOCK,actor=NAME))
COUNTER = obj(dict(kind=enum('counter'),id=NAME,round=CLOCK,actor=NAME,target=NAME,utility=NAME))
EVENT = {'oneOf':[ATTACK,CHARGE,TURN,COUNTER]}
SCRIPT = obj(dict(config_version=enum(1),scene=SCENE,events=arr(EVENT,LIMITS['events'])))
STRATEGY = deepcopy(ATTACK)
for name in ('kind','id','round','target','roll','confirmation','field'):
    STRATEGY['properties'].pop(name,None)
    if name in STRATEGY['required']:STRATEGY['required'].remove(name)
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
    out=deepcopy(dict(scene=SCENE,script=SCRIPT,plan=PLAN)[section])
    out.update({'$schema':'https://json-schema.org/draft/2020-12/schema',
        '$defs':powered_schema()['$defs'],
        'description':'Opt-in sourced effects; runtime additionally validates actual construction, resources, permissions, timing and work. Numerical policies are explicit experiments.'})
    return out
