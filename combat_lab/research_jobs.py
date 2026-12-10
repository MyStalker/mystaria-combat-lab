"""Research job planning, bounded sweeps, paired tournaments and universal ladders."""
from copy import deepcopy
from hashlib import sha256
from itertools import combinations,product
import json
import random
import time
from math import sqrt
from . import VERSION
from .engine import canonical
from .expressions import fail,Evaluator,validate as validate_expression
from .research_rules import validate_ruleset,shape,number,text
from .research_builds import ARCHETYPES,construct,standard_build,validate_build
from .research_combat import encounter

TYPE='research_job_v1'
MAX_ENCOUNTERS=2000000


def digest(value):return sha256(canonical(value).encode()).hexdigest()


def patch(value,changes):
    result=deepcopy(value)
    if not isinstance(changes,list) or len(changes)>128:fail('$.changes','<=128 set/remove operations')
    for i,c in enumerate(changes):
        shape(c,('path','value','op'),('path','op'),f'$.changes[{i}]')
        if c['op'] not in ('set','remove') or c['op']=='set' and 'value' not in c:fail('$.changes','set/value or remove')
        path=c['path']
        if not isinstance(path,list) or not 1<=len(path)<=32 or any(type(k) not in (str,int) for k in path):fail('$.changes.path','1..32 object keys/array indices')
        dest=result
        try:
            for k in path[:-1]:dest=dest[k]
            if c['op']=='set':dest[path[-1]]=deepcopy(c['value'])
            else:del dest[path[-1]]
        except (KeyError,IndexError,TypeError):fail('$.changes.path','existing parent path')
    return result


