"""Reusable, deterministic diagnostic fixtures. All presets are experiments."""
from copy import deepcopy
from decimal import Decimal
from itertools import combinations

from .training_fixtures import historical_fighter, matchup, parameters, evasion_price_ladder
from .training_rules import (ATTRIBUTES, progression, training_cost, hp_benefit,
    resolve_fighter, damage)

LEVELS = (1,5,10,25,50,75,100)
CORE = ('accuracy','damage','evasion','health')
HYBRIDS = tuple(combinations(CORE,2))
STAT = dict(accuracy='accuracy',damage='physical_damage',evasion='evasion',health='hp',armor='armor')
WEIGHTS = dict(generalist=(.35,.15,.35,0,.15),accuracy=(.3,.3,.2,0,.2),
    damage=(.65,.1,.15,0,.1),evasion=(.1,.6,.2,0,.1),
    health=(.2,.15,.55,0,.1),armor=(.3,.1,.5,0,.1))
# Explicit test fixtures at missing historical anchors; never catalogue interpolation.
GEAR = {
    1: dict(wr=4,light=(2,1),medium=(4,2),heavy=(6,3)),
    5: dict(wr=8,light=(6,3),medium=(12,6),heavy=(20,12)),
    10: dict(wr=12,light=(10,6),medium=(20,12),heavy=(35,22)),
    25: dict(wr=26,light=(22,12),medium=(40,22),heavy=(60,34)),
    50: dict(wr=45,light=(40,20),medium=(75,35),heavy=(110,55)),
    75: dict(wr=61,light=(53,28),medium=(95,45),heavy=(140,70)),
    100: dict(wr=77,light=(65,35),medium=(115,55),heavy=(165,85))}


def candidate_parameters(cap_percent=None, hp_per_level=0):
    """Retained numerical candidates; no final cap, scaling or prices adopted."""
    p = parameters(coefficient=.3,prices='evasion_3_1')
    p.update(label='Upgrade 3.2 configurable candidates',attack_roll_policy='natural_1_20',
        weapon_rating_multiplier=1.4,hp_training=dict(
            cap=dict(kind='uncapped') if cap_percent is None else dict(kind='percent_untrained',percent=cap_percent),
            benefit=dict(kind='linear_level',per_level=hp_per_level) if hp_per_level else dict(kind='static')))
    p['training_schedule']['physical_damage']['unit']=24
    # Recovered prior balance candidates, retained by the Upgrade 3.2 task.
    # Accuracy's quadratic continuation is explicit, not a game rank cap.
    p['training_schedule']['accuracy']['price_ladder']=dict(
        bands=[dict(first_rank=1,last_rank=4,tp_per_rank=2)],
        continuation=dict(kind='quadratic_bands',ranks_per_band=4,
            initial_cost=5,linear=5,quadratic=2))
    p['training_schedule']['hp']['price_ladder']=dict(
        bands=[dict(first_rank=1,last_rank=4,tp_per_rank=1),
               dict(first_rank=5,last_rank=8,tp_per_rank=2)],
        continuation=dict(kind='original_ladder',source_start_rank=9,source_ranks_per_rank=1))
    return p


def build_spec(*specializations, primary_share=.5, support_fraction=.2,
               attribute_weights=None, equipment_profile=None):
    specialties=specializations or ('generalist',)
    if attribute_weights is None:
        shares=[1] if len(specialties)==1 else [primary_share,1-primary_share]
        attribute_weights={k:sum(WEIGHTS[s][i]*share for s,share in zip(specialties,shares))
                           for i,k in enumerate(ATTRIBUTES)}
    return dict(specializations=list(specialties),primary_share=primary_share,
        support_fraction=support_fraction,attribute_weights=attribute_weights,
        equipment_profile=equipment_profile or ('heavy' if 'armor' in specialties else 'medium'))


def allocate(total,weights):
    values={k:Decimal(str(v)) for k,v in weights.items()}
    denominator=sum(values.values())
    if denominator<=0:
        raise ValueError('Attribute weights must include a positive investment')
    exact={k:total*v/denominator for k,v in values.items()}
    result={k:int(v) for k,v in exact.items()}
    order=sorted(ATTRIBUTES,key=lambda k:-(exact[k]-result[k]))
    for k in order[:total-sum(result.values())]:
        result[k]+=1
    return result


