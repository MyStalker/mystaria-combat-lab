"""Disposable correctness checks only. Never connect to the user's live queue."""
from pathlib import Path
import json, os, subprocess, sys, tempfile, time
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.resources import ACTIVE_PROCESS_LIMIT,MEMORY_CEILING,MEMORY_TARGET
from combat_lab.engine import canonical
from combat_lab.powered_jobs import digest
from combat_lab.hp_defense_fixtures import scene,plan,resume_plan
from scripts.build_hp_defense_examples import exports,controls
from scripts.validate_technology_combat import Adapter
from scripts.worker_acceptance import await_job

def protected():
    with tempfile.TemporaryDirectory(prefix='mystaria-defense-') as temporary:
        env=dict(os.environ,LOCALAPPDATA=temporary)
        log=open(Path(temporary)/'worker-stderr.log','w+',encoding='utf-8',errors='replace')
        worker=subprocess.Popen([sys.executable,'-m','combat_lab.worker'],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=log)
        adapter=None
        try:
            adapter=Adapter(env);deadline=time.monotonic()+15
            while time.monotonic()<deadline:
                if worker.poll() is not None:raise RuntimeError('Disposable combined-defense worker exited')
                if adapter.action('capabilities')['worker_online']:break
                time.sleep(.1)
            else:raise RuntimeError('Disposable combined-defense worker heartbeat timeout')
            runtime=adapter.action('runtime.status');assert runtime['adapter_worker_source_equal'] and runtime['queue']['idle']
            actual=runtime['worker']['runtime'];p=actual['observed_protection']
            assert actual['pid']==worker.pid and Path(actual['source_directory']).resolve()==ROOT.resolve()
            assert Path(actual['python_executable']).resolve()==Path(sys.executable).resolve()
            assert p['verified'] and p['below_normal'] and p['active_process_limit_enabled'] and p['active_process_limit']==ACTIVE_PROCESS_LIMIT
            assert p['memory_ceiling_enabled'] and p['job_memory_ceiling_bytes']==MEMORY_CEILING and p['application_memory_target_bytes']==MEMORY_TARGET
            transport=digest(adapter.rpc('tools/list',{}));assert len(adapter.rpc('tools/list',{})['tools'])==4
            assert adapter.action('hp.defense.prepare',dict(plan=plan()))['executed_trials']==0
            q=adapter.action('hp.defense.query',dict(scene=scene(),query=dict(kind='loadout',rig='loadout',selections=[dict(projector='hl_armor',form='medium'),dict(projector='hl_shield',form='medium'),dict(projector='hl_weapon',form='sword')])))
            assert q['preview']['mp_per_round']==1.5 and q['committed_actions']==0
            assert adapter.action('runtime.status')['queue']['idle']
            def wait(job):return await_job(adapter,job,worker=worker,progress_unit='defense_encounters')
            digests={};first_job=None
            for name,plan_value in controls().items():
                job=adapter.action('hp.defense.job.submit',dict(plan=plan_value))['job_id'];a=wait(job)
                b=wait(adapter.action('hp.defense.job.submit',dict(plan=plan_value))['job_id'])
                assert a['simulation_sha256']==b['simulation_sha256'] and a['completed_encounters']==8
                assert all(c['totals_valid'] for c in a['cases'])
                m=a['cases'][0]['metric_totals']['pilot'];assert m['hardlight_controls']>0 and m['hardlight_mp_spent']>0 and m['barrier_intercepts']>0 and m['hardlight_absorbed']>0
                assert a['cases'][3]['metric_totals']['pilot']['hardlight_mp_spent']==0
                if first_job is None:first_job=job
                digests[name]=a['simulation_sha256']
            pv=resume_plan();cancelled=adapter.action('hp.defense.job.submit',dict(plan=pv))['job_id']
            assert adapter.action('job.cancel',dict(job_id=cancelled))['state']=='cancelled'
            adapter.action('job.resume',dict(job_id=cancelled));resumed=wait(cancelled)
            fresh=wait(adapter.action('hp.defense.job.submit',dict(plan=pv))['job_id']);assert resumed['simulation_sha256']==fresh['simulation_sha256']
            for view in ('receipts','traces'):assert adapter.action('job.results',dict(job_id=first_job,view=view,limit=1))['items']
            adapter.close();adapter=Adapter(env)
            assert adapter.action('job.results',dict(job_id=first_job))['simulation_sha256']==next(iter(digests.values()))
            assert digest(adapter.rpc('tools/list',{}))==transport
            print(canonical(dict(verification='Actual disposable protected Windows combined-defense worker; no connected deployment or balance claim',repeated_digests=digests,seed=20261207,encounters_per_control=8,cancel_resume_equal=True,history_after_restart_equal=True,native_protections_observed=True,transport_unchanged=True)))
        except BaseException:
            # Disposable worker diagnostics only: exit code and its own stderr.
            log.flush();log.seek(0);print('Disposable worker exit code:',worker.poll(),'\n'+log.read()[-8000:],file=sys.stderr);raise
        finally:
            if adapter:adapter.close()
            if worker.poll() is None:worker.terminate()
            worker.wait(timeout=10);log.close()

def main():
    data=exports()
    for name,text in data.items():
        if (ROOT/name).read_text(encoding='utf-8')!=text:raise ValueError('Export drift: '+name)
    if '--external-schemas' in sys.argv:
        from jsonschema import Draft202012Validator
        from combat_lab.hp_defense_schema import schema
        for section in ('scene','plan','query'):Draft202012Validator.check_schema(schema(section))
        for name,text in data.items():
            if not name.startswith('examples/'):continue
            payload=json.loads(text)['configuration']['request']['payload']
            for section in ('scene','plan','query'):
                if section in payload:Draft202012Validator(schema(section)).validate(payload[section])
        print('Independent combined-defense schemas and eight complete requests validated.')
    subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-p','test_hp_defense*.py','-q'],cwd=ROOT,check=True)
    if os.name=='nt':protected()
    else:print('Portable combined-defense checks pass; native protected-worker acceptance requires Windows.')

if __name__=='__main__':main()
