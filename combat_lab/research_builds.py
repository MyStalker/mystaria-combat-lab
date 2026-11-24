"""Lawful research builders with exact marginal cost/equipment substitution receipts."""
from copy import deepcopy
from math import ceil,floor
from .expressions import Evaluator,finite,fail
from .research_rules import STATS,shape,number,text,apply_mode
from .training_rules import ATTRIBUTES,STATISTICS,progression,resolve_fighter,training_cost,damage
from .training_generation import build_spec,allocate
from .foundation_generation import prepare
from .foundation import training_unit,base_stats,rebased_start
from .specialty_fixtures import build as specialty_build

ARCHETYPES=('damage','accuracy','evasion','health','armor','generalist')
CLASSIFICATIONS=('representative','optimized','counter','unrestricted')
TARGET_STAT=dict(accuracy='physical_accuracy',magical_accuracy='magical_accuracy',evasion='evasion',hp='max_hp',
    physical_damage='physical_raw',magical_damage='magical_raw',armor='armor',magic_resistance='magic_resistance',
    movement='movement',reflex='reflex',technique='physical_accuracy',status_resistance='resistance')


def standard_build(name):
    b=specialty_build(name)
    from .specialty_generation import shares_for
    _,weights=shares_for(b)
    return dict(name=name,archetype=name,classification='representative',hero=True,
        attribute_weights=b['attribute_weights'],training_weights={k:float(v) for k,v in weights.items()},
        equipment_profile='heavy' if name=='armor' else 'medium',properties=[],ranks={},min_ranks={},max_ranks={},
        final_spending=['accuracy','physical_damage','hp','evasion','armor'],substitute=[],equipment_budget=1e9)


def validate_build(b,r,path='$.build'):
    shape(b,('name','archetype','classification','hero','kind','attribute_weights','training_weights',
        'allocated','starting_base','multipliers','hero_bonus','tp_limit','ranks','min_ranks','max_ranks',
        'min_attributes','max_attributes','equipment_profile','gear','properties','equipment_candidates',
        'equipment_budget','attack','resources','sp_purchases','final_spending','substitute','effective_targets','equipment_objective'),
        ('name','archetype','classification','hero','attribute_weights','training_weights','equipment_profile','properties'),path)
    text(b['name'],path+'.name');text(b['archetype'],path+'.archetype')
    if b['classification'] not in CLASSIFICATIONS:fail(path+'.classification',str(CLASSIFICATIONS))
    if type(b['hero']) is not bool:fail(path+'.hero','Boolean')
    if b.get('kind','player') not in ('player','npc','monster'):fail(path+'.kind','player/npc/monster')
    if b['equipment_profile'] not in ('light','medium','heavy'):fail(path+'.equipment_profile','light/medium/heavy')
    for field in ('attribute_weights','starting_base','multipliers','hero_bonus','allocated','min_attributes','max_attributes'):
        if field not in b:continue
        shape(b[field],ATTRIBUTES,ATTRIBUTES if field in ('starting_base','multipliers','hero_bonus','allocated') else (),path=path+'.'+field)
        for k,v in b[field].items():number(v,0 if field!='starting_base' else -1000,10000,path+'.'+field+'.'+k,field=='allocated')
    if set(b['attribute_weights'])!=set(ATTRIBUTES) or sum(b['attribute_weights'].values())<=0:fail(path+'.attribute_weights','all five attributes and positive total')
    for field in ('training_weights','ranks','min_ranks','max_ranks'):
        shape(b.get(field,{}),STATISTICS,path=path+'.'+field)
        for k,v in b.get(field,{}).items():number(v,0,10000,path+'.'+field+'.'+k,field!='training_weights')
    for field in ('final_spending','substitute'):
        values=b.get(field,[])
        if not isinstance(values,list) or len(values)>len(STATISTICS) or len(set(values))!=len(values) or any(k not in STATISTICS for k in values):fail(path+'.'+field,'distinct training statistics')
    for field in ('equipment_budget','tp_limit'):
        if field in b:number(b[field],0,1e9,path+'.'+field)
    from .training_schema import FIGHTER,GEAR,check
    for field in ('attack','resources','sp_purchases'):
        if field in b:check(b[field],FIGHTER['properties'][field],path+'.'+field)
    if b.get('attack',{}).get('kind')=='sleep_status':fail(path+'.attack.kind','physical/magic_damage; author status effects with event hooks or use legacy training-1 Sleep')
    if 'gear' in b:check(b['gear'],GEAR,path+'.gear')
    if not isinstance(b['properties'],list):fail(path+'.properties','array of property names')
    for name in b['properties']:
        if name not in r['properties']:fail(path+'.properties','defined property '+str(name))
    if len(b['properties'])>32 or len(set(b['properties']))!=len(b['properties']):fail(path+'.properties','<=32 distinct names')
    shape(b.get('effective_targets',{}),STATS,path=path+'.effective_targets')
    for k,v in b.get('effective_targets',{}).items():number(v,0,1e9,path+'.effective_targets.'+k)
    shape(b.get('equipment_objective',{}),STATS,path=path+'.equipment_objective')
    for k,v in b.get('equipment_objective',{}).items():number(v,-1000,1000,path+'.equipment_objective.'+k)
    if 'equipment_candidates' in b:
        if not isinstance(b['equipment_candidates'],list) or not 1<=len(b['equipment_candidates'])<=16:fail(path+'.equipment_candidates','1..16 loadouts')
        for i,c in enumerate(b['equipment_candidates']):
            shape(c,('name','gear','properties'),('name','gear','properties'),path+'.equipment_candidates')
            probe=deepcopy(b);probe.pop('equipment_candidates');probe.update(gear=c['gear'],properties=c['properties']);validate_build(probe,r,path+f'.equipment_candidates[{i}]')


