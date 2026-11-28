"""Current HP/d20 numerical construction and reusable action-commitment kernel.

Unresolved purchase benefits, prices, Poise conversion and damage profiles remain
explicit research data. No migration of historical research-1 is performed.
"""
from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
from math import floor

from .engine import canonical
from .expressions import Evaluator, fail, validate as validate_expression, ref as R, op as O
from .engineering import named, references
from .spatial_schema import check
from .character_schema import (ENGINE, MILESTONE, ATTRIBUTES, TRAINING, CONSTRUCT,
                               ACTIONS, POLICY)

LIMITS = dict(expression_steps=500000, payload_bytes=240000, result_bytes=1048576, rank_purchases=2048)
RACES = {
    'moontouched': ([1,7,10,5,2], {'end':1.25}, 'moontouched'),
    'bloomkin': ([2,8,1,10,6], {'str':.75,'dex':1.25}, 'ordinary'),
    'thornguard': ([8,4,10,3,5], {'str':1.25}, 'thornguard'),
    'tidekin': ([5,9,6,5,8], {'dex':1.25}, 'ordinary'),
    'duskpaws': ([3,10,4,7,7], {'int':1.25}, 'ordinary'),
    'naga': ([7,6,8,7,6], {'end':1.25}, 'ordinary'),
    'vren': ([8,8,8,5,9], {'str':1.25,'skill':1.25}, 'ordinary'),
    'corvyn': ([3,6,3,8,7], {'str':.75,'int':1.25}, 'ordinary'),
    'drider': ([8,8,6,5,5], dict.fromkeys(ATTRIBUTES,1.1), 'ordinary'),
    'untouched_serpentari': ([5,10,7,5,8], {'dex':1.25}, 'ordinary'),
    'kharak': ([12,5,10,7,4], {'str':1.25,'int':1.25}, 'ordinary'),
    'kobold': ([2,8,3,10,7], {'str':.75,'dex':1.25,'int':1.25}, 'ordinary'),
    'centaur': ([11,3,8,6,10], {'str':1.25,'skill':1.25}, 'ordinary'),
}
UNSUPPORTED = [
    'Numerical construction and commitment/check diagnostics only; no combat effects, fuel expenditure, encounter scheduler or automatic turn generation.',
    'Permission, geometry, equipment ratings and exceptional grants are explicit sourced inputs; full catalogue, racial slot, anatomy and Craft rank legality is not certified.',
    'Prices/benefits, Poise Strength conversion, HP allowance END basis and attack attribute-damage profiles are declared experimental policies.',
    'No implant installation/rejection/displacement, Soul Strain deductions, machine control, shared Guard, spatial targeting, status application or saved-sheet migration.',
    'Channel Limit is an explicit applicable input; no universal Craft or non-Craft channel formula is inferred. External power still needs actual resource/hardware validation in M3.'
]


def default_policy():
    provenance = dict(status='experimental', source='explicit M2 research control; not finalized training canon')
    schedules = {}
    for stat in TRAINING:
        unit = (dict(op='curve', value=R('level'), points=[[1,10],[25,30],[100,30]]) if stat == 'hp'
                else 12 if stat == 'physical_damage' else 8 if stat == 'magical_damage' else 1)
        schedules[stat] = dict(price=O('add',2,O('floor',O('div',O('sub',R('rank'),1),4))),
                               benefit=unit, provenance=deepcopy(provenance))
    return dict(config_version=1, status='experimental',
        poise_strength_bonus=O('floor',O('div',R('attr.str'),20)),
        hp_allowance_basis='natural_only', training=schedules, provenance=provenance)


def bounded_payload(value, shape):
    if len(canonical(value).encode()) > LIMITS['payload_bytes']:
        fail('$', 'payload <=240000 bytes')
    check(value, shape, '$')


def curve(level, points):
    for (a,x),(b,y) in zip(points,points[1:]):
        if level <= b:
            return Fraction(str(x)) + Fraction(level-a,b-a)*(Fraction(str(y))-Fraction(str(x)))
    return Fraction(str(points[-1][1]))


