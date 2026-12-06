from contextlib import closing
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4
import json, time, unittest
from combat_lab import VERSION, mcp, store
from combat_lab.engine import canonical
from combat_lab.hp_projector_fixtures import scene, plan
from combat_lab.hp_projector_fixtures import plan as cover_plan
from combat_lab.hp_projector_jobs import simulate
from combat_lab.training_batch import source_provenance
from combat_lab.research_builds import standard_build

def request(action, payload=None, identifier=None):
    return dict(experiment_id=identifier or str(uuid4()), experiment_type='hp_d20_duel_v1', seed=0, trials=1, configuration=dict(schema_version=4, ruleset='research-1', request=dict(api_version=1, action=action, payload=payload or {})))

def online(db, extensions=None):
    db.execute('INSERT OR REPLACE INTO worker VALUES (1,?)', (time.time(),))
    db.execute("INSERT OR REPLACE INTO worker_capabilities VALUES (1,'research-1')")
    source = dict(source_provenance(), extensions=extensions if extensions is not None else ['powered-1', 'encounter-1', 'hp-spatial-1', 'hp-area-1', 'hp-launcher-1', 'hp-barrier-1', 'hp-projection-1', 'hp-interception-1', 'hp-hostile-1', 'hp-projector-1'])
    db.execute('INSERT OR REPLACE INTO worker_runtime VALUES (1,?,?)', (VERSION, canonical(source)))
    db.commit()