def basis(b,level,r):
    p=r['base_parameters'];legacy=build_spec(b.get('archetype') if b.get('archetype') in ARCHETYPES else 'generalist',attribute_weights=b['attribute_weights'],equipment_profile=b['equipment_profile'])
    for k in ('starting_base','multipliers','hero_bonus','allocated','gear'):
        if k in b:legacy['equipment' if k=='gear' else k]=deepcopy(b[k])
    context={'is_monster':b.get('kind')=='monster','is_npc':not b['hero'],'level':level,'hero':b['hero'],'legacy.attribute_budget':2*(level-1), 'legacy.tp_budget':0,'legacy.sp_budget':0}
    context.update({'allocated.'+k:0 for k in ATTRIBUTES})
    budget=Evaluator(context).evaluate(r['progression']['attribute_budget'])
    number(budget,0,10000,'$.progression.attribute_budget',True)
    alloc=b.get('allocated',allocate(budget,b['attribute_weights']))
    if sum(alloc.values())>budget:fail('$.build.allocated','within attribute budget')
    # Prepare with an explicit non-Hero comparison fixture, then apply programmable attributes.
    legacy['allocated']=alloc
    f=prepare(legacy,level,b['hero'],p,b['name'],{k:5 for k in ATTRIBUTES},validate_equipment=False)
    for field in ('attack','resources','sp_purchases'):
        if field in b:f[field]=deepcopy(b[field])
    # The historical progression bookkeeper has a fixed budget. Use it only to derive starts;
    # custom research allocation is accounted independently below.
    orig=deepcopy(f);orig['progression']['allocated']={k:0 for k in ATTRIBUTES}
    starts=rebased_start(orig['progression'])
    initial_milestone=level//5 if b['hero'] else orig['progression']['budget']['milestone_all']
    attrs={k:max(1,(float(starts[k])+initial_milestone+alloc.get(k,0)+f['progression']['hero_bonus'][k])*f['progression']['multipliers'][k]) for k in ATTRIBUTES}
    context.update({'raw_attr.'+k:v for k,v in attrs.items()});context.update({'allocated.'+k:alloc.get(k,0) for k in ATTRIBUTES})
    for k,e in r['attribute_formulas'].items():attrs[k]=Evaluator(context).evaluate(e)
    for k,v in attrs.items():
        number(v,1,10000,'$.attributes.'+k)
        if v<b.get('min_attributes',{}).get(k,1) or v>b.get('max_attributes',{}).get(k,10000):fail('$.attributes.'+k,'build investment constraint')
    # Pass final effective values through existing equipment qualification, without legacy TP.
    milestone=level//5 if b['hero'] else f['progression']['budget']['milestone_all']
    f['progression'].update(allocated={k:0 for k in ATTRIBUTES},starting_base={k:v-milestone for k,v in attrs.items()},
        multipliers={k:1 for k in ATTRIBUTES},hero_bonus={k:0 for k in ATTRIBUTES})
    f['progression'].pop('racial_rebase',None)
    f['training']={k:0 for k in STATISTICS}
    qualification=deepcopy(p)
    qualification['base_stats']=deepcopy(base_stats(p));qualification['base_stats']['carrying_capacity']=1e9
    raw=resolve_fighter(f,qualification)
    natural_capacity=base_stats(p)
    raw['weight_capacity']=floor(natural_capacity['carrying_capacity']+attrs['str']*natural_capacity['capacity_per_str']+attrs['end']*natural_capacity['capacity_per_end'])
    if any(abs(float(raw['attributes_exact'][k])-v)>1e-9 for k,v in attrs.items()):fail('$.attributes','exactly one milestone application')
    context.update({'attr.'+k:v for k,v in attrs.items()})
    context['legacy.tp_budget']=2*level+2*alloc.get('skill',0)+f['progression'].get('extra_earned_sp',0)
    context['legacy.sp_budget']=context['legacy.tp_budget']
    tp=Evaluator(context).evaluate(r['progression']['tp_budget']);sp=Evaluator(context).evaluate(r['progression']['sp_budget'])
    number(tp,0,10000,'$.progression.tp_budget',True);number(sp,0,10000,'$.progression.sp_budget',True)
    if 'tp_limit' in b:tp=min(tp,b['tp_limit'])
    if sum(x['cost'] for x in f['sp_purchases'])>sp:fail('$.sp_purchases','within available SP')
    properties=b['properties'];cost=f['equipment'].get('budget_cost',0)+sum(r['properties'][n]['cost'] for n in properties)
    weight=sum(float(x['weight']) for x in [f['equipment']['weapon'],f['equipment']['armor'],*f['equipment']['other_items']])+sum(r['properties'][n]['weight'] for n in properties)
    context.update({'equipment.cost':cost,'equipment.weight':weight,'equipment.weapon_rating':raw['mode']['weapon_rating'],
        'equipment.armor_rating':f['equipment']['armor']['rating'],'equipment.armor_weight':f['equipment']['armor']['weight'],
        'equipment.weapon_weight':f['equipment']['weapon']['weight']})
    if cost>b.get('equipment_budget',1e9):fail('$.equipment.cost','within build equipment budget')
    for name in properties:
        prop=r['properties'][name]
        if set(properties)&set(prop['excludes']):fail('$.properties.'+name,'mutually compatible properties')
        if not Evaluator(context).evaluate(prop['requirements']):fail('$.properties.'+name,'satisfied independent requirements')
    calc=deepcopy(raw)
    mode=calc['mode'];scaling=mode['scaling'];weights=dict(mode.get('attribute_scaling',dict(str=1,dex=1)))
    ratio=p['agile_damage_ratio']
    if scaling=='both':mode['attribute_scaling']=dict(str=weights.get('str',1),dex=weights.get('dex',1)*ratio)
    elif scaling=='either':
        req=mode['requirements'];sv=attrs['str']*weights.get('str',1) if attrs['str']>=req['str'] else -1
        dv=attrs['dex']*weights.get('dex',1)*ratio if attrs['dex']>=req['dex'] and attrs['str']>=req['support_str'] else -1
        mode['scaling']='str' if sv>=dv else 'dex'
    identity=raw.get('specialty_weapon',{}).get('identity','conventional')
    sr=r['specialty_damage_ratios'][identity]
    mods=calc.get('specialty_modifiers',{})
    for key in ('attribute_multiplier','weapon_multiplier','training_multiplier'):
        mods[key]=1+(float(mods.get(key,1))-1)*sr
    mods['flat_damage']=float(mods.get('flat_damage',0))*sr
    legacy_stats=dict(max_hp=raw['max_hp'],max_reserve=raw['max_reserve'],mp=raw['resources']['mp'],
        physical_accuracy=raw['physical_accuracy'],magical_accuracy=raw['magical_accuracy'],evasion=raw['evasion'],
        physical_raw=damage(calc,calc,p)['raw'],magical_raw=floor((attrs['int']*p['magic_attribute_coefficient']+f['attack']['rating'])*max(1,f['attack']['mp_cost'])),
        armor=raw['armor'],magic_resistance=raw['magic_resistance'],resistance=0,fixed_ap=raw['fixed_ap'],
        capacity=raw['weight_capacity'],actions=1,movement=raw['movement_feet'],reflex=raw['reflex'])
    context.update({'legacy.'+k:v for k,v in legacy_stats.items()});context['legacy.natural_hp']=raw['max_hp']
    context.update({'unit.'+k:float(training_unit(k,level,p)) for k in STATISTICS})
    context['unit.physical_damage']*=float(mods.get('training_multiplier',1))*p.get('damage_identity',{}).get('training_multiplier',1)
    return dict(budget=[2000000],context=context,fighter=f,attributes=attrs,allocated=dict(alloc),attribute_budget=budget,tp_budget=tp,sp_budget=sp,properties=properties,weight=weight,cost=cost)


