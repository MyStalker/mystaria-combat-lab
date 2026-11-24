"""Opt-in Upgrade 3.3 progression arithmetic; no catalogue or canon mutation."""
from decimal import Decimal
from hashlib import sha256
import json

from .hp_d20_v2_rules import decimal as D, floor

BASE_STATS = dict(ordinary_hp=50, hp_per_end=4, physical_accuracy=0,
    magical_accuracy=0, evasion=0, carrying_capacity=0, capacity_per_str=1,
    capacity_per_end=1, physical_damage=0, magical_damage=0,
    physical_accuracy_coefficients=dict(str=.05,dex=.05,end=0,int=0,skill=0),
    magical_accuracy_coefficients=dict(str=0,dex=.05,end=0,int=.05,skill=0),
    evasion_coefficients=dict(str=0,dex=.05,end=.05,int=0,skill=0))
INTRODUCTORY = {1:(.50,1.50),2:(.60,1.40),3:(.75,1.25),4:(.90,1.10)}


def active(parameters):
    return any(parameters.get(k)==0 for k in ('physical_attribute_coefficient','magic_attribute_coefficient')) or any(k in parameters for k in ('base_stats','weapon_progression')) or any(
        'benefit' in s for s in parameters.get('training_schedule',{}).values()) or (
        parameters.get('hp_training',{}).get('benefit',{}).get('kind') in ('linear_capped','anchors','bands')) or any(
        k in parameters.get('hp_training',{}).get('benefit',{}) for k in ('initial','value'))


def required(spec):
    return spec.get('ruleset')=='training-1' and (active(spec.get('parameters',{})) or
        any(spec.get('parameters',{}).get(k)==0 for k in ('physical_attribute_coefficient','magic_attribute_coefficient')) or
        spec.get('build_generation',{}).get('version')==2 or 'attribute_comparisons' in spec or
        any(fixture_active(f) for m in spec.get('matchups',[]) for f in m.get('combatants',[])))


def fixture_active(f):
    return any(k in f for k in ('encounter_kind','monster_modifiers','tp_budget_limit','hp_purchase_history')) or 'racial_rebase' in f['progression']


def base_stats(parameters):
    supplied=parameters.get('base_stats',{})
    result={**BASE_STATS,**supplied}
    for k in ('physical_accuracy','magical_accuracy','evasion'):
        field=k+'_coefficients'
        result[field]={**BASE_STATS[field],**supplied.get(field,{})}
    return result


def validate_curve(curve):
    kind=curve['kind']
    if kind=='anchors':
        levels=[a['level'] for a in curve['anchors']]
        if levels!=sorted(set(levels)):
            raise ValueError('Progression anchors require strictly increasing distinct levels')
    if kind=='bands':
        next_level=1
        for band in curve['bands']:
            if band['first_level']!=next_level or band['last_level']<next_level:
                raise ValueError('Benefit bands must cover levels 1 through 100 without gaps')
            next_level=band['last_level']+1
        if next_level!=101:
            raise ValueError('Benefit bands must cover levels 1 through 100')
    if kind=='linear_capped' and D(curve['maximum'])<D(curve['initial']):
        raise ValueError('Maximum benefit cannot be below initial benefit')


def curve_value(curve,level,unit=0):
    kind=curve['kind']
    if kind=='static':
        return D(curve.get('value',unit))
    if kind=='linear_level':
        return D(curve.get('initial',unit))+D(curve['per_level'])*(level-1)
    if kind=='linear_capped':
        return min(D(curve['maximum']),D(curve['initial'])+D(curve['per_level'])*(level-1))
    if kind=='bands':
        return D(next(b['value'] for b in curve['bands'] if b['first_level']<=level<=b['last_level']))
    anchors=curve['anchors']
    if level<=anchors[0]['level']:
        return D(anchors[0]['value'])
    for left,right in zip(anchors,anchors[1:]):
        if level<=right['level']:
            return D(left['value'])+(D(right['value'])-D(left['value']))*D(level-left['level'])/D(right['level']-left['level'])
    return D(anchors[-1]['value'])


def training_unit(stat,level,parameters):
    schedule=parameters['training_schedule'][stat]
    curve=schedule.get('benefit')
    if stat=='hp' and 'hp_training' in parameters:
        if curve is not None:
            raise ValueError('Declare HP benefit in hp_training or its schedule, not both')
        curve=parameters['hp_training']['benefit']
    return curve_value(curve,level,schedule['unit']) if curve else D(schedule['unit'])


def untrained_hp(end,parameters):
    b=base_stats(parameters)
    return D(b['ordinary_hp'])+D(b['hp_per_end'])*D(end)


