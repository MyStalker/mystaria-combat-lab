"""training-1 arithmetic. Candidate prices/effects are data, never global canon."""
from decimal import Decimal, ROUND_CEILING
from .hp_d20_v2_rules import (decimal as D, floor, qualified, fixed_ap,
    resolve as legacy_resolve, probabilities as legacy_probabilities)
from . import foundation, specialty_weapons as sw

RULESET = 'training-1'
ATTRIBUTES = ('str', 'dex', 'end', 'int', 'skill')
STATISTICS = ('accuracy', 'magical_accuracy', 'evasion', 'hp', 'physical_damage',
              'magical_damage', 'technique', 'movement', 'reflex', 'armor',
              'magic_resistance', 'status_resistance')


def flexible(parameters):
    return 'damage_identity' in parameters or foundation.active(parameters) or any(k in parameters for k in ('attack_roll_policy', 'hp_training', 'weapon_rating_multiplier'))


def resolve(roll, attack, evasion, confirmation=None, parameters=None):
    if (parameters or {}).get('attack_roll_policy', 'legacy') == 'legacy':
        return legacy_resolve(roll, attack, evasion, confirmation)
    result = legacy_resolve(roll, attack, evasion, confirmation)
    hit = roll == 20 or (roll != 1 and result['margin'] >= 0)
    threat = roll == 20
    critical = threat and confirmation is not None and (confirmation == 20 or
        (confirmation != 1 and confirmation + attack >= result['defense_target']))
    result.update(hit=hit, critical_threat=threat, critical=critical,
        critical_failure=not hit and (roll == 1 or result['margin'] <= -10),
        confirmation_roll=confirmation if threat else None,
        confirmation_total=confirmation+attack if threat and confirmation is not None else None,
        status_buildup_multiplier=2 if critical else 1)
    return result


def probabilities(attack, evasion, parameters=None):
    if (parameters or {}).get('attack_roll_policy', 'legacy') == 'legacy':
        return legacy_probabilities(attack, evasion)
    hits = 1+sum(r+attack >= 10+evasion for r in range(2,20))
    h = hits/20
    crit = hits/400
    return dict(hit_including_critical=h, normal_hit=h-crit, critical_success=crit,
        critical_failure=(1+sum(r+attack-(10+evasion)<=-10 for r in range(2,20)))/20, miss=1-h)


def hp_benefit(fighter, parameters, end, ranks):
    """Ordinary-HP cap only; every paid rank must improve rounded ordinary HP."""
    policy = parameters['hp_training']
    unit = foundation.training_unit('hp',fighter['level'],parameters)
    base = foundation.untrained_hp(end,parameters)
    untrained = max(1, floor(base))
    cap = policy['cap']
    maximum = (floor(D(untrained)*D(cap['percent'])/100)
               if cap['kind'] == 'percent_untrained' else None)
    nominal = unit*ranks
    applied = min(nominal,D(maximum)) if maximum is not None else nominal
    history=fighter.get('hp_purchase_history')
    if history is not None:
        if len(history)!=ranks or any(x['level']>fighter['level'] for x in history) or [x['level'] for x in history]!=sorted(x['level'] for x in history):
            raise ValueError('HP purchase history must give each rank in chronological order through current level')
        for rank,receipt in enumerate(history,1):
            old_unit=foundation.training_unit('hp',receipt['level'],parameters)
            old_hp=receipt['untrained_ordinary_hp']
            if old_hp>untrained:
                raise ValueError('Historical untrained HP cannot exceed current untrained HP in this monotone progression fixture')
            old_cap=floor(D(old_hp)*D(cap['percent'])/100) if maximum is not None else None
            def old_gain(count):
                value=count*old_unit
                return floor(min(value,D(old_cap)) if old_cap is not None else value)
            if old_gain(rank)<=old_gain(rank-1):
                raise ValueError('Historical HP rank had no benefit when purchased')
    # Rounding is exactly the existing final HP floor; cap is an integer HP allowance.
    hp = max(1, floor(base+applied))
    per_rank = []
    previous = untrained
    for rank in range(1,ranks+1):
        amount = min(unit*rank,D(maximum)) if maximum is not None else unit*rank
        current = max(1,floor(base+amount))
        gain = current-previous
        if gain <= 0 and not (history is not None and history[rank-1]['level']<fighter['level']):
            raise ValueError(f'HP rank {rank} provides no ordinary HP benefit; do not spend TP on it')
        per_rank.append(gain)
        previous = current
    previous_nominal = unit*max(0,ranks-1)
    partial = bool(ranks and maximum is not None and previous_nominal < maximum < nominal)
    diagnostic=dict(untrained_ordinary_hp=untrained, cap_hp=maximum,
        cap_excludes_shimmer=True, benefit_per_rank=float(unit),
        nominal_purchased_hp=float(nominal), effective_purchased_hp=hp-untrained,
        effective_hp_per_rank=per_rank, partially_effective_rank=ranks if partial else None,
        partial_rank_nominal_hp=float(unit) if partial else None,
        partial_rank_effective_hp=per_rank[-1] if partial else None,
        cap_reached=maximum is not None and nominal >= maximum,
        warnings=['Final HP rank is partially effective; full rank TP price applies'] if partial else [])
    if history is not None:
        diagnostic['retained_earlier_ranks_without_current_benefit']=[i+1 for i,gain in enumerate(per_rank) if gain==0]
        diagnostic['purchase_history_scope']='Explicit historical untrained-HP receipts; current benefits apply to all ranks; no refund or repurchase required'
    return applied,diagnostic


