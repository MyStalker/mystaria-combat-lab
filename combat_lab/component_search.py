"""Compile finite typed choices, account real inventory and qualify every candidate."""
from copy import deepcopy
from fractions import Fraction
from itertools import product
from math import prod
from .engine import canonical
from .expressions import fail
from .engineering import named
from .machine_construction import part_profile
from .spatial_schema import check
from .powered_jobs import digest,node_count
from .encounters import validate_scenario,UNSUPPORTED as ENCOUNTER_GAPS
from .component_search_schema import ENGINE,MILESTONE,LIMITS,PLAN

F=lambda x:Fraction(str(x))
UNSUPPORTED=[x for x in ENCOUNTER_GAPS if not x.startswith('Candidate cases')]+[
    'Finite exhaustive search over explicitly declared typed choices only; no global optimum, automatic recipe discovery, currency conversion or complete manufacture/medical certificate.',
    'Only catalogue machine-part replacements, existing Codex designs/fill and character allocations/ranks vary. Enemy builds, strategies, policies, grants, prices and combat formulas stay fixed.',
    'Initial fuel is budgeted actual stock. No free refill, full-pool assumption, recovery, hidden support inventory or validation-driven reselection.',
    'Selection freezes after training trials; all holdout results are descriptive independent-seed evidence, not proof of generalization or canonical balance.'
]


def kernel(data):return data['scene']['shared']['body']['kernel']


def member(items,identifier,key='id'):
    rows=[x for x in items if x[key]==identifier]
    if len(rows)!=1:fail('$.dimensions','one actual referenced '+key+': '+str(identifier))
    return rows[0]


def target_key(d):
    return ('character',d['actor']) if d['kind']=='character_training' else ('component',d['component'])


def validate_dimensions(plan,base):
    dims=plan['dimensions'];keys=[target_key(d) for d in dims]
    if len(set(keys))!=len(keys) or len({d['label'] for d in dims})!=len(dims):fail('$.dimensions','distinct physical targets and labels; no overlapping writes')
    party={e for e,x in base.entities.items() if x['team']==plan['base']['teams'][0]}
    if any(m['operator'] not in party for mid,m in base.machines.items() if mid in party):
        fail('$.party','actual optimized-party machine operators belong to the budgeted party')
    for d in dims:
        if len({v['label'] for v in d['values']})!=len(d['values']):fail('$.dimensions.values','unique choice labels')
        if d['kind']=='character_training':
            if d['actor'] not in party or d['actor'] not in base.characters:fail('$.dimensions.actor','actual party character only')
        else:
            mid=d['machine'];cid=d['component']
            if mid not in party or mid not in base.machines or base.owners.get(cid)!=mid:fail('$.dimensions','actual party-owned machine component')
            part=member(base.machines[mid]['recipe']['components'],cid)
            if d['kind']=='machine_part':
                if base.components[cid]['classification'] in ('codex','hex_cell','consumable'):fail('$.dimensions','reservoir ratings/stock require their actual frozen supply contract')
                for v in d['values']:
                    if v['part']['id']!=cid or v['part']['family']!=part['family']:fail('$.dimensions.values','preserve physical identity and catalogue family')
            elif not any(c['component']==cid for c in base.machines[mid]['codexes']):fail('$.dimensions','actual bound Codex')
    return party