def derived_accuracy(stat,attributes,parameters):
    b=base_stats(parameters)
    return floor(D(b[stat])+sum((D(attributes[k])*D(c) for k,c in b[stat+'_coefficients'].items()),D(0)))


def rebased_start(progression):
    start={k:D(v) for k,v in progression['starting_base'].items()}
    policy=progression.get('racial_rebase')
    if policy and policy['starting_base_includes_increase']:
        for k in policy['applicable_attributes']:
            start[k]-=10
    # Minimum is imposed on final effective attributes, after multiplier application.
    return start


def weapon_contribution(fighter,parameters):
    stored=D(fighter['mode']['weapon_rating'])
    multiplied=stored*D(parameters.get('weapon_rating_multiplier',1))
    curve=parameters.get('weapon_progression')
    if not curve:
        return multiplied
    ref=curve_value(curve['reference_rating'],fighter['level'])*D(curve['reference_multiplier'])
    return multiplied*curve_value(curve['contribution'],fighter['level'])/ref


def validate_weapon(curve):
    for k in ('reference_rating','contribution'):
        validate_curve(curve[k])
        if [a['level'] for a in curve[k]['anchors']][::len(curve[k]['anchors'])-1]!=[1,100]:
            raise ValueError('Weapon curves require explicit level 1 and 100 endpoints')
    if any(D(a['value'])<=0 for a in curve['reference_rating']['anchors']):
        raise ValueError('Reference weapon ratings must stay positive')
    if curve['preserve_endpoint'] and curve_value(curve['contribution'],100)!=curve_value(curve['reference_rating'],100)*D(curve['reference_multiplier']):
        raise ValueError('Weapon endpoint must preserve original rating times multiplier')


def monster_factors(f):
    policy=f.get('monster_modifiers')
    if not policy:
        return D(1),D(1)
    if f.get('encounter_kind')!='monster':
        raise ValueError('Monster modifiers require explicit encounter_kind monster; NPC is not monster')
    hp,dmg=INTRODUCTORY.get(f['level'],(1,1)) if policy['policy']=='introductory_guideline' else (policy['hp_multiplier'],policy['damage_multiplier'])
    mode=policy['mode']
    return (D(hp) if mode in ('hp_only','combined') else D(1),
            D(dmg) if mode in ('damage_only','combined') else D(1))


def effective_identity(f):
    """Ignore display identity/bookkeeping, retain every implemented combat property."""
    keys=('hero','level','attributes_exact','max_hp','max_reserve','attack_bonus',
        'physical_accuracy','magical_accuracy','evasion','technique_proficiency_candidate',
        'athletics','reflex','armor','magic_resistance','status_resistance_hp_candidate',
        'mode','fixed_ap','attack','resources','effects_exact','temporary_modifiers','monster_damage_multiplier')
    data={k:f[k] for k in keys if k in f}
    data['mode']={k:v for k,v in data['mode'].items() if k!='name'}
    if 'specialty_modifiers' in f:
        data['specialty_modifiers']=f['specialty_modifiers']
        # Fixed AP already participates; its provenance label is not combat power.
        data['mode'].pop('construction_ap',None)
    return sha256(json.dumps(data,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def duplicate_builds(matchups):
    groups={}
    for m in matchups:
        for side,f in enumerate(m['resolved']):
            groups.setdefault(effective_identity(f),[]).append(dict(matchup=m['name'],side=side,name=f['name'],requested_build=f['build']))
    return [dict(effective_build_sha256=k,occurrences=v) for k,v in groups.items() if len(v)>1]


def available_routes(fixture,opponent,parameters):
    from copy import deepcopy
    from .training_rules import resolve_fighter,damage
    if fixture['attack']['kind']!='physical':
        modes=[fixture['equipment']['attack_mode']]
    else:
        modes=[m['name'] for m in fixture['equipment']['weapon']['modes']]
    routes=[]
    for mode in modes:
        f=deepcopy(fixture);f['equipment']['attack_mode']=mode
        try:
            r=resolve_fighter(f,parameters);d=damage(r,opponent,parameters)
        except ValueError:
            continue  # Requirements/handling still determine actual availability.
        routes.append(dict(mode=mode,kind=f['attack']['kind'],normal_post_armor_damage=d['normal'],
            critical_post_armor_damage=2*d['normal'],fixed_ap=d['ap'],raw=d['raw']))
    return dict(routes=routes,all_available_damage_routes_zero=all(r['normal_post_armor_damage']==0 for r in routes),
        scope='Declared legal equipped modes and current spell only; no invented inventory, weak point or automatic switching')
