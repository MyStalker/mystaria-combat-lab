"""Disposable Windows worker acceptance; never touches the installed service."""
from pathlib import Path
from queue import Queue, Empty
from threading import Thread
from uuid import uuid4
import json,os,subprocess,sys,tempfile,time

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.resources import ACTIVE_PROCESS_LIMIT,MEMORY_CEILING,MEMORY_TARGET
from combat_lab.engine import canonical
from combat_lab.powered_jobs import digest
from combat_lab.technology_combat_fixtures import plan
from scripts.build_technology_combat_examples import exports


class Adapter:
    def __init__(self,env):
        self.process=subprocess.Popen([sys.executable,str(ROOT/'run_mcp.py')],cwd=ROOT,env=env,
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,encoding='utf-8')
        self.lines=Queue();self.counter=0
        def read():
            for line in self.process.stdout:self.lines.put(line)
            self.lines.put(None)
        self.reader=Thread(target=read,daemon=True);self.reader.start()

    def rpc(self,method,params):
        self.counter+=1
        self.process.stdin.write(canonical(dict(jsonrpc='2.0',id=self.counter,method=method,params=params))+'\n')
        self.process.stdin.flush()
        try:line=self.lines.get(timeout=20)
        except Empty:raise RuntimeError('Disposable MCP response deadline exceeded')
        if line is None:raise RuntimeError('Disposable MCP exited before response')
        r=json.loads(line)
        if 'error' in r:raise RuntimeError(r['error'])
        return r['result']

    def action(self,action,payload=None):
        args=dict(experiment_id=str(uuid4()),experiment_type='hp_d20_duel_v1',seed=0,trials=1,
            configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action=action,payload=payload or {})))
        r=self.rpc('tools/call',dict(name='submit_experiment',arguments=args))
        if r.get('isError'):raise RuntimeError(r)
        return json.loads(r['content'][0]['text'])

    def close(self):
        if self.process.poll() is None:self.process.terminate()
        self.process.wait(timeout=10);self.reader.join(timeout=2)
        self.process.stdin.close();self.process.stdout.close()


def protected():
    with tempfile.TemporaryDirectory(prefix='mystaria-tech-effects-') as temporary:
        env=dict(os.environ,LOCALAPPDATA=temporary)
        worker=subprocess.Popen([sys.executable,'-m','combat_lab.worker'],cwd=ROOT,env=env,
            stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        adapter=None
        try:
            adapter=Adapter(env)
            deadline=time.monotonic()+15
            while time.monotonic()<deadline:
                if worker.poll() is not None:raise RuntimeError('Disposable protected worker exited at startup')
                if adapter.action('capabilities')['worker_online']:break
                time.sleep(.1)
            else:raise RuntimeError('Disposable protected worker heartbeat deadline exceeded')
            runtime=adapter.action('runtime.status')
            assert runtime['adapter_worker_source_equal'] and runtime['queue']['idle']
            actual=runtime['worker']['runtime'];protection=actual['observed_protection']
            assert actual['pid']==worker.pid
            assert Path(actual['python_executable']).resolve()==Path(sys.executable).resolve()
            assert Path(actual['source_directory']).resolve()==ROOT.resolve()
            assert protection['verified'] and protection['below_normal']
            assert protection['active_process_limit_enabled'] and protection['active_process_limit']==ACTIVE_PROCESS_LIMIT
            assert protection['memory_ceiling_enabled'] and protection['job_memory_ceiling_bytes']==MEMORY_CEILING
            assert protection['application_memory_target_bytes']==MEMORY_TARGET
            transport=digest(adapter.rpc('tools/list',{}))
            assert len(adapter.rpc('tools/list',{})['tools'])==4
            for name,data in exports().items():
                if not name.startswith('examples/') or name.endswith('bounded_study.json'):continue
                req=json.loads(data)['configuration']['request']
                out=adapter.action(req['action'],req['payload']);assert out['engine']=='technology-combat-1'
            def await_job(job):
                deadline=time.monotonic()+60
                while time.monotonic()<deadline:
                    status=adapter.action('job.status',dict(job_id=job))
                    if status['state']=='completed':return adapter.action('job.results',dict(job_id=job))
                    if status['state'] in ('failed','cancelled'):raise RuntimeError(status)
                    time.sleep(.1)
                raise RuntimeError('Disposable technology study deadline exceeded')
            p=plan();job=adapter.action('technology.combat.job.submit',dict(plan=p))['job_id'];first=await_job(job)
            second=await_job(adapter.action('technology.combat.job.submit',dict(plan=p))['job_id'])
            assert first['simulation_sha256']==second['simulation_sha256']
            assert all(c['totals_valid'] for c in first['cases'])
            assert adapter.action('job.results',dict(job_id=job,view='receipts'))['items']
            p=plan(64);p['max_rounds']=4
            cancelled=adapter.action('technology.combat.job.submit',dict(plan=p))['job_id']
            assert adapter.action('job.cancel',dict(job_id=cancelled))['state']=='cancelled'
            adapter.action('job.resume',dict(job_id=cancelled));resumed=await_job(cancelled)
            repeated=await_job(adapter.action('technology.combat.job.submit',dict(plan=p))['job_id'])
            assert resumed['simulation_sha256']==repeated['simulation_sha256']
            adapter.close();adapter=Adapter(env)
            assert adapter.action('job.results',dict(job_id=job))['simulation_sha256']==first['simulation_sha256']
            assert digest(adapter.rpc('tools/list',{}))==transport
            print(canonical(dict(verification='Actual disposable Windows technology-combat worker; no production deployment',
                repeated_digest=first['simulation_sha256'],cancel_resume_equal=True,history_after_restart_equal=True,
                transport_unchanged=True,native_protections_observed=True)))
        finally:
            if adapter:adapter.close()
            if worker.poll() is None:worker.terminate()
            worker.wait(timeout=10)


def main():
    for name,data in exports().items():
        if (ROOT/name).read_text(encoding='utf-8')!=data:raise ValueError('Export drift: '+name)
    if '--external-schemas' in sys.argv:
        from jsonschema import Draft202012Validator
        from combat_lab.technology_combat_schema import schema
        for section in ('scene','script','plan'):Draft202012Validator.check_schema(schema(section))
        for name,data in exports().items():
            if not name.startswith('examples/'):continue
            req=json.loads(data)['configuration']['request'];payload=req['payload']
            section='plan' if req['action'].endswith('job.submit') else 'script'
            instance=payload['plan'] if section=='plan' else payload
            validator=Draft202012Validator(schema(section));validator.validate(instance)
            assert not validator.is_valid(dict(instance,unsupported_field=True))
        print('Independent Draft 2020-12 schemas and all four examples validated.')
    subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-p','test_technology_combat*.py','-q'],cwd=ROOT,check=True)
    if os.name=='nt':protected()
    else:print('Portable checks pass; actual protected-worker acceptance requires Windows.')


if __name__=='__main__':main()