def expand_plan(plan):
    shape(plan,('kind','ruleset','variants','sweep','levels','builds','trials','seed','validation_seed','max_rounds','mirror',
        'max_encounters','max_work','optimization','objectives','aggregate_levels','trace_trials'),
        ('kind','ruleset','levels','trials','seed','max_rounds','max_encounters'),'$.plan')
    if plan['kind'] not in ('duel','tournament','sweep','optimize','balance'):fail('$.plan.kind','duel/tournament/sweep/optimize/balance')
    validate_ruleset(plan['ruleset'])
    for k,lo,hi in (('trials',2,100000),('seed',0,2**32-1),('max_rounds',1,1000),('max_encounters',1,MAX_ENCOUNTERS)):
        number(plan[k],lo,hi,'$.plan.'+k,True)
    if plan['trials']%2:fail('$.plan.trials','even number for paired-seat sampling')
    levels=plan['levels']
    if not isinstance(levels,list) or not 1<=len(levels)<=16 or len(set(levels))!=len(levels):fail('$.plan.levels','1..16 distinct levels')
    for l in levels:number(l,1,100,'$.plan.levels',True)
    if type(plan.get('mirror',False)) is not bool or type(plan.get('aggregate_levels',False)) is not bool:fail('$.plan','Boolean mirror/aggregate_levels')
    number(plan.get('trace_trials',0),0,2,'$.plan.trace_trials',True)
    variants=[dict(label='baseline',ruleset=deepcopy(plan['ruleset']))]
    if not isinstance(plan.get('variants',[]),list) or len(plan.get('variants',[]))>31:fail('$.plan.variants','<=31 variants plus baseline')
    for v in plan.get('variants',[]):
        shape(v,('label','changes'),('label','changes'),'$.plan.variants');text(v['label'],'$.plan.variants.label')
        candidate=patch(plan['ruleset'],v['changes']);validate_ruleset(candidate);variants.append(dict(label=v['label'],ruleset=candidate))
    if plan.get('sweep'):
        knobs=plan['sweep']
        if not isinstance(knobs,list) or not 1<=len(knobs)<=8:fail('$.plan.sweep','1..8 parameter dimensions')
        for knob in knobs:
            shape(knob,('path','values'),('path','values'),'$.plan.sweep')
            if not isinstance(knob['values'],list) or not 1<=len(knob['values'])<=16:fail('$.plan.sweep.values','1..16 values')
        if __import__('math').prod(len(k['values']) for k in knobs)>31:fail('$.plan.sweep','<=31 combinations')
        for indices in product(*[range(len(k['values'])) for k in knobs]):
            candidate=patch(plan['ruleset'],[dict(op='set',path=k['path'],value=k['values'][i]) for k,i in zip(knobs,indices)])
            validate_ruleset(candidate);variants.append(dict(label='sweep-'+str(len(variants)),ruleset=candidate))
    if len(variants)>32 or len(set(v['label'] for v in variants))!=len(variants):fail('$.plan.variants','<=32 distinct labels including baseline')
    builds=plan.get('builds',[standard_build(a) for a in ARCHETYPES])
    if not isinstance(builds,list) or not (1 if plan.get('optimization',{}).get('allow_single_opponent') else 2)<=len(builds)<=16 or len({b.get('name') for b in builds})!=len(builds):fail('$.plan.builds','2..16 distinct named builds')
    if plan['kind']=='duel' and len(builds)!=2:fail('$.plan.builds','exactly two for duel')
    for b in builds:validate_build(b,plan['ruleset'])
    optimization=plan.get('optimization')
    if plan['kind']=='optimize' and not optimization:fail('$.plan.optimization','optimization settings')
    candidates=[]
    if optimization:
        shape(optimization,('base','candidates','sample','max_candidates','allow_single_opponent'),('base','max_candidates'),'$.plan.optimization')
        if type(optimization.get('allow_single_opponent',False)) is not bool:fail('$.optimization.allow_single_opponent','Boolean')
        number(optimization['max_candidates'],1,32,'$.plan.optimization.max_candidates',True)
        validate_build(optimization['base'],plan['ruleset'])
        candidates=[optimization['base'],*optimization.get('candidates',[])]
        if optimization.get('sample'):
            knobs=optimization['sample']
            if not isinstance(knobs,list) or not 1<=len(knobs)<=8:fail('$.plan.optimization.sample','1..8 dimensions')
            rng=random.Random(plan['seed'])
            for knob in knobs:
                shape(knob,('path','values'),('path','values'),'$.plan.optimization.sample')
                if not isinstance(knob['values'],list) or not 1<=len(knob['values'])<=32:fail('$.sample.values','1..32 values')
            for _ in range(optimization['max_candidates']-len(candidates)):
                c=patch(optimization['base'],[dict(op='set',path=k['path'],value=rng.choice(k['values'])) for k in knobs]);candidates.append(c)
        candidates=candidates[:optimization['max_candidates']]
        for i,b in enumerate(candidates):
            b=deepcopy(b);b.update(name='candidate-'+str(i),classification='optimized' if b['classification']=='representative' else b['classification']);validate_build(b,plan['ruleset']);candidates[i]=b
        number(plan.get('validation_seed',plan['seed']^0xA5A5A5A5),0,2**32-1,'$.plan.validation_seed',True)
        if plan.get('validation_seed',plan['seed']^0xA5A5A5A5)==plan['seed']:fail('$.plan.validation_seed','independent validation seed')
    objectives=plan.get('objectives',[])
    if not isinstance(objectives,list) or len(objectives)>32:fail('$.plan.objectives','<=32 weighted objectives')
    for o in objectives:
        shape(o,('metric','archetype','min','max','target','weight','expression'),('metric','weight'),'$.plan.objectives')
        if o['metric'] not in ('win_rate','duration','timeout_rate','survivability','damage_output','resource_efficiency','equipment_efficiency','robustness','identity','expression'):fail('$.plan.objectives.metric','documented research metric')
        if o['metric']=='expression':
            if 'expression' not in o:fail('$.objectives.expression','metric expression')
            validate_expression(o['expression'],{'metric.'+k for k in ('win_rate','duration','timeout_rate','survivability','damage_output','resource_efficiency','equipment_efficiency','robustness','identity')},'$.objectives.expression')
        for k in ('min','max','target','weight'):
            if k in o:number(o[k],0,1e9,'$.plan.objectives.'+k)
    if len(variants)*len(levels)*(len(builds)+len(candidates))>512:fail('$.plan','<=512 constructed fighters per job')
    tasks=[];receipts={}
    for v in variants:
        rr=v['ruleset'];rid=digest(rr)
        for l in levels:
            fighters=[construct(b,l,rr) for b in builds]
            for f in fighters:receipts[(v['label'],l,f['name'])]=f
            if optimization:
                for cand in candidates:
                    f=construct(cand,l,rr);receipts[(v['label'],l,f['name'])]=f
                    for phase,seed in (('train',plan['seed']),('validation',plan.get('validation_seed',plan['seed']^0xA5A5A5A5))):
                        for opponent in fighters:tasks.append(dict(variant=v['label'],ruleset_id=rid,level=l,names=[f['name'],opponent['name']],phase=phase,seed=seed))
            else:
                pairs=list(combinations(range(len(fighters)),2))
                if plan.get('mirror'):pairs.extend((i,i) for i in range(len(fighters)))
                for a,b in pairs:tasks.append(dict(variant=v['label'],ruleset_id=rid,level=l,names=[fighters[a]['name'],fighters[b]['name']],phase='study',seed=plan['seed']))
    total=len(tasks)*plan['trials']
    if total>min(plan['max_encounters'],MAX_ENCOUNTERS):fail('$.plan.max_encounters',f'>=planned {total} encounters within {MAX_ENCOUNTERS}')
    work=total*plan['max_rounds']*2*8
    number(plan.get('max_work',100000000),1,1000000000,'$.plan.max_work',True)
    if work>plan.get('max_work',100000000):fail('$.plan.max_work',f'>=worst-case {work} bounded action slots')
    return variants,tasks,receipts,total


