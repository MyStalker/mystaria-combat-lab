"""Source-pinned technology study compiler; outputs ordinary powered-1 data.

Catalogue numbers retain their source status. No weapon name executes a callback
in combat, and no compiled receipt certifies unresolved campaign construction.
"""
from copy import deepcopy
from math import floor
from hashlib import sha256

from .engine import canonical
from .expressions import ref as R,op as O,Evaluator,fail
from .research_schema import obj,arr,enum,NAME
from .character_schema import POLICY as TRAINING_POLICY
from .character_rules import construct,RACES,default_policy
from .powered_fixtures import scene as prototype
from .powered_combat import Session
from .powered_jobs import prepare
from .powered_schema import LIMITS as POWERED_LIMITS
from .spatial_schema import check

ENGINE='technology-research-1'
MILESTONE='4.1-M3b'
CANON='34b95fb1f219d1a4feb18ea4de9810a943b23896'
SOURCE=dict(status='working_candidate',source='HP_D20_Equipment_Conversion_DRAFT and owning Nov26/27 equipment references')
EXPERIMENT=dict(status='experimental',source='Explicit M3b profile/allocation/qualification research control')
SHAPES={
 'rapier':dict(governing='handling',attribute='dex',weight=6,wr=[12,26,44,60,76],damage=[50,79,114,144,181],ap=[28,45,65,82,103]),
 'war_pick':dict(governing='weight',attribute='str',weight=6,wr=[13,27,47,64,80],damage=[58,91,131,166,208],ap=[33,51,75,94,118]),
 'dagger':dict(governing='handling',attribute='dex',weight=2,wr=[9,20,35,47,59],damage=[39,63,92,116,145],ap=[22,36,52,66,82])}
ARMOR={
 'none':dict(weight=[0]*5,armor=[0]*5),
 'light_boughsteel':dict(weight=[6,12,20,28,35],armor=[10,22,40,52,65]),
 'medium_boughsteel':dict(weight=[12,22,35,45,55],armor=[20,40,75,95,115]),
 'heavy_boughsteel':dict(weight=[24,34,55,70,85],armor=[35,60,110,138,165]),
 'heavy_adamantite':dict(weight=[56,86,139,177,215],armor=[42,74,139,184,244])}
CONSTRUCTIONS=('conventional','honed','hulking','lightweight_vibro','standard_vibro','reinforced_vibro')
OPPONENTS=('unarmored','light_armor','heavy_boughsteel','heavy_adamantite','end_specialist','agility_specialist')
N=dict(type='number',minimum=0,maximum=10000)
FIVE=arr(N,5,5)
TUNING=obj(dict(status=enum('experimental'),body_weight_curve=FIVE,
    honed_dex_factor=N,ordinary_dex_factor=N,honed_wr_penalty=N,hulking_wr_bonus=N,
    hulking_str_factor=N,hulking_accuracy_caps=FIVE,active_sustained_load=N,active_burst_load=N,
    memory_replacement=enum('oldest','refuse'),guard_overflow=enum('carry_test','discard_test'),
    allocation=enum('fixed','handling_floor'),armor=enum('fixed_light','best_legal'),
    training_shares=obj({k:dict(type='number',minimum=0,maximum=1) for k in ('accuracy','agility','physical_damage','hp','armor')})))
CASE=obj(dict(level=dict(type='integer',minimum=1,maximum=100),quality=dict(type='integer',minimum=1,maximum=5),
    shape=enum(*SHAPES),construction=enum(*CONSTRUCTIONS),opponent=enum(*OPPONENTS),ap_multiplier={'oneOf':[enum(1.5,1.75),enum(2)]},
    attacker_race=enum(*RACES),defender_race=enum(*RACES)))