def rank_cost(rank, ladder=None):
    """Four-rank bands; after 20: 22,29,37,46,... TP per rank. No rank cap."""
    band = (rank - 1) // 4
    if rank < 1:
        raise ValueError('Purchased rank must be positive')
    if ladder is not None:
        return ladder_cost(rank, ladder)-ladder_cost(rank-1, ladder)
    return 2 + band * (band + 3) // 2


def original_cost(ranks):
    # Formula avoids a loop proportional to user input. Prices in blocks of four.
    bands, remainder = divmod(ranks, 4)
    ladder = 8*bands + 2*(bands*(bands-1)*(2*bands-1)//6 + 3*bands*(bands-1)//2)
    ladder += remainder * (2 + bands*(bands+3)//2)
    return ladder


def ladder_cost(ranks, ladder):
    """Bounded band arithmetic, independent of the number of purchased ranks."""
    total, last = 0, 0
    for band in ladder['bands']:
        count = max(0, min(ranks, band['last_rank'])-band['first_rank']+1)
        total += count*band['tp_per_rank']
        last = band['last_rank']
    remaining = max(0, ranks-last)
    tail = ladder['continuation']
    if tail['kind'] == 'original_ladder':
        start = tail['source_start_rank']-1
        total += original_cost(start+remaining*tail['source_ranks_per_rank'])-original_cost(start)
    else:
        bands, rem = divmod(remaining, tail['ranks_per_band'])
        # Cost in continuation band b: c + linear*b + quadratic*b*(b-1)/2.
        c, linear, quadratic = (tail[k] for k in ('initial_cost','linear','quadratic'))
        total += tail['ranks_per_band']*(c*bands+linear*bands*(bands-1)//2+
            quadratic*bands*(bands-1)*(bands-2)//6)
        total += rem*(c+linear*bands+quadratic*bands*(bands-1)//2)
    return total


def validate_ladder(ladder):
    """Structural bounds are checked by schema; reject gaps and falling prices."""
    next_rank, previous = 1, 0
    for band in ladder['bands']:
        if band['first_rank'] != next_rank or band['last_rank'] < band['first_rank']:
            raise ValueError('Price ladder bands must be contiguous from rank 1')
        if band['tp_per_rank'] < previous:
            raise ValueError('Price ladder costs must not decrease')
        next_rank, previous = band['last_rank']+1, band['tp_per_rank']
    if rank_cost(next_rank, ladder) < previous:
        raise ValueError('Price ladder continuation must not decrease')


def training_cost(ranks, schedule):
    ladder = (ladder_cost(ranks, schedule['price_ladder']) if 'price_ladder' in schedule
              else original_cost(ranks))
    return int((D(ladder) * D(schedule['cost_multiplier'])).to_integral_value(rounding=ROUND_CEILING))


def progression(fighter):
    p, level = fighter['progression'], fighter['level']
    allocated = p['allocated']
    if fighter['hero']:
        if p['budget']['policy'] != 'hero':
            raise ValueError('Heroes require approved Hero progression bookkeeping')
        budget = dict(attribute_points=2*(level-1), milestone_all=level//5,
                      base_sp=2*level, base_tp=2*level, skill_sp=2, skill_tp=2)
    else:
        if p['budget']['policy'] != 'explicit_nonhero':
            raise ValueError('Non-Hero advancement must be explicit')
        budget = {k:v for k,v in p['budget'].items() if k != 'policy'}
    if sum(allocated.values()) > budget['attribute_points']:
        raise ValueError('Illegal allocated attribute budget')
    if not fighter['hero'] and any(p['hero_bonus'].values()):
        raise ValueError('Non-Hero cannot silently receive Hero-specific bonuses')
    starting = foundation.rebased_start(p)
    attrs = {k: max(D(1), (starting[k] + D(allocated[k]) +
                 D(budget['milestone_all']) + D(p['hero_bonus'][k])) * D(p['multipliers'][k])) for k in ATTRIBUTES}
    earned_sp = budget['base_sp'] + allocated['skill']*budget['skill_sp'] + p['extra_earned_sp']
    earned_tp = budget['base_tp'] + allocated['skill']*budget['skill_tp'] + p['extra_earned_sp']
    spent_sp = sum(x['cost'] for x in fighter['sp_purchases'])
    if spent_sp > earned_sp:
        raise ValueError('Illegal SP spending')
    return attrs, dict(**budget, attribute_spent=sum(allocated.values()),
        attribute_unspent=budget['attribute_points']-sum(allocated.values()),
        attribute_allocation=dict(allocated), total_sp=earned_sp, sp_spent=spent_sp,
        sp_unspent=earned_sp-spent_sp, total_tp=earned_tp)


def resolve_fighter(fighter, parameters):
    a, ledger = progression(fighter)
    ranks = fighter['training']
    costs = {k:training_cost(ranks[k], parameters['training_schedule'][k]) for k in STATISTICS}
    spent = sum(costs.values())
    available = fighter.get('tp_budget_limit',ledger['total_tp'])
    if available > ledger['total_tp']:
        raise ValueError('Available TP cannot exceed naturally earned TP')
    if spent > available:
        raise ValueError('Illegal TP allocation: spending exceeds earned TP')
    exact_effects = {k:D(ranks[k])*foundation.training_unit(k,fighter['level'],parameters) for k in STATISTICS}
    hp_diagnostic = None
    if 'hp_training' in parameters:
        exact_effects['hp'], hp_diagnostic = hp_benefit(fighter,parameters,a['end'],ranks['hp'])
    effects = {k:float(v) for k,v in exact_effects.items()}
    ledger.update(tp_spent=spent, tp_unspent=ledger['total_tp']-spent, tp_costs=costs,
                  purchased_ranks=dict(ranks), training_effects=effects)
    if 'tp_budget_limit' in fighter:
        ledger.update(available_tp=available,tp_unspent=available-spent,
            earned_tp_withheld=ledger['total_tp']-available)
    if hp_diagnostic is not None:
        ledger['hp_training'] = hp_diagnostic
    if flexible(parameters) or 'temporary_modifiers' in fighter or foundation.fixture_active(fighter):
        ledger['tp_investment_shares'] = {k:v/spent if spent else 0 for k,v in costs.items()}
    gear = fighter['equipment']
    selected = next((m for m in gear['weapon']['modes'] if m['name'] == gear['attack_mode']), None)
    if selected is None or not qualified(selected, a):
        raise ValueError('Illegal selected weapon mode/requirements')
    if len({m['name'] for m in gear['weapon']['modes']}) != len(gear['weapon']['modes']):
        raise ValueError('Duplicate weapon mode name')
    if gear['weapon']['hands'] > gear['available_hands']:
        raise ValueError('Insufficient free hands')
    if any(D(a[k]) < D(v) for k,v in gear['armor']['requirements'].items()):
        raise ValueError('Illegal armor requirements')
    weight = floor(sum((D(x['weight']) for x in [gear['weapon'], gear['armor'], *gear['other_items']]), D(0)))
    base_stats = foundation.base_stats(parameters)
    capacity = floor(D(base_stats['carrying_capacity'])+D(a['str'])*D(base_stats['capacity_per_str'])+
        D(a['end'])*D(base_stats['capacity_per_end']))
    if weight > capacity:
        raise ValueError('Equipped Weight exceeds shared STR+END capacity')
    attack = fighter['attack']
    if attack['kind'] != 'physical':
        if not any(x['category'] == 'craft' for x in fighter['sp_purchases']):
            raise ValueError('Magical fixture requires an explicit SP Craft purchase')
        if attack['mp_cost'] == 0 or fighter['resources']['mp'] < attack['mp_cost']:
            raise ValueError('Magical fixture requires finite sufficient MP')
        if fighter['resources']['medium_required'] and fighter['resources']['medium_units'] < attack['medium_cost']:
            raise ValueError('Insufficient magical medium')
    attr_accuracy = floor((D(a['str'])+D(a['dex']))/20)
    magical_accuracy = floor((D(a['int'])+D(a['dex']))/20)
    evasion = floor((D(a['dex'])+D(a['end']))/20)
    if 'base_stats' in parameters:
        attr_accuracy = foundation.derived_accuracy('physical_accuracy',a,parameters)
        magical_accuracy = foundation.derived_accuracy('magical_accuracy',a,parameters)
        evasion = foundation.derived_accuracy('evasion',a,parameters)
    hp = max(1, floor(foundation.untrained_hp(a['end'],parameters)+exact_effects['hp']))
    before_monster_hp = hp
    monster_hp, monster_damage = foundation.monster_factors(fighter)
    hp = max(1,floor(D(hp)*monster_hp))
    # Technique is explicitly a proficiency candidate, not the old raw-attribute score.
    technique = floor((D(a['str'])+D(a['dex']))/20)+effects['technique']
    athletics = floor(D(a['dex'])/20)+effects['movement']
    result = dict(name=fighter['name'], build=fighter['build'], hero=fighter['hero'],
        classification=fighter['classification'], level=fighter['level'],
        attributes={k:float(v) for k,v in a.items()}, attributes_exact={k:str(v) for k,v in a.items()},
        ledger=ledger, max_hp=hp, max_reserve=hp if fighter['hero'] else 0,
        attack_bonus=(attr_accuracy+effects['accuracy'] if attack['kind']=='physical' else magical_accuracy+effects['magical_accuracy']),
        physical_accuracy=attr_accuracy+effects['accuracy'], magical_accuracy=magical_accuracy+effects['magical_accuracy'],
        evasion=evasion+effects['evasion'], technique_proficiency_candidate=technique,
        athletics=athletics, movement_feet=30+5*floor(D(athletics)/2),
        reflex=floor(D(a['dex'])/20)+effects['reflex'],
        armor=gear['armor']['rating']+effects['armor'],
        magic_resistance=gear['armor']['magic_resistance']+effects['magic_resistance'],
        status_resistance_hp_candidate=effects['status_resistance'],
        mode=selected, fixed_ap=fixed_ap(selected), weight=weight, weight_capacity=capacity,
        attack=dict(attack), resources=dict(fighter['resources']), effects=effects,
        effects_exact={k:str(v) for k,v in exact_effects.items()})
    if 'temporary_modifiers' in fighter:
        modifiers = dict(fighter['temporary_modifiers'])
        result['temporary_modifiers'] = modifiers
        result['attack_bonus'] += modifiers['attack_bonus']
        result['evasion'] += modifiers['evasion']
    if foundation.active(parameters) or foundation.fixture_active(fighter):
        result.update(encounter_kind=fighter.get('encounter_kind','player' if fighter['hero'] else 'npc'),
            monster_damage_multiplier=str(monster_damage),
            monster_adjustments=dict(hp_multiplier=str(monster_hp),damage_multiplier=str(monster_damage),
                ordinary_hp_before_multiplier=before_monster_hp,
                hp_stage='Once after ordinary HP final floor, before reserve creation',
                damage_stage='Once after raw damage floor, before armor and critical doubling'),
            attribute_contributions=dict(
                hp_from_end=str(D(base_stats['hp_per_end'])*a['end']),base_hp=base_stats['ordinary_hp'],
                physical_accuracy_before_training=attr_accuracy,magical_accuracy_before_training=magical_accuracy,
                evasion_before_training=evasion,base_capacity=base_stats['carrying_capacity'],
                capacity_from_str=str(D(base_stats['capacity_per_str'])*a['str']),
                capacity_from_end=str(D(base_stats['capacity_per_end'])*a['end'])),
            training_benefits_per_rank={k:str(foundation.training_unit(k,fighter['level'],parameters)) for k in STATISTICS})
        if 'racial_rebase' in fighter['progression']:
            ledger['racial_rebase']=dict(policy=dict(fighter['progression']['racial_rebase']),
                original_starting_base=dict(fighter['progression']['starting_base']),
                rebased_starting_base={k:str(v) for k,v in foundation.rebased_start(fighter['progression']).items()},
                order='Subtract once from marked starting bases; add allocation/milestones/Hero bonuses; multiply; minimum effective 1')
    sw.augment_resolved(result,gear,parameters)
    return result


def governing(mode, a):
    if mode['scaling'] == 'both':
        return D(a['str'])+D(a['dex']), False
    if mode['scaling'] == 'either':
        r = mode['requirements']
        eligible = []
        if D(a['str']) >= D(r['str']):
            eligible.append((D(a['str']), False))
        if D(a['dex']) >= D(r['dex']) and D(a['str']) >= D(r['support_str']):
            eligible.append((D(a['dex']), True))
        return max(eligible, key=lambda v:v[0])
    return D(a[mode['scaling']]), mode['scaling']=='dex'


def damage(attacker, defender, parameters, critical=False):
    spell = attacker['attack']['kind'] != 'physical'
    attrs=attacker['attributes_exact']
    effects=attacker['effects_exact']
    base=foundation.base_stats(parameters)
    if spell:
        raw = max(0, floor((D(attrs['int'])*D(parameters['magic_attribute_coefficient'])+
            D(attacker['attack']['rating'])+D(effects['magical_damage'])+D(base['magical_damage']))*D(attacker['attack']['mp_cost'])))
        armor, ap = defender['magic_resistance'], 0
    else:
        value, agile = sw.attribute_value(attacker['mode'], attrs, governing)
        attr = value*D(parameters['physical_attribute_coefficient'])
        ratio = D(parameters['agile_damage_ratio']) if agile else D(1)
        if parameters['agile_reduction_scope'] == 'attribute_only':
            attr *= ratio
        weapon = foundation.weapon_contribution(attacker,parameters)
        identity=parameters.get('damage_identity',{})
        modifiers=attacker.get('specialty_modifiers',{})
        attr*=D(modifiers.get('attribute_multiplier',1))
        weapon*=D(identity.get('weapon_multiplier',1))*D(modifiers.get('weapon_multiplier',1))
        purchased=D(effects['physical_damage'])*D(identity.get('training_multiplier',1))*D(modifiers.get('training_multiplier',1))
        specialty_flat=D(modifiers.get('flat_damage',0))
        raw_value = attr+weapon+purchased+D(base['physical_damage'])+specialty_flat
        if parameters['agile_reduction_scope'] == 'whole_output':
            raw_value *= ratio
        raw = max(0, floor(raw_value))
        armor, ap = defender['armor'], attacker['fixed_ap']
    pre_monster_raw=raw
    raw=max(0,floor(D(raw)*D(attacker.get('monster_damage_multiplier',1))))
    net = max(0, floor(D(raw)-max(D(0), D(armor)-D(ap))))
    if attacker['attack']['kind'] == 'sleep_status':
        net = 0
    result=dict(raw=raw, ap=ap, armor=armor, normal=net, delivered=net*(2 if critical else 1))
    if foundation.active(parameters) or 'monster_adjustments' in attacker or 'specialty_weapon' in attacker:
        if spell:
            contributions=dict(base=str(D(base['magical_damage'])),
                attribute=str(D(attrs['int'])*D(parameters['magic_attribute_coefficient'])),
                equipment=str(D(attacker['attack']['rating'])),training=effects['magical_damage'],
                mp_multiplier=attacker['attack']['mp_cost'])
        else:
            contributions=dict(base=str(D(base['physical_damage'])),attribute=str(attr),equipment=str(weapon),
                stored_weapon_rating=attacker['mode']['weapon_rating'],training=effects['physical_damage'],
                agile_ratio=str(ratio),agile_scope=parameters['agile_reduction_scope'])
        if not spell and 'specialty_weapon' in attacker:
            contributions.update(training=str(purchased),specialty_flat_damage=str(specialty_flat),
                specialty_modifiers=attacker['specialty_modifiers'],damage_identity=parameters.get('damage_identity',{}))
        result['contributions']=dict(**contributions,raw_before_monster=pre_monster_raw,
            monster_multiplier=attacker.get('monster_damage_multiplier','1'),
            effective_armor=str(max(D(0),D(armor)-D(ap))),critical_multiplier=2 if critical else 1)
    return result


def new_state(fighter):
    return dict(hp=fighter['max_hp'], reserve=fighter['max_reserve'],
        guard='dormant' if fighter['hero'] else 'absent', mp=fighter['resources']['mp'],
        medium=fighter['resources']['medium_units'], sleep_pool=0.0, sleep_severity=0,
        sleep_last_round=-100, defeated=False)


def apply_damage(state, fighter, amount):
    """Overflow policy is declared in schema; no death/injury conclusion is inferred."""
    metric = dict(ordinary_hp_absorbed=0, shimmer_absorbed=0, break_count=0,
                  reserve_activations=0, reserve_depletions=0, ordinary_exhaustions=0,
                  post_break_damage=0, break_negated_damage=0)
    threshold = (102*fighter['max_hp']+99)//100
    if state['guard']=='dormant' and amount >= threshold:
        state.update(guard='broken', reserve=0)
        metric.update(break_count=1, break_negated_damage=amount)
        return metric
    ordinary = min(state['hp'], amount)
    if state['guard']=='broken':
        metric['post_break_damage'] = ordinary
    metric['ordinary_hp_absorbed'] = ordinary
    state['hp'] -= ordinary
    remainder = amount-ordinary
    if ordinary and state['hp']==0:
        metric['ordinary_exhaustions'] = 1
        if state['guard']=='dormant':
            state['guard']='active'
            metric['reserve_activations']=1
    if state['guard']=='active':
        absorbed=min(state['reserve'], remainder)
        state['reserve']-=absorbed
        metric['shimmer_absorbed']=absorbed
        if state['reserve']==0:
            metric['reserve_depletions']=1
    state['defeated'] = state['hp']==0 and (state['guard']!='active' or state['reserve']==0)
    return metric


def status_hp(fighter, state):
    return max(D(state['hp']), D(fighter['max_hp'])*D('.25') if fighter['hero'] else D(0)) + D(fighter['status_resistance_hp_candidate'])


def apply_sleep(state, fighter, power, critical, round_number):
    # Pure incapacitating status: 3x * 0.5. Reserve does not resist buildup.
    h = status_hp(fighter, state)
    state['sleep_pool'] += float(D(power)*D('1.5')*(2 if critical else 1))
    state['sleep_last_round']=round_number
    severity = 2 if D(state['sleep_pool'])>=2*h else 1 if D(state['sleep_pool'])>=h else 0
    broken = 0
    if severity==2 and state['guard']=='dormant':
        # Explicit auto-use test policy; precise author timing/action cost remains open.
        state.update(guard='broken', reserve=0, sleep_pool=float(h))
        severity, broken = 1, 1
    state['sleep_severity']=severity
    if severity==2:
        state['defeated']=True
    return dict(status_applications=1, status_resisted=int(severity==0),
                status_standard=int(severity==1), status_advanced=int(severity==2),
                status_breaks=broken, status_buildup=float(D(power)*D('1.5')*(2 if critical else 1)))


def technique_probability(a, b):
    """Proficiency-scale diagnostic only; defender wins ties. No maneuver conversion."""
    return sum(x+a > y+b for x in range(1,21) for y in range(1,21))/400
