"""Disposable reactive correctness checks. Never connect to the user's live queue."""
from pathlib import Path
import json,os,subprocess,sys,tempfile,time
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.resources import ACTIVE_PROCESS_LIMIT,MEMORY_CEILING,MEMORY_TARGET
from combat_lab.engine import canonical
from combat_lab.powered_jobs import digest
from combat_lab.hp_planning_fixtures import scene,plan,resume_plan
from scripts.build_hp_planning_examples import exports,controls
from scripts.validate_technology_combat import Adapter
from scripts.worker_acceptance import await_job


def protected():
    with tempfile.TemporaryDirectory(prefix='mystaria-planning-') as temporary:
        env=dict(os.environ,LOCALAPPDATA=temporary)
        worker=subprocess.Popen([sys.executable,'-m','combat_lab.worker'],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        adapter=None
        try:
            adapter=Adapter(env);deadline=time.monotonic()+15
            while time.monotonic()<deadline:
                if worker.poll() is not None:raise RuntimeError('Disposable planning worker exited')
                if adapter.action('capabilities')['worker_online']:break
                time.sleep(.1)
            else:raise RuntimeError('Disposable planning worker heartbeat timeout')
            runtime=adapter.action('runtime.status');assert runtime['adapter_worker_source_equal'] and runtime['queue']['idle']
            actual=runtime['worker']['runtime'];p=actual['observed_protection']
            assert actual['pid']==worker.pid and Path(actual['source_directory']).resolve()==ROOT.resolve()
            assert Path(actual['python_executable']).resolve()==Path(sys.executable).resolve()
            assert p['verified'] and p['below_normal'] and p['active_process_limit_enabled'] and p['active_process_limit']==ACTIVE_PROCESS_LIMIT
            assert p['memory_ceiling_enabled'] and p['job_memory_ceiling_bytes']==MEMORY_CEILING and p['application_memory_target_bytes']==MEMORY_TARGET
            transport=digest(adapter.rpc('tools/list',{}));assert len(adapter.rpc('tools/list',{})['tools'])==4
            assert adapter.action('hp.planning.prepare',dict(plan=plan()))['executed_trials']==0
            q=adapter.action('hp.planning.query',dict(scene=scene(),query=dict(kind='observation',actor='foe2')))
            assert q['preview']['awareness']['local']['actor']=='foe2' and q['committed_actions']==0
            assert adapter.action('runtime.status')['queue']['idle']
            def wait(job):return await_job(adapter,job,worker=worker,progress_unit='planning_encounters')
            digests={};first_job=None
            for name,plan_value in controls().items():
                job=adapter.action('hp.planning.job.submit',dict(plan=plan_value))['job_id'];a=wait(job)
                b=wait(adapter.action('hp.planning.job.submit',dict(plan=plan_value))['job_id'])
                assert a['simulation_sha256']==b['simulation_sha256'] and a['completed_encounters']==4
                assert all(c['totals_valid'] for c in a['cases'])
                actor=plan_value['base']['planners'][0]['actor']
                active=a['cases'][0]['metric_totals'][actor];idle=a['cases'][1]['metric_totals'][actor]
                assert active['planning_decisions']>0 and idle.get('planning_decisions',0)==0
                if name=='goal':assert a['cases'][0]['wins']==[2,0] and a['cases'][1]['timeouts']==2
                if name in ('firing_position','dash_attack'):assert active['attempts']==2 and idle['attempts']==0
                if name=='dash_attack':assert active['move_actions']==2 and active['planning_full_attacks']==0
                if name=='firing_position':assert active['planning_full_attacks']==2
                if name=='conserve':assert active['moves']==0 and idle['moves']>0 and active['planning_full_attacks']==2
                if name=='hidden':assert active['attempts']==0 and active['moves']==0
                if name=='report_budget':assert active['awareness_report_actions']==2 and active['planning_full_attacks']==0 and active['attempts']==2
                if first_job is None:first_job=job
                digests[name]=a['simulation_sha256']
            pv=resume_plan();cancelled=adapter.action('hp.planning.job.submit',dict(plan=pv))['job_id']
            assert adapter.action('job.cancel',dict(job_id=cancelled))['state']=='cancelled'
            adapter.action('job.resume',dict(job_id=cancelled));resumed=wait(cancelled)
            fresh=wait(adapter.action('hp.planning.job.submit',dict(plan=pv))['job_id']);assert resumed['simulation_sha256']==fresh['simulation_sha256']
            for view in ('receipts','traces'):assert adapter.action('job.results',dict(job_id=first_job,view=view,limit=1))['items']
            adapter.close();adapter=Adapter(env)
            assert adapter.action('job.results',dict(job_id=first_job))['simulation_sha256']==next(iter(digests.values()))
            assert digest(adapter.rpc('tools/list',{}))==transport
            print(canonical(dict(verification='Actual disposable protected Windows planning worker; no connected deployment or balance claim',
                repeated_digests=digests,seed=20261208,encounters_per_control=4,cancel_resume_equal=True,history_after_restart_equal=True,
                native_protections_observed=True,transport_unchanged=True)))
        finally:
            if adapter:adapter.close()
            if worker.poll() is None:worker.terminate()
            worker.wait(timeout=10)


def main():
    data=exports()
    for name,text in data.items():
        if (ROOT/name).read_text(encoding='utf-8')!=text:raise ValueError('Export drift: '+name)
    if '--external-schemas' in sys.argv:
        from jsonschema import Draft202012Validator
        from combat_lab.hp_planning_schema import schema
        from combat_lab.hp_planning import Session
        for section in ('scene','plan','query','template','observation'):Draft202012Validator.check_schema(schema(section))
        for name,text in data.items():
            if not name.startswith('examples/'):continue
            request=json.loads(text)['configuration']['request'];payload=request['payload']
            for section in ('scene','plan','query'):
                if section in payload:Draft202012Validator(schema(section)).validate(payload[section])
            if request['action']=='hp.planning.templates':Draft202012Validator(schema('template')).validate(payload)
        Draft202012Validator(schema('observation')).validate(Session(scene()).planning_observe('foe2'))
        print('Independent planning schemas, ten complete requests and actual observation contract validated.')
    subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-p','test_hp_planning*.py','-q'],cwd=ROOT,check=True)
    if os.name=='nt':protected()
    else:print('Portable planning checks pass; native protected-worker acceptance requires Windows.')

if __name__=='__main__':main()