def derived(base,ranks,r):
    c=dict(base['context']);c.update({'rank.'+k:ranks.get(k,0) for k in STATISTICS})
    ev=Evaluator(c,r['formulas'],steps=32768,budget=base['budget'])
    result={k:ev.named(k) for k in STATS};trace=list(ev.trace)
    c.update({'formula.'+k:ev.named(k) for k in r['formulas']})
    for name in base['properties']:
        for m in r['properties'][name]['modifiers']:
            c.update({'stat.'+k:v for k,v in result.items()});me=Evaluator(c,budget=base['budget'])
            if me.evaluate(m['when']):
                before=result[m['stat']];value=me.evaluate(m['value']);result[m['stat']]=finite(apply_mode(before,value,m['mode']))
                trace.append(dict(property=name,stat=m['stat'],before=before,mode=m['mode'],modifier=value,value=result[m['stat']]))
    for k,v in result.items():
        if k not in ('physical_accuracy','magical_accuracy','evasion','reflex') and v<0:fail('$.derived.'+k,'nonnegative result')
    for k in ('max_hp','max_reserve','actions'):result[k]=floor(result[k])
    if result['max_hp']<1 or not 1<=result['actions']<=8:fail('$.derived','positive HP and 1..8 actions')
    if not 0<=result['resistance']<=1:fail('$.derived.resistance','fraction 0..1')
    if base['weight']>result['capacity']:fail('$.equipment.weight','within final carrying capacity')
    return result,trace,ev.cache