CONFIG=obj(dict(config_version=enum(1),mode=enum('numerical'),case=CASE,tuning=TUNING,training_policy=TRAINING_POLICY))
STUDY=obj(dict(config_version=enum(1),mode=enum('numerical'),rows=arr(obj(dict(
    level=dict(type='integer',minimum=1,maximum=100),quality=dict(type='integer',minimum=1,maximum=5))),5,1),
    tuning=TUNING,training_policy=TRAINING_POLICY,attacker_race=enum(*RACES),defender_race=enum(*RACES),
    trials=dict(type='integer',minimum=2,maximum=1000),seed=dict(type='integer',minimum=0,maximum=4294967295),
    max_rounds=dict(type='integer',minimum=1,maximum=200),page_size=dict(type='integer',minimum=1,maximum=6),
    offset=dict(type='integer',minimum=0,maximum=390)))
LIMITS=dict(cases=390,page_cases=6,expression_steps=2000000,result_bytes=4194304,payload_bytes=240000)
BOUNDARIES=[
 'Catalogue feasibility is conditional, not certified full material/tempering/Mastercraft/anatomical legality.',
 'Finished inherent damage/AP and source WR are separate. Neither WR nor Quality grants another runtime damage contribution.',
 'QI shape Weight is approved; remaining body curve, material armor conversion, Honed fractions and intermediate Hulking caps remain experimental.',
 'Declared active structural demands are explicit test inputs; unknown real forces are not thereby certified.',
 'Matched armor controls use the same qualified attribute allocation; END/Agility specialists are separate declared builds.',
 'All matrix attacks are stationary direct attacks; reach, formations, ranged attenuation and area coverage are unsupported.',
 'The matrix uses actual STR-mode war picks for Hulking rather than changing a DEX-only rapier into an invented STR weapon.',
 'A small study is an execution check, not a balance verdict. Prices and allocation policies are not new canon.']


def control():
    """Full explicit unresolved policy, included verbatim in every receipt."""
    return dict(status='experimental',body_weight_curve=[1,2.5,52/12,71/12,7.5],
        honed_dex_factor=1,ordinary_dex_factor=.5,honed_wr_penalty=.7,hulking_wr_bonus=.7,
        hulking_str_factor=2,hulking_accuracy_caps=[6,8,11,13,16],active_sustained_load=0,active_burst_load=0,
        memory_replacement='oldest',guard_overflow='carry_test',allocation='fixed',armor='best_legal',
        training_shares=dict(accuracy=.2,agility=.2,physical_damage=.25,hp=.25,armor=.1))


def example_case(level=25,quality=2,construction='standard_vibro',opponent='heavy_adamantite'):
    return dict(config_version=1,mode='numerical',case=dict(level=level,quality=quality,construction=construction,shape='war_pick' if construction=='hulking' else 'rapier',
        opponent=opponent,ap_multiplier=2,attacker_race='untouched_serpentari',defender_race='kharak'),
        tuning=control(),training_policy=default_policy())


def example_study(trials=100):
    return dict(config_version=1,mode='numerical',rows=[dict(level=l,quality=q) for q,l in enumerate((5,25,50,75,100),1)],
        tuning=control(),training_policy=default_policy(),attacker_race='untouched_serpentari',defender_race='kharak',
        trials=trials,seed=20261129,max_rounds=60,page_size=6,offset=0)


def schema(section='case'):
    from .research_schema import schema as rs
    if section not in ('case','matrix'):raise ValueError('section: case/matrix')
    result=deepcopy(CONFIG if section=='case' else STUDY)
    result.update({'$schema':'https://json-schema.org/draft/2020-12/schema','$defs':{'expression':rs('expression')['$defs']['expression']}})
    return result


def bounded(p,shape):
    if len(canonical(p).encode())>LIMITS['payload_bytes']:fail('$','bounded technology request')
    check(p,shape,'$')
    t=p['tuning']
    if abs(sum(t['training_shares'].values())-1)>1e-9:fail('$.tuning.training_shares','shares sum to one')
    if any(x<=0 for x in t['body_weight_curve']):fail('$.tuning.body_weight_curve','positive explicit curve')


