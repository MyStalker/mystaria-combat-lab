"""Bounded waits for disposable development workers, never service management."""
import time


def await_job(adapter, job, *, worker=None, timeout=180, stall_timeout=60,
              progress_unit=None):
    """Allow slow, advancing CI work while rejecting stalls and dead workers.

    Worker pacing, memory admission, trial counts and checkpoint sizes stay with
    the production engine. Neither heartbeats nor repeated identical status
    responses extend these deadlines.
    """
    started = time.monotonic()
    last_advance = started
    high_water = -1
    state = None
    while True:
        now = time.monotonic()
        if worker is not None and worker.poll() is not None:
            raise RuntimeError(f'Disposable worker exited (code {worker.poll()}) while awaiting {job}; last status: {state}')
        if now - started >= timeout or now - last_advance >= stall_timeout:
            reason = 'total deadline' if now - started >= timeout else 'no progress'
            raise RuntimeError(f'Disposable job {reason} after {now-started:.1f}s; last status: {state}')
        state = adapter.action('job.status', dict(job_id=job))
        if progress_unit is not None and state.get('progress_unit') != progress_unit:
            raise RuntimeError(f'Unexpected disposable job progress unit: {state}')
        if state['state'] == 'completed':
            return adapter.action('job.results', dict(job_id=job))
        if state['state'] in ('failed', 'cancelled'):
            raise RuntimeError(state)
        progress = state['completed_encounters']
        if type(progress) is not int or progress < 0:
            raise RuntimeError(f'Invalid disposable job progress: {state}')
        if progress > high_water:
            high_water = progress
            last_advance = time.monotonic()
        time.sleep(.1)