def empty_aggregate():return dict(completed=0,wins=[0,0],draws=0,timeouts=0,rounds=0,metrics=[dict(damage=0,attempts=0,hits=0,breaks=0,mp_spent=0) for _ in range(2)],clusters=[[],[]],pending=None,traces=[])


def add(a,result,trial):
    a['completed']+=1;a['rounds']+=result['rounds']
    if result['winner'] is not None:a['wins'][result['winner']]+=1
    else:a['draws']+=1
    a['timeouts']+=int(result['reason']=='timeout')
    for i in (0,1):
        for k,v in result['metrics'][i].items():a['metrics'][i][k]+=v
    scores=[int(result['winner']==i) for i in (0,1)]
    if trial%2==0:a['pending']=scores
    else:
        for i in (0,1):a['clusters'][i].append((a['pending'][i]+scores[i])/2)
        a['pending']=None
    if result['trace']:a['traces'].append(result['trace'])


def uncertainty(values):
    n=len(values)
    if not n:return None
    mean=sum(values)/n
    if mean in (0,1):
        bound=1-.025**(1/n)
        return [0,bound] if mean==0 else [1-bound,1]
    error=1.95996398454*sqrt(sum((x-mean)**2 for x in values)/(n*(n-1))) if n>1 else 1
    return [max(0,mean-error),min(1,mean+error)]