def price(base,stat,rank,r):
    schedule=r['base_parameters']['training_schedule'][stat]
    default=training_cost(rank,schedule)-training_cost(rank-1,schedule)
    c=dict(base['context'],rank=rank,default_price=default);c.update({'rank.'+k:0 for k in STATISTICS})
    value=Evaluator(c,budget=base['budget']).evaluate(r['price_formulas'].get(stat,{'ref':'default_price'}))
    number(value,1,1e9,'$.price_formulas.'+stat,True)
    return value


def construct(b,level,r):
    validate_build(b,r)
    if 'equipment_candidates' in b:
        choices=[];rejections=[]
        for i,c in enumerate(b['equipment_candidates']):
            trial=deepcopy(b);trial.pop('equipment_candidates');trial.update(gear=c['gear'],properties=c['properties'])
            try:built=construct(trial,level,r)
            except ValueError as error:rejections.append(dict(index=i,name=c['name'],reason=str(error)));continue
            score=sum(built['stats'][k]*v for k,v in b.get('equipment_objective',{}).items())
            choices.append((score,-i,built,c['name']))
        if not choices:fail('$.equipment_candidates','lawful choice; '+str(rejections))
        _,_,result,name=max(choices,key=lambda x:(x[0],x[1]));result['receipt']['equipment_selection']=dict(name=name,rejections=rejections,strategy='weighted derived objective; first declared breaks ties')
        return result
    base=basis(b,level,r);ranks={k:b.get('ranks',{}).get(k,b.get('min_ranks',{}).get(k,0)) for k in STATISTICS}
    if sum(ranks.values())>base['tp_budget']:fail('$.build.ranks','rank count cannot exceed TP budget with positive integer prices')
    costs={k:sum(price(base,k,n,r) for n in range(1,ranks[k]+1)) for k in STATISTICS}
    budget=base['tp_budget'];spent=sum(costs.values());purchases=[]
    if spent>budget:fail('$.build.ranks','explicit purchases within TP budget')
    for k,n in ranks.items():
        if n<b.get('min_ranks',{}).get(k,0) or n>b.get('max_ranks',{}).get(k,10000):fail('$.build.ranks.'+k,'min/max rank constraints')
    substitution=[]
    if b.get('substitute'):
        bare=deepcopy(base);bare['properties']=[]
        control=derived(bare,ranks,r)[0]
        for k in b['substitute']:
            old_rank=ranks[k];old_cost=costs[k]
            while ranks[k]>b.get('min_ranks',{}).get(k,0):
                ranks[k]-=1
                if derived(base,ranks,r)[0][TARGET_STAT[k]]+1e-9<control[TARGET_STAT[k]]:ranks[k]+=1;break
                costs[k]-=price(base,k,ranks[k]+1,r)
            saved=old_cost-costs[k];spent-=saved
            substitution.append(dict(statistic=k,ranks_removed=old_rank-ranks[k],exact_tp_saved=saved,effective_target=control[TARGET_STAT[k]]))
    weights=b['training_weights'];maxp=10000
    def attempt(k,phase,share_limit=None):
        nonlocal spent
        if ranks[k]>=b.get('max_ranks',{}).get(k,10000):return False
        delta=price(base,k,ranks[k]+1,r)
        if spent+delta>budget or share_limit is not None and costs[k]+delta>share_limit:return False
        before=derived(base,ranks,r)[0];ranks[k]+=1
        after=derived(base,ranks,r)[0]
        if after[TARGET_STAT[k]]<=before[TARGET_STAT[k]]:ranks[k]-=1;return False
        costs[k]+=delta;spent+=delta
        purchases.append(dict(statistic=k,rank=ranks[k],tp_cost=delta,phase=phase,effective_gain=after[TARGET_STAT[k]]-before[TARGET_STAT[k]]))
        return True
    total_weight=sum(weights.values())
    for _ in range(maxp):
        order=sorted((k for k,v in weights.items() if v>0),key=lambda k:(costs[k]/weights[k],k))
        if not any(attempt(k,'weighted',budget*weights[k]/total_weight) for k in order):break
    else:fail('$.build','purchase count <=10000')
    for stat,target in b.get('effective_targets',{}).items():
        candidates=[k for k,v in TARGET_STAT.items() if v==stat]
        for _ in range(maxp):
            if derived(base,ranks,r)[0][stat]>=target:break
            if not any(attempt(k,'effective_target') for k in candidates):fail('$.effective_targets.'+stat,'reachable target within budget/constraints')
    for _ in range(maxp):
        if not any(attempt(k,'final_spending') for k in b.get('final_spending',[])):break
    stats,trace,named=derived(base,ranks,r)
    hp_gains=[];previous=derived(base,dict(ranks,hp=0),r)[0]['max_hp']
    for n in range(1,ranks['hp']+1):
        current=derived(base,dict(ranks,hp=n),r)[0]['max_hp'];hp_gains.append(current-previous);previous=current
    receipt=dict(attribute_budget=base['attribute_budget'],allocated=base['allocated'],attribute_unspent=base['attribute_budget']-sum(base['allocated'].values()),
        available_tp=budget,tp_spent=spent,tp_unspent=budget-spent,total_sp=base['sp_budget'],sp_spent=sum(x['cost'] for x in base['fighter']['sp_purchases']),
        purchased_ranks=ranks,tp_costs=costs,purchases=purchases,substitution=substitution,equipment_properties=list(base['properties']),
        equipment_cost=base['cost'],equipment_weight=base['weight'],equipment=base['fighter']['equipment'],strategy=b['classification'],
        effective_hp_gains=hp_gains,partially_effective_hp_ranks=[i+1 for i,g in enumerate(hp_gains) if 0<g<base['context']['unit.hp']],
        ineffective_hp_ranks=[i+1 for i,g in enumerate(hp_gains) if g==0],formula_trace=trace,named_values=named)
    return dict(name=b['name'],archetype=b['archetype'],hero=b['hero'],level=level,kind=b.get('kind','player' if b['hero'] else 'npc'),
        classification=b['classification'],attributes=base['attributes'],stats=stats,receipt=receipt,context=base['context'],
        attack=base['fighter']['attack'],resources=base['fighter']['resources'],build_spec=deepcopy(b))