def marginal(value, rates):
    value = Fraction(str(value))
    if value < 0:
        return value*rates[0]
    return min(value,50)*rates[0] + max(0,min(value-50,50))*rates[1] + max(0,value-100)*rates[2]


def evaluate_expression(expr, context, budget, path):
    validate_expression(expr, set(context), path)
    return Evaluator(context, budget=budget).evaluate(expr, path)


def construct(payload, budget=None):
    bounded_payload(payload, CONSTRUCT)
    budget = budget if budget is not None else [LIMITS['expression_steps']]
    start_budget = budget[0]
    b, policy = payload['build'], payload['policy']
    check(policy, POLICY, '$.policy')
    if b['race'] == 'custom':
        if 'custom_race' not in b:
            fail('$.build.custom_race', 'explicit sourced base/multipliers/mana mode')
        race = b['custom_race']; base = race['base']; multipliers = race['multipliers']; mana_mode = race['mana_mode']
    else:
        if b['race'] not in RACES or 'custom_race' in b:
            fail('$.build.race', 'one current racial profile, or custom with explicit data')
        values, modifiers, mana_mode = RACES[b['race']]
        base = dict(zip(ATTRIBUTES, values)); multipliers = {k:modifiers.get(k,1) for k in ATTRIBUTES}
    if any(type(v) is not int for v in b['allocated'].values()):
        fail('$.build.allocated', 'whole allocated base attribute points')
    if b['hero']:
        if 'nonhero_progression' in b:
            fail('$.build.nonhero_progression', 'non-Hero only')
        attr_budget = 2*b['level']; milestone = b['level']//5
        base_sp = base_tp = 2*b['level']; sp_rate = 2
        tp_rate = curve(b['level'], [(1,.5),(10,.5),(25,1),(50,2),(75,2.5),(100,2.5)])
        hp_rate = curve(b['level'], [(1,0),(25,0),(50,1),(75,1),(100,1.5)])
    else:
        if 'nonhero_progression' not in b:
            fail('$.build.nonhero_progression', 'explicit non-Hero advancement; no automatic Hero levels/income')
        p = b['nonhero_progression']; attr_budget = p['attribute_points']; milestone = p['milestone_all']
        base_sp = p['base_sp']; base_tp = p['base_tp']; sp_rate = p['sp_per_skill']
        tp_rate = Fraction(str(p['tp_per_skill'])); hp_rate = Fraction(str(p['hp_allowance_per_skill']))
    attr_budget += b['grants']['attribute_points']
    if sum(b['allocated'].values()) > attr_budget:
        fail('$.build.allocated', 'within earned attribute budget')
    natural = {k: float(max(Fraction(1 if b['hero'] else -10),
                           (Fraction(str(base[k]))+b['allocated'][k]+milestone)*Fraction(str(multipliers[k])))) for k in ATTRIBUTES}
    enhancements = named(b['enhancements'], '$.build.enhancements')
    sources = sum(any(e['attributes'].values()) for e in enhancements.values())
    if sources > 15:
        fail('$.build.enhancements', 'at most 15 combined active attribute-enhancing item/implant systems')
    enhanced = {kind: {k:sum(Fraction(str(e['attributes'][k])) for e in enhancements.values() if e['kind']==kind)
                       for k in ATTRIBUTES} for kind in ('enchantment','cybernetic')}
    attrs = {k:float(Fraction(str(natural[k]))+enhanced['enchantment'][k]+enhanced['cybernetic'][k]) for k in ATTRIBUTES}
    hp_end = Fraction(str(natural['end']))+enhanced['enchantment']['end']
    mana_end = Fraction(str(natural['end']))+enhanced['cybernetic']['end']
    natural_hp = max(1,floor(115+marginal(natural['end'], (4,Fraction(7,2),3))))
    hp_before = max(1,floor(115+marginal(hp_end,(4,Fraction(7,2),3))))
    skill = b['allocated']['skill']
    sp = floor(Fraction(str(base_sp))+Fraction(str(sp_rate))*skill)+b['grants']['sp']
    tp = floor(Fraction(str(base_tp))+tp_rate*skill)+b['grants']['tp']
    purchases = named(b['sp_purchases'], '$.build.sp_purchases')
    spent_sp = sum(p['cost'] for p in purchases.values())
    if spent_sp > sp:
        fail('$.build.sp_purchases', 'within earned SP')
    hp_basis = natural_hp if policy['hp_allowance_basis']=='natural_only' else hp_before
    hp_allowance = floor(Fraction(3,2)*hp_basis+hp_rate*skill)
    ranks = {k:b['ranks'].get(k,0) for k in (*TRAINING,'mana_capacity')}
    if sum(ranks.values()) > LIMITS['rank_purchases']:
        fail('$.build.ranks','at most 2048 purchased-rank receipts; split the numerical evaluation')
    if ranks['mana_capacity'] > 20:
        fail('$.build.ranks.mana_capacity', 'maximum 20 ranks/+100 MP')
    effects = {}; costs = {}; rank_receipts = []; total_cost = 0
    ctx = {'level': b['level'], **{'natural.'+k:v for k,v in natural.items()}}
    # Validate even unpurchased policies, so a zero-rank build cannot hide unsafe code.
    for key in TRAINING:
        for field in ('price','benefit'):
            validate_expression(policy['training'][key][field], set(ctx)|{'rank'}, '$.policy.training.'+key+'.'+field)
    for key in (*TRAINING,'mana_capacity'):
        cost = Fraction(0); benefit = Fraction(0); previous_price = 0
        for rank in range(1,ranks[key]+1):
            path = '$.policy.training.'+key
            rank_ctx = dict(ctx,rank=rank)
            price = 2+(rank-1)//5 if key=='mana_capacity' else evaluate_expression(policy['training'][key]['price'],rank_ctx,budget,path+'.price')
            gain = 5 if key=='mana_capacity' else evaluate_expression(policy['training'][key]['benefit'],rank_ctx,budget,path+'.benefit')
            if type(price) is not int or not 1 <= price <= 100000 or price < previous_price:
                fail(path+'.price', 'nondecreasing positive integer purchased-rank prices <=100000')
            if type(gain) not in (int,float) or not 0 <= gain <= 100000:
                fail(path+'.benefit', 'nonnegative numeric benefit <=100000')
            cost += price; before = benefit; benefit += Fraction(str(gain)); previous_price = price
            if key=='hp' and floor(min(benefit,hp_allowance)) <= floor(min(before,hp_allowance)):
                fail('$.build.ranks.hp', 'each newly purchased rank improves ordinary HP; no automatic saved-ledger migration')
            effective_gain = min(benefit,hp_allowance)-min(before,hp_allowance) if key=='hp' else Fraction(str(gain))
            rank_receipts.append(dict(stat=key,rank=rank,price=price,nominal_benefit=gain,effective_benefit=float(effective_gain)))
        effects[key] = float(min(benefit,hp_allowance) if key=='hp' else benefit)
        costs[key] = int(cost); total_cost += cost
    if total_cost > tp:
        fail('$.build.ranks', 'within earned TP')
    poise_ctx = {'attr.str':attrs['str'],'level':b['level']}
    poise_strength = evaluate_expression(policy['poise_strength_bonus'],poise_ctx,budget,'$.policy.poise_strength_bonus')
    if type(poise_strength) not in (int,float) or not -10000 <= poise_strength <= 10000:
        fail('$.policy.poise_strength_bonus','bounded numeric Strength-only bonus')
    equipment = named(b['equipment'],'$.build.equipment')
    qualification = {k: attrs[k]+sum(e['qualification'][k] for e in enhancements.values()) for k in ATTRIBUTES}
    capacity = max(0,floor(20+attrs['str']+attrs['end']))+sum(e['qualification']['weight_capacity'] for e in enhancements.values())
    handling = attrs['dex']+sum(e['qualification']['handling'] for e in enhancements.values())
    handling = max(handling,qualification['dex'])
    charge = sum(g['burden'] for g in equipment.values() if g['governing']=='weight')
    gear_checks = []; context = {'qualification.'+k:v for k,v in qualification.items()}
    context.update({'qualification.weight_capacity':capacity,'qualification.handling':handling})
    for gear in equipment.values():
        checks = []
        if gear['governing']=='handling':
            checks.append(dict(name='governing_handling',passed=handling>=gear['burden'],actual=handling,required=gear['burden']))
        named(gear['requirements'],'$.build.equipment.requirements')
        for requirement in gear['requirements']:
            value = evaluate_expression(requirement['expression'],dict(context,**{'equipment.burden':gear['burden']}),budget,'$.build.equipment.requirements')
            if type(value) is not bool:
                fail('$.build.equipment.requirements','Boolean requirement')
            checks.append(dict(name=requirement['name'],passed=value,expression=deepcopy(requirement['expression']),
                references={k:dict(context,**{'equipment.burden':gear['burden']})[k] for k in sorted(
                    validate_expression(requirement['expression'],set(context)|{'equipment.burden'},'$.build.equipment.requirements'))}))
        gear_checks.append(dict(id=gear['id'],governing=gear['governing'],burden=gear['burden'],checks=checks,
                               qualified=all(x['passed'] for x in checks)))
    if charge > capacity or any(not g['qualified'] for g in gear_checks):
        fail('$.build.equipment','qualified finished Handling and shared Weight; inspect actual burdens/requirements')
    permissions = named(b['permissions'],'$.build.permissions')
    for permission in permissions.values():
        references(permission['effects'],('damage','physical_control','feint','utility'),'$.build.permissions.effects')
        source = permission['source']; sid = permission['source_id']
        if source=='equipment' and sid not in equipment or source=='sp_purchase' and sid not in purchases:
            fail('$.build.permissions','actual declared equipment or SP purchase source')
        if permission['kind']=='spell' and source=='equipment':
            fail('$.build.permissions','spell permission must be an explicit innate or learned capability')
        if permission['kind']=='spell' and source=='sp_purchase' and purchases[sid]['category']=='utility':
            fail('$.build.permissions','spell permission needs an actual Craft/ability purchase, not utility')
    stats = dict(natural_hp=natural_hp,hp_before_training=hp_before,hp_allowance=hp_allowance,
        max_hp=hp_before+floor(effects['hp']),
        physical_accuracy=floor((attrs['str']+attrs['dex'])/20)+effects['accuracy']+sum(g['accuracy_bonus'] for g in equipment.values()),
        magical_accuracy=floor((attrs['int']+attrs['dex'])/20)+effects['accuracy']+sum(g['accuracy_bonus'] for g in equipment.values()),
        agility=floor((attrs['dex']+attrs['end'])/20)+effects['agility']+sum(g['agility_bonus'] for g in equipment.values()),
        poise=poise_strength+effects['accuracy'], armor=sum(g['armor'] for g in equipment.values())+effects['armor'],
        energy_resistance=sum(g['energy_resistance'] for g in equipment.values())+effects['energy_resistance'],
        weight_capacity=capacity,shared_weight=charge,handling=handling,
        str_damage=float(10+marginal(attrs['str'],(1,Fraction(3,2),2))),
        int_damage=float(10+marginal(attrs['int'],(1,Fraction(3,2),2))),
        movement_training=effects['movement'],status_resistance_training=effects['status_resistance'])
    stats['max_reserve'] = stats['max_hp'] if b['hero'] else 0
    stats['evasive_defense'] = stats['agility']+sum(g['defense_bonus'] for g in equipment.values())
    stats['initiative'] = stats['agility']+sum(e['initiative_bonus'] for e in enhancements.values())
    stats['reflex'] = stats['agility']+sum(e['reflex_bonus'] for e in enhancements.values())
    mana_capacity = max(0,floor(mana_end+10))*(2 if mana_mode=='thornguard' else 1)+5*ranks['mana_capacity']
    stats.update(mana_capacity=mana_capacity,usable_personal_mp=0 if mana_mode=='moontouched' else mana_capacity,
                 can_shape_personal_mana=mana_mode not in ('moontouched','thornguard'),
                 mana_recovery='feeding_only' if mana_mode=='drakyn' else 'racial_rules')
    profile_ctx = {'level':b['level'],**{'attr.'+k:v for k,v in attrs.items()},
                   'stat.str_damage':stats['str_damage'],'stat.int_damage':stats['int_damage']}
    profiles = named(b['profiles'],'$.build.profiles'); resolved_profiles = []
    for profile in profiles.values():
        references(profile['permission_ids'],permissions,'$.build.profiles.permission_ids')
        contribution = evaluate_expression(profile['attribute_damage'],profile_ctx,budget,'$.build.profiles.attribute_damage')
        if type(contribution) not in (int,float) or not -100000 <= contribution <= 100000:
            fail('$.build.profiles.attribute_damage','bounded numeric contribution')
        training = effects['magical_damage' if profile['kind']=='magical' else 'physical_damage']
        resolved_profiles.append(dict(deepcopy(profile),attribute_contribution=contribution,trained_damage=training,
            raw_damage=max(0,floor(profile['inherent_damage']+contribution+training))))
    result = dict(engine=ENGINE,milestone=MILESTONE,config_version=1,mode='numerical',
        configuration=deepcopy(payload),configuration_sha256=sha256(canonical(payload).encode()).hexdigest(),
        id=b['id'],name=b['name'],hero=b['hero'],race=b['race'],mana_mode=mana_mode,level=b['level'],
        attributes=dict(natural=natural,effective=attrs,hp_eligible_end=float(hp_end),mana_eligible_end=float(mana_end),
                        qualification=qualification,enhancement_sources=sources),stats=stats,profiles=resolved_profiles,
        receipt=dict(attribute_budget=attr_budget,attribute_spent=sum(b['allocated'].values()),attribute_unspent=attr_budget-sum(b['allocated'].values()),
            invested_skill=skill,tp_per_skill=float(tp_rate),hp_allowance_per_skill=float(hp_rate),
            earned_sp=sp,spent_sp=spent_sp,unspent_sp=sp-spent_sp,earned_tp=tp,spent_tp=int(total_cost),unspent_tp=tp-int(total_cost),
            training_costs=costs,purchased_ranks=ranks,effects=effects,rank_receipts=rank_receipts,
            gear_checks=gear_checks,poise_strength_bonus=poise_strength,poise_training_bonus=effects['accuracy']),
        expression_steps=start_budget-budget[0],catalogue_legality_certified=False,unsupported=list(UNSUPPORTED))
    return result


