from contextlib import closing
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4
import json,time,unittest

from combat_lab import VERSION,mcp,store
from combat_lab.engine import canonical
from combat_lab.shared_burning_fixtures import plan,script,scene
from combat_lab.shared_burning_jobs import prepare,simulate,empty,digest
from combat_lab.training_batch import source_provenance


def request(action,payload=None,identifier=None):
    return dict(experiment_id=identifier or str(uuid4()),experiment_type='hp_d20_duel_v1',seed=0,trials=1,
        configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action=action,payload=payload or {})))


def online(db,extensions=None):
    db.execute('INSERT OR REPLACE INTO worker VALUES (1,?)',(time.time(),))
    db.execute("INSERT OR REPLACE INTO worker_capabilities VALUES (1,'research-1')")
    source=dict(source_provenance(),extensions=extensions if extensions is not None else ['powered-1','technology-combat-1','machine-combat-1','shared-burning-1'])
    db.execute('INSERT OR REPLACE INTO worker_runtime VALUES (1,?,?)',(VERSION,canonical(source)));db.commit()


class SharedBurningStudyTests(unittest.TestCase):
    def test_end_phases_close_every_actual_body_clock_and_report_burning(self):
        p=plan();p['trace_trials']=2;r=simulate(dict(plan=p),lambda _:True)
        traces=r['cases'][0]['aggregate']['traces']
        self.assertTrue(all(not t['final_state']['burning_turn_owners'] for t in traces))
        self.assertTrue(any(e.get('burning_ticks') for t in traces for e in t['events']))
        self.assertGreater(sum(m['burning_packet_total'] for m in r['cases'][0]['summary']['metric_totals']),0)

    def test_exhausted_attacks_do_not_stop_still_burning_bodies(self):
        p=plan(2);p['max_rounds']=10;k=p['base']['scene']['shared']['body']['kernel']
        for pool in k['engineering']['pools']:
            if pool['kind'] in ('personal_mana','codex'):pool['contents']=[dict(color=c,amount=1 if pool['id']=='foe_mana' and c=='red' else 0) for c in pool['colors']]
        r=simulate(dict(plan=p),lambda _:True)['cases'][0]['summary']
        self.assertGreater(r['average_rounds'],2);self.assertEqual(r['outcome_reasons']['defeat'],1)
        self.assertGreater(r['metric_totals'][0]['burning_ticks'],0)

    def test_seeded_paired_repeats_and_totals_are_identical(self):
        a=simulate(dict(plan=plan()),lambda _:True);b=simulate(dict(plan=plan()),lambda _:True)
        self.assertEqual(a['simulation_sha256'],b['simulation_sha256']);self.assertEqual(a['completed_encounters'],4)
        self.assertTrue(a['cases'][0]['summary']['totals_valid']);self.assertEqual(len(a['cases'][0]['summary']['ci95']),2)

    def test_autonomous_paired_fixture_pays_real_activation_and_operation(self):
        p=plan();p['base']['scene']=scene(mode='autonomous');p['base']['strategies'][0]['actor']='mech'
        r=simulate(dict(plan=p),lambda _:True)
        self.assertTrue(r['cases'][0]['summary']['totals_valid'])
        self.assertGreater(r['cases'][0]['summary']['metric_totals'][0]['mp_spent'],0)

    def test_completed_batches_resume_with_exact_same_digest(self):
        p=plan(32);p['max_rounds']=2;saved={}
        r=simulate(dict(plan=p),lambda n:n<16,lambda i:deepcopy(saved.get(i)),lambda i,a:saved.__setitem__(i,deepcopy(a)))
        self.assertIsNone(r);self.assertEqual(saved[0]['completed'],16)
        resumed=simulate(dict(plan=p),lambda _:True,lambda i:deepcopy(saved.get(i)))
        self.assertEqual(resumed['simulation_sha256'],simulate(dict(plan=p),lambda _:True)['simulation_sha256'])

    def test_invalid_work_and_configuration_reject_before_queue(self):
        for mutate in (lambda p:p.update(max_work=1),lambda p:p.update(trials=3),
            lambda p:p['base']['strategies'][0].update(actor='foe'),lambda p:p['base']['combatants'].append('pilot'),
            lambda p:p['cases'].append(deepcopy(p['cases'][0]))):
            p=plan();mutate(p)
            with self.assertRaises(ValueError):prepare(p)

    def test_checkpoint_configuration_and_partial_batch_reject(self):
        p=plan();a=empty();a.update(completed=1,configuration_sha256=digest(p))
        with self.assertRaisesRegex(ValueError,'complete bounded batch'):simulate(dict(plan=p),lambda _:True,lambda _:a)
        a['configuration_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'matching immutable'):simulate(dict(plan=p),lambda _:True,lambda _:a)

    def test_actual_adapter_actions_preserve_four_tool_discovery(self):
        with TemporaryDirectory() as tmp,closing(store.connect(Path(tmp))) as db:
            before=canonical(mcp.TOOLS)
            self.assertEqual(mcp.call(db,'submit_experiment',request('shared.burning.specification'))['engine'],'shared-burning-1')
            self.assertEqual(mcp.call(db,'submit_experiment',request('shared.burning.resolve',script()))['engine'],'shared-burning-1')
            self.assertEqual(canonical(mcp.TOOLS),before)

    def test_admission_requires_matching_extension_and_same_uuid_is_idempotent(self):
        with TemporaryDirectory() as tmp,closing(store.connect(Path(tmp))) as db:
            req=request('shared.burning.job.submit',dict(plan=plan()))
            with self.assertRaisesRegex(ValueError,'online existing'):mcp.call(db,'submit_experiment',req)
            online(db,['powered-1'])
            with self.assertRaisesRegex(ValueError,'shared-burning-1'):mcp.call(db,'submit_experiment',req)
            online(db);r=mcp.call(db,'submit_experiment',req)
            self.assertEqual(r,mcp.call(db,'submit_experiment',req));self.assertEqual(db.execute('SELECT count(*) FROM jobs').fetchone()[0],1)

    def test_resume_rejects_source_or_configuration_change(self):
        for field in ('engine_source_sha256','configuration_sha256'):
            with TemporaryDirectory() as tmp,closing(store.connect(Path(tmp))) as db:
                online(db);r=mcp.call(db,'submit_experiment',request('shared.burning.job.submit',dict(plan=plan())))
                job=r['job_id'];mcp.call(db,'submit_experiment',request('job.cancel',dict(job_id=job)))
                spec=json.loads(db.execute('SELECT spec FROM jobs WHERE id=?',(job,)).fetchone()[0]);spec[field]='0'*64
                db.execute('UPDATE jobs SET spec=? WHERE id=?',(canonical(spec),job));db.commit()
                with self.assertRaises(ValueError):mcp.call(db,'submit_experiment',request('job.resume',dict(job_id=job)))
                self.assertEqual(db.execute('SELECT state FROM jobs WHERE id=?',(job,)).fetchone()[0],'cancelled')

    def test_paged_results_and_old_records_are_preserved(self):
        with TemporaryDirectory() as tmp,closing(store.connect(Path(tmp))) as db:
            online(db);p=plan();r=mcp.call(db,'submit_experiment',request('shared.burning.job.submit',dict(plan=p)))
            job=r['job_id'];out=simulate(dict(plan=p),lambda _:True)
            db.execute("UPDATE jobs SET state='completed',result=?,progress=4 WHERE id=?",(canonical(out),job))
            old=str(uuid4());db.execute("INSERT INTO jobs(id,spec,state,result) VALUES (?,?,'completed',?)",(old,'{}','{"old":true}'));db.commit()
            summary=mcp.call(db,'submit_experiment',request('job.results',dict(job_id=job)))
            self.assertEqual(summary['engine'],'shared-burning-1')
            self.assertTrue(mcp.call(db,'submit_experiment',request('job.results',dict(job_id=job,view='receipts')))['items'][0]['machines'])
            self.assertEqual(db.execute('SELECT result FROM jobs WHERE id=?',(old,)).fetchone()[0],'{"old":true}')


if __name__=='__main__':unittest.main()
