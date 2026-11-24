"""Disposable Windows protected-worker research acceptance, actual MCP stdio calls."""
from contextlib import closing
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from uuid import uuid4
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab import VERSION
from combat_lab.engine import canonical
from combat_lab.research_rules import hp_candidate
from combat_lab.research_builds import standard_build
from combat_lab.research_jobs import digest


def command(action,payload=None):
    return dict(experiment_id=str(uuid4()),experiment_type='hp_d20_duel_v1',seed=0,trials=1,
        configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action=action,payload=payload or {})))


def main():
    if os.name!='nt':raise SystemExit('Native Windows protected worker is required')
    with tempfile.TemporaryDirectory(prefix='mystaria-research-') as temporary:
        env=dict(os.environ,LOCALAPPDATA=temporary)
        worker=subprocess.Popen([sys.executable,'-m','combat_lab.worker'],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        adapter=subprocess.Popen([sys.executable,str(ROOT/'run_mcp.py')],cwd=ROOT,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8')
        request_id=0
        def rpc(method,params):
            nonlocal request_id
            request_id+=1
            adapter.stdin.write(canonical(dict(jsonrpc='2.0',id=request_id,method=method,params=params))+'\n');adapter.stdin.flush()
            response=json.loads(adapter.stdout.readline())
            if 'error' in response:raise RuntimeError(response['error'])
            return response['result']
        def invoke(args):
            out=rpc('tools/call',dict(name='submit_experiment',arguments=args))
            if out.get('isError'):raise RuntimeError(out)
            return json.loads(out['content'][0]['text'])
        def action(name,payload=None):return invoke(command(name,payload))
        def await_job(job):
            deadline=time.monotonic()+60
            while time.monotonic()<deadline:
                s=action('job.status',dict(job_id=job))
                if s['state']=='completed':return action('job.results',dict(job_id=job))
                if s['state'] in ('failed','cancelled'):raise RuntimeError(s)
                time.sleep(.1)
            raise RuntimeError('Bounded protected-worker test timed out')
        try:
            discovery=rpc('tools/list',{});assert len(discovery['tools'])==4
            before=digest(discovery['tools'][0]['inputSchema'])
            deadline=time.monotonic()+15
            while time.monotonic()<deadline:
                cap=action('capabilities')
                if cap['worker_online']:break
                time.sleep(.1)
            assert cap['adapter_version']==cap['worker_version']==VERSION
            baseline=action('ruleset.create')['ruleset_id']
            changes=[dict(op='set',path=['formulas','natural_hp'],value=hp_candidate('gentle')['formulas']['natural_hp']),
                dict(op='set',path=['formulas','hp_nominal'],value=dict(op='marginal',value=dict(ref='rank.hp'),bands=[[4,30],[None,15]])),
                dict(op='set',path=['price_formulas','hp'],value=dict(op='ceil',args=[dict(op='add',args=[1,dict(op='div',args=[dict(ref='rank'),4])])])),
                dict(op='set',path=['properties','deflection'],value=dict(weight=0,cost=5,requirements=True,excludes=[],modifiers=[
                    dict(stat='armor',mode='mul',value=.5,when=True),dict(stat='evasion',mode='add',value=3,when=True)])),
                dict(op='set',path=['triggers'],value=[dict(name='early-guard',event='turn_start',when=dict(op='le',args=[dict(ref='event.round'),2]),max_per_combat=2,
                    effects=[dict(target='self',field='armor',mode='add',value=1,duration=1)])])]
            modified=action('ruleset.patch',dict(ruleset_id=baseline,changes=changes))['ruleset_id']
            action('checkpoint.set',dict(name='acceptance-control',ruleset_id=baseline,expected_revision=0,tags=['experimental']))
            builds=[standard_build(a) for a in ('damage','accuracy','evasion','health','armor','generalist')];builds[4]['properties']=['deflection']
            action('build.construct',dict(ruleset_id=modified,build=builds[4],level=25))
            from scripts.build_research_examples import examples
            substitution=invoke(examples()['substitution'])['build']['receipt']['substitution'][0]
            assert substitution['ranks_removed']==4 and substitution['exact_tp_saved']>0
            plan=dict(kind='tournament',levels=[25,100],trials=4,seed=42,max_rounds=100,max_encounters=1000,builds=builds)
            job=action('job.submit',dict(ruleset_id=modified,plan=plan))['job_id'];first=await_job(job)
            second=await_job(action('job.submit',dict(ruleset_id=modified,plan=plan))['job_id'])
            assert first['simulation_sha256']==second['simulation_sha256'] and first['consistency_valid']
            assert len(first['ladders'])==2
            action('job.compare',dict(job_id=job,baseline_id=job))
            optimize=deepcopy(plan);optimize.update(kind='optimize',levels=[25],optimization=dict(base=standard_build('damage'),max_candidates=2,candidates=[standard_build('generalist')]))
            optimized=await_job(action('job.submit',dict(ruleset_id=modified,plan=optimize))['job_id'])
            assert optimized['optimization']['selected_using'].startswith('training seed only')
            assert digest(rpc('tools/list',{})['tools'][0]['inputSchema'])==before
            # An interrupted/restarted adapter can still retrieve the persistent completed result.
            adapter.terminate();adapter.wait(timeout=10)
            adapter=subprocess.Popen([sys.executable,str(ROOT/'run_mcp.py')],cwd=ROOT,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8')
            assert action('job.results',dict(job_id=job))['simulation_sha256']==first['simulation_sha256']
            print(canonical(dict(engine_version=VERSION,verification='disposable Windows protected worker and actual MCP stdio; not connected deployment',
                schema_unchanged=True,repeat_matched=True,tournament_digest=first['simulation_sha256'],optimizer_independent_validation=True,adapter_restart_preserved=True,exact_tp_substitution=True)))
        finally:
            adapter.terminate();worker.terminate()
            adapter.wait(timeout=10);worker.wait(timeout=10)
            for stream in (adapter.stdin,adapter.stdout,adapter.stderr):
                if stream:stream.close()

if __name__=='__main__':main()
