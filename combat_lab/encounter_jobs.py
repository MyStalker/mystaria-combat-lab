"""Paired, source-checked team/sequence jobs on the existing protected worker."""
from copy import deepcopy
from math import ceil
import json,time
from . import VERSION,store
from .engine import canonical
from .expressions import fail
from .research_jobs import uncertainty
from .powered_jobs import digest
from .encounter_schema import ENGINE,TYPE,MILESTONE,LIMITS
from .encounter_random import SAMPLER
from .encounters import prepare,encounter,UNSUPPORTED


def empty():
    return dict(completed=0,wins=[0,0],draws=0,timeouts=0,rounds=0,actual_encounters=0,blocked_actions=0,
        metrics={},clusters=[[],[]],pending=None,outcome_reasons={},phase_totals={},traces=[])


def add(a,r,trial):
    a['completed']+=1;a['rounds']+=r['rounds'];a['actual_encounters']+=r['actual_encounters'];a['blocked_actions']+=r['blocked_actions']
    a['draws']+=int(r['winner'] is None);a['timeouts']+=int(r['reason']=='round_limit')
    if r['winner'] is not None:a['wins'][r['winner']]+=1
    a['outcome_reasons'][r['reason']]=a['outcome_reasons'].get(r['reason'],0)+1
    for body,values in r['metrics'].items():
        target=a['metrics'].setdefault(body,dict.fromkeys(values,0))
        for key,value in values.items():target[key]+=value
    for phase in r['phases']:
        total=a['phase_totals'].setdefault(phase['label'],dict(visited=0,wins=[0,0],draws=0,rounds=0))
        total['visited']+=1;total['rounds']+=phase['rounds'];total['draws']+=int(phase['winner'] is None)
        if phase['winner'] is not None:total['wins'][phase['winner']]+=1
    scores=[int(r['winner']==i) for i in (0,1)]
    if trial%2==0:a['pending']=scores
    else:
        if a['pending'] is None:fail('$.checkpoint','intact paired team cluster')
        for i in (0,1):a['clusters'][i].append((a['pending'][i]+scores[i])/2)
        a['pending']=None
    if r['state'] is not None:a['traces'].append(dict(trial=trial,events=r['trace'],truncated=r['trace_truncated'],final_state=r['state'],phases=r['phases']))


def validate_snapshot(spec):
    if spec.get('configuration_sha256')!=digest(spec['plan']):fail('$.configuration_sha256','same immutable team/sequence configuration')


def simulate(spec,checkpoint,load=None,save=None):
    if spec.get('experiment_type')==TYPE:validate_snapshot(spec)
    started=time.monotonic();cpu=time.process_time();plan=spec['plan'];prepared,work,worst=prepare(plan);completed=0;rows=[];last=[time.monotonic()]
    def pulse():
        if time.monotonic()-last[0]>=.1:last[0]=time.monotonic();return checkpoint(completed)
        return True
    for index,case in enumerate(prepared):
        a=deepcopy(load(index)) if load else None
        if a is not None and a.get('configuration_sha256')!=digest(plan):fail('$.checkpoint','matching immutable team configuration')
        a=a or empty();a['configuration_sha256']=digest(plan);count=a['completed']
        if type(count) is not int or not 0<=count<=plan['trials'] or count%16 and count!=plan['trials']:fail('$.checkpoint','complete bounded batch of sequence trials')
        if count%2 or a['pending'] is not None:fail('$.checkpoint','completed paired clusters')
        completed+=count
        for trial in range(count,plan['trials']):
            r=encounter(case['template'],case['data'],plan['seed'],trial,plan['max_rounds'],trial<plan['trace_trials'],pulse)
            if r is None:return None
            add(a,r,trial);completed+=1
            if (trial+1)%16==0 or trial+1==plan['trials']:
                if save:save(index,a)
                if not checkpoint(completed):return None
        n=a['completed'];valid=sum(a['wins'])+a['draws']==n and sum(a['outcome_reasons'].values())==n
        summary=dict(label=case['label'],teams=case['data']['teams'],sequence_trials=n,actual_encounters=a['actual_encounters'],wins=a['wins'],draws=a['draws'],timeouts=a['timeouts'],
            win_rates=[x/n for x in a['wins']],ci95=[uncertainty(x) for x in a['clusters']],average_total_rounds=a['rounds']/n,
            metric_totals=a['metrics'],phase_totals=a['phase_totals'],blocked_actions=a['blocked_actions'],outcome_reasons=a['outcome_reasons'],totals_valid=valid)
        rows.append(dict(summary=summary,receipts=case['receipts'],aggregate=a))
    from .training_batch import source_provenance
    data=dict(engine=ENGINE,milestone=MILESTONE,output_schema=1,plan=deepcopy(plan),configuration_sha256=digest(plan),cases=rows,
        completed_sequences=completed,completed_encounters=sum(c['aggregate']['actual_encounters'] for c in rows),worst_case_encounters=worst,
        progress_unit='sequence_trials',sampler=SAMPLER,paired_seeds=True,uncertainty='95% descriptive paired-team cluster intervals; draws are not wins',limits=dict(LIMITS),unsupported=list(UNSUPPORTED))
    out=dict(data,simulation_sha256=digest(data),provenance=dict(engine_version=VERSION,**source_provenance()),performance=dict(cpu_seconds=time.process_time()-cpu,elapsed_seconds=time.monotonic()-started,conservative_work=work))
    if len(canonical(out).encode())>LIMITS['result_bytes']:fail('$','bounded stored team/sequence result')
    return out


def require_worker(db):
    from .powered_jobs import require_worker as require_powered
    require_powered(db);row=db.execute('SELECT source_json FROM worker_runtime WHERE id=1').fetchone()
    if ENGINE not in json.loads(row[0]).get('extensions',[]):fail('$.worker','installed matching encounter-1 worker; publication is not deployment')


def submit(db,p,command_id):
    from .research_rules import shape
    shape(p,('plan',),('plan',));_,_,worst=prepare(p['plan']);require_worker(db)
    counts=db.execute("SELECT count(*),sum(state IN ('queued','running')) FROM jobs").fetchone()
    if counts[0]>=store.MAX_RECORDS or (counts[1] or 0)>=store.MAX_PENDING:fail('$.queue','existing bounded queue/storage headroom')
    if db.execute('SELECT id FROM jobs WHERE id=?',(command_id,)).fetchone():fail('$.experiment_id','unused UUID')
    from .training_batch import source_provenance
    total=p['plan']['trials']*len(p['plan']['cases'])
    spec=dict(experiment_type=TYPE,engine_version=VERSION,engine_source_sha256=source_provenance()['engine_source_sha256'],configuration_sha256=digest(p['plan']),plan=deepcopy(p['plan']),seed=p['plan']['seed'],trials=total)
    db.execute("INSERT INTO jobs(id,spec,state) VALUES (?,?,'queued')",(command_id,canonical(spec)))
    return dict(job_id=command_id,state='queued',planned_sequences=total,worst_case_encounters=worst,progress_unit='sequence_trials',planned_batches=ceil(p['plan']['trials']/16)*len(p['plan']['cases']))


def results(output,result,p):
    from .powered_jobs import results as pages
    out=pages(output,result,p);out.update(engine=ENGINE,milestone=MILESTONE,completed_sequences=result['completed_sequences'],completed_encounters=result['completed_encounters'],progress_unit='sequence_trials');return out
