"""Opt-in current-character numerical contracts; historical schemas are frozen."""
from copy import deepcopy
from .research_schema import obj, arr, enum, NAME, BOOL, schema as research_schema
from .engineering_schema import PROVENANCE

ENGINE = 'character-1'
MILESTONE = '4.1-M2'
ATTRIBUTES = ('str', 'dex', 'end', 'int', 'skill')
TRAINING = ('accuracy', 'agility', 'hp', 'physical_damage', 'magical_damage',
            'armor', 'energy_resistance', 'movement', 'status_resistance')
N = dict(type='number', minimum=0, maximum=100000)
SIGNED = dict(type='number', minimum=-10000, maximum=10000)
INTEGER = dict(type='integer', minimum=0, maximum=1000)
E = {'$ref': '#/$defs/expression'}
ATTRS = obj({k: N for k in ATTRIBUTES})
RANKS = obj({k: INTEGER for k in (*TRAINING, 'mana_capacity')}, [])
RANKS['properties']['mana_capacity'] = dict(type='integer', minimum=0, maximum=20)
CUSTOM_RACE = obj(dict(base=obj({k: SIGNED for k in ATTRIBUTES}),
    multipliers=obj({k: dict(type='number', minimum=.01, maximum=10) for k in ATTRIBUTES}),
    mana_mode=enum('ordinary', 'moontouched', 'thornguard', 'drakyn'), provenance=PROVENANCE))
SCHEDULE = obj(dict(price=E, benefit=E, provenance=PROVENANCE))
POLICY = obj(dict(config_version=enum(1), status=enum('experimental'),
    poise_strength_bonus=E, hp_allowance_basis=enum('natural_only', 'hp_eligible_end'),
    training=obj({k: SCHEDULE for k in TRAINING}), provenance=PROVENANCE))
ENHANCEMENT = obj(dict(id=NAME, kind=enum('enchantment', 'cybernetic'),
    attributes=ATTRS, qualification=obj({k: N for k in (*ATTRIBUTES, 'weight_capacity', 'handling')}),
    initiative_bonus=N, reflex_bonus=N, provenance=PROVENANCE))
REQUIREMENT = obj(dict(name=NAME, expression=E, provenance=PROVENANCE))
EQUIPMENT = obj(dict(id=NAME, governing=enum('weight', 'handling'), burden=N,
    armor=N, energy_resistance=N, accuracy_bonus=SIGNED, agility_bonus=SIGNED,
    defense_bonus=SIGNED, requirements=arr(REQUIREMENT, 16), provenance=PROVENANCE))
PERMISSION = obj(dict(id=NAME, kind=enum('physical', 'tool', 'spell'),
    source=enum('innate', 'equipment', 'sp_purchase'), source_id=NAME,
    effects=arr(enum('damage', 'physical_control', 'feint', 'utility'), 4, 1), provenance=PROVENANCE))
PURCHASE = obj(dict(id=NAME, cost=dict(type='integer', minimum=0, maximum=100000),
    category=enum('craft', 'ability', 'utility'), provenance=PROVENANCE))
PROFILE = obj(dict(id=NAME, kind=enum('physical', 'magical', 'technological'),
    accuracy_basis=enum('physical_accuracy', 'magical_accuracy'), accuracy_bonus=SIGNED, inherent_damage=N,
    attribute_damage=E, fixed_ap=N, permission_ids=arr(NAME, 16, 1), provenance=PROVENANCE))
GRANTS = obj(dict(attribute_points=INTEGER, sp=INTEGER, tp=INTEGER, provenance=PROVENANCE))
NONHERO = obj(dict(attribute_points=INTEGER, milestone_all=INTEGER, base_sp=INTEGER,
    base_tp=INTEGER, sp_per_skill=N, tp_per_skill=N, hp_allowance_per_skill=N,
    provenance=PROVENANCE))
BUILD = obj(dict(id=NAME, name=NAME, hero=BOOL, level=dict(type='integer', minimum=1, maximum=100),
    race=NAME, custom_race=CUSTOM_RACE, nonhero_progression=NONHERO,
    allocated=obj({k: dict(type='integer', minimum=0, maximum=100000) for k in ATTRIBUTES}),
    grants=GRANTS, enhancements=arr(ENHANCEMENT, 32), equipment=arr(EQUIPMENT, 32),
    sp_purchases=arr(PURCHASE, 64), permissions=arr(PERMISSION, 64),
    profiles=arr(PROFILE, 32), ranks=RANKS),
    ['id', 'name', 'hero', 'level', 'race', 'allocated', 'grants', 'enhancements',
     'equipment', 'sp_purchases', 'permissions', 'profiles', 'ranks'])
CONSTRUCT = obj(dict(config_version=enum(1), mode=enum('numerical'), build=BUILD, policy=POLICY))
ACTION = obj(dict(id=NAME, turn=dict(type='integer', minimum=0, maximum=1000000),
    actor=NAME, target=NAME, profile=NAME, permission=NAME,
    effect=enum('damage', 'physical_control', 'feint', 'utility'),
    actions=enum(1, 2), geometry_confirmed=BOOL, mana_source=enum('none', 'personal', 'external'),
    mana_investment=N, full_channel_limit=dict(type='integer', minimum=0, maximum=100000),
    minimum_one_mp_eligible=BOOL, roll=dict(type='integer', minimum=1, maximum=20),
    confirmation=dict(type='integer', minimum=1, maximum=20)),
    ['id', 'turn', 'actor', 'target', 'profile', 'permission', 'effect', 'actions',
     'geometry_confirmed', 'mana_source', 'mana_investment', 'full_channel_limit', 'minimum_one_mp_eligible'])
ACTIONS = obj(dict(config_version=enum(1), mode=enum('numerical'),
    characters=arr(CONSTRUCT, 32, 1), actions=arr(ACTION, 256)))


def schema(section='construct'):
    if section not in ('construct', 'actions'):
        raise ValueError('section: construct/actions')
    result = deepcopy(CONSTRUCT if section == 'construct' else ACTIONS)
    result.update({'$schema': 'https://json-schema.org/draft/2020-12/schema',
                   '$defs': {'expression': research_schema('expression')['$defs']['expression']},
                   'description': 'Character-1 numerical construction or commitment/check diagnostics. '
                   'Runtime additionally checks budgets, safe expressions, IDs, permissions and domains. '
                   'No combat effects, fuel resolution or full catalogue/anatomical legality is inferred.'})
    return result
