"""Bounded, paired technology studies on the existing protected worker only."""
from copy import deepcopy
from math import ceil
import json
import time

from . import VERSION, store
from .engine import canonical
from .expressions import fail
from .spatial_schema import check
from .duel_random import EventRolls, SAMPLER
from .research_jobs import patch, uncertainty
from .powered_jobs import digest, node_count, empty, add
from .technology_combat_schema import ENGINE, TYPE, MILESTONE, LIMITS, PLAN, BASE
from .technology_combat import Session, bounded, UNSUPPORTED


def prepare(plan):
    bounded(plan, PLAN)
    if plan['trials'] % 2:
        fail('$.plan.trials','even paired-seat trials')
    if len({c['label'] for c in plan['cases']}) != len(plan['cases']):
        fail('$.plan.cases','unique labels')
    if len(plan['cases'])*plan['trials'] > LIMITS['encounters']:
        fail('$.plan','<=4000 encounters')
    prepared=[];work=0;size=0;budget=[LIMITS['construction_steps']]
    for case in plan['cases']:
        data=patch(plan['base'],case['changes']);check(data,BASE,'$.case')
        s=Session(data['scene'],budget);ids=data['combatants'];strategies=data['strategies']
        if len(set(ids))!=2 or set(ids)!=set(s.characters) or len({x['actor'] for x in strategies})!=2 or {x['actor'] for x in strategies}!=set(ids):
            fail('$.plan.base','exactly two real combatants with unique strategies; group scheduler not implemented')
        for st in strategies:
            if st['weapon'] not in s.technology or s.kernel.weapons[st['weapon']]['actor']!=st['actor']:
                fail('$.plan.strategies','actual owned weapon')
            if s.technology[st['weapon']]['mode'].startswith('disruptor'):
                fail('$.plan.strategies','Disruptor is scripted until field-selection policies are implemented')
            if st['full_channel_limit']!=s.channel(st['actor']) or st['minimum_one_mp_eligible']:
                fail('$.plan.strategies','actual INT-only channel and qualified minimum flag')
        # Include copying the entire admitted scene, not merely evaluating a few
        # expressions: event transactions copy state before any resource debit.
        event_work=512+8*node_count(data['scene'])
        work+=plan['trials']*plan['max_rounds']*6*event_work
        receipts=s.receipts();size+=len(canonical(receipts).encode())
        prepared.append(dict(label=case['label'],data=data,template=s,receipts=receipts))
    if work>plan['max_work'] or work>LIMITS['work']:
        fail('$.plan.max_work',f'worst-case work {work} within declared/global bound; split study')
    size+=len(canonical(plan).encode())+len(prepared)*(plan['trace_trials']*LIMITS['trace_bytes']+plan['trials']*48+32768)
    if size>LIMITS['result_bytes']:fail('$.plan','bounded stored result')
    return prepared,work


