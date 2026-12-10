"""Start once on the Windows host, independently of the tunnel."""

from contextlib import closing
import json
import msvcrt
import sqlite3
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
    from .runtime_diagnostics import worker_identity
    return canonical(dict(source_provenance(),extensions=['powered-1','technology-combat-1','machine-combat-1','body-interface-1','shared-status-1','shared-burning-1','encounter-1','component-search-1','hp-spatial-1','hp-area-1','hp-launcher-1','hp-barrier-1','hp-projection-1','hp-interception-1','hp-collimation-1','hp-hostile-1','hp-projector-1','hp-hardlight-1','hp-defense-1','hp-environment-1','hp-scenario-1','hp-tactics-1','hp-awareness-1','hp-planning-1','hp-sensors-1','hp-countersensors-1','hp-links-1','hp-team-1','hp-mission-1'],runtime=worker_identity(windows.protection_report)))


def heartbeat(db):
    db.execute("INSERT OR REPLACE INTO worker VALUES (1, ?)", (time.time(),))
    db.execute("INSERT OR REPLACE INTO worker_capabilities VALUES (1, 'research-1')")

    db.execute('INSERT OR REPLACE INTO worker_runtime VALUES (1,?,?)',(VERSION,runtime_source()))


def busy(error):
    message = str(error).lower()
    return 'locked' in message or 'busy' in message


BUSY_RETRY_SECONDS = 300


def write(db, control, statements):
    """Run one short write transaction, waiting out a submit's queue lock.

    A submit may hold BEGIN IMMEDIATE longer than SQLite's busy timeout while it
    validates a large plan. A running job's progress, batch and outcome writes
    must outlast that instead of failing the job with "database is locked".
    Gives up (re-raises) only after BUSY_RETRY_SECONDS or when the worker stops.
    """
    deadline = time.monotonic() + BUSY_RETRY_SECONDS
    while True:
        try:
            with db:
                return statements(db)
        except sqlite3.OperationalError as error:
            if not busy(error) or time.monotonic() >= deadline or control.stopped():
                raise
            time.sleep(0.25)


def run(db, control):
    with db:
        db.execute("UPDATE jobs SET state = 'failed', error = 'Worker interrupted' "
                   "WHERE state = 'running'")
    from .research_api import initialize
    initialize(db)
    with db:
        for row in db.execute("SELECT id,spec FROM jobs WHERE state='failed' AND error='Worker interrupted'").fetchall():
            spec=json.loads(row['spec'])
            if spec.get('experiment_type')=='research_job_v1' and spec.get('engine_version')==VERSION:
                db.execute("UPDATE jobs SET state='queued',error=NULL WHERE id=?",(row['id'],))
            elif spec.get('experiment_type') in ('powered_job_v1','technology_job_v1','machine_job_v1','interface_job_v1','shared_status_job_v1','shared_burning_job_v1','encounter_job_v1','component_search_job_v1','hp_spatial_job_v1','hp_area_job_v1','hp_launcher_job_v1','hp_barrier_job_v1','hp_projection_job_v1','hp_interception_job_v1','hp_collimation_job_v1','hp_hostile_job_v1','hp_projector_job_v1','hp_hardlight_job_v1','hp_defense_job_v1','hp_environment_job_v1','hp_scenario_job_v1','hp_tactics_job_v1','hp_awareness_job_v1','hp_planning_job_v1','hp_sensors_job_v1','hp_countersensors_job_v1','hp_links_job_v1','hp_team_job_v1','hp_mission_job_v1') and spec.get('engine_version')==VERSION and spec.get('engine_source_sha256')==json.loads(runtime_source())['engine_source_sha256']:
                db.execute("UPDATE jobs SET state='queued',error=NULL WHERE id=?",(row['id'],))
    while not control.stopped():
        job = None
        try:
            with db:
                db.execute("BEGIN IMMEDIATE")
                heartbeat(db)
                if windows.memory_available() >= windows.MEMORY_TARGET:
                    job = db.execute("SELECT id, spec FROM jobs WHERE state = 'queued' "
                                     "ORDER BY rowid LIMIT 1").fetchone()
                    if job:
                        db.execute("UPDATE jobs SET state = 'running' WHERE id = ?", (job["id"],))
        except sqlite3.OperationalError as error:
            # A submit may hold the queue write lock past the busy timeout while
            # it validates a slow plan. Nothing was claimed; poll again.
            if not busy(error):
                raise
            job = None
        if not job:
            time.sleep(0.25)
            continue
        execute(db, job, control)