def allocation(level,role):
    weights=dict(dex=.5,end=.25,str=.1,skill=.15,int=0)
    if role=='strength':weights=dict(str=.65,end=.2,dex=.05,skill=.1,int=0)
    elif role=='end':weights=dict(end=.65,dex=.15,str=.1,skill=.1,int=0)
    elif role=='agility':weights=dict(dex=.7,end=.15,str=.05,skill=.1,int=0)
    elif role=='carrier':weights=dict(str=.2,dex=.25,end=.4,skill=.15,int=0)
    out={k:floor(2*level*v) for k,v in weights.items()}
    out[max(weights,key=weights.get)]+=2*level-sum(out.values())
    return out


def estimate(b):
    base,mults,_=RACES[b['race']];l=b['level']//5
    attrs={k:(v+b['allocated'][k]+l)*mults.get(k,1) for k,v in zip(('str','dex','end','int','skill'),base)}
    return attrs,max(0,floor(20+attrs['str']+attrs['end']))


def qualify(b,handling,weight):
    """Move actual allocated points, preserving their budget; final M2 validates."""
    for _ in range(2*b['level']+1):
        attrs,cap=estimate(b)
        if attrs['dex']+1e-9>=handling and cap+1e-9>=weight:return
        want='dex' if attrs['dex']<handling else 'str'
        donors=['int','skill', 'end' if want=='dex' else 'dex']
        donor=next((k for k in donors if b['allocated'][k]>0),None)
        if donor is None:fail('$.case','no legal qualification allocation under this explicit budget/race')
        b['allocated'][donor]-=1;b['allocated'][want]+=1
    fail('$.case','qualification did not converge within bounded allocation moves')


def train(config,shares,cap,budget):
    f=construct(config,budget);b=config['build'];total=f['receipt']['earned_tp'];remaining=total
    ctx={'level':b['level'],**{'natural.'+k:v for k,v in f['attributes']['natural'].items()}}
    gains={k:0 for k in shares};b['ranks']={}
    def next_purchase(stat):
        rank=b['ranks'].get(stat,0)+1
        if rank>1000:return None
        e=config['policy']['training'][stat];rc=dict(ctx,rank=rank)
        price=Evaluator(rc,budget=budget).evaluate(e['price']);gain=Evaluator(rc,budget=budget).evaluate(e['benefit'])
        if type(price) is not int or not 1<=price<=100000 or type(gain) not in (int,float) or not 0<=gain<=100000:
            fail('$.training_policy','bounded positive integer price and nonnegative numeric benefit')
        if gain==0:return None
        if stat=='hp' and gains[stat]>=f['stats']['hp_allowance']:return None
        if stat=='accuracy' and cap is not None and f['stats']['physical_accuracy']+gains[stat]+gain>cap:return None
        return price,gain
    for stat,share in shares.items():
        allowance=min(remaining,floor(total*share))
        while (p:=next_purchase(stat)) and p[0]<=allowance:
            b['ranks'][stat]=b['ranks'].get(stat,0)+1;gains[stat]+=p[1];allowance-=p[0];remaining-=p[0]
    # Plan remaining purchases before construction; no in-play refund occurs.
    for stat in ('hp','physical_damage','agility','armor','accuracy'):
        while (p:=next_purchase(stat)) and p[0]<=remaining:
            b['ranks'][stat]=b['ranks'].get(stat,0)+1;gains[stat]+=p[1];remaining-=p[0]


