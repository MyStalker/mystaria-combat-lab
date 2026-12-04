"""Typed bounded component search; no arbitrary patches or new mechanics."""
from copy import deepcopy
from .research_schema import obj,arr,enum,NAME,schema as expression_schema
from .engineering_schema import PROVENANCE
from .character_schema import BUILD,RANKS
from .machine_construction import PART
from .encounter_schema import SCENARIO

ENGINE='component-search-1'
TYPE='component_search_job_v1'
MILESTONE='4.1-M5-component-search'
LIMITS=dict(dimensions=6,values=8,expansions=64,candidates=32,trials=1000,rounds=100,
    encounters=4000,construction_steps=2000000,work=50000000,payload_bytes=240000,
    result_bytes=8388608,trace_bytes=65536,trace_events=96)
N=dict(type='number',minimum=0,maximum=1e9)
PART_OPTION=obj(dict(label=NAME,part=PART,stock_consumed=N,provenance=PROVENANCE))
TRAINING_OPTION=obj(dict(label=NAME,allocated=deepcopy(BUILD['properties']['allocated']),ranks=RANKS))
CODEX_OPTION=obj(dict(label=NAME,design=enum('standard','reservoir','pulse','rapid_cycle'),
    fill=dict(type='number',minimum=0,maximum=1)))
DIMENSION={'oneOf':[
    obj(dict(kind=enum('machine_part'),label=NAME,machine=NAME,component=NAME,values=arr(PART_OPTION,8,1))),
    obj(dict(kind=enum('codex_design'),label=NAME,machine=NAME,component=NAME,values=arr(CODEX_OPTION,8,1))),
    obj(dict(kind=enum('character_training'),label=NAME,actor=NAME,values=arr(TRAINING_OPTION,8,1)))]}
BUDGET=obj(dict(cost_unit=enum('declared_abstract_units_test'),abstract_cost=N,stock_consumed=N,
    finished_weight=N,initial_mp=N,mp_capacity=N,hex_capacity=N,consumables=N,
    max_quality=dict(type='integer',minimum=0,maximum=6),
    characters=arr(obj(dict(actor=NAME,attribute_points=N,sp=N,tp=N)),12,1)))
PLAN=obj(dict(config_version=enum(1),base=SCENARIO,dimensions=arr(DIMENSION,6,1),budget=BUDGET,
    train_trials=dict(type='integer',minimum=2,maximum=1000),
    validation_trials=dict(type='integer',minimum=2,maximum=1000),
    train_seed=dict(type='integer',minimum=0,maximum=4294967295),
    validation_seed=dict(type='integer',minimum=0,maximum=4294967295),
    max_rounds=dict(type='integer',minimum=1,maximum=100),
    max_candidates=dict(type='integer',minimum=1,maximum=32),
    max_expansions=dict(type='integer',minimum=1,maximum=64),
    max_work=dict(type='integer',minimum=1,maximum=50000000),
    trace_trials=dict(type='integer',minimum=0,maximum=1),
    objective=enum('party_win_rate'),
    selection=enum('train_win_rate_then_cost_weight_id_test')))


def schema(section='plan'):
    if section not in ('plan','dimension'):raise ValueError('section: plan/dimension')
    value=deepcopy(dict(plan=PLAN,dimension=DIMENSION)[section])
    value.update({'$schema':'https://json-schema.org/draft/2020-12/schema',
        '$defs':{'expression':expression_schema('expression')['$defs']['expression']},
        'description':'Bounded typed component/training/Codex search over unchanged encounter-1. Declared costs and qualification are conditional; no catalogue-wide or manufacturing legality certificate.'})
    return value