def commit_action(action, actor, target, turn_state):
    """Shared commitment kernel: no RNG, damage application or resource spending.

    A future resolver must validate/pay actual operating resources before committing
    this returned next state. Misses still consume a successful commitment.
    """
    next_state = deepcopy(turn_state); reasons = []
    b = actor['configuration']['build']
    profile = next((p for p in actor['profiles'] if p['id']==action['profile']),None)
    permission = next((p for p in b['permissions'] if p['id']==action['permission']),None)
    if profile is None or permission is None:
        fail('$.actions','declared actor profile and permission')
    if permission['id'] not in profile['permission_ids']:
        reasons.append('permission is not bound to selected profile')
    if action['effect'] not in permission['effects']:
        reasons.append('actual capability does not permit this effect')
    if profile['kind']=='magical' and permission['kind']!='spell':
        reasons.append('magical attack requires actual spell permission')
    if action['effect']=='physical_control' and permission['kind']=='spell' and profile['kind']!='magical':
        reasons.append('spell control requires a magical profile')
    if not action['geometry_confirmed']:
        reasons.append('actual reach/geometry has not been confirmed')
    offensive = action['effect']!='utility'
    if next_state['actions_remaining'] < action['actions']:
        reasons.append('insufficient remaining actions')
    if offensive and next_state['offensive_used']:
        reasons.append('one offensive attack per turn already committed')
    full = action['full_channel_limit']
    cap = full if action['actions']==2 else floor(full/2)
    if action['actions']==1 and full >= 1 and action['minimum_one_mp_eligible']:
        cap = max(1,cap)
    if action['mana_source']=='none' and action['mana_investment']:
        reasons.append('mana investment requires a declared supply')
    if action['mana_source']=='personal':
        if not actor['stats']['can_shape_personal_mana'] and action['mana_investment']:
            reasons.append('racial personal mana shaping restriction')
        if action['mana_investment'] > cap or Fraction(str(next_state['personal_channel_used']))+Fraction(str(action['mana_investment'])) > full:
            reasons.append('applicable personal commitment/turn Channel Limit exceeded')
        prior_full = next_state.get('full_channel_limit')
        if prior_full is not None and prior_full != full:
            reasons.append('changing applicable full Channel Limit within a turn requires a future explicit channel-group policy')
    if 'confirmation' in action and 'roll' not in action:
        fail('$.actions.confirmation','attack roll when supplying confirmation')
    if not offensive and ('roll' in action or 'confirmation' in action):
        fail('$.actions.roll','offensive attack check; arbitrary utility checks unsupported')
    bonus = actor['stats'][profile['accuracy_basis']] + profile['accuracy_bonus'] + (-2 if offensive and action['actions']==1 else 0)
    defense = 10 + (max(target['stats']['evasive_defense'],target['stats']['poise']) if action['effect']=='physical_control' else target['stats']['evasive_defense'])
    result = dict(id=action['id'],actor=action['actor'],target=action['target'],
        commitment_legal=not reasons,rejected_reasons=reasons,attack_bonus=bonus,defense_target=defense,
        personal_commitment_cap=cap if action['mana_source']=='personal' else None,
        raw_damage=profile['raw_damage'],resource_resolution_supported=False,effects_applied=False)
    if reasons:
        return result, deepcopy(turn_state)
    next_state['actions_remaining'] -= action['actions']
    next_state['offensive_used'] = next_state['offensive_used'] or offensive
    if action['mana_source']=='personal':
        next_state['personal_channel_used'] = float(Fraction(str(next_state['personal_channel_used']))+Fraction(str(action['mana_investment'])))
        next_state['full_channel_limit'] = full
    if 'roll' in action and offensive:
        roll = action['roll']; confirmation = action.get('confirmation')
        hit = roll==20 or roll!=1 and roll+bonus>=defense
        threat = hit and roll==20
        confirmed = bool(threat and confirmation is not None and
                         (confirmation==20 or confirmation!=1 and confirmation+bonus>=defense))
        result.update(hit=hit,critical_threat=threat,critical_confirmed=confirmed,
                      confirmation_pending=threat and confirmation is None)
    return result, next_state


