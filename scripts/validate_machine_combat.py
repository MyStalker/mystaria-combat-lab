"""Actual disposable protected-worker structural-combat acceptance."""
from pathlib import Path
import json,os,subprocess,sys,tempfile,time

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.resources import ACTIVE_PROCESS_LIMIT,MEMORY_CEILING,MEMORY_TARGET
from combat_lab.engine import canonical
from combat_lab.powered_jobs import digest
from combat_lab.machine_combat_fixtures import plan
from scripts.build_machine_combat_examples import exports
from scripts.validate_technology_combat import Adapter


def protected():
    with tempfile.TemporaryDirectory(prefix='mystaria-structural-') as temporary:
        env=dict(os.environ,LOCALAPPDATA=temporary)
        worker=subprocess.Popen([sys.executable,'-m','combat_lab.worker'],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        adapter=None
        try:
            adapter=Adapter(env);deadline=time.monotonic()+15
            while time.monotonic()<deadline:
                if worker.poll() is not None:raise RuntimeError('Disposable structural worker exited during startup')
                if adapter.action('capabilities')['worker_online']:break
                time.sleep(.1)
            else:raise RuntimeError('Disposable structural worker heartbeat timeout')
            runtime=adapter.action('runtime.status');assert runtime['adapter_worker_source_equal'] and runtime['queue']['idle']
            actual=runtime['worker']['runtime'];p=actual['observed_protection']
            assert actual['pid']==worker.pid and Path(actual['source_directory']).resolve()==ROOT.resolve()
            assert Path(actual['python_executable']).resolve()==Path(sys.executable).resolve()
            assert p['verified'] and p['below_normal'] and p['active_process_limit_enabled'] and p['active_process_limit']==ACTIVE_PROCESS_LIMIT
            assert p['memory_ceiling_enabled'] and p['job_memory_ceiling_bytes']==MEMORY_CEILING
            assert p['application_memory_target_bytes']==MEMORY_TARGET
            transport=digest(adapter.rpc('tools/list',{}));assert len(adapter.rpc('tools/list',{})['tools'])==4
            scripted={}
            for name,data in exports().items():
                if not name.startswith('examples/') or name.endswith('bounded_study.json'):continue
                req=json.loads(data)['configuration']['request'];r=adapter.action(req['action'],req['payload'])
                assert r['engine']=='machine-combat-1';scripted[Path(name).stem]=r
            assert scripted['qv_fuel']['state']['resources'][0]['total']==81
            assert scripted['autonomous_fuel']['state']['resources'][0]['total']==60
            assert scripted['structural_failure']['state']['bodies']['mech']['hp']==278
            assert not scripted['remote_link_expiry']['state']['guard_links']
            def await_job(job):
                deadline=time.monotonic()+60
                while time.monotonic()<deadline:
                    s=adapter.action('job.status',dict(job_id=job))
                    if s['state']=='completed':return adapter.action('job.results',dict(job_id=job))
                    if s['state'] in ('failed','cancelled'):raise RuntimeError(s)
                    time.sleep(.1)
                raise RuntimeError('Bounded disposable machine study timeout')
            p=plan();job=adapter.action('machine.combat.job.submit',dict(plan=p))['job_id'];first=await_job(job)
            repeated=await_job(adapter.action('machine.combat.job.submit',dict(plan=p))['job_id'])
            assert first['simulation_sha256']==repeated['simulation_sha256'] and all(c['totals_valid'] for c in first['cases'])
            assert adapter.action('job.results',dict(job_id=job,view='receipts'))['items'][0]['machines']
            p=plan(32);p['max_rounds']=2
            cancelled=adapter.action('machine.combat.job.submit',dict(plan=p))['job_id']
            assert adapter.action('job.cancel',dict(job_id=cancelled))['state']=='cancelled'
            adapter.action('job.resume',dict(job_id=cancelled));resumed=await_job(cancelled)
            whole=await_job(adapter.action('machine.combat.job.submit',dict(plan=p))['job_id'])
            assert resumed['simulation_sha256']==whole['simulation_sha256']
            adapter.close();adapter=Adapter(env)
            assert adapter.action('job.results',dict(job_id=job))['simulation_sha256']==first['simulation_sha256']
            assert digest(adapter.rpc('tools/list',{}))==transport
            print(canonical(dict(verification='Actual disposable Windows machine-combat worker; not installed deployment',
                repeated_digest=first['simulation_sha256'],cancel_resume_equal=True,history_after_restart_equal=True,
                transport_unchanged=True,native_protections_observed=True,scripted_cases=5)))
        finally:
            if adapter:adapter.close()
            if worker.poll() is None:worker.terminate()
            worker.wait(timeout=10)


def main():
    for name,data in exports().items():
        if (ROOT/name).read_text(encoding='utf-8')!=data:raise ValueError('Export drift: '+name)
    if '--external-schemas' in sys.argv:
        from jsonschema import Draft202012Validator
        from combat_lab.machine_combat_schema import schema
        for section in ('scene','script','plan'):Draft202012Validator.check_schema(schema(section))
        for name,data in exports().items():
            if not name.startswith('examples/'):continue
            req=json.loads(data)['configuration']['request'];payload=req['payload']
            section='plan' if req['action'].endswith('job.submit') else 'script';instance=payload['plan'] if section=='plan' else payload
            validator=Draft202012Validator(schema(section));validator.validate(instance)
            assert not validator.is_valid(dict(instance,unsupported_field=True))
        print('Independent Draft 2020-12 machine schemas and six examples validated.')
    for pattern in ('test_machine_combat.py','test_machine_jobs.py'):
        subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-p',pattern,'-q'],cwd=ROOT,check=True)
    if os.name=='nt':protected()
    else:print('Portable machine combat checks pass; native protected-worker checks require Windows.')


if __name__=='__main__':main()
