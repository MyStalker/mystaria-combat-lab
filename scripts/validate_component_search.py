"""Focused typed-search tests and actual disposable Windows worker acceptance."""
from copy import deepcopy
import json,os,subprocess,sys,tempfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.resources import ACTIVE_PROCESS_LIMIT,MEMORY_CEILING,MEMORY_TARGET
from combat_lab.engine import canonical
from combat_lab.powered_jobs import digest
from combat_lab.component_search_fixtures import plan
from combat_lab.research_builds import standard_build
from scripts.build_component_search_examples import exports,resume_plan
from scripts.validate_technology_combat import Adapter


def protected():
    with tempfile.TemporaryDirectory(prefix='mystaria-component-search-') as temporary:
        env=dict(os.environ,LOCALAPPDATA=temporary)
        worker=subprocess.Popen([sys.executable,'-m','combat_lab.worker'],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);adapter=None
        try:
            adapter=Adapter(env);deadline=time.monotonic()+15
            while time.monotonic()<deadline:
                if worker.poll() is not None:raise RuntimeError('Disposable search worker exited')
                if adapter.action('capabilities')['worker_online']:break
                time.sleep(.1)
            else:raise RuntimeError('Disposable search worker heartbeat timeout')
            runtime=adapter.action('runtime.status');assert runtime['adapter_worker_source_equal'] and runtime['queue']['idle']
            actual=runtime['worker']['runtime'];protection=actual['observed_protection']
            assert actual['pid']==worker.pid and Path(actual['source_directory']).resolve()==ROOT.resolve()
            assert Path(actual['python_executable']).resolve()==Path(sys.executable).resolve()
            assert protection['verified'] and protection['below_normal'] and protection['active_process_limit_enabled'] and protection['active_process_limit']==ACTIVE_PROCESS_LIMIT
            assert protection['memory_ceiling_enabled'] and protection['job_memory_ceiling_bytes']==MEMORY_CEILING and protection['application_memory_target_bytes']==MEMORY_TARGET
            transport=digest(adapter.rpc('tools/list',{}));assert len(adapter.rpc('tools/list',{})['tools'])==4
            p=plan();p['trace_trials']=1
            prepared=adapter.action('component.search.prepare',dict(plan=p,offset=0,limit=1))
            assert prepared['executed_trials']==0 and prepared['total_candidates']==4 and prepared['planned_sequences']==16
            rejected=deepcopy(p);rejected['dimensions'][1]['values'][1]['fill']=1
            bad=adapter.action('component.search.prepare',dict(plan=rejected))
            assert bad['total_candidates']==2 and len(bad['search']['rejected'])==2
            rid=adapter.action('ruleset.create')['ruleset_id']
            assert adapter.action('build.construct',dict(ruleset_id=rid,build=standard_build('damage'),level=25))['build']
            def await_job(job):
                deadline=time.monotonic()+90
                while time.monotonic()<deadline:
                    state=adapter.action('job.status',dict(job_id=job));assert state['progress_unit']=='sequence_evaluations'
                    if state['state']=='completed':return adapter.action('job.results',dict(job_id=job,limit=4))
                    if state['state'] in ('failed','cancelled'):raise RuntimeError(state)
                    time.sleep(.1)
                raise RuntimeError('Bounded disposable component search timeout')
            job=adapter.action('component.search.job.submit',dict(plan=p))['job_id'];first=await_job(job)
            second=await_job(adapter.action('component.search.job.submit',dict(plan=p))['job_id'])
            assert first['simulation_sha256']==second['simulation_sha256'] and first['completed_sequences']==16
            assert first['search']['unique_candidates']==4 and not first['selection']['holdout_used_for_selection']
            assert all(c[phase]['totals_valid'] for c in first['cases'] for phase in ('train','validation'))
            assert adapter.action('job.results',dict(job_id=job,view='receipts',limit=1))['items'][0]['search_accounting']['component_ids']
            assert adapter.action('job.results',dict(job_id=job,view='traces',limit=1))['items'][0]
            p=resume_plan();cancelled=adapter.action('component.search.job.submit',dict(plan=p))['job_id']
            assert adapter.action('job.cancel',dict(job_id=cancelled))['state']=='cancelled'
            adapter.action('job.resume',dict(job_id=cancelled));resumed=await_job(cancelled)
            fresh=await_job(adapter.action('component.search.job.submit',dict(plan=p))['job_id'])
            assert resumed['simulation_sha256']==fresh['simulation_sha256']
            adapter.close();adapter=Adapter(env)
            assert adapter.action('job.results',dict(job_id=job))['simulation_sha256']==first['simulation_sha256']
            assert digest(adapter.rpc('tools/list',{}))==transport
            print(canonical(dict(verification='Actual disposable Windows component-search worker; not installed deployment or balance certification',
                unique_candidates=4,repeated_sequence_evaluations=16,repeated_digest=first['simulation_sha256'],
                holdout_used_for_selection=False,cancel_resume_equal=True,history_after_restart_equal=True,transport_unchanged=True,native_protections_observed=True)))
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
        from combat_lab.component_search_schema import schema
        for section in ('plan','dimension'):Draft202012Validator.check_schema(schema(section))
        validator=Draft202012Validator(schema('plan'))
        for name,text in data.items():
            if not name.startswith('examples/'):continue
            value=json.loads(text)['configuration']['request']['payload']['plan'];validator.validate(value)
            assert not validator.is_valid(dict(value,unsupported_field=True))
        print('Independent Draft 2020-12 component search contracts and four requests validated.')
    subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-p','test_component_search*.py','-q'],cwd=ROOT,check=True)
    if os.name=='nt':protected()
    else:print('Portable component search checks pass; native acceptance requires Windows.')


if __name__=='__main__':main()
