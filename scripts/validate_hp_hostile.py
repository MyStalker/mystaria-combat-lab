"""Exact contracts, focused tests and native contested-projector acceptance."""
import json,os,subprocess,sys,tempfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.resources import ACTIVE_PROCESS_LIMIT,MEMORY_CEILING,MEMORY_TARGET
from combat_lab.engine import canonical
from combat_lab.powered_jobs import digest
from combat_lab.hp_hostile_fixtures import scene,plan,resume_plan
from scripts.build_hp_hostile_examples import exports,resistance_plan
from scripts.validate_technology_combat import Adapter
from scripts.worker_acceptance import await_job as wait_for_job


def protected():
    with tempfile.TemporaryDirectory(prefix='mystaria-hp-hostile-') as temporary:
        env=dict(os.environ,LOCALAPPDATA=temporary)
        worker=subprocess.Popen([sys.executable,'-m','combat_lab.worker'],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);adapter=None
        try:
            adapter=Adapter(env);deadline=time.monotonic()+15
            while time.monotonic()<deadline:
                if worker.poll() is not None:raise RuntimeError('Disposable hostile-anchor worker exited')
                if adapter.action('capabilities')['worker_online']:break
                time.sleep(.1)
            else:raise RuntimeError('Disposable hostile-anchor worker heartbeat timeout')
            runtime=adapter.action('runtime.status');assert runtime['adapter_worker_source_equal'] and runtime['queue']['idle']
            actual=runtime['worker']['runtime'];protection=actual['observed_protection']
            assert actual['pid']==worker.pid and Path(actual['source_directory']).resolve()==ROOT.resolve()
            assert Path(actual['python_executable']).resolve()==Path(sys.executable).resolve()
            assert protection['verified'] and protection['below_normal'] and protection['active_process_limit_enabled'] and protection['active_process_limit']==ACTIVE_PROCESS_LIMIT
            assert protection['memory_ceiling_enabled'] and protection['job_memory_ceiling_bytes']==MEMORY_CEILING and protection['application_memory_target_bytes']==MEMORY_TARGET
            transport=digest(adapter.rpc('tools/list',{}));assert len(adapter.rpc('tools/list',{})['tools'])==4
            prepared=adapter.action('hp.hostile.prepare',dict(plan=plan()))
            assert prepared['executed_trials']==0 and prepared['total_cases']==2
            queried=adapter.action('hp.hostile.query',dict(scene=scene(),query=dict(kind='hostile_check',barrier='ward',target='foe',reflex_rolls=[20,1])))
            assert queried['committed_actions']==0 and queried['preview']['selected_roll']==1 and not queried['preview']['saved']
            assert adapter.action('runtime.status')['queue']['idle']
            def await_job(job):return wait_for_job(adapter,job,worker=worker,progress_unit='hostile_encounters')
            def repeat(p):
                job=adapter.action('hp.hostile.job.submit',dict(plan=p))['job_id'];first=await_job(job)
                second=await_job(adapter.action('hp.hostile.job.submit',dict(plan=p))['job_id'])
                assert first['simulation_sha256']==second['simulation_sha256'] and first['completed_encounters']==4
                assert all(c['totals_valid'] for c in first['cases'])
                guarded=first['cases'][0]['metric_totals']['pilot'];inactive=first['cases'][1]['metric_totals']['pilot']
                assert guarded['hostile_attempts']==2 and guarded['hostile_anchors']>0
                assert guarded['barrier_upkeeps']==2*guarded['hostile_anchors']
                assert guarded['hostile_outgoing_intercepts']>0 and guarded['barrier_intercepts']==guarded['hostile_outgoing_intercepts']
                assert guarded['barrier_mp_spent']==.75*(guarded['barrier_upkeeps']+guarded['barrier_intercepts'])
                assert inactive['barrier_intercepts']==0 and inactive['barrier_mp_spent']==0
                return job,first
            job,status=repeat(plan());assert status['cases'][0]['metric_totals']['pilot']['barrier_buildup_reduced']>0
            assert status['cases'][0]['metric_totals']['foe2']['cover_bonus_total']>0
            _,weapon=repeat(plan(status=False))
            p=resistance_plan();resisted=await_job(adapter.action('hp.hostile.job.submit',dict(plan=p))['job_id'])
            again=await_job(adapter.action('hp.hostile.job.submit',dict(plan=p))['job_id'])
            assert resisted['simulation_sha256']==again['simulation_sha256'] and resisted['completed_encounters']==8
            m=resisted['cases'][0]['metric_totals']['pilot']
            assert m['hostile_resists']>0 and m['hostile_attempts']==m['hostile_resists']+m['hostile_anchors']==8
            assert m['barrier_upkeeps']==m['hostile_anchors'] and m['barrier_mp_spent']==.75*(m['barrier_upkeeps']+m['barrier_intercepts'])
            p=resume_plan();cancelled=adapter.action('hp.hostile.job.submit',dict(plan=p))['job_id']
            assert adapter.action('job.cancel',dict(job_id=cancelled))['state']=='cancelled'
            adapter.action('job.resume',dict(job_id=cancelled));resumed=await_job(cancelled)
            fresh=await_job(adapter.action('hp.hostile.job.submit',dict(plan=p))['job_id'])
            assert resumed['simulation_sha256']==fresh['simulation_sha256']
            assert adapter.action('job.results',dict(job_id=job,view='receipts',limit=1))['items'][0]['world_sha256']
            adapter.close();adapter=Adapter(env)
            assert adapter.action('job.results',dict(job_id=job))['simulation_sha256']==status['simulation_sha256']
            assert digest(adapter.rpc('tools/list',{}))==transport
            print(canonical(dict(verification='Actual disposable Windows current-HP hostile-anchor worker; not installed deployment or full spatial/tactical certification',
                repeated_status_digest=status['simulation_sha256'],repeated_weapon_digest=weapon['simulation_sha256'],repeated_encounters_per_plan=4,
                repeated_resistance_digest=resisted['simulation_sha256'],resistance_encounters=8,resisted_commitment_observed=True,
                cancel_resume_equal=True,history_after_restart_equal=True,native_protections_observed=True,transport_unchanged=True)))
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
        from combat_lab.hp_hostile_schema import schema
        for section in ('scene','plan','query'):Draft202012Validator.check_schema(schema(section))
        for name,text in data.items():
            if not name.startswith('examples/'):continue
            payload=json.loads(text)['configuration']['request']['payload']
            if 'plan' in payload:Draft202012Validator(schema('plan')).validate(payload['plan'])
            else:
                Draft202012Validator(schema('scene')).validate(payload['scene']);Draft202012Validator(schema('query')).validate(payload['query'])
        print('Independent Draft 2020-12 HP hostile-anchor contracts and eight requests validated.')
    subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-p','test_hp_hostile*.py','-q'],cwd=ROOT,check=True)
    if os.name=='nt':protected()
    else:print('Portable HP hostile-anchor checks pass; native acceptance requires Windows.')


if __name__=='__main__':main()
