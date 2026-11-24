"""Strict schema 3; training-1 remains opt-in on the existing two HP tools."""
from copy import deepcopy
from .spatial_schema import obj, num, enum, array, check, ID, BOOL
from .hp_d20_v2_schema import MODE as HISTORICAL_MODE
from . import specialty_weapons as sw
MODE=deepcopy(HISTORICAL_MODE)
for mode_schema in MODE['oneOf']:
    mode_schema['properties'].update(attribute_scaling=sw.SCALING,construction_ap=sw.CONSTRUCTION_AP)
from .hp_d20_schema import TYPES
from .duel_schema import MAX_ENCOUNTERS, MAX_WORK
from .engine import MAX_TRIALS
from .training_rules import ATTRIBUTES, STATISTICS, resolve_fighter, validate_ladder
from . import foundation, foundation_schema as fs
from .attribute_diagnostics import COMPARISONS,validate_comparisons

def attributes(low, high, integer=False):
    return obj({k:num(low,high,integer) for k in ATTRIBUTES})

NONHERO_BUDGET = obj(dict(policy=enum('explicit_nonhero'), attribute_points=num(0,10000,True),
    milestone_all=num(0,1000,True), base_sp=num(0,10000,True), base_tp=num(0,10000,True),
    skill_sp=num(0,10,True), skill_tp=num(0,10,True)))
PROGRESSION = obj(dict(starting_base=attributes(-1000,10000),
    multipliers=attributes(.01,10), hero_bonus=attributes(0,1000), allocated=attributes(0,10000,True),
    extra_earned_sp=num(0,10000,True), budget={'oneOf':[obj(dict(policy=enum('hero'))), NONHERO_BUDGET]},
    source_label=ID))
PROGRESSION['properties']['racial_rebase']=fs.RACIAL_REBASE
PURCHASE = obj(dict(name=ID, category=enum('craft','ability','utility','option'), cost=num(0,10000,True)))
WEAPON = obj(dict(name=ID, construction_label=ID, weight=num(0,100000),
    hands=enum(1,2), handling=enum('ordinary_explicit_fixture'), modes=array(MODE,1,4)))
WEAPON['properties']['specialty']=sw.SPECIALTY
ARMOR = obj(dict(rating=num(0,1000000,True), magic_resistance=num(0,1000000,True),
    weight=num(0,100000), requirements=obj({k:num(1,10000) for k in ('str','dex','end')})))
GEAR = obj(dict(weapon=WEAPON, armor=ARMOR, attack_mode=ID, available_hands=num(0,2,True),
    other_items=array(obj(dict(name=ID,weight=num(0,100000))),0,16)))
GEAR['properties']['budget_cost']=num(0,1000000000)
ATTACK = obj(dict(kind=enum('physical','magic_damage','sleep_status'), rating=num(0,100000),
    mp_cost=num(0,100,True), medium_cost=num(0,100,True), actions=enum(1,2)))
FIGHTER = obj(dict(name=ID, build=ID, level=num(1,100,True), hero=BOOL,
    classification=enum('ordinary','hero','legend'), progression=PROGRESSION,
    sp_purchases=array(PURCHASE,0,32), training=obj({k:num(0,100000,True) for k in STATISTICS}),
    equipment=GEAR, attack=ATTACK, resources=obj(dict(mp=num(0,100000,True),
        medium_required=BOOL,medium_units=num(0,100000,True)))))
FIGHTER['properties']['temporary_modifiers'] = obj(dict(attack_bonus=num(-1000,1000),evasion=num(-1000,1000)))
FIGHTER['properties'].update(encounter_kind=enum('player','npc','monster'),monster_modifiers=fs.MONSTER_MODIFIERS,
    tp_budget_limit=num(0,100000,True),hp_purchase_history=fs.HP_PURCHASE_HISTORY)
PRICE_LADDER = obj(dict(
    bands=array(obj(dict(first_rank=num(1,100000,True),last_rank=num(1,100000,True),
                         tp_per_rank=num(1,1000000,True))),1,32),
    continuation={'oneOf':[
        obj(dict(kind=enum('original_ladder'),source_start_rank=num(1,100000,True),
                 source_ranks_per_rank=num(1,100,True))),
        obj(dict(kind=enum('quadratic_bands'),ranks_per_band=num(1,100000,True),
                 initial_cost=num(1,1000000,True),linear=num(0,1000000,True),
                 quadratic=num(0,1000000,True)))]}))
