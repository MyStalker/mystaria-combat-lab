from contextlib import closing
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4
import json, time, unittest
from combat_lab import VERSION, mcp, store
from combat_lab.engine import canonical
from combat_lab.hp_mission_fixtures import scene, plan, resume_plan
from combat_lab.hp_mission_jobs import simulate, prepared
from combat_lab.training_batch import source_provenance

def request(action,payload=None,identifier=None):
    return dict(experiment_id=identifier or str(uuid4()),experiment_type='hp_d20_duel_v1',seed=0,trials=1,
        configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action=action,payload=payload or {})))

def online(db,extensions=None):
    db.execute('INSERT OR REPLACE INTO worker VALUES (1,?)',(time.time(),))
    db.execute("INSERT OR REPLACE INTO worker_capabilities VALUES (1,'research-1')")
    source=dict(source_provenance(),extensions=extensions if extensions is not None else ['powered-1','encounter-1','hp-spatial-1','hp-team-1','hp-mission-1'])
    db.execute('INSERT OR REPLACE INTO worker_runtime VALUES (1,?,?)',(VERSION,canonical(source)));db.commit()

RESULT={}
def control():
    if 'r' not in RESULT:RESULT['r']=simulate(dict(plan=plan(name='service_stop')),lambda n:True)
    return RESULT['r']

class MissionJobTests(unittest.TestCase):
    def test_read_only_query_prepare_and_specification_never_queue_or_record_mutations(self):
        with TemporaryDirectory() as t,closing(store.connect(Path(t))) as db:
            before=canonical(mcp.TOOLS)
            r=mcp.call(db,'submit_experiment',request('hp.mission.query',dict(scene=scene('service_stop'),query=dict(kind='schedule'))))
            self.assertEqual(r['preview']['totals']['encounters'],2);self.assertEqual(r['committed_actions'],0)
            out=mcp.call(db,'submit_experiment',request('hp.mission.prepare',dict(plan=plan())))
            self.assertEqual(out['executed_trials'],0);self.assertEqual(out['planned_encounters'],8);self.assertEqual(out['planned_sequences'],4)
            self.assertEqual(mcp.call(db,'submit_experiment',request('hp.mission.specification'))['engine'],'hp-mission-1')
            self.assertEqual(db.execute('SELECT count(*) FROM jobs').fetchone()[0],0)
            self.assertEqual(db.execute('SELECT count(*) FROM research_commands').fetchone()[0],0)
            self.assertEqual(canonical(mcp.TOOLS),before)

    def test_actual_seeded_cases_repeat_and_report_logistics(self):
        a=control();b=simulate(dict(plan=plan(name='service_stop')),lambda n:True)
        self.assertEqual(a['simulation_sha256'],b['simulation_sha256']);self.assertEqual(a['completed_sequences'],4)
        self.assertTrue(all(c['summary']['totals_valid'] for c in a['cases']))
        served,bare=(c['summary'] for c in a['cases'])
        self.assertEqual(served['label'],'mission');self.assertEqual(bare['label'],'no_recovery')
        self.assertGreater(served['fuel_used'].get('red',0),0);self.assertEqual(sum(bare['fuel_used'].values()),0)
        self.assertEqual(served['sequence_trials'],2);self.assertIn('ambush',served['encounter_totals'])

    def test_checkpoint_cancel_resume_equals_fresh_plan_and_bad_batches_reject(self):
        p=resume_plan();saved={}
        r=simulate(dict(plan=p),lambda n:n<8,lambda i:deepcopy(saved.get(i)),lambda i,a:saved.__setitem__(i,deepcopy(a)))
        self.assertIsNone(r);self.assertEqual(saved[0]['completed'],8)
        resumed=simulate(dict(plan=p),lambda n:True,lambda i:deepcopy(saved.get(i)))
        self.assertEqual(resumed['simulation_sha256'],simulate(dict(plan=p),lambda n:True)['simulation_sha256'])
        for change in [dict(completed=1),dict(configuration_sha256='bad'),dict(case='wrong')]:
            bad=deepcopy(saved);bad[0].update(change)
            with self.assertRaises(ValueError):simulate(dict(plan=p),lambda n:True,lambda i:bad.get(i))

    def test_stale_worker_or_missing_extension_rejects(self):
        with TemporaryDirectory() as t,closing(store.connect(Path(t))) as db:
            with self.assertRaises(ValueError):mcp.call(db,'submit_experiment',request('hp.mission.job.submit',dict(plan=plan())))
            prepared(plan());online(db,extensions=['powered-1','encounter-1','hp-spatial-1','hp-team-1'])
            with self.assertRaisesRegex(ValueError,'hp-mission'):mcp.call(db,'submit_experiment',request('hp.mission.job.submit',dict(plan=plan())))
            self.assertEqual(db.execute('SELECT count(*) FROM jobs').fetchone()[0],0)

    def test_idempotent_submit_cancel_resume_and_immutable_config(self):
        with TemporaryDirectory() as t,closing(store.connect(Path(t))) as db:
            prepared(plan());online(db);args=request('hp.mission.job.submit',dict(plan=plan()));job=args['experiment_id']
            first=mcp.call(db,'submit_experiment',args);self.assertEqual(mcp.call(db,'submit_experiment',args),first)
            self.assertEqual(first['progress_unit'],'mission_sequences');self.assertEqual(first['planned_sequences'],4)
            self.assertEqual(db.execute('SELECT count(*) FROM jobs').fetchone()[0],1)
            self.assertEqual(mcp.call(db,'submit_experiment',request('job.cancel',dict(job_id=job)))['state'],'cancelled')
            online(db)  # mission preparation is slow; refresh the simulated heartbeat
            self.assertEqual(mcp.call(db,'submit_experiment',request('job.resume',dict(job_id=job)))['state'],'queued')
            mcp.call(db,'submit_experiment',request('job.cancel',dict(job_id=job)))
            spec=json.loads(db.execute('SELECT spec FROM jobs WHERE id=?',(job,)).fetchone()[0]);spec['plan']['seed']+=1
            db.execute('UPDATE jobs SET spec=? WHERE id=?',(canonical(spec),job));db.commit();online(db)
            with self.assertRaisesRegex(ValueError,'configuration'):mcp.call(db,'submit_experiment',request('job.resume',dict(job_id=job)))

    def test_bounded_result_pages_survive_database_reopen(self):
        r=control();p=plan(name='service_stop')
        with TemporaryDirectory() as t:
            root=Path(t)
            with closing(store.connect(root)) as db:
                prepared(p);online(db);a=request('hp.mission.job.submit',dict(plan=p));job=a['experiment_id'];mcp.call(db,'submit_experiment',a)
                db.execute("UPDATE jobs SET state='completed',progress=4,result=? WHERE id=?",(canonical(r),job));db.commit()
            with closing(store.connect(root)) as db:
                out=mcp.call(db,'submit_experiment',request('job.results',dict(job_id=job)))
                self.assertEqual(out['simulation_sha256'],r['simulation_sha256']);self.assertEqual(out['progress_unit'],'mission_sequences')
                status=mcp.call(db,'submit_experiment',request('job.status',dict(job_id=job)));self.assertEqual(status['progress_unit'],'mission_sequences')
                for view in ('receipts','traces'):
                    self.assertTrue(mcp.call(db,'submit_experiment',request('job.results',dict(job_id=job,view=view,limit=1)))['items'])
                with self.assertRaises(ValueError):mcp.call(db,'submit_experiment',request('job.compare',dict(job_id=job,baseline_id=job)))

