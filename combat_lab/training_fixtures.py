"""Reproducible candidate roster builders, not final races, equipment or NPC canon."""
from copy import deepcopy
from .training_rules import ATTRIBUTES, STATISTICS, training_cost, progression
from .hp_d20_fixtures import armor_anchor

BUILDS={
    'pure_strength':('str',), 'damage_strength':('str',), 'dex_evasion':('dex',),
    'end_hp':('end',), 'precision':('str','dex'), 'generalist':('str','end'),
    'dex_skill':('dex','skill'), 'int_skill':('int','skill'),
    'noncombatant':('skill',), 'soldier':('str','dex','end'),
    'accuracy':('str','skill'), 'armor':('str','end'), 'status':('int','skill'),
    'technique':('str','dex')}

ROUTINE_BUILDS = tuple(k for k in BUILDS if k != 'noncombatant')


def evasion_price_ladder():
    """Approved Upgrade 3.1 experiment; every purchased rank still grants +1."""
    bands=[dict(first_rank=1,last_rank=4,tp_per_rank=2)]
    for first,cost in zip(range(5,19,2),(8,14,22,32,44,58,74)):
        bands.append(dict(first_rank=first,last_rank=first+1,tp_per_rank=cost))
    return dict(bands=bands,continuation=dict(kind='original_ladder',
        source_start_rank=33,source_ranks_per_rank=2))


def parameters(schedule='balanced', coefficient=.5, agile=1.0, scope='attribute_only', prices='legacy'):
    factor={'restrained':.5,'balanced':1,'generous':2}[schedule]
    units=dict(accuracy=1,magical_accuracy=1,evasion=1,hp=40,physical_damage=8,
        magical_damage=8,technique=1,movement=1,reflex=1,armor=2,
        magic_resistance=2,status_resistance=40)
    training={k:dict(cost_multiplier=1,unit=v if k in ('accuracy','magical_accuracy','evasion') else v*factor)
              for k,v in units.items()}
    if prices not in ('legacy','evasion_3_1'):
        raise ValueError('Unknown training price preset')
    if prices=='evasion_3_1':
        training['evasion']['price_ladder']=evasion_price_ladder()
    return dict(label=f'{schedule}-str{coefficient}-dex{agile}-{scope}',
        physical_attribute_coefficient=coefficient,magic_attribute_coefficient=coefficient,
        agile_damage_ratio=float(agile),agile_reduction_scope=scope,training_schedule=training,
        ap_policy='frozen_hp_d20_2_construction',shimmer_overflow_policy='carry_overflow_test',
        status_policy='pure_sleep_hp_thresholds_auto_break_test',technique_policy='proficiency_diagnostic_only',
        magic_policy='linear_int_times_mp_candidate',movement_policy='stationary_duel_derived_only')


