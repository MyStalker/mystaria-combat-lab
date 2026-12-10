from contextlib import closing
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4
import json
import unittest
from combat_lab import store
from combat_lab.research_api import handle
from combat_lab.runtime_diagnostics import report,worker_identity,process_identity,validate_evidence


class RuntimeDiagnosticTests(unittest.TestCase):
    def setUp(self):
        temporary=TemporaryDirectory();self.addCleanup(temporary.cleanup)
        self.db=store.connect(Path(temporary.name));self.addCleanup(self.db.close)

    def test_older_worker_evidence_remains_unknown(self):
        self.db.execute("INSERT INTO worker_runtime VALUES (1,'4.0.0',?)",(json.dumps(dict(engine_source_sha256='old')),))
        r=report(self.db)
        self.assertIsNone(r['worker']['runtime'])
        self.assertFalse(r['adapter_worker_source_equal'])
        self.assertTrue(r['queue']['idle'])

    def test_queue_counts_running_and_queued_without_mutating_jobs(self):
        for i,state in enumerate(('queued','running','completed','cancelled')):
            self.db.execute('INSERT INTO jobs (id,spec,state) VALUES (?,?,?)',(str(uuid4()),'{}',state))
        before=self.db.execute('SELECT * FROM jobs ORDER BY rowid').fetchall()
        r=report(self.db)
        self.assertEqual(r['queue']['pending_count'],2)
        self.assertFalse(r['queue']['idle'])
        self.assertEqual(len(r['queue']['pending']),2)
        self.assertEqual(before,self.db.execute('SELECT * FROM jobs ORDER BY rowid').fetchall())

    def test_worker_executable_identity_and_observed_protection_are_separate(self):
        r=worker_identity(lambda:dict(verified=True,active_process_limit=1))
        self.assertGreater(r['pid'],0)
        self.assertTrue(r['python_executable'])
        self.assertTrue(r['source_directory'])
        self.assertEqual(r['observed_protection']['active_process_limit'],1)
        def fail():raise OSError('unavailable')
        self.assertFalse(worker_identity(fail)['observed_protection']['verified'])

    def test_nested_action_is_read_only_and_rejects_unknown_payload(self):
        def request(payload):
            return dict(experiment_id=str(uuid4()),experiment_type='hp_d20_duel_v1',seed=0,trials=1,
                configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action='runtime.status',payload=payload)))
        r=handle(self.db,request({}));self.assertTrue(r['diagnostic_only'])
        self.assertEqual(self.db.execute('SELECT count(*) FROM research_commands').fetchone()[0],0)
        with self.assertRaises(ValueError):handle(self.db,request({'restart':True}))

    def test_release_gate_requires_real_paths_and_all_retained_limits(self):
        expected=process_identity()
        from combat_lab.resources import MEMORY_CEILING,ACTIVE_PROCESS_LIMIT,MEMORY_TARGET
        p=dict(verified=True,priority_class=0x4000,below_normal=True,
               memory_ceiling_enabled=True,job_memory_ceiling_bytes=MEMORY_CEILING,
               active_process_limit_enabled=True,active_process_limit=ACTIVE_PROCESS_LIMIT,application_memory_target_bytes=MEMORY_TARGET)
        evidence=dict(expected,observed_protection=p)
        validate_evidence(evidence,expected)
        for key in p:
            changed=dict(p);changed.pop(key)
            with self.assertRaisesRegex(ValueError,'protection'):validate_evidence(dict(evidence,observed_protection=changed),expected)
        with self.assertRaisesRegex(ValueError,'mismatch'):validate_evidence(dict(evidence,source_directory='other'),expected)
        with self.assertRaises(ValueError):validate_evidence(None,expected)


if __name__=='__main__':unittest.main()