SCHEDULE = obj({k:obj(dict(cost_multiplier=num(.1,100),unit=num(0,100000),
    price_ladder=PRICE_LADDER),['cost_multiplier','unit']) for k in STATISTICS})
for schedule in SCHEDULE['properties'].values():
    schedule['properties']['benefit']=fs.BENEFIT
PARAMETERS = obj(dict(label=ID, physical_attribute_coefficient=num(0,2),
    magic_attribute_coefficient=num(0,2), agile_damage_ratio=enum(.5,.6,.75,1.0),
    agile_reduction_scope=enum('attribute_only','whole_output'), training_schedule=SCHEDULE,
    ap_policy=enum('frozen_hp_d20_2_construction'),
    shimmer_overflow_policy=enum('carry_overflow_test'),
    status_policy=enum('pure_sleep_hp_thresholds_auto_break_test'),
    technique_policy=enum('proficiency_diagnostic_only'),
    magic_policy=enum('linear_int_times_mp_candidate'),
    movement_policy=enum('stationary_duel_derived_only')))
PARAMETERS['properties'].update(
    damage_identity=sw.DAMAGE_IDENTITY,
    base_stats=fs.BASE_STATS,weapon_progression=fs.WEAPON_PROGRESSION,
    attack_roll_policy=enum('legacy','natural_1_20'),
    weapon_rating_multiplier=num(0,10),
    hp_training=obj(dict(cap={'oneOf':[
        obj(dict(kind=enum('uncapped'))),
        obj(dict(kind=enum('percent_untrained'),percent=num(0,10000)))]},
        benefit=fs.BENEFIT)))

# Compact reusable builders are expanded and then validated as ordinary fixtures.
BUILD = obj(dict(specializations=array(enum('generalist','accuracy','damage','evasion','health','armor'),1,2),
    primary_share=num(0,1), support_fraction=num(0,1), attribute_weights=attributes(0,100),
    equipment_profile=enum('light','medium','heavy')))
GENERATION = obj(dict(version=enum(1),matchups=array(obj(dict(name=ID,
    level=num(1,100,True),population=enum('hero_vs_nonhero','nonhero_vs_nonhero','hero_vs_hero'),
    left=BUILD,right=BUILD,intentional_counter=BOOL,limit=num(1,1000,True))),1,16)))
from .foundation_generation import generation_schema
GENERATION=generation_schema(GENERATION,BUILD,FIGHTER,attributes)
from .specialty_generation import extend_schema
extend_schema(GENERATION,GEAR)
COMMON = dict(name=ID, combatants=array(FIGHTER,2,2),
    intentional_counter=BOOL, asymmetry_label=ID)
MATCHUPS = {
    TYPES[0]:obj(dict(**COMMON,max_attempts=num(1,1000,True))),
    TYPES[1]:obj(dict(**COMMON,max_rounds=num(1,1000,True),swap_sides=BOOL,
        turn_order_policy=enum('seeded_coin_fixed_test','reflex_d20_fixed_test')))}
CONFIGS = {kind:obj(dict(schema_version=enum(3),ruleset=enum('training-1'),
    parameters=PARAMETERS,matchups=array(matchup,1,16),trace_trials=num(0,2,True)),
    ['schema_version','ruleset','parameters','matchups']) for kind,matchup in MATCHUPS.items()}
GENERATED_CONFIG = obj(dict(schema_version=enum(3),ruleset=enum('training-1'),
    parameters=PARAMETERS,build_generation=GENERATION,trace_trials=num(0,2,True)),
    ['schema_version','ruleset','parameters','build_generation'])
for config in (*CONFIGS.values(),GENERATED_CONFIG):
    config['properties']['attribute_comparisons']=COMPARISONS
CONFIG = {'oneOf':[*CONFIGS.values(),GENERATED_CONFIG]}
SCHEMAS = {kind:obj(dict(experiment_type=enum(kind),seed=num(0,2**32-1,True),
    trials=num(1,MAX_TRIALS,True),**cfg['properties']),
    ['experiment_type','seed','trials',*cfg['required']]) for kind,cfg in CONFIGS.items()}
