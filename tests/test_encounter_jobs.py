from contextlib import closing
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4
import json,time,unittest
from combat_lab import VERSION,mcp,store
from combat_lab.engine import canonical
from combat_lab.encounter_fixtures import plan
from combat_lab.encounter_jobs import simulate,empty,digest,prepare
from combat_lab.training_batch import source_provenance


def request(action,payload=None,identifier=None):
    return dict(experiment_id=identifier or str(uuid4()),experiment_type='hp_d20_duel_v1',seed=0,trials=1,
        configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action=action,payload=payload or {})))


def online(db,extensions=None):
    db.execute('INSERT OR REPLACE INTO worker VALUES (1,?)',(time.time(),))
    db.execute("INSERT OR REPLACE INTO worker_capabilities VALUES (1,'research-1')")
    source=dict(source_provenance(),extensions=extensions if extensions is not None else ['powered-1','encounter-1'])
    db.execute('INSERT OR REPLACE INTO worker_runtime VALUES (1,?,?)',(VERSION,canonical(source)));db.commit()


class TeamJobTests(unittest.TestCase):
    def test_existing_build_and_history_commands_keep_shared_number_validation(self):
        from combat_lab.research_builds import standard_build
        with TemporaryDirectory() as tmp,closing(store.connect(Path(tmp))) as db:
            rules=mcp.call(db,'submit_experiment',request('ruleset.create'))['ruleset_id']
            before=mcp.call(db,'submit_experiment',request('build.construct',dict(ruleset_id=rules,build=standard_build('damage'),level=25)))
            mcp.call(db,'submit_experiment',request('encounter.prepare',dict(plan=plan())))
            after=mcp.call(db,'submit_experiment',request('build.construct',dict(ruleset_id=rules,build=standard_build('damage'),level=25)))
            self.assertEqual(before,after)
            self.assertTrue(mcp.call(db,'submit_experiment',request('ruleset.history',dict(offset=0,limit=1)))['history'])
            with self.assertRaises(ValueError):
                mcp.call(db,'submit_experiment',request('build.construct',dict(ruleset_id=rules,build=standard_build('damage'),level=0)))

    def test_paired_repeated_team_results_and_totals(self):
        p=plan(outnumbered=True);a=simulate(dict(plan=p),lambda _:True);b=simulate(dict(plan=p),lambda _:True)
        self.assertEqual(a['simulation_sha256'],b['simulation_sha256']);self.assertEqual(a['completed_sequences'],4)
        self.assertEqual(a['completed_encounters'],4);self.assertTrue(a['cases'][0]['summary']['totals_valid'])
        self.assertEqual(len(a['cases'][0]['summary']['ci95']),2)

    def test_sequence_progress_is_distinct_from_actual_visited_encounters(self):
        r=simulate(dict(plan=plan(waves=True)),lambda _:True)
        self.assertEqual(r['completed_sequences'],4);self.assertGreater(r['completed_encounters'],4)
        self.assertEqual(r['progress_unit'],'sequence_trials');self.assertEqual(r['worst_case_encounters'],8)

    def test_saved_complete_batches_resume_with_exact_stateful_digest(self):
        p=plan(32);p['max_rounds']=2;saved={}
        r=simulate(dict(plan=p),lambda n:n<16,lambda i:deepcopy(saved.get(i)),lambda i,a:saved.__setitem__(i,deepcopy(a)))
        self.assertIsNone(r);self.assertEqual(saved[0]['completed'],16);self.assertIsNone(saved[0]['pending'])
        resumed=simulate(dict(plan=p),lambda _:True,lambda i:deepcopy(saved.get(i)))
        self.assertEqual(resumed['simulation_sha256'],simulate(dict(plan=p),lambda _:True)['simulation_sha256'])

    def test_partial_pair_or_changed_configuration_checkpoint_rejects(self):
        p=plan();a=empty();a.update(completed=1,configuration_sha256=digest(p))
        with self.assertRaises(ValueError):simulate(dict(plan=p),lambda _:True,lambda _:a)
        a.update(completed=0,configuration_sha256='0'*64)
        with self.assertRaises(ValueError):simulate(dict(plan=p),lambda _:True,lambda _:a)

    def test_work_counts_limits_and_duplicate_cases_reject_before_queue(self):
        for mutate in (lambda p:p.update(max_work=1),lambda p:p.update(trials=3),lambda p:p['cases'].append(deepcopy(p['cases'][0]))):
            p=plan();mutate(p)
            with self.assertRaises(ValueError):prepare(p)

    def test_case_patches_revalidate_actual_geometry_and_controller_references(self):
        p=plan();p['cases'][0]['changes']=[dict(op='set',path=['strategies',0,'actor'],value='foe')]
        with self.assertRaises(ValueError):prepare(p)

    def test_read_only_compiler_preserves_four_tools_and_creates_no_jobs(self):
        with TemporaryDirectory() as tmp,closing(store.connect(Path(tmp))) as db:
            before=canonical(mcp.TOOLS)
            self.assertEqual(mcp.call(db,'submit_experiment',request('encounter.specification'))['engine'],'encounter-1')
            p=plan();p['cases'].append(dict(label='second',changes=[]))
            out=mcp.call(db,'submit_experiment',request('encounter.prepare',dict(plan=p,offset=1,limit=1)))
            self.assertEqual(out['executed_trials'],0);self.assertEqual(out['total_cases'],2);self.assertEqual(out['cases'][0]['label'],'second')
            self.assertEqual(db.execute('SELECT count(*) FROM jobs').fetchone()[0],0);self.assertEqual(canonical(mcp.TOOLS),before)

    def test_admission_requires_matching_actual_worker_and_is_idempotent(self):
        with TemporaryDirectory() as tmp,closing(store.connect(Path(tmp))) as db:
            req=request('encounter.job.submit',dict(plan=plan()))
            with self.assertRaisesRegex(ValueError,'online existing'):mcp.call(db,'submit_experiment',req)
            online(db,['powered-1'])
            with self.assertRaisesRegex(ValueError,'encounter-1'):mcp.call(db,'submit_experiment',req)
            online(db);r=mcp.call(db,'submit_experiment',req)
            self.assertEqual(r,mcp.call(db,'submit_experiment',req));self.assertEqual(r['planned_sequences'],4)
            status=mcp.call(db,'submit_experiment',request('job.status',dict(job_id=r['job_id'])))
            self.assertEqual(status['progress_unit'],'sequence_trials');self.assertNotIn('completed_encounters',status)

    def test_resume_rejects_changed_source_or_immutable_plan(self):
        for key in ('engine_source_sha256','configuration_sha256'):
            with TemporaryDirectory() as tmp,closing(store.connect(Path(tmp))) as db:
                online(db);j=mcp.call(db,'submit_experiment',request('encounter.job.submit',dict(plan=plan())))['job_id']
                mcp.call(db,'submit_experiment',request('job.cancel',dict(job_id=j)))
                spec=json.loads(db.execute('SELECT spec FROM jobs WHERE id=?',(j,)).fetchone()[0]);spec[key]='0'*64
                db.execute('UPDATE jobs SET spec=? WHERE id=?',(canonical(spec),j));db.commit()
                with self.assertRaises(ValueError):mcp.call(db,'submit_experiment',request('job.resume',dict(job_id=j)))

    def test_paged_group_receipts_traces_and_old_records_remain_available(self):
        with TemporaryDirectory() as tmp,closing(store.connect(Path(tmp))) as db:
            online(db);p=plan(waves=True);j=mcp.call(db,'submit_experiment',request('encounter.job.submit',dict(plan=p)))['job_id']
            r=simulate(dict(plan=p),lambda _:True);db.execute("UPDATE jobs SET state='completed',result=?,progress=4 WHERE id=?",(canonical(r),j))
            old=str(uuid4());db.execute("INSERT INTO jobs(id,spec,state,result) VALUES (?,?,'completed',?)",(old,'{}','{"old":true}'));db.commit()
            out=mcp.call(db,'submit_experiment',request('job.results',dict(job_id=j)))
            self.assertEqual(out['engine'],'encounter-1');self.assertEqual(out['completed_sequences'],4);self.assertGreater(out['completed_encounters'],4)
            receipt=mcp.call(db,'submit_experiment',request('job.results',dict(job_id=j,view='receipts')))['items'][0]
            self.assertTrue(receipt['actual_controllers']);self.assertTrue(receipt['encounter_policy'])
            self.assertTrue(mcp.call(db,'submit_experiment',request('job.results',dict(job_id=j,view='traces')))['items'])
            self.assertEqual(db.execute('SELECT result FROM jobs WHERE id=?',(old,)).fetchone()[0],'{"old":true}')


if __name__=='__main__':unittest.main()
