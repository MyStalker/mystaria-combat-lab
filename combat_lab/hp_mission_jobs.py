"""Paired mission-sequence jobs using the unchanged worker, ledger, scheduler and sampler."""
from copy import deepcopy
from math import ceil
import json,time
from . import VERSION,store
from .engine import canonical
from .expressions import fail
from .powered_jobs import digest
from . import parallel
from .research_jobs import uncertainty
from .hp_mission_schema import ENGINE,TYPE,MILESTONE,LIMITS
from .hp_mission import prepare,UNSUPPORTED


def empty():
    return dict(completed=0,successes=0,reasons={},clusters=[],pending=None,steps_completed=0,actual_encounters=0,rounds=0,
        blocked_actions=0,knockouts=0,defeated=0,repair_hp=0,miles=0,travel_days=0,nights=0,waiting_hours=0,returned=0,
        fuel_used={},fuel_tonnes_used=0,encounter_totals={},final_party={},metrics={},traces=[])


def add(a,r,index):
    a['completed']+=1;a['successes']+=int(r['success']);a['reasons'][r['reason']]=a['reasons'].get(r['reason'],0)+1
    for key in ('actual_encounters','rounds','blocked_actions','knockouts','repair_hp','fuel_tonnes_used'):a[key]+=r[key]
    a['steps_completed']+=r['completed_steps'];a['defeated']+=len(r['defeated'])
    for key in ('miles','travel_days','nights','waiting_hours'):a[key]+=r['clock'][key]
    a['returned']+=int(r['clock']['returned'])
    for color,value in r['fuel_used'].items():a['fuel_used'][color]=a['fuel_used'].get(color,0)+value
    for e in r['encounters']:
        row=a['encounter_totals'].setdefault(e['label'],dict(visited=0,party_wins=0,rounds=0,reasons={}))
        row['visited']+=1;row['rounds']+=e['rounds'];row['party_wins']+=int(e['winner'] is not None and e['winner']==r['team'])
        row['reasons'][e['reason']]=row['reasons'].get(e['reason'],0)+1
    for body,values in r['party'].items():
        row=a['final_party'].setdefault(body,{})
        for key,value in values.items():
            if type(value) in (int,float) and type(value) is not bool:row[key]=row.get(key,0)+value
            elif type(value) is bool:row[key]=row.get(key,0)+int(value)
    for body,values in r['metrics'].items():
        row=a['metrics'].setdefault(body,{})
        for key,value in values.items():row[key]=row.get(key,0)+value
    score=int(r['success'])
    if index%2==0:a['pending']=score
    else:
        if a['pending'] is None:fail('$.checkpoint','intact paired mission cluster')
        a['clusters'].append((a['pending']+score)/2);a['pending']=None
    if r['traces'] is not None:a['traces'].append(dict(trial=index,steps=r['steps'],encounters=r['traces']))


def validate_snapshot(spec):
    if spec.get('configuration_sha256')!=digest(spec['plan']):fail('$.configuration_sha256','identical immutable mission plan')


