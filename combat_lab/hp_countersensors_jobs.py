"""Paired countersensor encounter jobs using the unchanged worker, ledger and sampler."""
from copy import deepcopy
from math import ceil
import json,time
from . import VERSION,store
from .engine import canonical
from .expressions import fail
from .powered_jobs import digest
from . import parallel
from .research_jobs import uncertainty
from .encounter_jobs import empty,add as native_add
from .hp_countersensors_schema import ENGINE,TYPE,MILESTONE,LIMITS
from .hp_countersensors import prepare,trial,UNSUPPORTED


def add(a,r,index):
    native_add(a,r,index)
    for goal in r.get('objectives',[]):
        row=a.setdefault('objective_totals',{}).setdefault(goal['id'],dict(satisfied=0,failed=0,consecutive_rounds=0))
        row['satisfied']+=int(goal['satisfied']);row['failed']+=int(goal['failed']);row['consecutive_rounds']+=goal.get('consecutive_rounds',0)


def validate_snapshot(spec):
    if spec.get('configuration_sha256')!=digest(spec['plan']):fail('$.configuration_sha256','identical immutable spatial plan')


def simulate(spec,checkpoint,load=None,save=None):
    if spec.get('experiment_type')==TYPE:validate_snapshot(spec)
    started=time.monotonic();cpu=time.process_time();plan=spec['plan'];rows,work=prepare(plan);scheduler=parallel.prepared('combat_lab.hp_countersensors',plan,rows)
    configuration=digest(plan);completed=0;cases=[];last=[time.monotonic()]
    def pulse():
        if time.monotonic()-last[0]>=.1:last[0]=time.monotonic();return checkpoint(completed)
        return True
    for i,row in enumerate(rows):
        a=deepcopy(load(i)) if load else None
        if a is not None and (a.get('configuration_sha256')!=configuration or a.get('case')!=row['label']):fail('$.checkpoint','matching spatial case and immutable configuration')
        a=a or dict(empty(),configuration_sha256=configuration,case=row['label'])
        n=a['completed']
        if type(n) is not int or not 0<=n<=plan['trials'] or n%16 and n!=plan['trials'] or n%2 or a['pending'] is not None:fail('$.checkpoint','complete paired spatial batches')
        completed+=n
        # Ordered results; identical to sequential execution (combat_lab/parallel.py).
        for index,r in parallel.trials(scheduler,'combat_lab.hp_countersensors',plan,i,row,n,pulse):
            if r is None:return None
            add(a,r,index);completed+=1
            if (index+1)%16==0 or index+1==plan['trials']:
                if save:save(i,a)
                if not checkpoint(completed):return None
        n=a['completed'];summary=dict(label=row['label'],sequence_trials=n,actual_encounters=a['actual_encounters'],
            wins=a['wins'],draws=a['draws'],timeouts=a['timeouts'],win_rates=[x/n for x in a['wins']],
            ci95=[uncertainty(c) for c in a['clusters']],metric_totals=a['metrics'],blocked_actions=a['blocked_actions'],
            outcome_reasons=a['outcome_reasons'],phase_totals=a['phase_totals'],objective_totals=a.get('objective_totals',{}),
            totals_valid=sum(a['wins'])+a['draws']==n and sum(a['outcome_reasons'].values())==n)
        cases.append(dict(summary=summary,receipts=row['receipts'],aggregate=a))
    from .training_batch import source_provenance
    data=dict(engine=ENGINE,milestone=MILESTONE,output_schema=1,plan=deepcopy(plan),configuration_sha256=configuration,
        cases=cases,completed_sequences=completed,completed_encounters=sum(c['aggregate']['actual_encounters'] for c in cases),
        progress_unit='countersensor_encounters',sampler='sha256-encounter-entity-event-rejection-d20-v1',paired_seeds=True,
        uncertainty='95% descriptive paired-team cluster intervals; no tactical or balance certification',limits=dict(LIMITS),unsupported=list(UNSUPPORTED))
    out=dict(data,simulation_sha256=digest(data),provenance=dict(engine_version=VERSION,**source_provenance()),
        performance=dict(cpu_seconds=time.process_time()-cpu,elapsed_seconds=time.monotonic()-started,conservative_work=work))
    if len(canonical(out).encode())>LIMITS['result_bytes']:fail('$','bounded stored countersensor result')
    return out


def require_worker(db):
    from .encounter_jobs import require_worker as require_encounter
    require_encounter(db);row=db.execute('SELECT source_json FROM worker_runtime WHERE id=1').fetchone()
    if ENGINE not in json.loads(row[0]).get('extensions',[]):fail('$.worker','matching installed hp-countersensors-1 worker')


def submit(db,p,command_id):
    from .research_rules import shape
    shape(p,('plan',),('plan',));rows,_=prepare(p['plan']);require_worker(db)
    counts=db.execute("SELECT count(*),sum(state IN ('queued','running')) FROM jobs").fetchone()
    if counts[0]>=store.MAX_RECORDS or (counts[1] or 0)>=store.MAX_PENDING:fail('$.queue','existing bounded queue/storage headroom')
    if db.execute('SELECT id FROM jobs WHERE id=?',(command_id,)).fetchone():fail('$.experiment_id','unused UUID')
    from .training_batch import source_provenance
    plan=p['plan'];total=plan['trials']*len(rows)
    spec=dict(experiment_type=TYPE,engine_version=VERSION,engine_source_sha256=source_provenance()['engine_source_sha256'],
        configuration_sha256=digest(plan),plan=deepcopy(plan),seed=plan['seed'],trials=total)
    db.execute("INSERT INTO jobs(id,spec,state) VALUES (?,?,'queued')",(command_id,canonical(spec)))
    return dict(job_id=command_id,state='queued',planned_sequences=total,planned_encounters=total,progress_unit='countersensor_encounters',
        planned_batches=len(rows)*ceil(plan['trials']/16))


def results(output,result,p):
    from .powered_jobs import results as pages
    out=pages(output,result,p)
    out.update(engine=ENGINE,milestone=MILESTONE,completed_sequences=result['completed_sequences'],completed_encounters=result['completed_encounters'],progress_unit='countersensor_encounters')
    if len(canonical(out).encode())>1048576:fail('$.limit','smaller spatial result page <=1 MiB')
    return out
