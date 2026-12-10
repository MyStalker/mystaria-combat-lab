"""The idle worker must outlast a submit that holds the queue write lock."""
import os
import threading
import time
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock


class Control:
    def __init__(self):
        self.stop = threading.Event()

    def stopped(self):
        return self.stop.is_set()


@unittest.skipUnless(os.name == 'nt', 'the worker binds Windows process controls')
class WorkerQueueLockTests(unittest.TestCase):
    def test_idle_worker_outlasts_a_held_queue_write_lock(self):
        from combat_lab import store, worker
        with TemporaryDirectory() as directory:
            root = Path(directory)
            control, errors = Control(), []

            def target():
                db = store.connect(root)
                # Far shorter than the slow submit below, as on a slow host.
                db.execute('PRAGMA busy_timeout=100')
                try:
                    worker.run(db, control)
                except Exception as error:
                    errors.append(error)
                finally:
                    db.close()

            other = store.connect(root)
            # The heartbeat's protection report observes the real worker's Job
            # Object; this test checks queue locking only.
            patch = mock.patch.object(worker, 'runtime_source', lambda: '{}')
            patch.start()
            thread = threading.Thread(target=target, daemon=True)
            thread.start()
            try:
                deadline = time.monotonic() + 30
                while not store.online(other):
                    self.assertTrue(thread.is_alive(), errors)
                    self.assertLess(time.monotonic(), deadline, 'worker heartbeat')
                    time.sleep(.05)
                other.execute('BEGIN IMMEDIATE')
                time.sleep(1)
                other.rollback()
                released = time.time()
                while other.execute('SELECT heartbeat FROM worker').fetchone()[0] <= released:
                    self.assertTrue(thread.is_alive(), errors)
                    self.assertLess(time.monotonic(), deadline, 'heartbeat after release')
                    time.sleep(.05)
            finally:
                control.stop.set()
                thread.join(30)
                patch.stop()
                other.close()
            self.assertFalse(thread.is_alive())
            self.assertEqual(errors, [])

    def test_running_job_writes_outlast_a_held_queue_write_lock(self):
        # Progress, batch and outcome writes during a job retry a busy queue
        # instead of failing the job with "database is locked".
        from combat_lab import store, worker
        with TemporaryDirectory() as directory:
            root = Path(directory)
            db = store.connect(root)
            locked, done = threading.Event(), threading.Event()

            def hold():
                # A slow submit holding the queue write lock for a second.
                other = store.connect(root)
                try:
                    other.execute('BEGIN IMMEDIATE')
                    locked.set()
                    time.sleep(1)
                    other.rollback()
                finally:
                    other.close()
                    done.set()

            try:
                db.execute('PRAGMA busy_timeout=100')
                db.execute('CREATE TABLE IF NOT EXISTS probe (n INTEGER)')
                db.commit()
                holder = threading.Thread(target=hold, daemon=True)
                holder.start()
                self.assertTrue(locked.wait(10))
                started = time.monotonic()
                worker.write(db, Control(), lambda db: db.execute('INSERT INTO probe VALUES (1)'))
                self.assertTrue(done.wait(10))
                self.assertGreaterEqual(time.monotonic() - started, 0.5)
                self.assertEqual(db.execute('SELECT count(*) FROM probe').fetchone()[0], 1)
                holder.join(10)
            finally:
                db.close()

    def test_running_job_writes_stop_retrying_when_the_worker_stops(self):
        import sqlite3
        from combat_lab import store, worker
        with TemporaryDirectory() as directory:
            root = Path(directory)
            db, other = store.connect(root), store.connect(root)
            try:
                db.execute('PRAGMA busy_timeout=50')
                db.execute('CREATE TABLE IF NOT EXISTS probe (n INTEGER)')
                db.commit()
                other.execute('BEGIN IMMEDIATE')
                control = Control()
                control.stop.set()
                with self.assertRaises(sqlite3.OperationalError):
                    worker.write(db, control, lambda db: db.execute('INSERT INTO probe VALUES (1)'))
                other.rollback()
            finally:
                db.close()
                other.close()


if __name__ == '__main__':
    unittest.main()