class MissionLockTests(unittest.TestCase):
    def test_submit_prepares_outside_the_queue_write_lock(self):
        from unittest import mock
        from combat_lab import hp_mission_jobs
        with TemporaryDirectory() as t,closing(store.connect(Path(t))) as db:
            online(db);seen=[];real=hp_mission_jobs.prepare;hp_mission_jobs._PREPARED.clear()
            def spy(value):
                seen.append(db.in_transaction);r=real(value);online(db);return r  # simulated heartbeat
            with mock.patch.object(hp_mission_jobs,'prepare',spy):
                out=mcp.call(db,'submit_experiment',request('hp.mission.job.submit',dict(plan=plan())))
            self.assertEqual(out['state'],'queued');self.assertEqual(seen,[False])
            other=store.connect(Path(t))
            try:
                other.execute('BEGIN IMMEDIATE');other.rollback()
            finally:other.close()

class MissionTemplateApiTests(unittest.TestCase):
    def test_catalogue_and_reusable_templates_are_read_only_and_strict(self):
        with TemporaryDirectory() as t,closing(store.connect(Path(t))) as db:
            r=mcp.call(db,'submit_experiment',request('hp.mission.templates'))
            self.assertEqual(len(r['templates']),4);self.assertIsNone(r['scene'])
            r=mcp.call(db,'submit_experiment',request('hp.mission.templates',dict(name='hard_road')))
            self.assertEqual(r['scene']['steps'][1]['condition'],'very_difficult')
            for p in [dict(name='unknown'),dict(name='patrol',unrecognized=True)]:
                with self.assertRaises(ValueError):mcp.call(db,'submit_experiment',request('hp.mission.templates',p))
            self.assertEqual(db.execute('SELECT count(*) FROM jobs').fetchone()[0],0)
            self.assertEqual(db.execute('SELECT count(*) FROM research_commands').fetchone()[0],0)

if __name__=='__main__':unittest.main()
