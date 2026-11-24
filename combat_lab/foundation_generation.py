"""Version-2 identity-first build generation. Version 1 is a frozen replay path."""
from copy import deepcopy
from .spatial_schema import obj,num,enum,array,BOOL
from .training_rules import ATTRIBUTES,STATISTICS,progression,training_cost,resolve_fighter
from .training_generation import GEAR,STAT,allocate,build_spec
from .training_fixtures import historical_fighter,matchup
from .foundation import curve_value,effective_identity


def generation_schema(legacy,build,fighter,attributes):
    b=deepcopy(build)
    b['properties'].update(starting_base=attributes(-1000,10000),multipliers=attributes(.01,10),
        hero_bonus=attributes(0,1000),allocated=attributes(0,10000,True),
        specialty_tp_target=num(0,1),support_weights=obj({k:num(0,100) for k in STATISTICS}),
        equipment=fighter['properties']['equipment'],explicit_fighter=fighter,
        racial_rebase=fighter['properties']['progression']['properties']['racial_rebase'])
    v2=deepcopy(legacy)
    v2['properties']['version']=enum(2)
    item=v2['properties']['matchups']['items']
    item['properties'].update(left=b,right=b,
        population=enum('hero_vs_nonhero','nonhero_vs_nonhero','hero_vs_hero','hero_vs_monster'))
    v2['properties'].update(tp_budget_policy=enum('natural_skill','equal_available'),
        equal_tp_budget=num(0,10000,True),starting_base=attributes(-1000,10000))
    v2['required'].extend(['tp_budget_policy','starting_base'])
    return {'oneOf':[legacy,v2]}


def equipment(level,profile):
    def interpolate(values):
        return float(curve_value(dict(kind='anchors',anchors=[dict(level=k,value=v) for k,v in values]),level))
    return dict(wr=interpolate([(k,v['wr']) for k,v in GEAR.items()]),
        rating=int(interpolate([(k,v[profile][0]) for k,v in GEAR.items()])),
        weight=interpolate([(k,v[profile][1]) for k,v in GEAR.items()]))


def prepare(spec,level,hero,p,name,starting_base,validate_equipment=True):
    if 'explicit_fighter' in spec:
        f=deepcopy(spec['explicit_fighter'])
        if f['level']!=level or f['hero']!=hero:
            raise ValueError('Explicit fighter must match declared level and population')
        f['name']=name
        return f
    specialties=spec['specializations']
    if len(set(specialties))!=len(specialties) or ('generalist' in specialties and len(specialties)>1):
        raise ValueError('Use distinct specialties; generalist stands alone')
    f=historical_fighter('generalist',level,hero,'attribute_only',p)
    f.update(name=name,build='+'.join(specialties),encounter_kind='player' if hero else 'npc')
    prog=f['progression']
    prog.update(starting_base=deepcopy(spec.get('starting_base',starting_base)),
        allocated=deepcopy(spec.get('allocated',allocate(2*(level-1),spec['attribute_weights']))),
        source_label='3.3 experimental low-start fixture; explicit Skill; identity-first TP')
    for k in ('multipliers','hero_bonus','racial_rebase'):
        if k in spec:prog[k]=deepcopy(spec[k])
    gear=equipment(level,spec['equipment_profile'])
    f['equipment']['weapon']['modes'][0]['weapon_rating']=gear['wr']
    f['equipment']['armor'].update(rating=gear['rating'],weight=gear['weight'])
    if 'equipment' in spec:f['equipment']=deepcopy(spec['equipment'])
    if validate_equipment:resolve_fighter(f,p)
    return f


def invest(f,spec,p):
    if 'explicit_fighter' in spec:return
    ledger=resolve_fighter(f,p)['ledger']
    available=ledger.get('available_tp',ledger['total_tp'])
    specialties=spec['specializations']
    selected=[STAT[s] for s in specialties if s!='generalist']
    general=not selected
    target=spec.get('specialty_tp_target',1-spec['support_fraction'])
    if len(selected)==2:
        shares={selected[0]:target*spec['primary_share'],selected[1]:target*(1-spec['primary_share'])}
    elif selected:
        shares={selected[0]:target}
    else:
        shares={s:.25 for s in ('accuracy','physical_damage','hp','evasion')}
    support=spec.get('support_weights',{k:1 if k in ('accuracy','physical_damage','hp','evasion') and k not in selected else 0 for k in STATISTICS})
    denominator=sum(v for k,v in support.items() if k not in selected)
    if not general and denominator:
        shares.update({k:(1-target)*v/denominator for k,v in support.items() if k not in selected and v>0})
    costs={k:training_cost(f['training'][k],p['training_schedule'][k]) for k in STATISTICS}
    spent=sum(costs.values())
    def buy(k,limit):
        nonlocal spent
        rank=f['training'][k]
        new_cost=training_cost(rank+1,p['training_schedule'][k])
        delta=new_cost-costs[k]
        if spent+delta>available or costs[k]+delta>limit:return False
        before=resolve_fighter(f,p)['effects'][k]
        f['training'][k]+=1
        try:
            resolved=resolve_fighter(f,p)
            if resolved['effects'][k]<=before:
                f['training'][k]-=1
                return False
        except ValueError:
            f['training'][k]-=1
            return False
        costs[k]=new_cost
        spent+=delta
        return True
    # Whole-rank affordability wins over a fractional target at tiny budgets.
    # No support purchase is allowed to preempt an affordable first primary rank.
    if selected and shares[selected[0]]>0:
        buy(selected[0],available)
    for k in selected:
        while shares[k]>0 and buy(k,max(costs[k],available*shares[k])):pass
    # Strict independent spending targets allow leftovers. No win-rate optimization.
    while True:
        order=sorted((k for k,v in shares.items() if v>0),key=lambda k:(costs[k]/shares[k],k))
        if not any(buy(k,max(costs[k],available*shares[k])) for k in order):break
    resolve_fighter(f,p)


