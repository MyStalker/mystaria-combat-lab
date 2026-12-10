"""Actual disposable protected-worker acceptance; production state is untouched."""
from pathlib import Path
import json,os,subprocess,sys,tempfile,time
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.resources import ACTIVE_PROCESS_LIMIT,MEMORY_CEILING,MEMORY_TARGET
from combat_lab.engine import canonical
from combat_lab.powered_jobs import digest
from combat_lab.shared_burning_fixtures import plan
from scripts.build_shared_burning_examples import exports
from scripts.validate_technology_combat import Adapter


def protected():
    with tempfile.TemporaryDirectory(prefix='mystaria-shared-burning-') as temporary:
        env=dict(os.environ,LOCALAPPDATA=temporary)
        worker=subprocess.Popen([sys.executable,'-m','combat_lab.worker'],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);adapter=None
        try:
            adapter=Adapter(env);deadline=time.monotonic()+15
            while time.monotonic()<deadline:
                if worker.poll() is not None:raise RuntimeError('Disposable interface worker exited')
                if adapter.action('capabilities')['worker_online']:break
                time.sleep(.1)
            else:raise RuntimeError('Disposable interface worker heartbeat timeout')
            runtime=adapter.action('runtime.status');assert runtime['adapter_worker_source_equal'] and runtime['queue']['idle']
            actual=runtime['worker']['runtime'];protection=actual['observed_protection']
            assert actual['pid']==worker.pid and Path(actual['source_directory']).resolve()==ROOT.resolve()
            assert Path(actual['python_executable']).resolve()==Path(sys.executable).resolve()
            assert protection['verified'] and protection['below_normal'] and protection['active_process_limit_enabled'] and protection['active_process_limit']==ACTIVE_PROCESS_LIMIT
            assert protection['memory_ceiling_enabled'] and protection['job_memory_ceiling_bytes']==MEMORY_CEILING and protection['application_memory_target_bytes']==MEMORY_TARGET
            transport=digest(adapter.rpc('tools/list',{}));assert len(adapter.rpc('tools/list',{})['tools'])==4
            cases={}
            for name,text in exports().items():
                if not name.startswith('examples/') or name.endswith('bounded_study.json'):continue
                req=json.loads(text)['configuration']['request'];cases[Path(name).stem]=adapter.action(req['action'],req['payload'])
            assert cases['personal_cadence']['state']['bodies']['pilot']['hp']==73
            assert len(cases['shared_burning']['trace'][-1]['burning_ticks'])==2
            assert not cases['qualified_douse']['state']['conditions']['mech']['entries']
            assert not cases['severity_downgrade']['trace'][5]['burning_ticks'] and len(cases['severity_downgrade']['trace'][-1]['burning_ticks'])==2
            guard=cases['guard_absorption']['state']['guards']['pilot'];assert guard['state']=='active' and guard['remaining']==167
            def await_job(job):
                deadline=time.monotonic()+60
                while time.monotonic()<deadline:
                    state=adapter.action('job.status',dict(job_id=job))
                    if state['state']=='completed':return adapter.action('job.results',dict(job_id=job))
                    if state['state'] in ('failed','cancelled'):raise RuntimeError(state)
                    time.sleep(.1)
                raise RuntimeError('Bounded disposable interface study timeout')
            p=plan();job=adapter.action('shared.burning.job.submit',dict(plan=p))['job_id'];first=await_job(job)
            second=await_job(adapter.action('shared.burning.job.submit',dict(plan=p))['job_id'])
            assert first['simulation_sha256']==second['simulation_sha256'] and all(c['totals_valid'] for c in first['cases'])
            assert adapter.action('job.results',dict(job_id=job,view='receipts'))['items'][0]['burning_sources']
            p=plan(32);p['max_rounds']=2
            cancelled=adapter.action('shared.burning.job.submit',dict(plan=p))['job_id'];assert adapter.action('job.cancel',dict(job_id=cancelled))['state']=='cancelled'
            adapter.action('job.resume',dict(job_id=cancelled));resumed=await_job(cancelled)
            fresh=await_job(adapter.action('shared.burning.job.submit',dict(plan=p))['job_id']);assert resumed['simulation_sha256']==fresh['simulation_sha256']
            adapter.close();adapter=Adapter(env)
            assert adapter.action('job.results',dict(job_id=job))['simulation_sha256']==first['simulation_sha256']
            assert digest(adapter.rpc('tools/list',{}))==transport
            print(canonical(dict(verification='Actual disposable Windows shared-burning worker; not installed deployment',repeated_digest=first['simulation_sha256'],
                cancel_resume_equal=True,history_after_restart_equal=True,transport_unchanged=True,native_protections_observed=True,scripted_or_construction_cases=len(cases))))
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
        from combat_lab.shared_burning_schema import schema
        for section in ('scene','script','plan'):Draft202012Validator.check_schema(schema(section))
        for name,text in data.items():
            if not name.startswith('examples/'):continue
            req=json.loads(text)['configuration']['request'];payload=req['payload']
            section='plan' if req['action'].endswith('job.submit') else 'script'
            value=payload['plan'] if section=='plan' else payload;v=Draft202012Validator(schema(section));v.validate(value)
            assert not v.is_valid(dict(value,unsupported_field=True))
        print('Independent Draft 2020-12 shared-burning contracts and six examples validated.')
    subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-p','test_shared_burning*.py','-q'],cwd=ROOT,check=True)
    if os.name=='nt':protected()
    else:print('Portable interface checks pass; native protected-worker verification requires Windows.')


if __name__=='__main__':main()