def ladders(rows,receipts,aggregate_levels=False,include_mirrors=False):
    groups={};checks=[]
    for row in rows:
        t=row['task'];a=row['aggregate'];n=a['completed']
        if sum(a['wins'])+a['draws']!=n:fail('$.results','wins+draws=trials')
        checks.append(dict(task=t,totals_valid=True,complementary_win_sum=(sum(a['wins'])+a['draws'])/n))
        mirror=t['names'][0]==t['names'][1]
        if mirror and not include_mirrors:continue
        for i,name in enumerate(t['names'][:1] if mirror else t['names']):
            key=(t['variant'],t['level'],t['phase']);g=groups.setdefault(key,{})
            f=receipts[(t['variant'],t['level'],name)]
            b=g.setdefault(name,dict(name=name,archetype=f['archetype'],opponents=[],sample_size=0,draws=0,timeouts=0,rounds=0,clusters=[],damage=0,attempts=0))
            samples=[(x+y)/2 for x,y in zip(*a['clusters'])] if mirror else a['clusters'][i]
            rate=sum(a['wins'])/(2*n) if mirror else a['wins'][i]/n
            b['opponents'].append(dict(name=t['names'][1-i],win_rate=rate,ci95=uncertainty(samples)))
            b['sample_size']+=n;b['draws']+=a['draws'];b['timeouts']+=a['timeouts'];b['rounds']+=a['rounds']
            b['damage']+=a['metrics'][i]['damage'];b['attempts']+=a['metrics'][i]['attempts'];b['clusters'].append(samples)
    result=[]
    for (variant,level,phase),g in groups.items():
        items=[]
        for b in g.values():
            b['universal_win_rate']=sum(o['win_rate'] for o in b['opponents'])/len(b['opponents'])
            # Matchups share seed addresses: average each paired seed across opponents first.
            clusters=[sum(c[i] for c in b['clusters'])/len(b['clusters']) for i in range(len(b['clusters'][0]))]
            b['ci95']=uncertainty(clusters);b.pop('clusters');b['average_rounds']=b.pop('rounds')/b['sample_size']
            b['damage_per_attempt']=b.pop('damage')/max(1,b.pop('attempts'))
            b['important_counters']=sorted(b['opponents'],key=lambda o:abs(o['win_rate']-.5),reverse=True)[:3]
            b['delta_pp']=None
            items.append(b)
        group_rows=[x for x in rows if (x['task']['variant'],x['task']['level'],x['task']['phase'])==(variant,level,phase) and x['task']['names'][0]!=x['task']['names'][1]]
        complete=all(len([o for o in b['opponents'] if o['name']!=b['name']])==len(items)-1 for b in items)
        if complete and not include_mirrors:
            decisive=sum(sum(x['aggregate']['wins']) for x in group_rows)/sum(x['aggregate']['completed'] for x in group_rows)
            if abs(sum(b['universal_win_rate'] for b in items)-len(items)*decisive/2)>1e-9:fail('$.ladder','overall tournament totals consistent')
        result.append(dict(variant=variant,level=level,phase=phase,complete_round_robin=complete,ladder=sorted(items,key=lambda b:(-b['universal_win_rate'],b['name'])),
            uncertainty='95% descriptive interval on paired-seed means averaged across opponents; shared seeds preserved'))
    for g in result:
        baseline=next((x for x in result if x['variant']=='baseline' and x['level']==g['level'] and x['phase']==g['phase']),None)
        if baseline:
            rates={b['name']:b['universal_win_rate'] for b in baseline['ladder']}
            for b in g['ladder']:
                if b['name'] in rates:b['delta_pp']=100*(b['universal_win_rate']-rates[b['name']])
    if aggregate_levels:
        for variant,phase in sorted({(g['variant'],g['phase']) for g in result}):
            per=[g for g in result if g['variant']==variant and g['phase']==phase];items=[]
            for name in per[0]['ladder']:
                values=[next(b for b in g['ladder'] if b['name']==name['name']) for g in per]
                items.append(dict(name=name['name'],universal_win_rate=sum(b['universal_win_rate'] for b in values)/len(values),
                    delta_pp=sum(b['delta_pp'] for b in values)/len(values) if all(b['delta_pp'] is not None for b in values) else None,
                    sample_size=sum(b['sample_size'] for b in values),ci95=None))
            result.append(dict(variant=variant,level='aggregate',levels=[g['level'] for g in per],phase=phase,ladder=items,weighting='equal selected levels; no pooled CI asserted'))
    return result,checks


def score_objectives(groups,objectives,receipts):
    results=[]
    for g in groups:
        if g['level']=='aggregate':continue
        penalties=[]
        for o in objectives:
            builds=[b for b in g['ladder'] if 'archetype' not in o or b['archetype']==o['archetype'] or b['name']==o['archetype']]
            if not builds:fail('$.objectives.archetype','included archetype/name')
            values=[]
            for b in builds:
                f=receipts[(g['variant'],g['level'],b['name'])];stats=f['stats'];ledger=f['receipt']
                vals=dict(win_rate=b['universal_win_rate'],duration=b['average_rounds'],timeout_rate=b['timeouts']/b['sample_size'],
                    survivability=stats['max_hp']+stats['max_reserve'],damage_output=b['damage_per_attempt'],
                    resource_efficiency=b['universal_win_rate']/max(1,ledger['tp_spent']),equipment_efficiency=b['universal_win_rate']/max(1,ledger['equipment_cost']),
                    robustness=min(x['win_rate'] for x in b['opponents']),identity=ledger['tp_costs'].get({'damage':'physical_damage','health':'hp'}.get(b['archetype'],b['archetype']),0)/max(1,ledger['tp_spent']))
                values.append(Evaluator({'metric.'+k:v for k,v in vals.items()}).evaluate(o['expression']) if o['metric']=='expression' else vals[o['metric']])
            value=sum(values)/len(values)
            penalty=max(0,o.get('min',value)-value)+max(0,value-o.get('max',value))
            if 'target' in o:penalty+=abs(value-o['target'])
            if not any(k in o for k in ('min','max','target')):penalty=-value
            penalties.append(dict(objective=o,value=value,weighted_penalty=penalty*o['weight']))
        results.append(dict(variant=g['variant'],level=g['level'],phase=g['phase'],score=-sum(p['weighted_penalty'] for p in penalties),tradeoffs=penalties))
    return results