class ProjectorJobTests(unittest.TestCase):

    def test_seeded_open_and_blocked_cases_repeat_with_real_metrics(self):
        p = cover_plan()
        a = simulate(dict(plan=p), lambda _: True)
        b = simulate(dict(plan=p), lambda _: True)
        self.assertEqual(a['simulation_sha256'], b['simulation_sha256'])
        self.assertEqual(a['completed_sequences'], 4)
        self.assertTrue(all((c['summary']['totals_valid'] for c in a['cases'])))
        self.assertGreater(a['cases'][0]['summary']['metric_totals']['pilot']['barrier_mp_spent'], 0)
        self.assertGreater(a['cases'][0]['summary']['metric_totals']['pilot']['barrier_intercepts'], 0)
        self.assertEqual(a['cases'][1]['summary']['metric_totals']['pilot']['barrier_mp_spent'], 0)

    def test_complete_paired_batches_cancel_and_resume_exactly(self):
        p = plan(32)
        p['max_rounds'] = 1
        p['trace_trials'] = 0
        saved = {}
        r = simulate(dict(plan=p), lambda n: n < 16, lambda i: deepcopy(saved.get(i)), lambda i, a: saved.__setitem__(i, deepcopy(a)))
        self.assertIsNone(r)
        self.assertEqual(saved[0]['completed'], 16)
        resumed = simulate(dict(plan=p), lambda _: True, lambda i: deepcopy(saved.get(i)))
        self.assertEqual(resumed['simulation_sha256'], simulate(dict(plan=p), lambda _: True)['simulation_sha256'])

    def test_checkpoint_rejects_partial_pair_or_changed_world_config(self):
        p = plan(32)
        p['max_rounds'] = 1
        saved = {}
        simulate(dict(plan=p), lambda n: n < 16, lambda i: deepcopy(saved.get(i)), lambda i, a: saved.__setitem__(i, deepcopy(a)))
        for mutate in (lambda a: a.update(completed=1), lambda a: a.update(configuration_sha256='0' * 64), lambda a: a.update(case='wrong')):
            changed = deepcopy(saved)
            mutate(changed[0])
            with self.assertRaises(ValueError):
                simulate(dict(plan=p), lambda _: True, lambda i: deepcopy(changed.get(i)))

    def test_read_only_path_visibility_and_preparation_create_no_jobs(self):
        with TemporaryDirectory() as tmp, closing(store.connect(Path(tmp))) as db:
            before = canonical(mcp.TOOLS)
            d = scene()
            r = mcp.call(db, 'submit_experiment', request('hp.projector.query', dict(scene=d, query=dict(kind='field', barrier='ward'))))
            self.assertEqual(r['preview']['br'], 75)
            self.assertEqual(r['committed_actions'], 0)
            out = mcp.call(db, 'submit_experiment', request('hp.projector.prepare', dict(plan=plan())))
            self.assertEqual(out['executed_trials'], 0)
            self.assertEqual(db.execute('SELECT count(*) FROM jobs').fetchone()[0], 0)
            self.assertEqual(db.execute('SELECT count(*) FROM research_commands').fetchone()[0], 0)
            self.assertEqual(canonical(mcp.TOOLS), before)
            rid = mcp.call(db, 'submit_experiment', request('ruleset.create'))['ruleset_id']
            self.assertTrue(mcp.call(db, 'submit_experiment', request('build.construct', dict(ruleset_id=rid, build=standard_build('damage'), level=25)))['build'])

    def test_matching_worker_extension_required_and_retries_are_idempotent(self):
        with TemporaryDirectory() as tmp, closing(store.connect(Path(tmp))) as db:
            req = request('hp.projector.job.submit', dict(plan=plan()))
            with self.assertRaises(ValueError):
                mcp.call(db, 'submit_experiment', req)
            online(db, ['powered-1', 'encounter-1', 'hp-spatial-1', 'hp-area-1', 'hp-launcher-1', 'hp-barrier-1', 'hp-projection-1', 'hp-interception-1', 'hp-hostile-1'])
            with self.assertRaisesRegex(ValueError, 'hp-projector-1'):
                mcp.call(db, 'submit_experiment', req)
            online(db)
            r = mcp.call(db, 'submit_experiment', req)
            self.assertEqual(r, mcp.call(db, 'submit_experiment', req))
            out = mcp.call(db, 'submit_experiment', request('job.status', dict(job_id=r['job_id'])))
            self.assertEqual(out['progress_unit'], 'projector_encounters')

    def test_cover_and_projection_previews_are_read_only(self):
        with TemporaryDirectory() as tmp, closing(store.connect(Path(tmp))) as db:
            d = scene()
            queries = [dict(kind='cover', body='foe', weapon='foe_attack', target='foe2'), dict(kind='projection', barrier='ward', target='foe')]
            for query in queries:
                r = mcp.call(db, 'submit_experiment', request('hp.projector.query', dict(scene=d, query=query)))
                self.assertTrue(r['preview']['allowed'])
                self.assertEqual(r['committed_actions'], 0)
            self.assertEqual(db.execute('SELECT count(*) FROM jobs').fetchone()[0], 0)
            self.assertEqual(db.execute('SELECT count(*) FROM research_commands').fetchone()[0], 0)

    def test_hostile_save_packet_and_cover_previews_are_read_only(self):
        with TemporaryDirectory() as tmp, closing(store.connect(Path(tmp))) as db:
            d = scene()
            queries = [dict(kind='packet', source='fire'), dict(kind='status_cover', source='fire', target='foe2'), dict(kind='hostile_check', barrier='ward', target='foe', reflex_rolls=[1, 20])]
            outputs = [mcp.call(db, 'submit_experiment', request('hp.projector.query', dict(scene=d, query=q))) for q in queries]
            self.assertEqual(outputs[0]['preview']['status_type'], 'energy')
            self.assertEqual(outputs[1]['preview']['bonus'], 2)
            self.assertFalse(outputs[2]['preview']['saved'])
            self.assertEqual(outputs[2]['preview']['selected_roll'], 1)
            self.assertTrue(all((r['committed_actions'] == 0 for r in outputs)))
            self.assertEqual(db.execute('SELECT count(*) FROM jobs').fetchone()[0], 0)
            self.assertEqual(db.execute('SELECT count(*) FROM research_commands').fetchone()[0], 0)

    def test_resume_rejects_changed_source_or_spatial_snapshot(self):
        for key in ('engine_source_sha256', 'configuration_sha256'):
            with TemporaryDirectory() as tmp, closing(store.connect(Path(tmp))) as db:
                online(db)
                job = mcp.call(db, 'submit_experiment', request('hp.projector.job.submit', dict(plan=plan())))['job_id']
                mcp.call(db, 'submit_experiment', request('job.cancel', dict(job_id=job)))
                spec = json.loads(db.execute('SELECT spec FROM jobs WHERE id=?', (job,)).fetchone()[0])
                spec[key] = '0' * 64
                db.execute('UPDATE jobs SET spec=? WHERE id=?', (canonical(spec), job))
                db.commit()
                with self.assertRaises(ValueError):
                    mcp.call(db, 'submit_experiment', request('job.resume', dict(job_id=job)))

    def test_paged_spatial_receipts_and_traces_keep_prior_history(self):
        with TemporaryDirectory() as tmp, closing(store.connect(Path(tmp))) as db:
            online(db)
            p = plan()
            job = mcp.call(db, 'submit_experiment', request('hp.projector.job.submit', dict(plan=p)))['job_id']
            r = simulate(dict(plan=p), lambda _: True)
            db.execute("UPDATE jobs SET state='completed',result=?,progress=4 WHERE id=?", (canonical(r), job))
            old = str(uuid4())
            db.execute("INSERT INTO jobs(id,spec,state,result) VALUES (?,?,'completed',?)", (old, '{}', '{"legacy":true}'))
            db.commit()
            for view in ('summary', 'receipts', 'traces'):
                out = mcp.call(db, 'submit_experiment', request('job.results', dict(job_id=job, view=view)))
            self.assertEqual(out['engine'], 'hp-projector-1')
            self.assertEqual(out['completed_encounters'], 4)
            self.assertEqual(db.execute('SELECT result FROM jobs WHERE id=?', (old,)).fetchone()[0], '{"legacy":true}')
if __name__ == '__main__':
    unittest.main()
