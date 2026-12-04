"""Two-stage paired component search on the existing single protected worker."""
from copy import deepcopy
from math import ceil
import json,time
from . import VERSION,store
from .engine import canonical
from .expressions import fail
from .powered_jobs import digest
from .encounters import encounter
from .encounter_jobs import empty,add
from .research_jobs import uncertainty
from .component_search_schema import ENGINE,TYPE,MILESTONE,LIMITS
from .component_search import prepare,select,UNSUPPORTED


def validate_snapshot(spec):
    if spec.get('configuration_sha256')!=digest(spec['plan']):fail('$.configuration_sha256','identical immutable component search plan')


def simulate(spec,checkpoint,load=None,save=None):
    if spec.get('experiment_type')==TYPE:validate_snapshot(spec)
    started=time.monotonic();cpu=time.process_time();plan=spec['plan'];prepared=prepare(plan);rows=prepared['rows']
    configuration=digest(plan);completed=0;last=[time.monotonic()];training={};validation={};selection=None
    def pulse():
        if time.monotonic()-last[0]>=.1:last[0]=time.monotonic();return checkpoint(completed)
        return True
    for phase_index,(phase,trials,seed) in enumerate((('train',plan['train_trials'],plan['train_seed']),('validation',plan['validation_trials'],plan['validation_seed']))):
        for i,row in enumerate(rows):
            index=phase_index*len(rows)+i;task=dict(candidate=row['id'],phase=phase,seed=seed,trials=trials)
            aggregate=deepcopy(load(index)) if load else None
            if aggregate is not None and (aggregate.get('configuration_sha256')!=configuration or aggregate.get('task')!=task):fail('$.checkpoint','matching candidate, phase, seed and immutable plan')
            aggregate=aggregate or dict(empty(),configuration_sha256=configuration,task=task)
            count=aggregate['completed']
            if type(count) is not int or not 0<=count<=trials or count%16 and count!=trials or count%2 or aggregate['pending'] is not None:fail('$.checkpoint','complete paired batch under identical search source')
            completed+=count
            for trial in range(count,trials):
                result=encounter(row['template'],row['data'],seed,trial,plan['max_rounds'],phase=='validation' and trial<plan['trace_trials'],pulse)
                if result is None:return None
                add(aggregate,result,trial);completed+=1
                if (trial+1)%16==0 or trial+1==trials:
                    if save:save(index,aggregate)
                    if not checkpoint(completed):return None
            (training if phase=='train' else validation)[row['id']]=aggregate
        if phase=='train':selection=select(training,rows)
    def summary(a):
        n=a['completed']
        return dict(sequence_trials=n,actual_encounters=a['actual_encounters'],wins=a['wins'],draws=a['draws'],timeouts=a['timeouts'],
            party_win_rate=a['wins'][0]/n,ci95=[uncertainty(c) for c in a['clusters']],phase_totals=a['phase_totals'],
            metric_totals=a['metrics'],blocked_actions=a['blocked_actions'],outcome_reasons=a['outcome_reasons'],
            totals_valid=sum(a['wins'])+a['draws']==n and sum(a['outcome_reasons'].values())==n)
    cases=[]
    for row in rows:
        identifier=row['id'];train=training[identifier];holdout=validation[identifier]
        cases.append(dict(summary=dict(candidate_id=identifier,configuration_sha256=row['configuration_sha256'],choices=row['choices'],
            accounting=row['accounting'],train=summary(train),validation=summary(holdout)),
            receipts=row['receipts'],aggregate=dict(train=train,validation=holdout,traces=holdout['traces'])))
    winner=next(c['summary'] for c in cases if c['summary']['candidate_id']==selection['selected'])
    selection.update(train=winner['train'],validation=winner['validation'])
    from .training_batch import source_provenance
    data=dict(engine=ENGINE,milestone=MILESTONE,output_schema=1,plan=deepcopy(plan),configuration_sha256=configuration,cases=cases,
        selection=selection,search=dict(raw_expansions=prepared['raw_expansions'],unique_candidates=len(rows),rejected=prepared['rejected'],aliases=prepared['aliases']),
        completed_sequences=completed,completed_encounters=sum(a['actual_encounters'] for a in [*training.values(),*validation.values()]),
        planned_sequences=prepared['planned_sequences'],progress_unit='sequence_evaluations',paired_seeds=True,
        uncertainty='95% descriptive paired-team cluster intervals; independent holdouts never select the winner',
        limits=dict(LIMITS),unsupported=list(UNSUPPORTED))
    out=dict(data,simulation_sha256=digest(data),provenance=dict(engine_version=VERSION,**source_provenance()),
        performance=dict(cpu_seconds=time.process_time()-cpu,elapsed_seconds=time.monotonic()-started,
            conservative_work=prepared['conservative_work'],construction_steps=prepared['construction_steps']))
    if len(canonical(out).encode())>LIMITS['result_bytes']:fail('$','bounded stored component search result')
    return out


def require_worker(db):
    from .encounter_jobs import require_worker as require_encounter
    require_encounter(db);row=db.execute('SELECT source_json FROM worker_runtime WHERE id=1').fetchone()
    if ENGINE not in json.loads(row[0]).get('extensions',[]):fail('$.worker','matching installed component-search-1 worker')


def submit(db,p,command_id):
    from .research_rules import shape
    shape(p,('plan',),('plan',));prepared=prepare(p['plan']);require_worker(db)
    counts=db.execute("SELECT count(*),sum(state IN ('queued','running')) FROM jobs").fetchone()
    if counts[0]>=store.MAX_RECORDS or (counts[1] or 0)>=store.MAX_PENDING:fail('$.queue','existing bounded queue/storage headroom')
    if db.execute('SELECT id FROM jobs WHERE id=?',(command_id,)).fetchone():fail('$.experiment_id','unused UUID')
    from .training_batch import source_provenance
    plan=p['plan'];spec=dict(experiment_type=TYPE,engine_version=VERSION,engine_source_sha256=source_provenance()['engine_source_sha256'],
        configuration_sha256=digest(plan),plan=deepcopy(plan),seed=plan['train_seed'],trials=prepared['planned_sequences'])
    db.execute("INSERT INTO jobs(id,spec,state) VALUES (?,?,'queued')",(command_id,canonical(spec)))
    return dict(job_id=command_id,state='queued',planned_sequences=spec['trials'],worst_case_encounters=prepared['worst_case_encounters'],
        progress_unit='sequence_evaluations',unique_candidates=len(prepared['rows']),
        planned_batches=len(prepared['rows'])*(ceil(plan['train_trials']/16)+ceil(plan['validation_trials']/16)))


def results(output,result,p):
    from .powered_jobs import results as pages
    from .research_rules import number
    if p.get('view','summary')=='summary':
        offset=p.get('offset',0);limit=p.get('limit',1)
        number(offset,0,1000000,'$.offset',True);number(limit,1,4,'$.limit',True)
        out=dict(output,engine=ENGINE,milestone=MILESTONE,simulation_sha256=result['simulation_sha256'],
            provenance=result['provenance'],performance=result['performance'],unsupported=result['unsupported'],
            cases=[c['summary'] for c in result['cases'][offset:offset+limit]],total=len(result['cases']),offset=offset)
    else:out=pages(output,result,p)
    out.update(engine=ENGINE,milestone=MILESTONE,selection=result['selection'],search=result['search'],
        completed_sequences=result['completed_sequences'],completed_encounters=result['completed_encounters'],
        planned_sequences=result['planned_sequences'],progress_unit='sequence_evaluations')
    if len(canonical(out).encode())>1048576:fail('$.limit','smaller result page <=1 MiB')
    return out