def distribute(total, keys):
    return {k:(total//len(keys)+int(keys.index(k)<total%len(keys))) if k in keys else 0 for k in ATTRIBUTES}


def historical_fighter(build,level=50,hero=True,variant='extreme',p=None):
    p=p or parameters()
    allocated=distribute(2*(level-1),BUILDS[build])
    # Equal-resource neutral fixtures: non-Hero advancement is supplied explicitly.
    budget=(dict(policy='hero') if hero else dict(policy='explicit_nonhero',
        attribute_points=2*(level-1),milestone_all=level//5,base_sp=2*level,base_tp=2*level,skill_sp=2,skill_tp=2))
    progression_input=dict(starting_base=dict(str=17,dex=16,end=17,int=17,skill=16),
        multipliers={k:1 for k in ATTRIBUTES},hero_bonus={k:0 for k in ATTRIBUTES},
        allocated=allocated,extra_earned_sp=0,budget=budget,
        source_label='neutral equal-start fixture; Skill16 candidate; no automatic race/SPD conversion')
    magical=build in ('int_skill','status')
    dex=build in ('dex_evasion','dex_skill')
    both=build in ('precision','technique')
    scaling='dex' if dex else 'both' if both else 'str'
    req=dict(dex=1,support_str=1) if dex else dict(str=1,dex=1) if both else dict(str=1)
    wr={10:12,50:45,100:77}.get(level,12)
    armor=armor_anchor(level,'medium' if build in ('generalist','soldier','armor') else 'light') if level in (10,50,100) else dict(rating=10,weight=6)
    if build=='noncombatant':
        armor=dict(rating=0,weight=0)
        wr=1
    f=dict(name=f'{build}-L{level}-{"H" if hero else "N"}-{variant}',build=build,level=level,
        hero=hero,classification='hero' if hero else 'ordinary',progression=progression_input,
        sp_purchases=[dict(name='diagnostic spell access; price candidate',category='craft',cost=2)] if magical else [],
        training={k:0 for k in STATISTICS},equipment=dict(
            weapon=dict(name='explicit candidate weapon',construction_label='no catalogue conversion',weight=2,hands=1,
                handling='ordinary_explicit_fixture',modes=[dict(name='primary',scaling=scaling,form='blunt',
                    weapon_rating=wr,requirements=req)]),
            armor=dict(**armor,magic_resistance=0,requirements=dict(str=1,dex=1,end=1)),
            attack_mode='primary',available_hands=2,other_items=[]),
        attack=dict(kind='sleep_status' if build=='status' else 'magic_damage' if magical else 'physical',
            rating=wr if magical else 0,mp_cost=1 if magical else 0,medium_cost=1 if magical else 0,actions=1),
        resources=dict(mp=0,medium_required=magical,medium_units=0))
    attrs,ledger=progression(f)
    if magical:
        f['resources'].update(mp=int(attrs['end']),medium_units=int(attrs['end']))
    if build=='noncombatant':
        f['sp_purchases']=[dict(name='civilian utility options; price candidate',category='utility',cost=min(10,ledger['total_sp']))]
    if variant=='attribute_only' or build=='noncombatant':
        return f
    priorities={
        'pure_strength':['accuracy','evasion'], 'damage_strength':['physical_damage'],
        'dex_evasion':['evasion'], 'end_hp':['hp'], 'accuracy':['accuracy'],
        'armor':['armor'], 'status':['magical_accuracy','magical_damage'],
        'technique':['technique'], 'int_skill':['magical_accuracy','magical_damage','hp'],
        'dex_skill':['accuracy','evasion','physical_damage'],
        'precision':['accuracy','physical_damage','evasion'],
        'generalist':['accuracy','physical_damage','hp','evasion'],
        'soldier':['accuracy','evasion','physical_damage','hp']}[build]
    if variant=='balanced':
        priorities=['magical_accuracy' if magical else 'accuracy','evasion','magical_damage' if magical else 'physical_damage','hp']
    share=ledger['total_tp']//len(priorities)
    spent=0
    for k in priorities:
        ranks=0
        while training_cost(ranks+1,p['training_schedule'][k])<=share:
            ranks+=1
        f['training'][k]=ranks
        spent+=training_cost(ranks,p['training_schedule'][k])
    # Spend legal leftover TP in declared priority order, preserving actual accounting.
    changed=True
    while changed:
        changed=False
        for k in priorities:
            current=f['training'][k]
            delta=training_cost(current+1,p['training_schedule'][k])-training_cost(current,p['training_schedule'][k])
            if spent+delta<=ledger['total_tp']:
                f['training'][k]+=1
                spent+=delta
                changed=True
    return f


def fighter(build,level=50,hero=True,variant='specialist',p=None):
    """Routine rounded specialists; historical pure inputs remain explicit archives."""
    if variant not in ('specialist','extreme','balanced','attribute_only'):
        raise ValueError('Unknown diagnostic build variant')
    p=p or parameters()
    f=historical_fighter(build,level,hero,'attribute_only',p)
    f['name']=f'{build}-L{level}-{"H" if hero else "N"}-{variant}'
    if variant=='attribute_only' or build=='noncombatant':
        return f
    total=progression(f)[1]['total_tp']
    magical=f['attack']['kind']!='physical'
    accuracy='magical_accuracy' if magical else 'accuracy'
    damage='magical_damage' if magical else 'physical_damage'
    ranks=f['training']
    spent=0

    def buy(stat,limit):
        nonlocal spent
        s=p['training_schedule'][stat]
        delta=training_cost(ranks[stat]+1,s)-training_cost(ranks[stat],s)
        if spent+delta>limit:
            return False
        ranks[stat]+=1
        spent+=delta
        return True

    def fill(stats,limit):
        while True:
            changed=False
            for stat in stats:
                changed=buy(stat,limit) or changed
            if not changed:
                break

    specialty={'damage_strength':[damage], 'dex_evasion':['evasion'], 'end_hp':['hp'],
        'accuracy':[accuracy], 'armor':['armor'], 'status':['magical_damage'],
        'technique':['technique']}.get(build)
    if variant=='balanced' or specialty is None:
        fill([accuracy,'hp',damage,'evasion'],total)
        return f

    # A roughly 20% weakness allocation. Accuracy may need more than that share.
    # Defensive specialists keep damage and accuracy without copying an offensive budget.
    support=[accuracy,'hp',damage,'evasion']
    support=[k for k in support if k not in specialty]
    defensive=build in ('dex_evasion','end_hp','armor','technique')
    if defensive:
        buy(damage,total)
    fill(support,total//5)
    reference=fighter('generalist',level,hero,'balanced',p)
    ref_attrs=progression(reference)[0]
    attrs=progression(f)[0]
    target=int((ref_attrs['str']+ref_attrs['dex'])//20)+reference['training']['accuracy']
    base=int((attrs['int' if magical else 'str']+attrs['dex'])//20)
    if defensive:
        target=base+max(1,reference['training']['accuracy']//2)
    while base+ranks[accuracy]<target and buy(accuracy,total):
        pass
    fill(specialty,total)
    # Discrete rank costs can leave a remainder too small for the next specialty rank.
    fill(support,total)
    return f


def matchup(a,b,name='diagnostic',study=False,counter=False,asymmetry='explicit equal development; Hero defense is intentional'):
    common=dict(name=name,combatants=[deepcopy(a),deepcopy(b)],intentional_counter=counter,asymmetry_label=asymmetry)
    return dict(**common,max_attempts=100) if study else dict(**common,max_rounds=100,swap_sides=True,turn_order_policy='seeded_coin_fixed_test')


def specification(level=50,trials=200,study=False):
    p=parameters()
    return dict(experiment_type='hp_d20_attack_study_v1' if study else 'hp_d20_duel_v1',
        schema_version=3,ruleset='training-1',parameters=p,seed=42,trials=trials,trace_trials=2,
        matchups=[matchup(fighter('damage_strength',level,p=p),fighter('generalist',level,False,p=p),study=study)])
