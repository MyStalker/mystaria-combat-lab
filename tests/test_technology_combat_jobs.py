from contextlib import closing
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import uuid4
import json
import time
import unittest

from combat_lab import VERSION,mcp,store
from combat_lab.engine import canonical
from combat_lab.technology_combat_fixtures import plan,script
from combat_lab.technology_combat_jobs import prepare,simulate,digest
from combat_lab.training_batch import source_provenance


def request(action,payload=None,identifier=None):
    return dict(experiment_id=identifier or str(uuid4()),experiment_type='hp_d20_duel_v1',seed=0,trials=1,
        configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action=action,payload=payload or {})))


def online(db,extensions=None):
    db.execute('INSERT OR REPLACE INTO worker VALUES (1,?)',(time.time(),))
    db.execute("INSERT OR REPLACE INTO worker_capabilities VALUES (1,'research-1')")
    source=dict(source_provenance(),extensions=extensions if extensions is not None else ['powered-1','technology-combat-1'])
    db.execute('INSERT OR REPLACE INTO worker_runtime VALUES (1,?,?)',(VERSION,canonical(source)))
    db.commit()


class TechnologyStudyTests(unittest.TestCase):
    def test_seeded_paired_replay_has_equal_digest_and_valid_totals(self):
        p=plan();a=simulate(dict(plan=p),lambda _:True);b=simulate(dict(plan=p),lambda _:True)
        self.assertEqual(a['simulation_sha256'],b['simulation_sha256'])
        self.assertEqual(a['completed_encounters'],4)
        row=a['cases'][0]['summary'];self.assertTrue(row['totals_valid']);self.assertEqual(len(row['ci95']),2)

    def test_cancel_and_resume_exact_completed_batches(self):
        p=plan(32);p['max_rounds']=2;saved={}
        r=simulate(dict(plan=p),lambda n:n<16,lambda i:deepcopy(saved.get(i)),lambda i,a:saved.__setitem__(i,deepcopy(a)))
        self.assertIsNone(r);self.assertEqual(saved[0]['completed'],16)
        resumed=simulate(dict(plan=p),lambda _:True,lambda i:deepcopy(saved.get(i)))
        self.assertEqual(resumed['simulation_sha256'],simulate(dict(plan=p),lambda _:True)['simulation_sha256'])

    def test_invalid_partial_checkpoint_rejects(self):
        p=plan();from combat_lab.powered_jobs import empty
        a=empty();a['completed']=1;a['configuration_sha256']=digest(p)
        with self.assertRaisesRegex(ValueError,'complete batch'):simulate(dict(plan=p),lambda _:True,lambda _:a)

    def test_strict_work_case_group_and_paired_bounds(self):
        for change in (lambda p:p.update(trials=3),lambda p:p.update(max_work=1),
            lambda p:p['base']['combatants'].append('third'),lambda p:p['cases'].append(deepcopy(p['cases'][0])),
            lambda p:p['base']['strategies'][1].update(actor='hero')):
            p=plan();change(p)
            with self.assertRaises(ValueError):prepare(p)

    def test_illegal_case_patch_rejects_before_submission(self):
        p=plan();p['cases'][0]['changes']=[dict(op='set',path=['scene','kernel','mode'],value='spatial')]
        with self.assertRaises(ValueError):prepare(p)

    def test_traces_are_bounded_and_diagnose_truncation(self):
        with patch.dict('combat_lab.technology_combat_jobs.LIMITS',trace_bytes=400):
            r=simulate(dict(plan=plan()),lambda _:True)
            trace=r['cases'][0]['aggregate']['traces'][0]
            self.assertLessEqual(len(canonical(trace['events']).encode()),400);self.assertTrue(trace['truncated'])

    def test_actual_readonly_adapter_actions_keep_four_tool_transport(self):
        with TemporaryDirectory() as tmp,closing(store.connect(Path(tmp))) as db:
            before=canonical(mcp.TOOLS)
            r=mcp.call(db,'submit_experiment',request('technology.combat.specification'))
            self.assertEqual(r['engine'],'technology-combat-1')
            r=mcp.call(db,'submit_experiment',request('technology.combat.resolve',script()))
            self.assertEqual(r['engine'],'technology-combat-1');self.assertEqual(canonical(mcp.TOOLS),before)

    def test_queue_requires_matching_real_worker_and_idempotent_uuid(self):
        with TemporaryDirectory() as tmp,closing(store.connect(Path(tmp))) as db:
            req=request('technology.combat.job.submit',dict(plan=plan()))
            with self.assertRaisesRegex(ValueError,'online existing'):mcp.call(db,'submit_experiment',req)
            online(db,['powered-1'])
            with self.assertRaisesRegex(ValueError,'technology-combat-1'):mcp.call(db,'submit_experiment',req)
            online(db);first=mcp.call(db,'submit_experiment',req)
            self.assertEqual(first,mcp.call(db,'submit_experiment',req));self.assertEqual(db.execute('SELECT count(*) FROM jobs').fetchone()[0],1)
            other=deepcopy(req);other['configuration']['request']['payload']['plan']['seed']+=1
            with self.assertRaisesRegex(ValueError,'new UUID'):mcp.call(db,'submit_experiment',other)

    def test_source_drift_rejects_resume_and_preserves_historical_job(self):
        with TemporaryDirectory() as tmp,closing(store.connect(Path(tmp))) as db:
            online(db);r=mcp.call(db,'submit_experiment',request('technology.combat.job.submit',dict(plan=plan())))
            job=r['job_id'];mcp.call(db,'submit_experiment',request('job.cancel',dict(job_id=job)))
            spec=json.loads(db.execute('SELECT spec FROM jobs WHERE id=?',(job,)).fetchone()[0])
            spec['engine_source_sha256']='0'*64;db.execute('UPDATE jobs SET spec=? WHERE id=?',(canonical(spec),job));db.commit()
            with self.assertRaisesRegex(ValueError,'same version'):mcp.call(db,'submit_experiment',request('job.resume',dict(job_id=job)))
            self.assertEqual(db.execute('SELECT state FROM jobs WHERE id=?',(job,)).fetchone()[0],'cancelled')

    def test_configuration_drift_rejects_resume_without_mutating_cancelled_job(self):
        with TemporaryDirectory() as tmp,closing(store.connect(Path(tmp))) as db:
            online(db);r=mcp.call(db,'submit_experiment',request('technology.combat.job.submit',dict(plan=plan())))
            job=r['job_id'];mcp.call(db,'submit_experiment',request('job.cancel',dict(job_id=job)))
            spec=json.loads(db.execute('SELECT spec FROM jobs WHERE id=?',(job,)).fetchone()[0])
            spec['plan']['seed']+=1;db.execute('UPDATE jobs SET spec=? WHERE id=?',(canonical(spec),job));db.commit()
            with self.assertRaisesRegex(ValueError,'same immutable'):mcp.call(db,'submit_experiment',request('job.resume',dict(job_id=job)))
            self.assertEqual(db.execute('SELECT state FROM jobs WHERE id=?',(job,)).fetchone()[0],'cancelled')

    def test_results_are_paged_under_new_engine_and_do_not_modify_old_rows(self):
        with TemporaryDirectory() as tmp,closing(store.connect(Path(tmp))) as db:
            online(db);p=plan();r=mcp.call(db,'submit_experiment',request('technology.combat.job.submit',dict(plan=p)))
            job=r['job_id'];result=simulate(dict(plan=p),lambda _:True)
            db.execute("UPDATE jobs SET state='completed',result=?,progress=4 WHERE id=?",(canonical(result),job))
            old=str(uuid4());db.execute("INSERT INTO jobs(id,spec,state,result) VALUES (?,?,'completed',?)",(old,'{}','{"retained":true}'));db.commit()
            summary=mcp.call(db,'submit_experiment',request('job.results',dict(job_id=job)))
            self.assertEqual(summary['engine'],'technology-combat-1')
            page=mcp.call(db,'submit_experiment',request('job.results',dict(job_id=job,view='receipts')))
            self.assertEqual(len(page['items']),1)
            self.assertEqual(db.execute('SELECT result FROM jobs WHERE id=?',(old,)).fetchone()[0],'{"retained":true}')


if __name__=='__main__':unittest.main()
