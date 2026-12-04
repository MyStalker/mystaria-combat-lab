from contextlib import closing
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4
import json,time,unittest
from combat_lab import VERSION,mcp,store
from combat_lab.engine import canonical
from combat_lab.component_search_fixtures import plan
from combat_lab.component_search_jobs import simulate
from combat_lab.training_batch import source_provenance
from combat_lab.research_builds import standard_build


def request(action,payload=None,identifier=None):
    return dict(experiment_id=identifier or str(uuid4()),experiment_type='hp_d20_duel_v1',seed=0,trials=1,
        configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action=action,payload=payload or {})))


def online(db,extensions=None):
    db.execute('INSERT OR REPLACE INTO worker VALUES (1,?)',(time.time(),))
    db.execute("INSERT OR REPLACE INTO worker_capabilities VALUES (1,'research-1')")
    source=dict(source_provenance(),extensions=extensions if extensions is not None else ['powered-1','encounter-1','component-search-1'])
    db.execute('INSERT OR REPLACE INTO worker_runtime VALUES (1,?,?)',(VERSION,canonical(source)));db.commit()


def small(trials=2):
    p=plan();p['dimensions']=p['dimensions'][:1]
    p['dimensions'][0]['values']=p['dimensions'][0]['values'][:1]
    p.update(train_trials=trials,max_rounds=1)
    return p