def generate_matchups(g,p,study=False):
    result=[]
    if g['tp_budget_policy']=='natural_skill' and 'equal_tp_budget' in g:
        raise ValueError('equal_tp_budget requires equal_available policy')
    for item in g['matchups']:
        pop=item['population']
        left=prepare(item['left'],item['level'],pop!='nonhero_vs_nonhero',p,item['name'][:77]+'-L',g['starting_base'])
        right=prepare(item['right'],item['level'],pop=='hero_vs_hero',p,item['name'][:77]+'-R',g['starting_base'])
        if pop=='hero_vs_monster':
            right['encounter_kind']='monster'
            if 'explicit_fighter' not in item['right']:
                right['monster_modifiers']=dict(policy='introductory_guideline',mode='hp_only')
        if g['tp_budget_policy']=='equal_available':
            available=min(progression(left)[1]['total_tp'],progression(right)[1]['total_tp'])
            requested=g.get('equal_tp_budget',available)
            if requested>available:
                raise ValueError('Equal available TP cannot exceed either natural earned budget')
            for f in (left,right):f['tp_budget_limit']=requested
        for f,key in ((left,'left'),(right,'right')):invest(f,item[key],p)
        m=matchup(left,right,item['name'],study,item['intentional_counter'],
            '3.3 identity-first fixtures; lawful gear; explicit available budgets')
        m['max_attempts' if study else 'max_rounds']=item['limit']
        result.append(m)
    return result


def generation_diagnostics(g,matchups,p):
    result=[]
    for request,m in zip(g['matchups'],matchups):
        combatants=[]
        for side,key in enumerate(('left','right')):
            s=request[key]; f=m['resolved'][side]; ledger=f['ledger']
            selected=[STAT[k] for k in s['specializations'] if k!='generalist']
            primary=selected[0] if selected else None
            costs=ledger['tp_costs'];spent=ledger['tp_spent'];available=ledger.get('available_tp',ledger['total_tp'])
            achieved=primary is None or f['ledger']['purchased_ranks'][primary]>0
            dominant=[k for k,v in costs.items() if v==max(costs.values()) and v>0]
            warnings=[]
            if not achieved:warnings.append('Requested primary specialty has no effective purchased rank')
            if primary and any(costs[k]>costs[primary] for k in costs if k not in selected):
                warnings.append('Support investment exceeds primary specialty investment')
            if ledger['tp_unspent']:warnings.append('TP left unspent because of discrete targets, prices or HP caps')
            actual=sum(costs[k] for k in selected)/spent if spent else 0
            target=s.get('specialty_tp_target',1-s['support_fraction'])
            if selected and abs(actual-target)>.15:warnings.append('Actual specialty investment differs from requested target')
            combatants.append(dict(requested_identity=s['specializations'],
                achieved_identity=[k for k in s['specializations'] if k=='generalist' or ledger['purchased_ranks'][STAT[k]]>0] or ['unachieved'],
                specialty_achieved={k:ledger['purchased_ranks'][STAT[k]]>0 for k in s['specializations'] if k!='generalist'},
                meaningful_primary_specialization=achieved,dominant_investments=dominant,
                actual_specialty_tp_share=actual,requested_specialty_tp_share=target,
                actual_tp_costs=costs,actual_investment_proportions={k:v/spent if spent else 0 for k,v in costs.items()},
                available_tp=available,natural_total_tp=ledger['total_tp'],unspent_tp=ledger['tp_unspent'],
                actual_attribute_allocation=ledger['attribute_allocation'],
                effective_build_sha256=effective_identity(f),warnings=warnings))
        result.append(dict(name=m['name'],combatants=combatants))
    return result