def compile_case(payload,budget=None):
    bounded(payload,CONFIG);p=deepcopy(payload);c,t=p['case'],p['tuning'];q=c['quality']-1
    budget=budget if budget is not None else [LIMITS['expression_steps']]
    kind=c['construction'];vibro=kind.endswith('_vibro');shape=c['shape']
    if not vibro and c['ap_multiplier']!=2:fail('$.case.ap_multiplier','AP alternatives apply only to Vibro attunement')
    if kind=='hulking' and SHAPES[shape]['attribute']!='str':fail('$.case.shape','actual STR-mode shape for Hulking')
    if kind=='honed' and SHAPES[shape]['attribute']!='dex':fail('$.case.shape','tested DEX-mode Honed only; STR conversion unresolved')
    s=prototype(c['level'],family='vibro' if vibro else 'conventional')
    s['policy']['guard_overflow']=t['guard_overflow']
    # All modules remain real physical components. Qualities never increase an
    # unrelated component's statistics or add phantom controllers/reservoirs.
    mods=(1,1.5,2,2.5,3);factor=mods[q];body_factor=.5 if kind=='lightweight_vibro' else 1.5 if kind in ('reinforced_vibro','hulking') else 1
    damage_factor=.75 if kind=='lightweight_vibro' else 1.5 if kind=='reinforced_vibro' else 1
    h=SHAPES[shape];body_weight=h['weight']*t['body_weight_curve'][q]*body_factor
    inherent=floor(h['damage'][q]*damage_factor);ap=floor(h['ap'][q]*damage_factor)
    if kind=='honed':inherent-=t['honed_wr_penalty']*h['wr'][q]
    if kind=='hulking':inherent+=t['hulking_wr_bonus']*h['wr'][q]
    weapon=next(w for w in s['weapons'] if w['actor']=='hero')
    body=next(x for x in s['engineering']['components'] if x['id']=='hero_body')
    body.update(finished_weight=body_weight,stock_consumed=body_weight,quality=c['quality'],provenance=dict(EXPERIMENT))
    body['ratings']=[dict(name='inherent_damage',value=inherent),dict(name='reference_ap',value=ap),
        dict(name='sustained_capacity',value=4*factor),dict(name='burst_capacity',value=4*factor)]
    for component in s['engineering']['components']:
        if component['id'].startswith('hero_') and component['id'] not in ('hero_body','hero_armor'):
            component.update(quality=c['quality'],finished_weight=component['finished_weight']*factor,
                             stock_consumed=component['stock_consumed']*factor)
    if vibro:
        weapon['parameters'][0]['value']=c['ap_multiplier'];weapon['replacement']=t['memory_replacement']
        weapon['tariff']=.25*factor
        codex=next(x for x in s['engineering']['components'] if x['id']=='hero_codex')
        cell=next(x for x in s['engineering']['components'] if x['id']=='hero_hex')
        ratings=dict(capacity=7.5*factor,discharge=3*factor,recharge=3.75*factor)
        codex['ratings']=[dict(name=k,value=v) for k,v in ratings.items()]
        cell['ratings']=[dict(name=k,value=v) for k,v in dict(capacity=15*factor,discharge=15*factor,recharge=15*factor).items()]
        for pool in s['engineering']['pools']:
            rr=ratings if pool['kind']=='codex' else dict(capacity=15*factor,discharge=15*factor,recharge=15*factor)
            pool.update(rr)
            if pool['contents']:pool['contents'][0]['amount']=rr['capacity']
    a=s['engineering']['assemblies'][0];a['governing']=h['governing']
    extra=sum(x['finished_weight'] for x in s['engineering']['components'] if x['id'] in a['component_ids'] and x['id']!='hero_body')
    a['context']=[dict(name='declared_sustained',value=t['active_sustained_load']),dict(name='declared_burst',value=t['active_burst_load'])]
    a['requirements']=[dict(name=mode+'_supported_hardware',provenance=dict(EXPERIMENT),expression=O('ge',R('component.hero_body.rating.'+mode+'_capacity'),
        O('add',O('sub',R('assembly.finished_weight'),R('component.hero_body.finished_weight')),t['active_'+mode+'_load']))) for mode in ('sustained','burst')]
    # Stable target dagger: source profile and real shape Weight, no invented STR
    # damage substitution for its DEX-only physical design.
    target_shape=SHAPES['dagger'];target_weight=2*t['body_weight_curve'][q]
    tb=next(x for x in s['engineering']['components'] if x['id']=='target_body')
    tb.update(finished_weight=target_weight,stock_consumed=target_weight,quality=c['quality'])
    tb['ratings']=[dict(name='inherent_damage',value=target_shape['damage'][q]),dict(name='reference_ap',value=target_shape['ap'][q])]
    s['engineering']['assemblies'][2]['governing']='handling'
    for i,actor in enumerate(('hero','target')):
        config=s['characters'][i];b=config['build'];b['race']=c['attacker_race' if i==0 else 'defender_race']
        role=('strength' if h['attribute']=='str' else 'dex') if i==0 else ('end' if c['opponent']=='end_specialist' else 'agility' if c['opponent']=='agility_specialist' else 'carrier')
        b['allocated']=allocation(c['level'],role);b['ranks']={};config['policy']=deepcopy(p['training_policy'])
        gear=b['equipment'][0];gear.update(governing=h['governing'] if i==0 else 'handling',burden=body_weight+extra if i==0 else target_weight)
        required_weight=gear['burden'] if gear['governing']=='weight' else 0
        # Four material controls share one carrier allocation qualified for the
        # heaviest actual suit; these are not independently optimized opponents.
        if i==1 and role=='carrier':required_weight+=ARMOR['heavy_adamantite']['weight'][q]
        qualify(b,gear['burden'] if gear['governing']=='handling' else 0,required_weight)
        if i==0 and t['allocation']=='handling_floor' and gear['governing']=='handling':
            while b['allocated']['dex']:
                b['allocated']['dex']-=1
                if estimate(b)[0]['dex']+1e-9<gear['burden']:
                    b['allocated']['dex']+=1;break
                b['allocated']['end']+=1
        chosen='light_boughsteel'
        if i==1:chosen={'unarmored':'none','light_armor':'light_boughsteel','heavy_boughsteel':'heavy_boughsteel','heavy_adamantite':'heavy_adamantite','end_specialist':'heavy_boughsteel','agility_specialist':'light_boughsteel'}[c['opponent']]
        elif t['armor']=='best_legal':
            free=estimate(b)[1]-(gear['burden'] if gear['governing']=='weight' else 0)
            chosen=next((key for key in ('heavy_boughsteel','medium_boughsteel','light_boughsteel','none') if ARMOR[key]['weight'][q]<=free),'none')
        armor=ARMOR[chosen];b['equipment'][1].update(burden=armor['weight'][q],armor=armor['armor'][q])
        ac=next(x for x in s['engineering']['components'] if x['id']==actor+'_armor')
        ac.update(finished_weight=armor['weight'][q],stock_consumed=armor['weight'][q],quality=c['quality'],material='Adamantite' if chosen=='heavy_adamantite' else 'Boughsteel',provenance=dict(EXPERIMENT))
        if chosen=='none':
            b['equipment']=[g for g in b['equipment'] if g['id']!='armor']
            s['engineering']['components']=[x for x in s['engineering']['components'] if x['id']!=actor+'_armor']
            s['engineering']['assemblies']=[x for x in s['engineering']['assemblies'] if x['id']!=actor+'_armor_assembly']
            s['loadouts']=[x for x in s['loadouts'] if not (x['actor']==actor and x['equipment']=='armor')]
        for profile in b['profiles']:
            mode=h['attribute'] if i==0 else 'dex'
            coeff=t['hulking_str_factor'] if i==0 and kind=='hulking' else t['honed_dex_factor'] if i==0 and kind=='honed' else t['ordinary_dex_factor'] if mode=='dex' else 1
            profile.update(inherent_damage=inherent if i==0 else target_shape['damage'][q],fixed_ap=ap if i==0 else target_shape['ap'][q],
                attribute_damage=O('mul',coeff,R('stat.str_damage') if mode=='str' else O('add',10,dict(op='marginal',value=R('attr.dex'),bands=[[50,1],[100,1.5],[None,2]]))),provenance=dict(SOURCE))
        cap=t['hulking_accuracy_caps'][q] if i==0 and kind=='hulking' else None
        train(config,t['training_shares'],cap,budget)
        if cap is not None:
            bonus=min(0,cap-construct(config,budget)['stats']['physical_accuracy'])
            for profile in b['profiles']:profile['accuracy_bonus']=bonus
    session=Session(s,budget)
    result=dict(engine=ENGINE,milestone=MILESTONE,config_version=1,configuration=p,
        configuration_sha256=sha256(canonical(p).encode()).hexdigest(),scene=s,receipts=session.receipts(),
        source=dict(repository='MyStalker/mystaria-codex',commit=CANON),unsupported=list(BOUNDARIES))
    if len(canonical(result).encode())>LIMITS['result_bytes']:fail('$','bounded technology receipt')
    return result


