"""Version 3: explicit complementary builds, lawful gear choices and spending receipts."""
from copy import deepcopy
from decimal import Decimal
from .spatial_schema import obj,num,enum,array,BOOL,ID
from .training_rules import STATISTICS,resolve_fighter,progression,training_cost
from .training_generation import STAT
from .foundation_generation import prepare as old_prepare, generation_diagnostics as old_diagnostics
from .training_fixtures import matchup
from .specialty_weapons import FINAL_SPENDING

PHILOSOPHIES=('reinforced','attribute_led','training_led','hybrid','generalist')


def extend_schema(generation,gear):
    v3=deepcopy(generation['oneOf'][1]);v3['properties']['version']=enum(3)
    for side in ('left','right'):
        b=v3['properties']['matchups']['items']['properties'][side]
        b['properties'].update(philosophy=enum(*PHILOSOPHIES),
            equipment_candidates=array(gear,1,16),final_spending=FINAL_SPENDING,
            equipment_budget=num(0,1000000000),equipment_budget_label=ID)
        b['required'].append('philosophy')
    generation['oneOf'].append(v3)


def prepare(spec,level,hero,p,name,starting_base):
    if 'equipment_budget_label' in spec and 'equipment_budget' not in spec:
        raise ValueError('equipment_budget_label needs equipment_budget')
    if 'equipment_budget' in spec and not any(k in spec for k in ('equipment','equipment_candidates')):
        raise ValueError('Equipment budget requires explicit equipment choices')
    if 'equipment_candidates' in spec and ('equipment' in spec or 'explicit_fighter' in spec):
        raise ValueError('Choose equipment_candidates or explicit equipment/fighter, not both')
    if 'explicit_fighter' in spec:
        return old_prepare(spec,level,hero,p,name,starting_base),[]
    # Start from an ordinary light fixture to establish attributes and ledgers.
    # Candidate selection never changes attributes to make an item legal.
    base=deepcopy(spec);base.pop('equipment',None);base.pop('equipment_candidates',None)
    base['equipment_profile']='light'
    f=old_prepare(base,level,hero,p,name,starting_base,validate_equipment=False)
    if 'equipment_candidates' in spec:choices=spec['equipment_candidates']
    elif 'equipment' in spec:choices=[spec['equipment']]
    else:
        # Reconstruct exactly the requested ordinary profile, with no fallback.
        return old_prepare(spec,level,hero,p,name,starting_base),[]
    receipts=[]
    for i,gear in enumerate(choices):
        trial=deepcopy(f);trial['equipment']=deepcopy(gear)
        try:
            if 'equipment_budget' in spec:
                if 'equipment_budget_label' not in spec or 'budget_cost' not in gear:
                    raise ValueError('Equipment budget needs explicit label and candidate budget_cost')
                if gear['budget_cost']>spec['equipment_budget']:
                    raise ValueError('Equipment exceeds declared experimental construction budget')
            resolve_fighter(trial,p)
        except ValueError as error:
            receipts.append(dict(index=i,weapon=gear['weapon']['name'],eligible=False,reason=str(error)))
            continue
        receipts.append(dict(index=i,weapon=gear['weapon']['name'],eligible=True,reason='First lawful declared choice'))
        return trial,receipts
    raise ValueError('No lawful equipment candidate: '+str(receipts))


def shares_for(spec):
    selected=[STAT[k] for k in spec['specializations'] if k!='generalist']
    target=Decimal(str(spec.get('specialty_tp_target',1-spec['support_fraction'])))
    if len(selected)==2:
        first=Decimal(str(spec['primary_share']));shares={selected[0]:target*first,selected[1]:target*(1-first)}
    elif selected:shares={selected[0]:target}
    else:shares={k:Decimal('.25') for k in ('accuracy','physical_damage','hp','evasion')}
    weights=spec.get('support_weights',{k:1 if k in ('accuracy','physical_damage','hp','evasion') and k not in selected else 0 for k in STATISTICS})
    total=sum(Decimal(str(v)) for k,v in weights.items() if k not in selected)
    if selected and total:
        shares.update({k:(1-target)*Decimal(str(v))/total for k,v in weights.items() if k not in selected and v>0})
    return selected,shares


