"""Start once on the Windows host, independently of the tunnel."""

from contextlib import closing
import json
import msvcrt
import sys
import time

from . import VERSION, store, windows
from functools import lru_cache
from .training_batch import source_provenance
from .engine import canonical
from .experiments import simulate
from .lifecycle import WorkerControl


@lru_cache(maxsize=1)
def runtime_source():
    return canonical(source_provenance())


def heartbeat(db):
    db.execute("INSERT OR REPLACE INTO worker VALUES (1, ?)", (time.time(),))
    db.execute("INSERT OR REPLACE INTO worker_capabilities VALUES (1, 'foundational-progression-1')")

    db.execute('INSERT OR REPLACE INTO worker_runtime VALUES (1,?,?)',(VERSION,runtime_source()))


def run(db, control):
    with db:
        db.execute("UPDATE jobs SET state = 'failed', error = 'Worker interrupted' "
                   "WHERE state = 'running'")
    while not control.stopped():
        job = None
        with db:
            db.execute("BEGIN IMMEDIATE")
            heartbeat(db)
            if windows.memory_available() >= windows.MEMORY_TARGET:
                job = db.execute("SELECT id, spec FROM jobs WHERE state = 'queued' "
                                 "ORDER BY rowid LIMIT 1").fetchone()
                if job:
                    db.execute("UPDATE jobs SET state = 'running' WHERE id = ?", (job["id"],))
        if not job:
            time.sleep(0.25)
            continue
        execute(db, job, control)


def execute(db, job, control):
    job_id = job["id"]
    started = time.monotonic()

    def checkpoint(progress):
        nonlocal started
        # Sleep at least as long as the batch took, even on an idle machine.
        time.sleep(max(0.002, time.monotonic() - started))
        while True:
            if control.stopped():
                return False
            with db:
                running = db.execute(
                    "UPDATE jobs SET progress = ? WHERE id = ? AND state = 'running'",
                    (progress, job_id),
                ).rowcount == 1
                heartbeat(db)
            if not running:
                return False
            if windows.private_commit() >= windows.MEMORY_TARGET:
                with db:
                    db.execute("UPDATE jobs SET state = 'failed', error = 'Worker memory target reached' "
                               "WHERE id = ? AND state = 'running'", (job_id,))
                return False
            if windows.memory_available() >= windows.MEMORY_TARGET:
                started = time.monotonic()
                return True
            time.sleep(0.25)

    try:
        result = simulate(json.loads(job["spec"]), checkpoint)
        if result is not None:
            if "performance" in result:
                result["performance"]["worker_memory"] = windows.memory_usage()
            with db:
                db.execute("UPDATE jobs SET state = 'completed', result = ? "
                           "WHERE id = ? AND state = 'running'", (canonical(result), job_id))
    except Exception as error:
        print(f"Experiment failed: {type(error).__name__}", file=sys.stderr)
        with db:
            message = str(error)[:300] if isinstance(error, ValueError) else 'Simulation failed: ' + type(error).__name__
            db.execute("UPDATE jobs SET state = 'failed', error = ? "
                       "WHERE id = ? AND state = 'running'", (message, job_id))


def main():
    root = store.data_dir()
    with (root / "worker.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            raise SystemExit("A Combat Lab worker already holds this data directory.")
        windows.configure_worker()
        control = WorkerControl(root)
        with closing(store.connect(root)) as db:
            print("Mystaria Combat Lab worker ready.", file=sys.stderr, flush=True)
            try:
                run(db, control)
            except KeyboardInterrupt:
                pass
            finally:
                with db:
                    db.execute("UPDATE jobs SET state = 'failed', error = 'Worker stopped' "
                               "WHERE state = 'running'")
                    db.execute("DELETE FROM worker")
                    db.execute("DELETE FROM worker_capabilities")
                    db.execute("DELETE FROM worker_runtime")
                control.close()


if __name__ == "__main__":
    main()
