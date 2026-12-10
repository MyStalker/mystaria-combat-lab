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


if __name__ == '__main__':
    unittest.main()
