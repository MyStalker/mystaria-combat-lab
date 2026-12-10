"""Synchronized contracts and actual protected Windows enhancement controls."""
import json,os,subprocess,sys,tempfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.resources import ACTIVE_PROCESS_LIMIT,MEMORY_CEILING,MEMORY_TARGET
from combat_lab.engine import canonical
from combat_lab.powered_jobs import digest
from combat_lab.hp_projector import Session
from combat_lab.hp_projector_fixtures import scene,plan,resume_plan
from scripts.build_hp_projector_examples import exports,controls
from scripts.validate_technology_combat import Adapter
from scripts.worker_acceptance import await_job

def protected():
 with tempfile.TemporaryDirectory(prefix='mystaria-hp-projector-') as temporary:
  env=dict(os.environ,LOCALAPPDATA=temporary)
  worker=subprocess.Popen([sys.executable,'-m','combat_lab.worker'],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);adapter=None
  try:
   adapter=Adapter(env);deadline=time.monotonic()+15
   while time.monotonic()<deadline:
    if worker.poll() is not None:raise RuntimeError('Disposable projector worker exited')
    if adapter.action('capabilities')['worker_online']:break
    time.sleep(.1)
   else:raise RuntimeError('Disposable projector worker heartbeat timeout')
   runtime=adapter.action('runtime.status');assert runtime['adapter_worker_source_equal'] and runtime['queue']['idle']
   actual=runtime['worker']['runtime'];protection=actual['observed_protection']
   assert actual['pid']==worker.pid and Path(actual['source_directory']).resolve()==ROOT.resolve()
   assert Path(actual['python_executable']).resolve()==Path(sys.executable).resolve()
   assert protection['verified'] and protection['below_normal'] and protection['active_process_limit_enabled'] and protection['active_process_limit']==ACTIVE_PROCESS_LIMIT
   assert protection['memory_ceiling_enabled'] and protection['job_memory_ceiling_bytes']==MEMORY_CEILING and protection['application_memory_target_bytes']==MEMORY_TARGET
   transport=digest(adapter.rpc('tools/list',{}));assert len(adapter.rpc('tools/list',{})['tools'])==4
   assert adapter.action('hp.projector.prepare',dict(plan=plan()))['executed_trials']==0
   q=adapter.action('hp.projector.query',dict(scene=scene(output='dual_field'),query=dict(kind='field',barrier='ward')))
   assert q['committed_actions']==0 and q['preview']['types']==['physical','energy'] and q['preview']['mp_per_upkeep_and_hit']==1.5
   assert adapter.action('runtime.status')['queue']['idle']
   def wait(job):return await_job(adapter,job,worker=worker,progress_unit='projector_encounters')
   digests={};first_job=None
   for name,p in controls().items():
    job=adapter.action('hp.projector.job.submit',dict(plan=p))['job_id'];first=wait(job)
    second=wait(adapter.action('hp.projector.job.submit',dict(plan=p))['job_id'])
    assert first['simulation_sha256']==second['simulation_sha256']
    assert first['completed_encounters']==(8 if name=='resistance' else 4)
    assert all(c['totals_valid'] for c in first['cases'])
    m=first['cases'][0]['metric_totals']['pilot'];cost=float(Session(p['base']).field_cost(Session(p['base']).barrier('ward')))
    assert m['hostile_attempts']==p['trials'] and m['hostile_anchors']>0
    assert m['barrier_mp_spent']==cost*(m['barrier_upkeeps']+m['barrier_intercepts'])
    if name=='resistance':
     assert m['hostile_resists']>0 and m['hostile_attempts']==m['hostile_resists']+m['hostile_anchors']
     assert m['barrier_upkeeps']==m['hostile_anchors']
    else:
     assert m['barrier_upkeeps']==2*m['hostile_anchors'] and m['hostile_outgoing_intercepts']>0
     assert first['cases'][1]['metric_totals']['pilot']['barrier_mp_spent']==0
    if name in ('amplifier','dual_field'):assert m['barrier_buildup_reduced']>0
    if name=='dual_field':assert m['barrier_raw_prevented']>0
    if first_job is None:first_job=job
    digests[name]=first['simulation_sha256']
   p=resume_plan();cancelled=adapter.action('hp.projector.job.submit',dict(plan=p))['job_id']
   assert adapter.action('job.cancel',dict(job_id=cancelled))['state']=='cancelled'
   adapter.action('job.resume',dict(job_id=cancelled));resumed=wait(cancelled)
   fresh=wait(adapter.action('hp.projector.job.submit',dict(plan=p))['job_id']);assert resumed['simulation_sha256']==fresh['simulation_sha256']
   for view in ('receipts','traces'):assert adapter.action('job.results',dict(job_id=first_job,view=view,limit=1))['items']
   adapter.close();adapter=Adapter(env);assert adapter.action('job.results',dict(job_id=first_job))['simulation_sha256']==digests['amplifier']
   assert digest(adapter.rpc('tools/list',{}))==transport
   print(canonical(dict(verification='Actual disposable protected Windows projector enhancement worker; no connected deployment or balance claim',
    repeated_digests=digests,seed=20261206,encounters_per_control=4,resistance_encounters=8,cancel_resume_equal=True,
    history_after_restart_equal=True,native_protections_observed=True,transport_unchanged=True)))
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
  from combat_lab.hp_projector_schema import schema
  for section in ('scene','plan','query'):Draft202012Validator.check_schema(schema(section))
  for name,text in data.items():
   if not name.startswith('examples/'):continue
   payload=json.loads(text)['configuration']['request']['payload']
   for section in ('scene','plan','query'):
    if section in payload:Draft202012Validator(schema(section)).validate(payload[section])
  print('Independent Draft 2020-12 projector contracts and ten complete requests validated.')
 subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-p','test_hp_projector*.py','-q'],cwd=ROOT,check=True)
 if os.name=='nt':protected()
 else:print('Portable projector checks pass; native protected-worker acceptance requires Windows.')

if __name__=='__main__':main()