def compile_choice(data,dimensions,values):
    data=deepcopy(data);k=kernel(data);eng=k['engineering']
    for d,v in zip(dimensions,values):
        if d['kind']=='character_training':
            c=next(c for c in k['characters'] if c['build']['id']==d['actor'])
            c['build']['allocated']=deepcopy(v['allocated']);c['build']['ranks']=deepcopy(v['ranks'])
            continue
        mid=d['machine'];cid=d['component'];m=member(k['machines'],mid);c=member(eng['components'],cid)
        old=member(m['recipe']['components'],cid)
        if d['kind']=='machine_part':
            p=deepcopy(v['part']);q=p['quality']
            if q>m['recipe']['fabrication_rank'] and not (q==6 and m['recipe']['fabrication_rank']==5 and m['recipe']['mastercraft']=={'orbcraft':5,'anvilcant':5}):
                fail('$.qualification','actual Fabrication/Mastercraft ceiling')
            profile=part_profile(p);old.clear();old.update(p)
            c.update(material=p['material'],quality=q,size=p['size'],finished_weight=profile['weight'],
                stock_consumed=v['stock_consumed'],abstract_cost=p['abstract_cost'],provenance=deepcopy(v['provenance']))
            ratings={r['name']:r['value'] for r in c['ratings']}
            ratings.update({key:profile[key] for key in ('sustained','burst','mp')})
            c['ratings']=[dict(name=key,value=value) for key,value in ratings.items()]
            for w in k['weapons']:
                if w['component']==cid:w['mp']=profile['mp']
            if cid==m['orb']:m['recipe']['control']['computation_quality']=q
        else:
            b=next(b for b in m['codexes'] if b['component']==cid);b['design']=v['design']
            pool=member(eng['pools'],cid);q=c['quality']
            factors=dict(standard=(1,1,1),reservoir=(2,.5,.75),pulse=(.75,3,.75),rapid_cycle=(.75,1,3))[b['design']]
            # Same sourced Codex contract checked again by frozen bind_codex.
            from .machine_combat import Session
            size=Session.size_factor(c['size'])
            rates=((15,30,45,60,75,90,105)[q]*size*factors[0]*(1.5 if b['colored'] else 1),
                (6,12,18,24,30,36,42)[q]*size*factors[1]*(.9 if b['chamber'] else 1),
                (7.5,15,22.5,30,37.5,45,52.5)[q]*size*factors[2])
            ratings={r['name']:r['value'] for r in c['ratings']}
            for key,rate in zip(('capacity','discharge','recharge'),rates):pool[key]=rate;ratings[key]=rate
            c['ratings']=[dict(name=key,value=value) for key,value in ratings.items()]
            total=sum(F(x['amount']) for x in pool['contents']);amount=F(pool['capacity'])*F(v['fill'])
            if amount and not total:fail('$.fuel','positive fill requires actual declared color proportions')
            for content in pool['contents']:content['amount']=float(amount*F(content['amount'])/total) if total else 0
    return data


def account(s,party,budget):
    ids={cid for cid,owner in s.owners.items() if owner in party};parts=[s.components[c] for c in sorted(ids)]
    pools=[p for p in s.pools.values() if p['owner'] in party]
    totals={key:sum(F(p[key]) for p in parts) for key in ('abstract_cost','stock_consumed')}
    totals['finished_weight']=sum(F(p['finished_weight']) for p in parts)
    totals.update(initial_mp=sum(F(c['amount']) for p in pools if p['unit']=='MP' for c in p['contents']),
        mp_capacity=sum(F(p['capacity']) for p in pools if p['unit']=='MP'),
        hex_capacity=sum(F(p['capacity']) for p in pools if p['unit']=='Hex'),
        consumables=sum(F(c['amount']) for p in pools if p['unit']=='count' for c in p['contents']))
    for key,value in totals.items():
        if value>F(budget[key]):fail('$.budget.'+key,'actual unique party inventory exceeds declared limit')
    if any(p['quality']>budget['max_quality'] for p in parts):fail('$.budget.max_quality','actual component Quality ceiling')
    limits=named([dict(x,id=x['actor']) for x in budget['characters']],'$.budget.characters')
    chars={e for e in party if e in s.characters}
    if set(limits)!=chars:fail('$.budget.characters','one explicit cap for every actual party character')
    receipts={}
    for actor in sorted(chars):
        r=s.characters[actor]['receipt'];values=dict(attribute_points=r['attribute_spent'],sp=r['spent_sp'],tp=r['spent_tp'])
        if any(F(v)>F(limits[actor][key]) for key,v in values.items()):fail('$.budget.characters.'+actor,'actual attribute/SP/TP spending within fixed caps')
        receipts[actor]=dict(spending=values,earned=dict(sp=r['earned_sp'],tp=r['earned_tp']),training_costs=deepcopy(r['training_costs']))
    if any(not r['limiter_allows'] for mid,r in s.receipts.items() if mid in party):fail('$.qualification','actual static Load within sourced Structure; no free safety override')
    return dict(totals={k:float(v) for k,v in totals.items()},exact_totals={k:str(v) for k,v in totals.items()},component_ids=sorted(ids),characters=receipts,
        cost_unit=budget['cost_unit'],canonical_legality_certified=False)