def execute(db, job, control):
    job_id = job["id"]
    started = time.monotonic()

    def checkpoint(progress):
        nonlocal started
        # Author direction (December 9, 2026): no deliberate pacing sleep between
        # batches. Below-normal priority still yields to foreground programs.
        while True:
            if control.stopped():
                return False
            def report(db):
                running = db.execute(
                    "UPDATE jobs SET progress = ? WHERE id = ? AND state = 'running'",
                    (progress, job_id),
                ).rowcount == 1
                heartbeat(db)
                return running
            running = write(db, control, report)
            if not running:
                return False
            if windows.private_commit() >= windows.MEMORY_TARGET:
                write(db, control, lambda db: db.execute(
                    "UPDATE jobs SET state = 'failed', error = 'Worker memory target reached' "
                    "WHERE id = ? AND state = 'running'", (job_id,)))
                return False
            if windows.memory_available() >= windows.MEMORY_TARGET:
                started = time.monotonic()
                return True
            time.sleep(0.25)

    try:
        spec=json.loads(job["spec"])
        if spec.get("experiment_type") in ("research_job_v1","powered_job_v1","technology_job_v1","machine_job_v1","interface_job_v1","shared_status_job_v1","shared_burning_job_v1","encounter_job_v1","component_search_job_v1","hp_spatial_job_v1","hp_area_job_v1","hp_launcher_job_v1","hp_barrier_job_v1","hp_projection_job_v1","hp_interception_job_v1","hp_collimation_job_v1","hp_hostile_job_v1","hp_projector_job_v1","hp_hardlight_job_v1","hp_defense_job_v1","hp_environment_job_v1","hp_scenario_job_v1","hp_tactics_job_v1","hp_awareness_job_v1","hp_planning_job_v1","hp_sensors_job_v1","hp_countersensors_job_v1","hp_links_job_v1","hp_team_job_v1","hp_mission_job_v1"):
            from .research_api import initialize
            from .research_jobs import simulate as research_simulate
            if spec.get('experiment_type')=='powered_job_v1':
                from .powered_jobs import simulate as research_simulate
            if spec.get('experiment_type')=='technology_job_v1':
                from .technology_combat_jobs import simulate as research_simulate
            if spec.get('experiment_type')=='hp_mission_job_v1':
                from .hp_mission_jobs import simulate as research_simulate
            elif spec.get('experiment_type')=='hp_team_job_v1':
                from .hp_team_jobs import simulate as research_simulate
            elif spec.get('experiment_type')=='hp_links_job_v1':
                from .hp_links_jobs import simulate as research_simulate
            elif spec.get('experiment_type')=='hp_countersensors_job_v1':
                from .hp_countersensors_jobs import simulate as research_simulate
            elif spec.get('experiment_type')=='hp_sensors_job_v1':
                from .hp_sensors_jobs import simulate as research_simulate
            elif spec.get('experiment_type')=='hp_planning_job_v1':
                from .hp_planning_jobs import simulate as research_simulate
            elif spec.get('experiment_type')=='hp_awareness_job_v1':
                from .hp_awareness_jobs import simulate as research_simulate
            elif spec.get('experiment_type')=='hp_tactics_job_v1':
                from .hp_tactics_jobs import simulate as research_simulate
            elif spec.get('experiment_type')=='hp_scenario_job_v1':
                from .hp_scenario_jobs import simulate as research_simulate
            elif spec.get('experiment_type')=='hp_environment_job_v1':
                from .hp_environment_jobs import simulate as research_simulate
            elif spec.get('experiment_type')=='hp_defense_job_v1':
                from .hp_defense_jobs import simulate as research_simulate
            elif spec.get('experiment_type')=='hp_hardlight_job_v1':
                from .hp_hardlight_jobs import simulate as research_simulate
            elif spec.get('experiment_type')=='hp_projector_job_v1':
                from .hp_projector_jobs import simulate as research_simulate
            elif spec.get('experiment_type')=='hp_hostile_job_v1':
                from .hp_hostile_jobs import simulate as research_simulate
            elif spec.get('experiment_type')=='hp_collimation_job_v1':
                from .hp_collimation_jobs import simulate as research_simulate
            elif spec.get('experiment_type')=='hp_interception_job_v1':
                from .hp_interception_jobs import simulate as research_simulate
            elif spec.get('experiment_type')=='hp_projection_job_v1':
                from .hp_projection_jobs import simulate as research_simulate
            elif spec.get('experiment_type')=='hp_barrier_job_v1':
                from .hp_barrier_jobs import simulate as research_simulate
            elif spec.get('experiment_type')=='hp_launcher_job_v1':
                from .hp_launcher_jobs import simulate as research_simulate
            elif spec.get('experiment_type')=='hp_area_job_v1':
                from .hp_area_jobs import simulate as research_simulate
            elif spec.get('experiment_type')=='hp_spatial_job_v1':
                from .hp_spatial_jobs import simulate as research_simulate
            if spec.get('experiment_type')=='component_search_job_v1':
                from .component_search_jobs import simulate as research_simulate
            if spec.get('experiment_type')=='encounter_job_v1':
                from .encounter_jobs import simulate as research_simulate

            if spec.get('experiment_type')=='shared_burning_job_v1':
                from .shared_burning_jobs import simulate as research_simulate

            if spec.get('experiment_type')=='shared_status_job_v1':
                from .shared_status_jobs import simulate as research_simulate

            if spec.get('experiment_type')=='interface_job_v1':
                from .body_interface_jobs import simulate as research_simulate
            if spec.get('experiment_type')=='machine_job_v1':
                from .machine_jobs import simulate as research_simulate
            initialize(db)
            if spec.get('engine_version')!=VERSION or spec.get('engine_source_sha256')!=json.loads(runtime_source())['engine_source_sha256']:
                raise ValueError('Research resume requires the recorded engine version; replay snapshot as a new job')
            def load_batch(index):
                row=db.execute('SELECT aggregate FROM research_batches WHERE job_id=? AND task=?',(job_id,index)).fetchone()
                return json.loads(row[0]) if row else None
            def save_batch(index,aggregate):
                write(db, control, lambda db: db.execute('INSERT OR REPLACE INTO research_batches VALUES (?,?,?)',(job_id,index,canonical(aggregate))))
            result=research_simulate(spec,checkpoint,load_batch,save_batch)
        else:
            result = simulate(spec, checkpoint)
        if result is not None:
            if "performance" in result:
                result["performance"]["worker_memory"] = windows.memory_usage()
                from . import parallel
                result["performance"]["simulation_processes"] = parallel.processes()
            payload = canonical(result)
            write(db, control, lambda db: db.execute("UPDATE jobs SET state = 'completed', result = ? "
                  "WHERE id = ? AND state = 'running'", (payload, job_id)))
    except Exception as error:
        print(f"Experiment failed: {type(error).__name__}", file=sys.stderr)
        message = str(error)[:300] if isinstance(error, ValueError) else 'Simulation failed: ' + type(error).__name__
        if isinstance(error, sqlite3.OperationalError):
            message += ': ' + str(error)[:200]
        write(db, control, lambda db: db.execute("UPDATE jobs SET state = 'failed', error = ? "
              "WHERE id = ? AND state = 'running'", (message, job_id)))


def main():
    root = store.data_dir()
    with (root / "worker.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            raise SystemExit("A Combat Lab worker already holds this data directory.")
        windows.configure_worker()
        # Simulation children inherit the Job Object and below-normal priority.
        from . import parallel
        from .resources import SIMULATION_PROCESSES
        parallel.configure(SIMULATION_PROCESSES)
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
                parallel.shutdown()


if __name__ == "__main__":
    main()
