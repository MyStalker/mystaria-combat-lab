"""Bounded paired stationary studies on the existing single protected worker."""
from copy import deepcopy
from hashlib import sha256
from math import ceil
import json
import time

from . import VERSION,store
from .engine import canonical
from .expressions import fail
from .powered_schema import ENGINE,MILESTONE,TYPE,LIMITS,PLAN
from .powered_combat import Session,bounded,UNSUPPORTED
from .research_jobs import patch,uncertainty
from .duel_random import EventRolls,SAMPLER


def digest(value):return sha256(canonical(value).encode()).hexdigest()


def node_count(x):
    if isinstance(x,dict):return 1+sum(node_count(v) for v in x.values())
    if isinstance(x,list):return 1+sum(node_count(v) for v in x)
    return 1


def prepare(plan):
    bounded(plan,PLAN)
    if plan['trials']%2:fail('$.plan.trials','even paired-seat trials')
    if len({c['label'] for c in plan['cases']})!=len(plan['cases']):fail('$.plan.cases','unique labels')
    if plan['trials']*len(plan['cases'])>LIMITS['encounters']:fail('$.plan','<=20000 total encounters')
    budget=[LIMITS['construction_steps']];prepared=[];work=0;receipt_size=0
    for case in plan['cases']:
        data=patch(plan['base'],case['changes'])
        # Patches cannot change the shape of the admitted configuration.
        from .powered_schema import BASE
        from .spatial_schema import check
        check(data,BASE,'$.plan.cases.'+case['label'])
        s=Session(data['scene'],budget)
        ids=data['combatants'];strategies=data['strategies']
        if len(set(ids))!=2 or set(ids)!=set(s.characters) or {st['actor'] for st in strategies}!=set(ids):
            fail('$.plan.base','exactly two stationary duelists, each with one declared strategy; groups come in M5')
        for st in strategies:
            if st['weapon'] not in s.weapons or s.weapons[st['weapon']]['actor']!=st['actor']:
                fail('$.plan.strategies','actual owned weapon')
        # Conservative AST work count includes every branch, effect and event overhead.
        event_work=256+sum(node_count(s.weapons[st['weapon']][key]) for st in strategies
                           for key in ('tariff','operating_requirements','accuracy_bonus','ap','raw','damage','after_hit'))
        event_work+=node_count(data['scene']['engineering']['components'])+node_count(data['scene']['engineering']['pools'])
        event_work+=16*sum(len(f['profiles']) for f in s.characters.values())
        work+=plan['trials']*plan['max_rounds']*2*event_work
        receipts=s.receipts();receipt_size+=len(canonical(receipts).encode())
        prepared.append(dict(label=case['label'],data=data,template=s,receipts=receipts))
    if work>plan['max_work'] or work>LIMITS['work']:
        fail('$.plan.max_work',f'worst-case work {work} within declared/global bound; split cases/trials')
    worst_result=receipt_size+len(canonical(plan).encode())+len(prepared)*(plan['trace_trials']*LIMITS['trace_bytes']+plan['trials']*48+32768)
    if worst_result>LIMITS['result_bytes']:fail('$.plan','bounded receipts/traces/aggregates; split study')
    return prepared,work