def work_per_trial(data):
    k=kernel(data)
    return (2+len(k['engineering']['entities'])+len(data['utilities'])+2*len(k['machines']))*(512+8*node_count(data['scene']))


def prepare(plan):
    if len(canonical(plan).encode())>LIMITS['payload_bytes']:fail('$','bounded component search request')
    check(plan,PLAN,'$')
    if plan['train_trials']%2 or plan['validation_trials']%2:fail('$.trials','even paired training and validation trials')
    if plan['train_seed']==plan['validation_seed']:fail('$.validation_seed','independent seed, never used for selection')
    expansions=prod(len(d['values']) for d in plan['dimensions'])
    if expansions>plan['max_expansions']:fail('$.max_expansions','complete finite Cartesian search fits declared bound; no silent truncation')
    construction=[LIMITS['construction_steps']];base=validate_scenario(plan['base'],construction)
    party=validate_dimensions(plan,base);baseline_account=account(base,party,plan['budget'])
    def row(data,s,accounting,identifier,choices):
        receipts=s.receipts_report();receipts.update(search_accounting=accounting,unsupported=list(UNSUPPORTED))
        return dict(id=identifier,configuration_sha256=digest(data),data=data,template=s,receipts=receipts,choices=choices,accounting=accounting)
    rows=[row(plan['base'],base,baseline_account,'baseline',[])];seen={digest(plan['base']):rows[0]};rejected=[];aliases=[]
    for values in product(*(d['values'] for d in plan['dimensions'])):
        choices=[dict(dimension=d['label'],value=v['label']) for d,v in zip(plan['dimensions'],values)]
        try:
            data=compile_choice(plan['base'],plan['dimensions'],values);h=digest(data)
            duplicate=seen.get(h) or next((r for r in rows if data==r['data']),None)
            if duplicate is not None:seen[h]=duplicate;aliases.append(dict(choices=choices,candidate_id=duplicate['id']));continue
            s=validate_scenario(data,construction);a=account(s,party,plan['budget'])
        except ValueError as error:
            if construction[0]<0:raise
            rejected.append(dict(choices=choices,reason=str(error)[:256]));continue
        if len(rows)>=plan['max_candidates']:fail('$.max_candidates','complete valid unique candidates fit bound; no silent truncation')
        r=row(data,s,a,'c_'+h[:24],choices);seen[h]=r;rows.append(r)
    rows[1:]=sorted(rows[1:],key=lambda r:r['id'])
    trials=plan['train_trials']+plan['validation_trials']
    worst=sum(trials*len(r['data']['phases']) for r in rows)
    work=sum(trials*plan['max_rounds']*work_per_trial(r['data']) for r in rows)
    if worst>LIMITS['encounters']:fail('$.plan','<=4000 worst-case encounters including holdouts')
    if work>plan['max_work']:fail('$.max_work','all training and holdout work fits declared bound')
    size=len(canonical(plan).encode())+65536
    for r in rows:
        snapshot=len(canonical(r['template'].snapshot()).encode())+plan['max_rounds']*len(r['template'].entities)*256+32768
        size+=len(canonical(r['receipts']).encode())+131072+trials*128+plan['trace_trials']*(LIMITS['trace_bytes']+snapshot)
    if size>LIMITS['result_bytes']:fail('$.plan','bounded receipts, paired aggregates, traces and final snapshots')
    return dict(rows=rows,rejected=rejected,aliases=aliases,raw_expansions=expansions,
        conservative_work=work,worst_case_encounters=worst,planned_sequences=len(rows)*trials,
        construction_steps=LIMITS['construction_steps']-construction[0],party=sorted(party))


def select(training,rows):
    """Accept only training aggregates; holdout state cannot enter this function."""
    ranked=sorted(rows,key=lambda r:(-Fraction(training[r['id']]['wins'][0],training[r['id']]['completed']),
        Fraction(r['accounting']['exact_totals']['abstract_cost']),Fraction(r['accounting']['exact_totals']['finished_weight']),r['id']))
    return dict(selected=ranked[0]['id'],ranking=[r['id'] for r in ranked],
        selected_using='training party win rate only; declared cost, Weight and stable ID break ties',
        holdout_used_for_selection=False,global_optimum_claimed=False,
        exhaustive_over_declared_choices=True)