def evaluate_actions(payload):
    bounded_payload(payload,ACTIONS)
    if sum(sum(p['build']['ranks'].values()) for p in payload['characters']) > LIMITS['rank_purchases']:
        fail('$.characters','at most 2048 total purchased-rank receipts')
    budget = [LIMITS['expression_steps']]
    characters = [construct(p,budget) for p in payload['characters']]
    actors = named(characters,'$.characters'); named(payload['actions'],'$.actions')
    states = {}; results = []; last_turn = -1
    for action in payload['actions']:
        if action['actor'] not in actors or action['target'] not in actors or action['turn'] < last_turn:
            fail('$.actions','known actor/target and nondecreasing declared turn IDs')
        last_turn = action['turn']; key = (action['turn'],action['actor'])
        before = states.get(key,dict(actions_remaining=2,offensive_used=False,personal_channel_used=0))
        result, after = commit_action(action,actors[action['actor']],actors[action['target']],before)
        states[key] = after; result.update(turn=action['turn'],budget_after=deepcopy(after)); results.append(result)
    return dict(engine=ENGINE,milestone=MILESTONE,mode='numerical',configuration=deepcopy(payload),
                configuration_sha256=sha256(canonical(payload).encode()).hexdigest(),
                characters=characters,actions=results,expression_steps=LIMITS['expression_steps']-budget[0],
                unsupported=list(UNSUPPORTED),resource_resolution_supported=False)


def report(payload, action):
    result = construct(payload) if action=='character.construct' else evaluate_actions(payload)
    from .training_batch import source_provenance
    result['provenance'] = source_provenance()
    if len(canonical(result).encode()) > LIMITS['result_bytes']:
        fail('$','result <=1048576 bytes; split numerical evaluation')
    return result
