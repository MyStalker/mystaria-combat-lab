"""Deadline semantics are tested without real sleeps or production state."""
import unittest
from unittest.mock import Mock, patch

from scripts.worker_acceptance import await_job


class Clock:
    def __init__(self):
        self.now = 0

    def monotonic(self):
        return self.now

    def sleep(self, _):
        self.now += 30


class Adapter:
    def __init__(self, states):
        self.states = iter(states)
        self.last = None
        self.results = 0

    def action(self, action, payload):
        if action == 'job.results':
            self.results += 1
            return dict(simulation_sha256='recorded_digest')
        self.last = next(self.states, self.last)
        return self.last


def status(progress=0, state='running', **kw):
    return dict(state=state, completed_encounters=progress,
                progress_unit='area_encounters', worker_online=True, **kw)


class AcceptanceWaitTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.time = patch('scripts.worker_acceptance.time', self.clock)
        self.time.start()
        self.addCleanup(self.time.stop)

    def test_advancing_paired_batches_can_finish_after_old_total_timeout(self):
        adapter = Adapter([status(0), status(16), status(32), status(32, 'completed')])
        out = await_job(adapter, 'job', progress_unit='area_encounters')
        self.assertEqual(self.clock.now, 90)
        self.assertEqual(out['simulation_sha256'], 'recorded_digest')
        self.assertEqual(adapter.results, 1)

    def test_repeated_status_and_heartbeat_do_not_extend_stall_deadline(self):
        adapter = Adapter([status(16)])
        with self.assertRaisesRegex(RuntimeError, 'no progress.*completed_encounters.*16'):
            await_job(adapter, 'job')
        self.assertEqual(self.clock.now, 60)
        self.assertEqual(adapter.results, 0)

    def test_hard_total_deadline_applies_even_with_continuing_progress(self):
        adapter = Adapter([status(i) for i in range(10)])
        with self.assertRaisesRegex(RuntimeError, 'total deadline'):
            await_job(adapter, 'job', timeout=90)
        self.assertEqual(self.clock.now, 90)

    def test_regressing_progress_cannot_keep_resetting_stall_timer(self):
        adapter = Adapter([status(16), status(0), status(16)])
        with self.assertRaisesRegex(RuntimeError, 'no progress'):
            await_job(adapter, 'job')

    def test_failed_and_cancelled_jobs_surface_state_and_error(self):
        for state in ('failed', 'cancelled'):
            with self.subTest(state=state):
                adapter = Adapter([status(state=state, error='recorded reason')])
                with self.assertRaisesRegex(RuntimeError, 'recorded reason'):
                    await_job(adapter, 'job')
                self.assertEqual(adapter.results, 0)

    def test_worker_exit_stops_wait_before_any_request(self):
        adapter = Adapter([])
        with self.assertRaisesRegex(RuntimeError, 'worker exited'):
            await_job(adapter, 'job', worker=Mock(poll=Mock(return_value=1)))
        self.assertIsNone(adapter.last)

    def test_wrong_progress_unit_rejects(self):
        adapter = Adapter([dict(status(), progress_unit='other')])
        with self.assertRaisesRegex(RuntimeError, 'progress unit'):
            await_job(adapter, 'job', progress_unit='area_encounters')

    def test_invalid_progress_rejects_without_result(self):
        for progress in (-1, 1.5, True):
            with self.subTest(progress=progress):
                adapter = Adapter([status(progress)])
                with self.assertRaisesRegex(RuntimeError, 'Invalid.*progress'):
                    await_job(adapter, 'job')
                self.assertEqual(adapter.results, 0)


if __name__ == '__main__':
    unittest.main()