def generate_fighter(spec,level,hero,p,name):
    specialties=spec['specializations']
    if len(set(specialties))!=len(specialties) or ('generalist' in specialties and len(specialties)!=1):
        raise ValueError('Use distinct specialties; generalist is a standalone build')
    if level not in GEAR:
        raise ValueError('Generated fixtures require an explicit equipment anchor: '+str(LEVELS))
    f=historical_fighter('generalist',level,hero,'attribute_only',p)
    f.update(name=name,build='+'.join(specialties),temporary_modifiers=dict(attack_bonus=0,evasion=0))
    f['progression']['allocated']=allocate(2*(level-1),spec['attribute_weights'])
    f['progression']['source_label']='3.2 rounded diagnostic; equal explicit nonhero budget; no racial conversion'
    gear=GEAR[level]
    f['equipment']['weapon']['modes'][0]['weapon_rating']=gear['wr']
    rating,weight=gear[spec['equipment_profile']]
    f['equipment']['armor'].update(rating=rating,weight=weight)
    attrs,ledger=progression(f)
    # Validate gear/budgets before allocation. Custom distributions can make heavy gear illegal.
    resolve_fighter(f,p)
    total=ledger['total_tp']
    spent=0
    def buy(stat,limit):
        nonlocal spent
        ranks=f['training'][stat]
        schedule=p['training_schedule'][stat]
        delta=training_cost(ranks+1,schedule)-training_cost(ranks,schedule)
        if spent+delta>limit or schedule['unit']==0:
            return False
        if stat=='hp' and 'hp_training' in p:
            try:
                hp_benefit(f,p,attrs['end'],ranks+1)
            except ValueError:
                return False
        f['training'][stat]+=1
        spent+=delta
        return True
    if specialties==['generalist']:
        shares={k:.25 for k in ('accuracy','physical_damage','hp','evasion')}
    else:
        selected=[STAT[s] for s in specialties]
        split=[1] if len(selected)==1 else [spec['primary_share'],1-spec['primary_share']]
        shares={s:(1-spec['support_fraction'])*v for s,v in zip(selected,split)}
        support=[k for k in ('accuracy','physical_damage','hp','evasion') if k not in selected]
        shares.update({s:spec['support_fraction']/len(support) for s in support})
        # One damage rank first for defensive specialists when support is allowed.
        # Whole-rank scarcity is reported; this is a fixture policy, not a game restriction.
        if 'damage' not in specialties and spec['support_fraction']>0:
            buy('physical_damage',total)
        if spec['support_fraction']>0:
            reference=resolve_fighter(generate_fighter(build_spec('generalist'),level,hero,p,'reference'),p)
            own=resolve_fighter(f,p)
            offensive='damage' in specialties or 'accuracy' in specialties
            target=(reference['physical_accuracy'] if offensive else
                own['physical_accuracy']+max(1,reference['ledger']['purchased_ranks']['accuracy']//2))
            while resolve_fighter(f,p)['attack_bonus']<target and buy('accuracy',total):
                pass
            if not offensive:
                damage_floor=damage(reference,reference,p)['normal']/2
                while damage(resolve_fighter(f,p),reference,p)['normal']<damage_floor and buy('physical_damage',total):
                    pass
    while True:
        costs={k:training_cost(f['training'][k],p['training_schedule'][k]) for k in shares}
        order=sorted((k for k,v in shares.items() if v>0),
            key=lambda k:(costs[k]/shares[k],k))
        if not any(buy(k,total) for k in order):
            break
    resolve_fighter(f,p)
    return f


def generate_matchups(generation,p,study=False):
    result=[]
    for item in generation['matchups']:
        population=item['population']
        left=generate_fighter(item['left'],item['level'],population!='nonhero_vs_nonhero',p,item['name'][:77]+'-L')
        right=generate_fighter(item['right'],item['level'],population=='hero_vs_hero',p,item['name'][:77]+'-R')
        m=matchup(left,right,item['name'],study,item['intentional_counter'],
            '3.2 declared rounded diagnostic equipment; equal explicit development budgets')
        m['max_attempts' if study else 'max_rounds']=item['limit']
        result.append(m)
    return result


def generation_diagnostics(generation,matchups,p):
    result=[]
    for item,m in zip(generation['matchups'],matchups):
        entries=[]
        for side,key in enumerate(('left','right')):
            f=m['resolved'][side]
            request=item[key]
            total=f['ledger']['tp_spent']
            specialties=request['specializations']
            selected=[STAT[s] for s in specialties if s!='generalist']
            specialty_cost=sum(f['ledger']['tp_costs'][s] for s in selected)
            reference=resolve_fighter(generate_fighter(build_spec('generalist'),item['level'],
                f['hero'],p,'reference'),p)
            delivered=damage(f,reference,p)['normal']
            generalist_damage=damage(reference,reference,p)['normal']
            warnings=[]
            if not f['ledger']['purchased_ranks']['accuracy']:
                warnings.append('No purchased accuracy; discrete budget or requested shares may prevent support')
            if not delivered:
                warnings.append('No normal post-armor damage route against same-level generalist')
            if selected and total and abs(specialty_cost/total-(1-request['support_fraction']))>.15:
                warnings.append('Actual specialty TP share differs from requested share by more than 15 percentage points')
            entries.append(dict(request=deepcopy(request),actual_specialty_tp_share=specialty_cost/total if total else 0,
                actual_attribute_allocation=f['ledger']['attribute_allocation'],actual_tp_costs=f['ledger']['tp_costs'],
                generalist_post_armor_damage=generalist_damage,post_armor_damage_against_generalist=delivered,
                damage_fraction_of_generalist=delivered/generalist_damage if generalist_damage else None,
                warnings=warnings))
        result.append(dict(name=m['name'],combatants=entries))
    return result


def diagnostic_batches(levels=LEVELS,populations=('hero_vs_nonhero','nonhero_vs_nonhero','hero_vs_hero'),
                       trials=20,primary_share=.5,support_fraction=.2,p=None):
    """Yield bounded interface-ready batches, including six hybrids, no giant job."""
    p=p or candidate_parameters()
    requests=[]
    roster=[('generalist',),*((s,) for s in (*CORE,'armor')),*HYBRIDS]
    for level in levels:
        for population in populations:
            for specialty in roster:
                requests.append(dict(name=f"L{level}-{population}-{'-'.join(specialty)}",
                    level=level,population=population,left=build_spec(*specialty,
                        primary_share=primary_share,support_fraction=support_fraction),
                    right=build_spec('generalist'),intentional_counter=False,limit=100))
    for start in range(0,len(requests),16):
        yield dict(experiment_type='hp_d20_duel_v1',schema_version=3,ruleset='training-1',
            parameters=deepcopy(p),seed=42,trials=trials,trace_trials=0,
            build_generation=dict(version=1,matchups=requests[start:start+16]))
