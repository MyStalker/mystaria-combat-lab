"""Focused geometry/adapter tests and actual disposable Windows spatial jobs."""
import json,os,subprocess,sys,tempfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.resources import ACTIVE_PROCESS_LIMIT,MEMORY_CEILING,MEMORY_TARGET
from combat_lab.engine import canonical
from combat_lab.powered_jobs import digest
from combat_lab.hp_interception_fixtures import scene,plan as cover_plan,resume_plan,launcher_scene_control
from scripts.build_hp_interception_examples import exports
from scripts.validate_technology_combat import Adapter
from scripts.worker_acceptance import await_job as wait_for_job


def protected():
    with tempfile.TemporaryDirectory(prefix='mystaria-hp-interception-') as temporary:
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
            prepared=adapter.action('hp.interception.prepare',dict(plan=cover_plan()))
            assert prepared['executed_trials']==0 and prepared['total_cases']==2
            queried=adapter.action('hp.interception.query',dict(scene=scene(),query=dict(kind='field',barrier='ward')))
            assert queried['committed_actions']==0 and queried['preview']['br']==50 and not queried['preview']['state']['active']
            assert adapter.action('runtime.status')['queue']['idle']
            def await_job(job):
                return wait_for_job(adapter,job,worker=worker,progress_unit='interception_encounters')
            p=cover_plan();job=adapter.action('hp.interception.job.submit',dict(plan=p))['job_id'];first=await_job(job)
            second=await_job(adapter.action('hp.interception.job.submit',dict(plan=p))['job_id'])
            assert first['simulation_sha256']==second['simulation_sha256'] and first['completed_encounters']==4
            assert all(c['totals_valid'] for c in first['cases'])
            assert first['cases'][0]['metric_totals']['pilot']['barrier_intercepts']>0
            assert first['cases'][0]['metric_totals']['pilot']['barrier_buildup_reduced']>0
            assert first['cases'][0]['metric_totals']['foe2']['cover_attacks']>0
            assert first['cases'][0]['metric_totals']['foe2']['cover_bonus_total']>0
            assert first['cases'][0]['metric_totals']['pilot']['barrier_upkeeps']==4
            assert first['cases'][0]['metric_totals']['pilot']['barrier_mp_spent']>0
            assert first['cases'][1]['metric_totals']['pilot']['barrier_intercepts']==0
            assert first['cases'][1]['metric_totals']['pilot']['barrier_mp_spent']==0
            area=cover_plan(area=True);area_first=await_job(adapter.action('hp.interception.job.submit',dict(plan=area))['job_id'])
            area_second=await_job(adapter.action('hp.interception.job.submit',dict(plan=area))['job_id'])
            assert area_first['simulation_sha256']==area_second['simulation_sha256'] and area_first['completed_encounters']==4
            assert area_first['cases'][0]['metric_totals']['pilot']['barrier_area_intercepts']>0
            assert area_first['cases'][1]['metric_totals']['pilot']['barrier_area_intercepts']==0
            launcher=cover_plan(area=True);launcher['base']=launcher_scene_control();launcher['cases']=launcher['cases'][:1];launcher['max_rounds']=1
            launcher_first=await_job(adapter.action('hp.interception.job.submit',dict(plan=launcher))['job_id'])
            launcher_second=await_job(adapter.action('hp.interception.job.submit',dict(plan=launcher))['job_id'])
            assert launcher_first['simulation_sha256']==launcher_second['simulation_sha256'] and launcher_first['completed_encounters']==2
            assert launcher_first['cases'][0]['metric_totals']['foe']['launcher_shots']==2
            assert launcher_first['cases'][0]['metric_totals']['foe']['grenades_thrown']==0
            p=resume_plan();cancelled=adapter.action('hp.interception.job.submit',dict(plan=p))['job_id']
            assert adapter.action('job.cancel',dict(job_id=cancelled))['state']=='cancelled'
            adapter.action('job.resume',dict(job_id=cancelled));resumed=await_job(cancelled)
            fresh=await_job(adapter.action('hp.interception.job.submit',dict(plan=p))['job_id'])
            assert resumed['simulation_sha256']==fresh['simulation_sha256']
            assert adapter.action('job.results',dict(job_id=job,view='receipts',limit=1))['items'][0]['world_sha256']
            adapter.close();adapter=Adapter(env)
            assert adapter.action('job.results',dict(job_id=job))['simulation_sha256']==first['simulation_sha256']
            assert digest(adapter.rpc('tools/list',{}))==transport
            print(canonical(dict(verification='Actual disposable Windows current-HP interception worker; not installed deployment or full spatial/tactical certification',
                repeated_status_digest=first['simulation_sha256'],repeated_area_digest=area_first['simulation_sha256'],repeated_encounters_per_plan=4,
                repeated_launcher_digest=launcher_first['simulation_sha256'],launcher_encounters=2,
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
        from combat_lab.hp_interception_schema import schema
        for section in ('scene','plan','query'):Draft202012Validator.check_schema(schema(section))
        for name,text in data.items():
            if not name.startswith('examples/'):continue
            payload=json.loads(text)['configuration']['request']['payload']
            if 'plan' in payload:Draft202012Validator(schema('plan')).validate(payload['plan'])
            else:
                Draft202012Validator(schema('scene')).validate(payload['scene']);Draft202012Validator(schema('query')).validate(payload['query'])
        print('Independent Draft 2020-12 HP interception contracts and seven requests validated.')
    for pattern in ('test_hp_interception*.py',):
        subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-p',pattern,'-q'],cwd=ROOT,check=True)
    if os.name=='nt':protected()
    else:print('Portable HP interception checks pass; native acceptance requires Windows.')


if __name__=='__main__':main()