def simulate(spec,checkpoint,load=None,save=None):
    if spec.get('experiment_type')==TYPE:validate_snapshot(spec)
    started=time.monotonic();cpu=time.process_time();plan=spec['plan'];rows,work=prepare(plan);scheduler=parallel.prepared('combat_lab.hp_mission',plan,rows)
    configuration=digest(plan);completed=0;cases=[];last=[time.monotonic()]
    def pulse():
        if time.monotonic()-last[0]>=.1:last[0]=time.monotonic();return checkpoint(completed)
        return True
    for i,row in enumerate(rows):
        a=deepcopy(load(i)) if load else None
        if a is not None and (a.get('configuration_sha256')!=configuration or a.get('case')!=row['label']):fail('$.checkpoint','matching mission case and immutable configuration')
        a=a or dict(empty(),configuration_sha256=configuration,case=row['label'])
        n=a['completed']
        if type(n) is not int or not 0<=n<=plan['trials'] or n%16 and n!=plan['trials'] or n%2 or a['pending'] is not None:fail('$.checkpoint','complete paired mission batches')
        completed+=n
        # Ordered results; identical to sequential execution (combat_lab/parallel.py).
        for index,r in parallel.trials(scheduler,'combat_lab.hp_mission',plan,i,row,n,pulse):
            if r is None:return None
            add(a,r,index);completed+=1
            if (index+1)%16==0 or index+1==plan['trials']:
                if save:save(i,a)
                if not checkpoint(completed):return None
        n=a['completed']
        summary=dict(label=row['label'],sequence_trials=n,successes=a['successes'],success_rate=a['successes']/n,ci95=uncertainty(a['clusters']),
            outcome_reasons=a['reasons'],actual_encounters=a['actual_encounters'],encounter_totals=a['encounter_totals'],
            means={k:a[k]/n for k in ('steps_completed','rounds','knockouts','defeated','repair_hp','miles','travel_days','nights','waiting_hours','fuel_tonnes_used')},
            returned=a['returned'],fuel_used=a['fuel_used'],final_party_means={b:{k:v/n for k,v in row.items()} for b,row in a['final_party'].items()},
            metric_totals=a['metrics'],blocked_actions=a['blocked_actions'],totals_valid=sum(a['reasons'].values())==n and a['successes']==a['reasons'].get('mission_complete',0))
        cases.append(dict(summary=summary,receipts=row['receipts'],aggregate=a))
    from .training_batch import source_provenance
    data=dict(engine=ENGINE,milestone=MILESTONE,output_schema=1,plan=deepcopy(plan),configuration_sha256=configuration,
        cases=cases,completed_sequences=completed,completed_encounters=sum(c['aggregate']['actual_encounters'] for c in cases),
        progress_unit='mission_sequences',sampler='sha256-encounter-entity-event-rejection-d20-v1',paired_seeds=True,
        uncertainty='95% descriptive paired mission-success cluster intervals; no balance or logistics certification',limits=dict(LIMITS),unsupported=list(UNSUPPORTED))
    out=dict(data,simulation_sha256=digest(data),provenance=dict(engine_version=VERSION,**source_provenance()),
        performance=dict(cpu_seconds=time.process_time()-cpu,elapsed_seconds=time.monotonic()-started,conservative_work=work))
    if len(canonical(out).encode())>LIMITS['result_bytes']:fail('$','bounded stored mission result')
    return out


def require_worker(db):
    from .encounter_jobs import require_worker as require_encounter
    require_encounter(db);row=db.execute('SELECT source_json FROM worker_runtime WHERE id=1').fetchone()
    if ENGINE not in json.loads(row[0]).get('extensions',[]):fail('$.worker','matching installed hp-mission-1 worker')


_PREPARED={}

def prepared(plan):
    """One cached preparation per immutable plan; failures are never cached."""
    key=digest(plan)
    if key not in _PREPARED:
        rows=prepare(plan);_PREPARED.clear();_PREPARED[key]=rows
    return _PREPARED[key]


def preflight(p):
    """Prepare before the queue write lock is taken.

    Mission preparation rebuilds every encounter step and can take longer than
    the worker's 5-second SQLite busy timeout; it must never run while the
    adapter holds BEGIN IMMEDIATE, or the worker's own claim would fail.
    """
    from .research_rules import shape
    shape(p,('plan',),('plan',));prepared(p['plan'])


def submit(db,p,command_id):
    from .research_rules import shape
    shape(p,('plan',),('plan',));require_worker(db);rows,_=prepared(p['plan'])
    counts=db.execute("SELECT count(*),sum(state IN ('queued','running')) FROM jobs").fetchone()
    if counts[0]>=store.MAX_RECORDS or (counts[1] or 0)>=store.MAX_PENDING:fail('$.queue','existing bounded queue/storage headroom')
    if db.execute('SELECT id FROM jobs WHERE id=?',(command_id,)).fetchone():fail('$.experiment_id','unused UUID')
    from .training_batch import source_provenance
    plan=p['plan'];total=plan['trials']*len(rows)
    spec=dict(experiment_type=TYPE,engine_version=VERSION,engine_source_sha256=source_provenance()['engine_source_sha256'],
        configuration_sha256=digest(plan),plan=deepcopy(plan),seed=plan['seed'],trials=total)
    db.execute("INSERT INTO jobs(id,spec,state) VALUES (?,?,'queued')",(command_id,canonical(spec)))
    return dict(job_id=command_id,state='queued',planned_sequences=total,
        planned_encounters=sum(plan['trials']*len(r['template'].legs) for r in rows),progress_unit='mission_sequences',
        planned_batches=len(rows)*ceil(plan['trials']/16))


def results(output,result,p):
    from .powered_jobs import results as pages
    out=pages(output,result,p)
    out.update(engine=ENGINE,milestone=MILESTONE,completed_sequences=result['completed_sequences'],completed_encounters=result['completed_encounters'],progress_unit='mission_sequences')
    if len(canonical(out).encode())>1048576:fail('$.limit','smaller mission result page <=1 MiB')
    return out