SCHEMA={'oneOf':list(SCHEMAS.values())}
GENERATED_SCHEMAS = {kind:obj(dict(experiment_type=enum(kind),seed=num(0,2**32-1,True),
    trials=num(1,MAX_TRIALS,True),**GENERATED_CONFIG['properties']),
    ['experiment_type','seed','trials',*GENERATED_CONFIG['required']]) for kind in TYPES}
SCHEMA['oneOf'].extend(GENERATED_SCHEMAS.values())


def validate(spec):
    mode=spec.get('experiment_type')
    if mode not in TYPES:
        raise ValueError('Unknown training experiment type')
    # JSON transports may serialize 1.0 as 1. Validate that numeric enum value
    # consistently without rewriting the saved input or historical float digests.
    checked=deepcopy(spec)
    parameters=checked.get('parameters')
    if isinstance(parameters,dict) and type(parameters.get('agile_damage_ratio')) is int and parameters['agile_damage_ratio']==1:
        parameters['agile_damage_ratio']=1.0
    check(checked,GENERATED_SCHEMAS[mode] if 'build_generation' in spec else SCHEMAS[mode],'training-1')
    raw, cfg=deepcopy(spec),deepcopy(spec)
    p=cfg['parameters']
    if sw.required(cfg):sw.validate_parameters(p)
    for k,schedule in p['training_schedule'].items():
        if k in ('accuracy','magical_accuracy','evasion') and (schedule['cost_multiplier'] != 1 or schedule['unit'] != 1):
            raise ValueError('Accuracy/evasion require cost multiplier 1 and +1 per rank')
        if 'price_ladder' in schedule:
            validate_ladder(schedule['price_ladder'])
        if 'benefit' in schedule:
            if k in ('accuracy','magical_accuracy','evasion'):
                raise ValueError('Accuracy/evasion benefits remain exactly +1 per rank')
            foundation.validate_curve(schedule['benefit'])
    if 'hp_training' in p:
        foundation.validate_curve(p['hp_training']['benefit'])
        if 'benefit' in p['training_schedule']['hp']:
            raise ValueError('Declare HP benefit only once')
    if 'weapon_progression' in p:
        foundation.validate_weapon(p['weapon_progression'])
    if 'build_generation' in cfg:
        from .training_generation import generate_matchups as legacy_generate
        from .foundation_generation import generate_matchups as improved_generate
        from .specialty_generation import generate_matchups as specialty_generate
        generate_matchups={1:legacy_generate,2:improved_generate,3:specialty_generate}[cfg['build_generation']['version']]
        cfg['matchups'] = generate_matchups(cfg['build_generation'],cfg['parameters'],mode==TYPES[0])
        for m in cfg['matchups']:
            receipts=m.pop('_generation_receipts',None)
            check(m,MATCHUPS[mode],'generated matchup')
            if receipts is not None:m['_generation_receipts']=receipts
    if cfg['trials']*len(cfg['matchups'])>MAX_ENCOUNTERS:
        raise ValueError('Existing encounter ceiling exceeded')
    bound='max_attempts' if mode==TYPES[0] else 'max_rounds'
    if sum(cfg['trials']*m[bound] for m in cfg['matchups'])>MAX_WORK:
        raise ValueError('Existing work ceiling exceeded')
    names=[m['name'] for m in cfg['matchups']]
    if len(names)!=len(set(names)):
        raise ValueError('Duplicate matchup names')
    if mode==TYPES[1]:
        paired={m['swap_sides'] for m in cfg['matchups']}
        if len(paired)!=1 or (True in paired and cfg['trials']%2):
            raise ValueError('Consistent mirrored sides require even trials')
    for m in cfg['matchups']:
        if m['combatants'][0]['name']==m['combatants'][1]['name']:
            raise ValueError('Distinct combatant names required')
        for f in m['combatants']:
            policy=f['progression'].get('racial_rebase')
            if policy and len(set(policy['applicable_attributes']))!=len(policy['applicable_attributes']):
                raise ValueError('Duplicate racial rebase attribute; subtraction must apply once')
            if (f['classification']=='hero') != f['hero'] and f['classification']!='legend':
                raise ValueError('Hero flag and classification disagree')
            if f['attack']['kind']=='physical' and (f['attack']['mp_cost'] or f['attack']['medium_cost']):
                raise ValueError('Physical attacks do not spend magical resources')
        m['resolved']=[resolve_fighter(f,p) for f in m['combatants']]
    cfg.setdefault('trace_trials',0)
    validate_comparisons(cfg)
    return raw,cfg