def descriptors(study):
    rows=study['rows']
    if len({(r['level'],r['quality']) for r in rows})!=len(rows):fail('$.rows','unique explicit level/Quality pairs')
    return [dict(level=r['level'],quality=r['quality'],shape=shape,construction=k,opponent=o,ap_multiplier=m,
                 attacker_race=study['attacker_race'],defender_race=study['defender_race'])
            for r in rows for o in OPPONENTS for k in CONSTRUCTIONS
            for shape in (('rapier','war_pick') if k=='conventional' else ('war_pick',) if k=='hulking' else ('rapier',))
            for m in ((2,1.75,1.5) if k.endswith('_vibro') else (2,))]


def matrix_page(payload):
    bounded(payload,STUDY)
    if payload['trials']%2:fail('$.trials','even paired trials')
    cases=descriptors(payload);start=payload['offset']
    if start>=len(cases):fail('$.offset','existing matrix case')
    budget=[LIMITS['expression_steps']];compiled=[];plan=None;work=0
    for i,c in enumerate(cases[start:start+payload['page_size']]):
        result=compile_case(dict(config_version=1,mode='numerical',case=c,tuning=payload['tuning'],training_policy=payload['training_policy']),budget)
        label=f"l{c['level']}_q{c['quality']}_{c['shape']}_{c['construction']}_{c['opponent']}_ap{str(c['ap_multiplier']).replace('.','')}"
        strategy=dict(actor='hero',weapon='hero_weapon',actions=2,power='powered',overcharge=0,firing_mode='single',full_channel_limit=0,minimum_one_mp_eligible=False)
        data=dict(scene=result['scene'],combatants=['hero','target'],strategies=[strategy,dict(strategy,actor='target',weapon='target_weapon')])
        candidate=deepcopy(plan) if plan else dict(config_version=1,base=data,cases=[],trials=payload['trials'],seed=payload['seed'],max_rounds=payload['max_rounds'],trace_trials=2,max_work=POWERED_LIMITS['work'])
        candidate['cases'].append(dict(label=label,changes=[] if not plan else [dict(op='set',path=['scene'],value=data['scene'])]))
        try:
            prepared,candidate_work=prepare(candidate)
            budget[0]-=POWERED_LIMITS['construction_steps']-prepared[-1]['template'].budget[0]
            if budget[0]<0:fail('$','shared compiler expression budget')
        except ValueError as error:
            if plan and any(token in str(error) for token in ('$.plan.max_work','payload <=240000 bytes')):break
            raise
        plan=candidate;work=candidate_work;compiled.append(dict(case=c,configuration_sha256=result['configuration_sha256'],receipts=result['receipts']))
    output=dict(engine=ENGINE,milestone=MILESTONE,configuration=deepcopy(payload),total_cases=len(cases),offset=start,
        next_offset=start+len(compiled) if start+len(compiled)<len(cases) else None,plan=plan,receipts=compiled,
        planned_encounters=len(compiled)*payload['trials'],conservative_work=work,
        compiler_expression_steps=LIMITS['expression_steps']-budget[0],unsupported=list(BOUNDARIES))
    if len(canonical(output).encode())>LIMITS['result_bytes']:fail('$','bounded page; reduce page_size')
    return output