def duel(template,data,seed,trial,max_rounds,trace,pulse):
    s=template.fresh();ids=data['combatants'];seats=ids if trial%2==0 else ids[::-1]
    rolls=EventRolls(seed,trial//2)
    scores=[rolls.d20(0,i,5)+s.characters[eid]['stats']['initiative'] for i,eid in enumerate(seats)]
    order=seats if scores[0]>=scores[1] else seats[::-1]
    strategies={st['actor']:st for st in data['strategies']};events=[];trace_bytes=2;truncated=False
    reason='timeout';winner=None;round_number=0
    for round_number in range(1,max_rounds+1):
        if not pulse():return None
        committed=0
        for actor in order:
            target=ids[1] if actor==ids[0] else ids[0]
            event=dict(strategies[actor],kind='attack',id=f'attack_{round_number}_{seats.index(actor)}',
                round=round_number,target=target,roll=rolls.d20(round_number,seats.index(actor),1),
                confirmation=rolls.d20(round_number,seats.index(actor),2))
            result=s.resolve(event);committed+=int(result['committed'])
            if trace:
                size=len(canonical(result).encode())+1
                if len(events)<LIMITS['trace_events'] and trace_bytes+size<=LIMITS['trace_bytes']:
                    events.append(result);trace_bytes+=size
                else:truncated=True
            if not s.alive(target):winner=ids.index(actor);reason='defeat';break
        if winner is not None:break
        if not committed:reason='no_legal_attack';break
    return dict(winner=winner,reason=reason,rounds=round_number,
        metrics=[s.metrics[eid] for eid in ids],state=s.snapshot() if trace else None,
        trace=events,trace_truncated=truncated)


def empty():
    metrics=dict(damage=0,attempts=0,hits=0,breaks=0,mp_spent=0,fuel_failures=0,unpowered_attacks=0)
    return dict(completed=0,wins=[0,0],draws=0,timeouts=0,blocked=0,rounds=0,
        metrics=[dict(metrics),dict(metrics)],clusters=[[],[]],pending=None,traces=[])


def add(a,r,trial):
    a['completed']+=1;a['rounds']+=r['rounds'];a['draws']+=int(r['winner'] is None)
    a['timeouts']+=int(r['reason']=='timeout');a['blocked']+=int(r['reason']=='no_legal_attack')
    if r['winner'] is not None:a['wins'][r['winner']]+=1
    for i in (0,1):
        for key,value in r['metrics'][i].items():a['metrics'][i][key]+=value
    scores=[int(r['winner']==i) for i in (0,1)]
    if trial%2==0:a['pending']=scores
    else:
        if a['pending'] is None:fail('$.checkpoint','intact paired-seat cluster')
        for i in (0,1):a['clusters'][i].append((a['pending'][i]+scores[i])/2)
        a['pending']=None
    if r['trace']:a['traces'].append(dict(trial=trial,events=r['trace'],truncated=r['trace_truncated'],final_state=r['state']))


def simulate(spec,checkpoint,load=None,save=None):
    started=time.monotonic();cpu=time.process_time();plan=spec['plan'];prepared,work=prepare(plan)
    rows=[];completed=0;last=[time.monotonic()]
    def pulse():
        if time.monotonic()-last[0]>=.1:
            last[0]=time.monotonic();return checkpoint(completed)
        return True
    for index,case in enumerate(prepared):
        aggregate=deepcopy(load(index)) if load else None
        aggregate=aggregate or empty()
        count=aggregate['completed']
        if type(count) is not int or not 0<=count<=plan['trials'] or count%16 and count!=plan['trials']:
            fail('$.checkpoint','complete bounded batch under identical plan/source')
        completed+=count
        for trial in range(count,plan['trials']):
            r=duel(case['template'],case['data'],plan['seed'],trial,plan['max_rounds'],trial<plan['trace_trials'],pulse)
            if r is None:return None
            add(aggregate,r,trial);completed+=1
            if (trial+1)%16==0 or trial+1==plan['trials']:
                if save:save(index,aggregate)
                if not checkpoint(completed):return None
        n=aggregate['completed']
        summary=dict(label=case['label'],combatants=case['data']['combatants'],trials=n,
            wins=aggregate['wins'],losses=aggregate['wins'][::-1],draws=aggregate['draws'],timeouts=aggregate['timeouts'],
            blocked=aggregate['blocked'],win_rates=[v/n for v in aggregate['wins']],
            ci95=[uncertainty(c) for c in aggregate['clusters']],average_rounds=aggregate['rounds']/n,
            metric_totals=aggregate['metrics'],totals_valid=sum(aggregate['wins'])+aggregate['draws']==n)
        rows.append(dict(summary=summary,receipts=case['receipts'],aggregate=aggregate))
    from .training_batch import source_provenance
    data=dict(engine=ENGINE,milestone=MILESTONE,output_schema=1,plan=deepcopy(plan),
        configuration_sha256=digest(plan),cases=rows,completed_encounters=completed,
        sampler=SAMPLER,paired_seeds=True,initiative_ties='first declared seat, reversed in paired trial',
        uncertainty='95% descriptive intervals on independent paired-seat win means; draws/timeouts are not wins',
        unsupported=list(UNSUPPORTED),limits=dict(LIMITS))
    result=dict(data,simulation_sha256=digest(data),provenance=dict(engine_version=VERSION,**source_provenance()),
        performance=dict(cpu_seconds=time.process_time()-cpu,elapsed_seconds=time.monotonic()-started,
                         conservative_work=work,construction_steps=LIMITS['construction_steps']-prepared[-1]['template'].budget[0]))
    if len(canonical(result).encode())>LIMITS['result_bytes']:fail('$','bounded stored result')
    return result


def require_worker(db):
    row=db.execute('SELECT engine_version,source_json FROM worker_runtime WHERE id=1').fetchone()
    cap=db.execute('SELECT version FROM worker_capabilities WHERE id=1').fetchone()
    from .training_batch import source_provenance
    if not store.online(db) or row is None or cap is None or cap['version']!='research-1':fail('$.worker','online existing protected Windows research worker')
    source=json.loads(row['source_json'])
    if row['engine_version']!=VERSION or ENGINE not in source.get('extensions',[]) or source.get('engine_source_sha256')!=source_provenance()['engine_source_sha256']:
        fail('$.worker','installed powered-1 extension with identical adapter/worker source; publication is not deployment')


def submit(db,p,command_id):
    from .research_rules import shape
    shape(p,('plan',),('plan',));prepare(p['plan']);require_worker(db)
    counts=db.execute("SELECT count(*),sum(state IN ('queued','running')) FROM jobs").fetchone()
    if counts[0]>=store.MAX_RECORDS or (counts[1] or 0)>=store.MAX_PENDING:fail('$.queue','existing queue/storage headroom')
    if db.execute('SELECT id FROM jobs WHERE id=?',(command_id,)).fetchone():fail('$.experiment_id','unused experiment UUID')
    from .training_batch import source_provenance
    total=p['plan']['trials']*len(p['plan']['cases'])
    spec=dict(experiment_type=TYPE,engine_version=VERSION,engine_source_sha256=source_provenance()['engine_source_sha256'],
              plan=deepcopy(p['plan']),seed=p['plan']['seed'],trials=total)
    db.execute("INSERT INTO jobs (id,spec,state) VALUES (?,?,'queued')",(command_id,canonical(spec)))
    return dict(job_id=command_id,state='queued',planned_encounters=total,planned_batches=ceil(p['plan']['trials']/16)*len(p['plan']['cases']))


def results(output,result,p):
    from .research_rules import number
    view=p.get('view','summary');offset=p.get('offset',0);limit=p.get('limit',1)
    number(offset,0,1000000,'$.offset',True);number(limit,1,4,'$.limit',True)
    base=dict(output,engine=ENGINE,milestone=MILESTONE,simulation_sha256=result['simulation_sha256'],
              provenance=result['provenance'],performance=result['performance'])
    if view=='summary':return dict(base,cases=[c['summary'] for c in result['cases']],unsupported=result['unsupported'])
    if view not in ('cases','receipts','traces'):fail('$.view','summary/cases/receipts/traces; no unbounded full-result transport')
    selected=result['cases'][offset:offset+limit]
    items=[c['summary'] if view=='cases' else c['receipts'] if view=='receipts' else c['aggregate']['traces'] for c in selected]
    response=dict(base,items=items,total=len(result['cases']))
    if len(canonical(response).encode())>1048576:fail('$.limit','smaller page <=1 MiB')
    return response
