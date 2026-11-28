"""Engineering-1 numerical contracts, independent of frozen research-1 combat."""
from copy import deepcopy
from .research_schema import obj, arr, enum, NAME, BOOL, schema as research_schema

VERSION = '4.1-M1'
ENGINE = 'engineering-1'
COLORS = ('red', 'blue', 'green', 'white', 'black', 'neutral')
LIMITS = dict(entities=32, components=128, assemblies=32, pools=128,
              transactions=128, operations=16, expression_steps=200000,
              ledger_entries=4096, result_bytes=1048576)
N = dict(type='number', minimum=0, maximum=1e9)
INTEGER = dict(type='integer', minimum=0, maximum=1000000)
PROVENANCE = obj(dict(status=enum('approved', 'working_candidate', 'experimental', 'historical'),
                      source=NAME))
VALUE = obj(dict(name=NAME, value=N))
CONTENT = obj(dict(color=enum(*COLORS), amount=N))
POOL = obj(dict(id=NAME, owner=NAME,
    kind=enum('personal_mana', 'codex', 'leywell', 'capacitor', 'hex_cell', 'consumable'),
    unit=enum('MP', 'Hex', 'count'), capacity=N, discharge=N, recharge=N,
    colors=arr(enum(*COLORS), 6, 1), contents=arr(CONTENT, 6), provenance=PROVENANCE))
CONTROLLER = obj(dict(mode=enum('self', 'occupied', 'remote', 'autonomous', 'hybrid', 'prismind'),
                      entity=NAME))
ENTITY = obj(dict(id=NAME, team=NAME, kind=enum('biological', 'mechanical', 'hybrid'),
                  hero=BOOL, controller=CONTROLLER, pool_ids=arr(NAME, 128)))
EXPRESSION = {'$ref': '#/$defs/expression'}
REQUIREMENT = obj(dict(name=NAME, expression=EXPRESSION, provenance=PROVENANCE))
COMPONENT = obj(dict(id=NAME, material=NAME, quality=dict(type='integer', minimum=0, maximum=6),
    size=NAME, classification=NAME, finished_weight=N, stock_consumed=N,
    abstract_cost=N, ratings=arr(VALUE, 32), provenance=PROVENANCE))
MODULE = obj(dict(id=NAME, component_ids=arr(NAME, 128, 1), children=arr(NAME, 64)))
CONNECTION = obj(dict(source=NAME, target=NAME, kind=enum('structure', 'power', 'data', 'fluid')))
ASSEMBLY = obj(dict(id=NAME, owner=NAME, governing=enum('weight', 'handling', 'installed'),
    component_ids=arr(NAME, 128, 1), composite_component_ids=arr(NAME, 128, 1),
    modules=arr(MODULE, 64), connections=arr(CONNECTION, 256), context=arr(VALUE, 32),
    requirements=arr(REQUIREMENT, 16)))
WASTE = obj(dict(pool=NAME, color=enum(*COLORS), amount=N))
OPERATION = {'oneOf': [
    obj(dict(kind=enum('consume'), pool=NAME, color=enum(*COLORS), amount=N, waste=arr(WASTE, 8))),
    obj(dict(kind=enum('transfer'), source=NAME, target=NAME, color=enum(*COLORS), amount=N)),
    obj(dict(kind=enum('refuel'), pool=NAME, color=enum(*COLORS), amount=N, supply_label=NAME)),
    obj(dict(kind=enum('service'), pool=NAME, color=enum(*COLORS), amount=N, service_label=NAME))]}
TRANSACTION = obj(dict(id=NAME, step=INTEGER, actor=NAME, reason=NAME,
                      operations=arr(OPERATION, LIMITS['operations'], 1)))
PAYLOAD = obj(dict(config_version=enum(1), mode=enum('numerical'),
    entities=arr(ENTITY, LIMITS['entities'], 1), components=arr(COMPONENT, LIMITS['components']),
    assemblies=arr(ASSEMBLY, LIMITS['assemblies']), pools=arr(POOL, LIMITS['pools']),
    transactions=arr(TRANSACTION, LIMITS['transactions'])))


def schema():
    return dict(**deepcopy(PAYLOAD), **{'$schema': 'https://json-schema.org/draft/2020-12/schema',
        '$defs': {'expression': research_schema('expression')['$defs']['expression']},
        'description': 'Engineering-1 / 4.1-M1, numerical feasibility only. Runtime validation '
        'also enforces ID references, acyclic modules, safe expression scopes, pooled capacities, '
        'color/unit compatibility and atomic resource accounting. Source classifications are caller-declared.'})