class ComponentSearchJobTests(unittest.TestCase):
    def test_repeated_two_phase_results_have_real_sequence_totals(self):
        p=plan();a=simulate(dict(plan=p),lambda _:True);b=simulate(dict(plan=p),lambda _:True)
        self.assertEqual(a['simulation_sha256'],b['simulation_sha256']);self.assertEqual(a['completed_sequences'],16)
        self.assertEqual(a['completed_encounters'],16);self.assertEqual(a['planned_sequences'],16)
        self.assertEqual(a['search']['unique_candidates'],4)
        self.assertTrue(all(c['summary'][phase]['totals_valid'] for c in a['cases'] for phase in ('train','validation')))

    def test_holdout_seed_cannot_change_training_selection(self):
        p=plan();p['dimensions']=p['dimensions'][:1];p['max_rounds']=1
        a=simulate(dict(plan=p),lambda _:True);p['validation_seed']+=17;b=simulate(dict(plan=p),lambda _:True)
        self.assertEqual(a['selection']['selected'],b['selection']['selected'])
        self.assertEqual(a['selection']['ranking'],b['selection']['ranking'])
        self.assertEqual(a['selection']['train'],b['selection']['train'])
        self.assertFalse(a['selection']['holdout_used_for_selection'])

    def test_complete_pair_batches_resume_across_search_phases_exactly(self):
        p=small(32);saved={}
        result=simulate(dict(plan=p),lambda n:n<16,lambda i:deepcopy(saved.get(i)),lambda i,a:saved.__setitem__(i,deepcopy(a)))
        self.assertIsNone(result);self.assertEqual(saved[0]['completed'],16)
        resumed=simulate(dict(plan=p),lambda _:True,lambda i:deepcopy(saved.get(i)))
        fresh=simulate(dict(plan=p),lambda _:True)
        self.assertEqual(resumed['simulation_sha256'],fresh['simulation_sha256'])
        self.assertEqual(resumed['completed_sequences'],34)

    def test_changed_candidate_phase_or_configuration_checkpoint_rejects(self):
        p=small(32);saved={}
        simulate(dict(plan=p),lambda n:n<16,lambda i:deepcopy(saved.get(i)),lambda i,a:saved.__setitem__(i,deepcopy(a)))
        for mutate in (lambda a:a.update(configuration_sha256='0'*64),lambda a:a['task'].update(phase='validation'),lambda a:a.update(completed=1)):
            data=deepcopy(saved);mutate(data[0])
            with self.assertRaises(ValueError):simulate(dict(plan=p),lambda _:True,lambda i:deepcopy(data.get(i)))

    def test_prepare_is_read_only_paged_and_keeps_legacy_build_validation(self):
        with TemporaryDirectory() as tmp,closing(store.connect(Path(tmp))) as db:
            before=canonical(mcp.TOOLS)
            spec=mcp.call(db,'submit_experiment',request('component.search.specification'))
            self.assertEqual(spec['engine'],'component-search-1')
            out=mcp.call(db,'submit_experiment',request('component.search.prepare',dict(plan=plan(),offset=1,limit=1)))
            self.assertEqual(out['executed_trials'],0);self.assertEqual(len(out['candidates']),1);self.assertEqual(out['total_candidates'],4)
            self.assertEqual(db.execute('SELECT count(*) FROM jobs').fetchone()[0],0)
            self.assertEqual(db.execute('SELECT count(*) FROM research_commands').fetchone()[0],0)
            rid=mcp.call(db,'submit_experiment',request('ruleset.create'))['ruleset_id']
            self.assertTrue(mcp.call(db,'submit_experiment',request('build.construct',dict(ruleset_id=rid,build=standard_build('damage'),level=25)))['build'])
            with self.assertRaises(ValueError):mcp.call(db,'submit_experiment',request('build.construct',dict(ruleset_id=rid,build=standard_build('damage'),level=0)))
            self.assertEqual(canonical(mcp.TOOLS),before)

    def test_matching_worker_extension_and_idempotent_job_admission(self):
        with TemporaryDirectory() as tmp,closing(store.connect(Path(tmp))) as db:
            req=request('component.search.job.submit',dict(plan=small()))
            with self.assertRaises(ValueError):mcp.call(db,'submit_experiment',req)
            online(db,['powered-1','encounter-1'])
            with self.assertRaisesRegex(ValueError,'component-search-1'):mcp.call(db,'submit_experiment',req)
            online(db);a=mcp.call(db,'submit_experiment',req)
            self.assertEqual(a,mcp.call(db,'submit_experiment',req))
            status=mcp.call(db,'submit_experiment',request('job.status',dict(job_id=a['job_id'])))
            self.assertEqual(status['progress_unit'],'sequence_evaluations');self.assertNotIn('completed_encounters',status)

    def test_resume_rejects_modified_source_or_plan(self):
        for key in ('engine_source_sha256','configuration_sha256'):
            with TemporaryDirectory() as tmp,closing(store.connect(Path(tmp))) as db:
                online(db);job=mcp.call(db,'submit_experiment',request('component.search.job.submit',dict(plan=small())))['job_id']
                mcp.call(db,'submit_experiment',request('job.cancel',dict(job_id=job)))
                spec=json.loads(db.execute('SELECT spec FROM jobs WHERE id=?',(job,)).fetchone()[0]);spec[key]='0'*64
                db.execute('UPDATE jobs SET spec=? WHERE id=?',(canonical(spec),job));db.commit()
                with self.assertRaises(ValueError):mcp.call(db,'submit_experiment',request('job.resume',dict(job_id=job)))

    def test_results_receipts_and_traces_are_paged_without_touching_old_history(self):
        with TemporaryDirectory() as tmp,closing(store.connect(Path(tmp))) as db:
            online(db);p=plan();p['max_rounds']=1;p['trace_trials']=1
            job=mcp.call(db,'submit_experiment',request('component.search.job.submit',dict(plan=p)))['job_id']
            result=simulate(dict(plan=p),lambda _:True)
            db.execute("UPDATE jobs SET state='completed',result=?,progress=16 WHERE id=?",(canonical(result),job))
            old=str(uuid4());db.execute("INSERT INTO jobs(id,spec,state,result) VALUES (?,?,'completed',?)",(old,'{}','{"old":true}'));db.commit()
            for view in ('summary','cases','receipts','traces'):
                out=mcp.call(db,'submit_experiment',request('job.results',dict(job_id=job,view=view,limit=1)))
                self.assertEqual(out['engine'],'component-search-1');self.assertIn('selection',out)
                if view=='summary':self.assertEqual(len(out['cases']),1);self.assertEqual(out['total'],4)
            self.assertEqual(db.execute('SELECT result FROM jobs WHERE id=?',(old,)).fetchone()[0],'{"old":true}')
            with self.assertRaises(ValueError):mcp.call(db,'submit_experiment',request('job.compare',dict(job_id=job,baseline_id=job)))


if __name__=='__main__':unittest.main()
