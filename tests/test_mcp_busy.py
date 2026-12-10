"""The stdio adapter waits out a briefly locked queue instead of failing the call."""
import json
import sqlite3
import threading
import time
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

from combat_lab import mcp, store


def status_request(job_id):
    return {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
            "params": {"name": "experiment_status", "arguments": {"experiment_id": job_id}}}


class AdapterBusyQueueTests(unittest.TestCase):
    def test_retries_a_locked_queue_then_answers(self):
        attempts = []

        def operation():
            attempts.append(1)
            if len(attempts) < 3:
                raise sqlite3.OperationalError('database is locked')
            return 'ok'

        self.assertEqual(mcp.busy_retry(operation, seconds=5), 'ok')
        self.assertEqual(len(attempts), 3)

    def test_other_storage_errors_are_not_retried(self):
        attempts = []

        def operation():
            attempts.append(1)
            raise sqlite3.OperationalError('no such table: jobs')

        with self.assertRaises(sqlite3.OperationalError):
            mcp.busy_retry(operation, seconds=5)
        self.assertEqual(len(attempts), 1)

    def test_gives_up_after_the_deadline(self):
        def operation():
            raise sqlite3.OperationalError('database is locked')

        with self.assertRaises(sqlite3.OperationalError):
            mcp.busy_retry(operation, seconds=0)

    def test_status_call_outlasts_a_writer_holding_the_queue(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            db = store.connect(root)
            job_id = '00000000-0000-4000-8000-0000000000aa'
            with db:
                db.execute("INSERT INTO jobs (id, spec, state) VALUES (?, ?, 'queued')",
                           (job_id, json.dumps({'seed': 1, 'trials': 1})))
            db.execute('PRAGMA busy_timeout=100')
            locked, done = threading.Event(), threading.Event()

            def hold():
                other = store.connect(root)
                try:
                    other.execute('BEGIN EXCLUSIVE')
                    locked.set()
                    time.sleep(1)
                    other.rollback()
                finally:
                    other.close()
                    done.set()

            try:
                holder = threading.Thread(target=hold, daemon=True)
                holder.start()
                self.assertTrue(locked.wait(10))
                with mock.patch.object(mcp, 'total_trials', lambda spec: 1):
                    reply = mcp.response(status_request(job_id), db)
                self.assertTrue(done.wait(10))
                holder.join(10)
                self.assertFalse(reply['result']['isError'], reply)
                self.assertEqual(reply['result']['structuredContent']['state'], 'queued')
            finally:
                db.close()


if __name__ == '__main__':
    unittest.main()