def simulate(spec,checkpoint,load=None,save=None):
    plan=spec['plan'];variants,tasks,receipts,total=expand_plan(plan)
    rules={v['label']:v['ruleset'] for v in variants};rows=[];completed=0
    from . import parallel
    # Matchups are independent; 64-trial chunks (a multiple of the 16-trial checkpoint) keep IPC small.
    scheduler=parallel.Scheduler(parallel._research,(plan,),range(len(tasks)),plan['trials'],64)
    last=[time.monotonic()]
    def pulse():
        if time.monotonic()-last[0]>=.1:
            last[0]=time.monotonic();return checkpoint(completed)
        return True
    for index,t in enumerate(tasks):
        a=load(index) if load else None
        a=a or empty_aggregate();completed+=a['completed']
        fighters=[receipts[(t['variant'],t['level'],n)] for n in t['names']]
        local=lambda trial:encounter(fighters,rules[t['variant']],t['seed'],trial,plan['max_rounds'],trial<plan.get('trace_trials',0),pulse)
        # Ordered results; identical to sequential execution (combat_lab/parallel.py).
        for trial,r in scheduler.run(index,a['completed'],local,pulse):
            if r is None:return None
            add(a,r,trial);completed+=1
            if (trial+1)%16==0 or trial+1==plan['trials']:
                if save:save(index,a)
                if not checkpoint(completed):return None
        rows.append(dict(task=t,aggregate=a))
    groups,checks=ladders(rows,receipts,plan.get('aggregate_levels',False),plan.get('mirror',False))
    scores=score_objectives(groups,plan.get('objectives',[]),receipts)
    recommendations=[]
    if plan['kind']=='balance' and scores:
        for label in rules:
            selected=[s for s in scores if s['variant']==label]
            recommendations.append(dict(variant=label,score=sum(s['score'] for s in selected)/len(selected),by_level=selected,status='proposal only; never applied automatically'))
        recommendations.sort(key=lambda x:(-x['score'],x['variant']))
    selection=None
    if plan.get('optimization'):
        ranking=[]
        for name in sorted({key[2] for key in receipts if key[2].startswith('candidate-')}):
            metrics={phase:[next(b for b in g['ladder'] if b['name']==name)['universal_win_rate'] for g in groups if g['level']!='aggregate' and g['phase']==phase] for phase in ('train','validation')}
            candidate_groups=[dict(g,ladder=[next(b for b in g['ladder'] if b['name']==name)]) for g in groups if g['level']!='aggregate']
            objectives=plan.get('objectives') or [dict(metric='win_rate',weight=1)]
            candidate_scores=score_objectives(candidate_groups,objectives,receipts)
            phase_scores={phase:[s['score'] for s in candidate_scores if s['phase']==phase] for phase in ('train','validation')}
            ranking.append(dict(name=name,train_win_rate=sum(metrics['train'])/len(metrics['train']),validation_win_rate=sum(metrics['validation'])/len(metrics['validation']),
                train_score=sum(phase_scores['train'])/len(phase_scores['train']),validation_score=sum(phase_scores['validation'])/len(phase_scores['validation'])))
        ranking.sort(key=lambda x:(-x['train_score'],x['name']))
        selection=dict(selected_using='training seed only; validation seed never used for selection',selected=ranking[0],ranking=ranking,
            search='bounded deterministic candidates/seeded parameter sampling; no global optimality guarantee')
    data=dict(ruleset='research-1',output_schema=4,plan=plan,ruleset_snapshots={digest(v['ruleset']):v['ruleset'] for v in variants},
        ladders=groups,recommendations=recommendations,consistency_checks=checks,matchups=rows,objective_scores=scores,optimization=selection,
        builds=[dict(f,variant=v) for (v,l,_),f in receipts.items()],completed_encounters=completed,
        limits=dict(max_encounters=plan['max_encounters'],max_rounds=plan['max_rounds'],batch_size=16),
        limitations=['stationary pair combat; movement/action resources have no spatial pathfinding',
            'existing wound/magic/spatial engines remain independent; no automatic conversions',
            'research fixtures are experimental; no catalogue economics or final canonical balance',
            'optimizer is bounded search; larger infrastructure changes still require an upgrade'])
    from .training_batch import source_provenance
    return dict(**data,simulation_sha256=digest(data),provenance=dict(engine_version=VERSION,configuration_version=1,**source_provenance(),
        expression_language='expressions-1',seed=plan['seed'],sampler='sha256 paired semantic events',status='experimental'))
