"""Read-only runtime evidence; never a service-control or source-execution API."""
from pathlib import Path
import json
import os
import sys
from . import VERSION,store
from .training_batch import source_provenance


def process_identity():
    return dict(pid=os.getpid(),python_executable=str(Path(sys.executable).resolve()),
                source_directory=str(Path(__file__).resolve().parent.parent),version=VERSION)


def worker_identity(protection):
    result=process_identity()
    try:
        result['observed_protection']=protection()
    except (OSError,ValueError,AttributeError) as error:
        result['observed_protection']=dict(verified=False,error_type=type(error).__name__)
    return result


def validate_evidence(evidence,expected):
    """Release gate for new checkouts only; old rollback sources keep old gates."""
    if not isinstance(evidence,dict) or any(evidence.get(k)!=expected[k] for k in ('python_executable','source_directory','version')):
        raise ValueError('Worker executable/source directory/version evidence mismatch')
    p=evidence.get('observed_protection',{})
    from .resources import MEMORY_CEILING,ACTIVE_PROCESS_LIMIT,MEMORY_TARGET
    required=dict(verified=True,priority_class=0x4000,below_normal=True,
        memory_ceiling_enabled=True,job_memory_ceiling_bytes=MEMORY_CEILING,
        active_process_limit_enabled=True,active_process_limit=ACTIVE_PROCESS_LIMIT,
        application_memory_target_bytes=MEMORY_TARGET)
    if any(p.get(k)!=v for k,v in required.items()):
        raise ValueError('Observed worker protection differs from preserved policy')


def report(db):
    adapter=dict(process_identity(),source=source_provenance())
    row=db.execute('SELECT engine_version,source_json FROM worker_runtime WHERE id=1').fetchone()
    source=json.loads(row['source_json']) if row else None
    worker=dict(online=store.online(db),version=row['engine_version'] if row else None,
                source=source,runtime=source.get('runtime') if source else None)
    counts={r['state']:r['count'] for r in db.execute('SELECT state,count(*) AS count FROM jobs GROUP BY state')}
    pending=[dict(r) for r in db.execute("SELECT id,state,progress FROM jobs WHERE state IN ('queued','running') ORDER BY rowid LIMIT ?",(store.MAX_PENDING,))]
    active=counts.get('queued',0)+counts.get('running',0)
    return dict(diagnostic_version=1,adapter=adapter,worker=worker,
        adapter_worker_source_equal=bool(source and source.get('engine_source_sha256')==adapter['source']['engine_source_sha256']),
        queue=dict(counts=counts,pending=pending,pending_count=active,idle=active==0),
        diagnostic_only=True,
        limitations=['Older workers do not report executable/process/protection evidence; missing runtime is unknown, not verified.',
                     'Idle is a point-in-time observation; the guarded installer must recheck queue and source before cutover.',
                     'This action cannot restart services, change limits, cancel jobs, read credentials or execute source.'])
