from contextlib import closing
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4
import json, time, unittest
from combat_lab import VERSION, mcp, store
from combat_lab.engine import canonical
from combat_lab.hp_hardlight_fixtures import scene, plan, resume_plan
from combat_lab.hp_hardlight_jobs import simulate
from combat_lab.training_batch import source_provenance

def request(action,payload=None,identifier=None):
    return dict(experiment_id=identifier or str(uuid4()),experiment_type='hp_d20_duel_v1',seed=0,trials=1,
        configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action=action,payload=payload or {})))

def online(db,extensions=None):
    db.execute('INSERT OR REPLACE INTO worker VALUES (1,?)',(time.time(),))
    db.execute("INSERT OR REPLACE INTO worker_capabilities VALUES (1,'research-1')")
    source=dict(source_provenance(),extensions=extensions if extensions is not None else ['powered-1','encounter-1','hp-spatial-1','hp-hardlight-1'])
    db.execute('INSERT OR REPLACE INTO worker_runtime VALUES (1,?,?)',(VERSION,canonical(source)));db.commit()

class HardlightJobTests(unittest.TestCase):
    def test_read_only_query_prepare_and_specification_never_queue_or_record_mutations(self):
        with TemporaryDirectory() as t,closing(store.connect(Path(t))) as db:
            before=canonical(mcp.TOOLS)
            r=mcp.call(db,'submit_experiment',request('hp.hardlight.query',dict(scene=scene(),query=dict(kind='loadout',rig='loadout',selections=[dict(projector='hl_weapon',form='sword')]))))
            self.assertEqual(r['preview']['mp_per_round'],.5);self.assertEqual(r['committed_actions'],0)
            self.assertEqual(mcp.call(db,'submit_experiment',request('hp.hardlight.prepare',dict(plan=plan())))['executed_trials'],0)
            self.assertEqual(mcp.call(db,'submit_experiment',request('hp.hardlight.specification'))['engine'],'hp-hardlight-1')
            self.assertEqual(db.execute('SELECT count(*) FROM jobs').fetchone()[0],0)
            self.assertEqual(db.execute('SELECT count(*) FROM research_commands').fetchone()[0],0)
            self.assertEqual(canonical(mcp.TOOLS),before)

    def test_actual_seeded_cases_repeat_with_real_fuel_and_shield_metrics(self):
        a=simulate(dict(plan=plan()),lambda n:True);b=simulate(dict(plan=plan()),lambda n:True)
        self.assertEqual(a['simulation_sha256'],b['simulation_sha256'])
        self.assertEqual(a['completed_encounters'],4)
        self.assertTrue(all(c['summary']['totals_valid'] for c in a['cases']))
        active=a['cases'][0]['summary']['metric_totals']['pilot'];inactive=a['cases'][1]['summary']['metric_totals']['pilot']
        self.assertGreater(active['hardlight_controls'],0);self.assertGreater(active['hardlight_absorbed'],0)
        self.assertGreater(active['attempts'],0);self.assertEqual(inactive['hardlight_mp_spent'],0)
        self.assertEqual(active['hardlight_mp_spent'],1.5*(active['hardlight_controls']+active['hardlight_upkeeps']))

    def test_checkpoint_cancel_resume_equals_fresh_plan_and_bad_batches_reject(self):
        p=resume_plan();saved={}
        r=simulate(dict(plan=p),lambda n:n<16,lambda i:deepcopy(saved.get(i)),lambda i,a:saved.__setitem__(i,deepcopy(a)))
        self.assertIsNone(r);self.assertEqual(saved[0]['completed'],16)
        resumed=simulate(dict(plan=p),lambda n:True,lambda i:deepcopy(saved.get(i)))
        self.assertEqual(resumed['simulation_sha256'],simulate(dict(plan=p),lambda n:True)['simulation_sha256'])
        for change in [dict(completed=1),dict(configuration_sha256='bad'),dict(case='wrong')]:
            bad=deepcopy(saved);bad[0].update(change)
            with self.assertRaises(ValueError):simulate(dict(plan=p),lambda n:True,lambda i:bad.get(i))

    def test_stale_worker_or_missing_extension_rejects(self):
        with TemporaryDirectory() as t,closing(store.connect(Path(t))) as db:
            with self.assertRaises(ValueError):mcp.call(db,'submit_experiment',request('hp.hardlight.job.submit',dict(plan=plan())))
            online(db,extensions=['powered-1','encounter-1','hp-spatial-1'])
            with self.assertRaisesRegex(ValueError,'hp-hardlight'):mcp.call(db,'submit_experiment',request('hp.hardlight.job.submit',dict(plan=plan())))
            self.assertEqual(db.execute('SELECT count(*) FROM jobs').fetchone()[0],0)

    def test_idempotent_submit_cancel_resume_and_immutable_config(self):
        with TemporaryDirectory() as t,closing(store.connect(Path(t))) as db:
            online(db);args=request('hp.hardlight.job.submit',dict(plan=plan()));job=args['experiment_id']
            first=mcp.call(db,'submit_experiment',args);self.assertEqual(mcp.call(db,'submit_experiment',args),first)
            self.assertEqual(first['progress_unit'],'hardlight_encounters')
            self.assertEqual(db.execute('SELECT count(*) FROM jobs').fetchone()[0],1)
            self.assertEqual(mcp.call(db,'submit_experiment',request('job.cancel',dict(job_id=job)))['state'],'cancelled')
            self.assertEqual(mcp.call(db,'submit_experiment',request('job.resume',dict(job_id=job)))['state'],'queued')
            mcp.call(db,'submit_experiment',request('job.cancel',dict(job_id=job)))
            spec=json.loads(db.execute('SELECT spec FROM jobs WHERE id=?',(job,)).fetchone()[0]);spec['plan']['seed']+=1
            db.execute('UPDATE jobs SET spec=? WHERE id=?',(canonical(spec),job));db.commit()
            with self.assertRaises(ValueError):mcp.call(db,'submit_experiment',request('job.resume',dict(job_id=job)))

    def test_bounded_result_pages_survive_database_reopen(self):
        p=plan();r=simulate(dict(plan=p),lambda n:True)
        with TemporaryDirectory() as t:
            root=Path(t)
            with closing(store.connect(root)) as db:
                online(db);a=request('hp.hardlight.job.submit',dict(plan=p));job=a['experiment_id'];mcp.call(db,'submit_experiment',a)
                db.execute("UPDATE jobs SET state='completed',progress=4,result=? WHERE id=?",(canonical(r),job));db.commit()
            with closing(store.connect(root)) as db:
                out=mcp.call(db,'submit_experiment',request('job.results',dict(job_id=job)))
                self.assertEqual(out['simulation_sha256'],r['simulation_sha256']);self.assertEqual(out['progress_unit'],'hardlight_encounters')
                for view in ('receipts','traces'):
                    self.assertTrue(mcp.call(db,'submit_experiment',request('job.results',dict(job_id=job,view=view,limit=1)))['items'])
                with self.assertRaises(ValueError):mcp.call(db,'submit_experiment',request('job.compare',dict(job_id=job,baseline_id=job)))

if __name__=='__main__':unittest.main()
