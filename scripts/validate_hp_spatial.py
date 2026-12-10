"""Focused geometry/adapter tests and actual disposable Windows spatial jobs."""
import json,os,subprocess,sys,tempfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.resources import ACTIVE_PROCESS_LIMIT,MEMORY_CEILING,MEMORY_TARGET
from combat_lab.engine import canonical
from combat_lab.powered_jobs import digest
from combat_lab.hp_spatial_fixtures import scene
from scripts.build_hp_spatial_examples import exports,open_blocked_plan,flight_plan,resume_plan
from scripts.validate_technology_combat import Adapter


def protected():
    with tempfile.TemporaryDirectory(prefix='mystaria-hp-spatial-') as temporary:
        env=dict(os.environ,LOCALAPPDATA=temporary)
        worker=subprocess.Popen([sys.executable,'-m','combat_lab.worker'],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);adapter=None
        try:
            adapter=Adapter(env);deadline=time.monotonic()+15
            while time.monotonic()<deadline:
                if worker.poll() is not None:raise RuntimeError('Disposable spatial worker exited')
                if adapter.action('capabilities')['worker_online']:break
                time.sleep(.1)
            else:raise RuntimeError('Disposable spatial worker heartbeat timeout')
            runtime=adapter.action('runtime.status');assert runtime['adapter_worker_source_equal'] and runtime['queue']['idle']
            actual=runtime['worker']['runtime'];protection=actual['observed_protection']
            assert actual['pid']==worker.pid and Path(actual['source_directory']).resolve()==ROOT.resolve()
            assert Path(actual['python_executable']).resolve()==Path(sys.executable).resolve()
            assert protection['verified'] and protection['below_normal'] and protection['active_process_limit_enabled'] and protection['active_process_limit']==ACTIVE_PROCESS_LIMIT
            assert protection['memory_ceiling_enabled'] and protection['job_memory_ceiling_bytes']==MEMORY_CEILING and protection['application_memory_target_bytes']==MEMORY_TARGET
            transport=digest(adapter.rpc('tools/list',{}));assert len(adapter.rpc('tools/list',{})['tools'])==4
            prepared=adapter.action('hp.spatial.prepare',dict(plan=open_blocked_plan()))
            assert prepared['executed_trials']==0 and prepared['total_cases']==2
            queried=adapter.action('hp.spatial.query',dict(scene=scene(),query=dict(kind='path',body='mech',destination=[3,1,0],mode='walk')))
            assert queried['committed_actions']==0 and queried['preview']['allowed'] and queried['preview']['requires_actual_operation']
            assert adapter.action('runtime.status')['queue']['idle']
            def await_job(job):
                deadline=time.monotonic()+90
                while time.monotonic()<deadline:
                    state=adapter.action('job.status',dict(job_id=job));assert state['progress_unit']=='spatial_encounters'
                    if state['state']=='completed':return adapter.action('job.results',dict(job_id=job))
                    if state['state'] in ('failed','cancelled'):raise RuntimeError(state)
                    time.sleep(.1)
                raise RuntimeError('Bounded disposable spatial job timeout')
            p=open_blocked_plan();job=adapter.action('hp.spatial.job.submit',dict(plan=p))['job_id'];first=await_job(job)
            second=await_job(adapter.action('hp.spatial.job.submit',dict(plan=p))['job_id'])
            assert first['simulation_sha256']==second['simulation_sha256'] and first['completed_encounters']==4
            assert all(c['totals_valid'] for c in first['cases'])
            assert sum(m['geometry_blocks'] for m in first['cases'][1]['metric_totals'].values())>0
            assert first['cases'][0]['metric_totals']['mech']['movement_feet']>0
            flown=await_job(adapter.action('hp.spatial.job.submit',dict(plan=flight_plan()))['job_id'])
            flight_trace=adapter.action('job.results',dict(job_id=flown['job_id'],view='traces'))['items'][0][0]
            assert flight_trace['final_state']['spatial']['positions']['mech'][2]==2
            assert flown['cases'][0]['metric_totals']['mech']['mp_spent']==48.75
            p=resume_plan();cancelled=adapter.action('hp.spatial.job.submit',dict(plan=p))['job_id']
            assert adapter.action('job.cancel',dict(job_id=cancelled))['state']=='cancelled'
            adapter.action('job.resume',dict(job_id=cancelled));resumed=await_job(cancelled)
            fresh=await_job(adapter.action('hp.spatial.job.submit',dict(plan=p))['job_id'])
            assert resumed['simulation_sha256']==fresh['simulation_sha256']
            assert adapter.action('job.results',dict(job_id=job,view='receipts',limit=1))['items'][0]['world_sha256']
            adapter.close();adapter=Adapter(env)
            assert adapter.action('job.results',dict(job_id=job))['simulation_sha256']==first['simulation_sha256']
            assert digest(adapter.rpc('tools/list',{}))==transport
            print(canonical(dict(verification='Actual disposable Windows current-HP spatial worker; not installed deployment or full spatial/tactical certification',
                repeated_digest=first['simulation_sha256'],repeated_encounters=4,powered_flight_encounters=2,
                stationary_equivalence_in_focused_suite=True,cancel_resume_equal=True,history_after_restart_equal=True,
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
        from combat_lab.hp_spatial_schema import schema
        for section in ('scene','plan','query'):Draft202012Validator.check_schema(schema(section))
        for name,text in data.items():
            if not name.startswith('examples/'):continue
            payload=json.loads(text)['configuration']['request']['payload']
            if 'plan' in payload:Draft202012Validator(schema('plan')).validate(payload['plan'])
            else:
                Draft202012Validator(schema('scene')).validate(payload['scene']);Draft202012Validator(schema('query')).validate(payload['query'])
        print('Independent Draft 2020-12 HP spatial contracts and four requests validated.')
    for pattern in ('test_hp_geometry.py','test_hp_spatial*.py'):
        subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-p',pattern,'-q'],cwd=ROOT,check=True)
    if os.name=='nt':protected()
    else:print('Portable HP spatial checks pass; native acceptance requires Windows.')


if __name__=='__main__':main()