def duel(template,data,seed,trial,max_rounds,trace,pulse):
    s=template.fresh();ids=data['combatants'];seats=ids if trial%2==0 else ids[::-1]
    rolls=EventRolls(seed,trial//2)
    scores=[rolls.d20(0,i,5)+s.characters[eid]['stats']['initiative'] for i,eid in enumerate(seats)]
    order=seats if scores[0]>=scores[1] else seats[::-1]
    strategies={x['actor']:x for x in data['strategies']};events=[];trace_bytes=2;truncated=False
    winner=None;reason='timeout';round_number=0
    def record(r):
        nonlocal trace_bytes,truncated
        if not trace:return
        n=len(canonical(r).encode())+1
        if len(events)<LIMITS['trace_events'] and trace_bytes+n<=LIMITS['trace_bytes']:
            events.append(r);trace_bytes+=n
        else:truncated=True
    for round_number in range(1,max_rounds+1):
        if not pulse():return None
        committed=0;temporarily_disabled=False
        for actor in order:
            if not s.alive(actor):continue
            target=ids[1] if actor==ids[0] else ids[0];seat=seats.index(actor)
            prefix=f'turn_{round_number}_{seat}'
            record(s.resolve(dict(kind='turn_start',id=prefix+'_start',round=round_number,actor=actor)))
            effects=s.statuses[actor].effects(s.basis(actor))
            temporarily_disabled|=effects['stunned']
            r=s.resolve(dict(strategies[actor],kind='attack',id=prefix+'_attack',round=round_number,target=target,
                roll=rolls.d20(round_number,seat,1),confirmation=rolls.d20(round_number,seat,2)))
            record(r);committed+=int(r['committed'])
            record(s.resolve(dict(kind='turn_end',id=prefix+'_end',round=round_number,actor=actor)))
            alive=[s.alive(e) for e in ids]
            if not all(alive):
                winner=alive.index(True) if any(alive) else None;reason='defeat';break
        if reason=='defeat':break
        # A lost Stun turn must expire through the real scheduler. Burning must
        # still tick even if neither side can legally attack this round.
        ongoing=any(st.severity('burning') for st in s.statuses.values())
        if not committed and not temporarily_disabled and not ongoing:
            reason='no_legal_attack';break
    return dict(winner=winner,reason=reason,rounds=round_number,
        metrics=[s.kernel.metrics[e] for e in ids],state=s.snapshot() if trace else None,
        trace=events,trace_truncated=truncated)


def simulate(spec,checkpoint,load=None,save=None):
    if spec.get('experiment_type')==TYPE:validate_snapshot(spec)
    started=time.monotonic();cpu=time.process_time();plan=spec['plan'];prepared,work=prepare(plan)
    rows=[];completed=0;last=[time.monotonic()]
    def pulse():
        if time.monotonic()-last[0]>=.1:
            last[0]=time.monotonic();return checkpoint(completed)
        return True
    for index,case in enumerate(prepared):
        a=deepcopy(load(index)) if load else None
        if a is not None and a.get('configuration_sha256')!=digest(plan):
            fail('$.checkpoint','matching immutable plan configuration')
        a=a or empty();a['configuration_sha256']=digest(plan);count=a['completed']
        if type(count) is not int or not 0<=count<=plan['trials'] or count%16 and count!=plan['trials']:
            fail('$.checkpoint','intact complete batch under identical source/config')
        completed+=count
        for trial in range(count,plan['trials']):
            r=duel(case['template'],case['data'],plan['seed'],trial,plan['max_rounds'],trial<plan['trace_trials'],pulse)
            if r is None:return None
            add(a,r,trial);completed+=1
            if (trial+1)%16==0 or trial+1==plan['trials']:
                if save:save(index,a)
                if not checkpoint(completed):return None
        n=a['completed']
        summary=dict(label=case['label'],combatants=case['data']['combatants'],trials=n,wins=a['wins'],losses=a['wins'][::-1],
            draws=a['draws'],timeouts=a['timeouts'],blocked=a['blocked'],win_rates=[v/n for v in a['wins']],
            ci95=[uncertainty(c) for c in a['clusters']],average_rounds=a['rounds']/n,
            metric_totals=a['metrics'],totals_valid=sum(a['wins'])+a['draws']==n)
        rows.append(dict(summary=summary,receipts=case['receipts'],aggregate=a))
    from .training_batch import source_provenance
    data=dict(engine=ENGINE,milestone=MILESTONE,output_schema=1,plan=deepcopy(plan),configuration_sha256=digest(plan),
        cases=rows,completed_encounters=completed,sampler=SAMPLER,paired_seeds=True,
        uncertainty='95% descriptive intervals on independent paired-seat win means; draws are not wins',
        unsupported=list(UNSUPPORTED),limits=dict(LIMITS))
    out=dict(data,simulation_sha256=digest(data),provenance=dict(engine_version=VERSION,**source_provenance()),
        performance=dict(cpu_seconds=time.process_time()-cpu,elapsed_seconds=time.monotonic()-started,conservative_work=work))
    if len(canonical(out).encode())>LIMITS['result_bytes']:fail('$','bounded stored result')
    return out


def require_worker(db):
    from .powered_jobs import require_worker as require_powered
    require_powered(db)
    row=db.execute('SELECT source_json FROM worker_runtime WHERE id=1').fetchone()
    if ENGINE not in json.loads(row[0]).get('extensions',[]):
        fail('$.worker','installed technology-combat-1 extension; publication is not deployment')


def validate_snapshot(spec):
    if spec.get('configuration_sha256')!=digest(spec['plan']):
        fail('$.configuration_sha256','same immutable technology configuration for resume/replay')


def submit(db,p,command_id):
    from .research_rules import shape
    shape(p,('plan',),('plan',));prepare(p['plan']);require_worker(db)
    counts=db.execute("SELECT count(*),sum(state IN ('queued','running')) FROM jobs").fetchone()
    if counts[0]>=store.MAX_RECORDS or (counts[1] or 0)>=store.MAX_PENDING:fail('$.queue','existing queue/storage headroom')
    if db.execute('SELECT id FROM jobs WHERE id=?',(command_id,)).fetchone():fail('$.experiment_id','unused UUID')
    from .training_batch import source_provenance
    total=p['plan']['trials']*len(p['plan']['cases'])
    spec=dict(experiment_type=TYPE,engine_version=VERSION,engine_source_sha256=source_provenance()['engine_source_sha256'],
              plan=deepcopy(p['plan']),configuration_sha256=digest(p['plan']),seed=p['plan']['seed'],trials=total)
    db.execute("INSERT INTO jobs (id,spec,state) VALUES (?,?,'queued')",(command_id,canonical(spec)))
    return dict(job_id=command_id,state='queued',planned_encounters=total,planned_batches=ceil(p['plan']['trials']/16)*len(p['plan']['cases']))


def results(output,result,p):
    from .powered_jobs import results as powered_results
    out=powered_results(output,result,p)
    out.update(engine=ENGINE,milestone=MILESTONE)
    return out
