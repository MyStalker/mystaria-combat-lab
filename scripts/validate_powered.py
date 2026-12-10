"""Portable checks plus real disposable Windows worker/MCP verification.

Never opens the installed queue, launcher, tunnel or authentication state.
"""
from contextlib import closing
from copy import deepcopy
from pathlib import Path
import json,os,subprocess,sys,tempfile,time
from uuid import uuid4

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.resources import ACTIVE_PROCESS_LIMIT,MEMORY_CEILING,MEMORY_TARGET
from scripts.build_powered_examples import exports
from combat_lab.engine import canonical
from combat_lab.powered_fixtures import script,plan,comparison_plan
from combat_lab.powered_combat import resolve_script
from combat_lab.powered_jobs import prepare,digest


def protected():
    with tempfile.TemporaryDirectory(prefix='mystaria-powered-') as temporary:
        env=dict(os.environ,LOCALAPPDATA=temporary)
        worker=subprocess.Popen([sys.executable,'-m','combat_lab.worker'],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        def start_adapter():
            return subprocess.Popen([sys.executable,str(ROOT/'run_mcp.py')],cwd=ROOT,env=env,
                stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8')
        adapter=start_adapter();counter=0
        def rpc(method,params):
            nonlocal counter
            counter+=1;adapter.stdin.write(canonical(dict(jsonrpc='2.0',id=counter,method=method,params=params))+'\n');adapter.stdin.flush()
            r=json.loads(adapter.stdout.readline())
            if 'error' in r:raise RuntimeError(r['error'])
            return r['result']
        def action(name,payload=None):
            args=dict(experiment_id=str(uuid4()),experiment_type='hp_d20_duel_v1',seed=0,trials=1,
                configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action=name,payload=payload or {})))
            r=rpc('tools/call',dict(name='submit_experiment',arguments=args))
            if r.get('isError'):raise RuntimeError(r)
            return json.loads(r['content'][0]['text'])
        def await_job(job):
            deadline=time.monotonic()+60
            while time.monotonic()<deadline:
                status=action('job.status',dict(job_id=job))
                if status['state']=='completed':return action('job.results',dict(job_id=job))
                if status['state'] in ('failed','cancelled'):raise RuntimeError(status)
                time.sleep(.1)
            raise RuntimeError('Bounded powered protected-worker timeout')
        try:
            deadline=time.monotonic()+15
            while time.monotonic()<deadline:
                if action('capabilities')['worker_online']:break
                time.sleep(.1)
            transport=digest(rpc('tools/list',{}));assert len(rpc('tools/list',{})['tools'])==4
            runtime=action('runtime.status')
            assert runtime['queue']['idle'] and runtime['adapter_worker_source_equal']
            actual=runtime['worker']['runtime'];assert actual['pid']==worker.pid
            assert Path(actual['python_executable']).resolve()==Path(sys.executable).resolve()
            assert Path(actual['source_directory']).resolve()==ROOT.resolve()
            protection=actual['observed_protection']
            assert protection['verified'] and protection['below_normal'],protection
            assert protection['active_process_limit_enabled'] and protection['active_process_limit']==ACTIVE_PROCESS_LIMIT,protection
            assert protection['memory_ceiling_enabled'] and protection['job_memory_ceiling_bytes']==MEMORY_CEILING,protection
            assert protection['application_memory_target_bytes']==MEMORY_TARGET,protection
            trace=action('powered.resolve',script())
            assert [e['effective_ap'] for e in trace['trace']]==[28,56,56,56]
            p=plan(4)
            first_id=action('powered.job.submit',dict(plan=p))['job_id'];first=await_job(first_id)
            second=await_job(action('powered.job.submit',dict(plan=p))['job_id'])
            assert first['simulation_sha256']==second['simulation_sha256']
            assert all(c['totals_valid'] for c in first['cases'])
            assert action('job.results',dict(job_id=first_id,view='receipts'))['items'][0]['construction']['assemblies'][0]['finished_weight']==8.25
            assert action('job.results',dict(job_id=first_id,view='traces'))['items'][0]
            # Cancel a sufficiently large but bounded job and resume its saved batches.
            p=plan(64);p['cases']=p['cases'][:1]
            job=action('powered.job.submit',dict(plan=p))['job_id']
            cancelled=action('job.cancel',dict(job_id=job))
            assert cancelled['state']=='cancelled',cancelled
            action('job.resume',dict(job_id=job));resumed=await_job(job)
            repeated=await_job(action('powered.job.submit',dict(plan=p))['job_id'])
            assert resumed['simulation_sha256']==repeated['simulation_sha256']
            # A small actual worker prototype screen is validation, not a balance verdict.
            screen=await_job(action('powered.job.submit',dict(plan=comparison_plan(16)))['job_id'])
            assert len(screen['cases'])==6 and all(c['totals_valid'] for c in screen['cases'])
            adapter.terminate();adapter.wait(timeout=10)
            for stream in (adapter.stdin,adapter.stdout,adapter.stderr):stream.close()
            adapter=start_adapter()
            assert action('job.results',dict(job_id=first_id))['simulation_sha256']==first['simulation_sha256']
            assert digest(rpc('tools/list',{}))==transport
            print(canonical(dict(verification='Actual disposable Windows protected worker and MCP stdio; not installed deployment',
                repeated_digest=first['simulation_sha256'],cancel_resume_equal=True,adapter_restart_equal=True,
                transport_unchanged=True,screen_encounters=96,screen=[dict(label=c['label'],wins=c['wins'],ci95=c['ci95']) for c in screen['cases']],
                limitation='QI conditional prototypes and explicit policies only; not the requested complete L5–100 matrix or full equipment qualification')))
        finally:
            adapter.terminate();worker.terminate();adapter.wait(timeout=10);worker.wait(timeout=10)
            for stream in (adapter.stdin,adapter.stdout,adapter.stderr):
                if stream and not stream.closed:stream.close()


def main():
    for name,text in exports().items():
        if (ROOT/name).read_text(encoding='utf-8')!=text:raise ValueError('Export out of sync: '+name)
    trace=resolve_script(script());assert [e['effective_ap'] for e in trace['trace']]==[28,56,56,56]
    prepare(comparison_plan())
    subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-p','test_powered.py','-q'],cwd=ROOT,check=True)
    if os.name=='nt':protected()
    else:print('Portable powered checks passed; native Windows protected-worker checks deferred to Windows CI.')


if __name__=='__main__':main()