def invest(f,spec,p):
    if 'explicit_fighter' in spec:
        if spec.get('final_spending',{}).get('enabled'):raise ValueError('Explicit fighters are not rebuilt by final spending')
        return dict(mode='explicit_fighter_unchanged',purchases=[],blocked_next_ranks={})
    selected,shares=shares_for(spec)
    ledger=resolve_fighter(f,p)['ledger'];available=ledger.get('available_tp',ledger['total_tp'])
    costs=dict(ledger['tp_costs']);spent=ledger['tp_spent'];purchases=[]
    def attempt(k,limit,phase,apply=True):
        nonlocal spent
        rank=f['training'][k];next_cost=training_cost(rank+1,p['training_schedule'][k]);delta=next_cost-costs[k]
        if spent+delta>available:return 'insufficient_available_tp'
        if next_cost>limit:return 'intended_share_limit'
        before=resolve_fighter(f,p)['effects'][k]
        f['training'][k]+=1
        try:
            after=resolve_fighter(f,p)
            if after['effects'][k]<=before:return 'no_effect_at_current_level'
        except ValueError as error:
            if k=='hp' and 'no ordinary HP benefit' in str(error):return 'hp_cap_no_further_effect'
            raise
        finally:f['training'][k]-=1
        if apply:
            f['training'][k]+=1;costs[k]=next_cost;spent+=delta
            purchases.append(dict(statistic=k,rank=rank+1,tp_cost=delta,phase=phase))
        return None
    # Retain the disclosed identity-first whole-rank exception at tiny budgets.
    if selected and shares[selected[0]]>0:attempt(selected[0],available,'first_primary')
    for k in selected:
        while shares[k]>0 and attempt(k,max(Decimal(costs[k]),Decimal(available)*shares[k]),'specialty') is None:pass
    while True:
        order=sorted((k for k,v in shares.items() if v>0),key=lambda k:(Decimal(costs[k])/shares[k],k))
        if not any(attempt(k,max(Decimal(costs[k]),Decimal(available)*shares[k]),'targeted') is None for k in order):break
    before_final=spent
    final=spec.get('final_spending',dict(enabled=False))
    allowed=final.get('allowed_statistics',[])
    if len(set(allowed))!=len(allowed) or any(k not in STATISTICS for k in allowed):
        raise ValueError('Final spending requires distinct supported statistics')
    if final['enabled']:
        if any(k in selected for k in allowed):raise ValueError('Final spending permits supporting statistics only')
        for _ in range(final['max_purchases']):
            # Declared priority order; first effective affordable rank wins each pass.
            if not any(attempt(k,available,'final_support') is None for k in allowed):break
    blocked={}
    for k in STATISTICS:
        limit=available if final['enabled'] and k in allowed else max(Decimal(costs[k]),Decimal(available)*shares.get(k,0))
        reason=attempt(k,limit,'diagnostic',False)
        blocked[k]=dict(reason=reason or 'permitted_final_pass_purchase_limit',
            next_rank_tp_cost=training_cost(f['training'][k]+1,p['training_schedule'][k])-costs[k])
    return dict(mode='identity_first_v3',purchases=purchases,
        intended_tp_shares={k:float(v) for k,v in shares.items()},blocked_next_ranks=blocked,
        final_spending=dict(policy=deepcopy(final),tp_spent=spent-before_final,
            stopped_at_purchase_limit=final['enabled'] and sum(x['phase']=='final_support' for x in purchases)==final['max_purchases']))


def generate_matchups(g,p,study=False):
    if g['tp_budget_policy']=='natural_skill' and 'equal_tp_budget' in g:raise ValueError('equal_tp_budget requires equal_available')
    result=[]
    for item in g['matchups']:
        pop=item['population'];fighters=[];gear_receipts=[]
        for key,hero in (('left',pop!='nonhero_vs_nonhero'),('right',pop=='hero_vs_hero')):
            f,receipt=prepare(item[key],item['level'],hero,p,item['name'][:77]+('-L' if key=='left' else '-R'),g['starting_base'])
            fighters.append(f);gear_receipts.append(receipt)
        if pop=='hero_vs_monster':
            fighters[1]['encounter_kind']='monster'
            if 'explicit_fighter' not in item['right']:fighters[1]['monster_modifiers']=dict(policy='introductory_guideline',mode='hp_only')
        if g['tp_budget_policy']=='equal_available':
            natural=min(progression(f)[1]['total_tp'] for f in fighters);budget=g.get('equal_tp_budget',natural)
            if budget>natural:raise ValueError('Equal budget exceeds natural earned TP')
            for f in fighters:f['tp_budget_limit']=budget
        receipts=[invest(f,item[key],p) for f,key in zip(fighters,('left','right'))]
        m=matchup(*fighters,item['name'],study,item['intentional_counter'],'3.4 explicit independent attributes/training; no opponent optimization')
        m['max_attempts' if study else 'max_rounds']=item['limit']
        # Receipts attach after schema validation, keeping input fixtures strictly validated.
        m['_generation_receipts']=dict(spending=receipts,equipment=gear_receipts)
        result.append(m)
    return result


def diagnostics(g,matchups,p):
    result=old_diagnostics(g,matchups,p)
    for request,m,row in zip(g['matchups'],matchups,result):
        for i,key in enumerate(('left','right')):
            spec=request[key];f=m['resolved'][i];entry=row['combatants'][i]
            receipts=m['_generation_receipts'];ledger=f['ledger'];spent=ledger['tp_spent']
            selected=[STAT[k] for k in spec['specializations'] if k!='generalist']
            entry.update(philosophy=spec['philosophy'],equipment_choices=receipts['equipment'][i],
                spending=receipts['spending'][i],hp_training=ledger.get('hp_training'),
                specialty_tp_share_of_available=sum(ledger['tp_costs'][k] for k in selected)/max(1,ledger.get('available_tp',ledger['total_tp'])),
                identity_scope='Purchased effective ranks and actual cost shares; philosophy is a declared intent, not a balance guarantee')
    return result
