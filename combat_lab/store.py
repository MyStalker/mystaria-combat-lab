"""Durable bounded queue shared by independent MCP sessions and one worker."""

import os
from pathlib import Path
import sqlite3
import time

from .engine import canonical

MAX_PENDING = 8
MAX_RECORDS = 1000
STALE_SECONDS = 10


def data_dir():
    path = Path(os.environ["LOCALAPPDATA"]) / "MystariaCombatLab" / "v1"
    path.mkdir(parents=True, exist_ok=True)
    return path


def connect(root):
    db = sqlite3.connect(root / "experiments.sqlite3", timeout=5)
    db.row_factory = sqlite3.Row
    db.executescript("""
        CREATE TABLE IF NOT EXISTS jobs (
            id TEXT PRIMARY KEY, spec TEXT NOT NULL, state TEXT NOT NULL,
            progress INTEGER NOT NULL DEFAULT 0, result TEXT, error TEXT
        );
        CREATE TABLE IF NOT EXISTS worker (
            id INTEGER PRIMARY KEY CHECK(id = 1), heartbeat REAL NOT NULL
        );
        CREATE TABLE IF NOT EXISTS worker_runtime (
            id INTEGER PRIMARY KEY CHECK(id = 1), engine_version TEXT NOT NULL,
            source_json TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS worker_capabilities (
            id INTEGER PRIMARY KEY CHECK(id = 1), version TEXT NOT NULL
        );
    """)
    return db


def online(db):
    worker = db.execute("SELECT heartbeat FROM worker").fetchone()
    return worker is not None and 0 <= time.time() - worker["heartbeat"] < STALE_SECONDS


def submit(db, job_id, spec):
    with db:
        db.execute("BEGIN IMMEDIATE")
        job = db.execute("SELECT spec FROM jobs WHERE id = ?", (job_id,)).fetchone()
        if job is not None:
            if job["spec"] != canonical(spec):
                raise ValueError("experiment_id already belongs to a different input")
            return
        if not online(db):
            raise ValueError("Combat Lab worker is offline")
        if "experiment_type" in spec:
            capability = db.execute("SELECT version FROM worker_capabilities WHERE id = 1").fetchone()
            from .hp_d20_schema import TYPES as HP_TYPES
            from .training_rules import flexible
            from .specialty_weapons import required as specialty_required
            if specialty_required(spec) and (capability is None or capability['version'] not in ('specialty-weapons-1','research-1')):
                raise ValueError('Running worker lacks specialty-weapons-1. Install Upgrade 3.4 through guarded deployment, restart and refresh the existing plugin.')
            from .foundation import required as foundation_required
            if foundation_required(spec) and (capability is None or capability['version'] not in ('foundational-progression-1','specialty-weapons-1','research-1')):
                raise ValueError('Running worker lacks foundational-progression-1. Install Upgrade 3.3 through guarded deployment, restart and refresh the existing plugin.')
            new_features = (flexible(spec.get('parameters',{})) or 'build_generation' in spec or
                any('temporary_modifiers' in f for m in spec.get('matchups',[]) for f in m.get('combatants',[])))
            if spec.get('ruleset')=='training-1' and new_features and (capability is None or capability['version'] not in ('flexible-specialization-1','foundational-progression-1','specialty-weapons-1','research-1')):
                raise ValueError('Running worker lacks flexible-specialization-1. Install Upgrade 3.2, restart the existing launcher and refresh the existing plugin.')
            if spec.get('ruleset') == 'training-1' and any('price_ladder' in s for s in spec.get('parameters',{}).get('training_schedule',{}).values()) and (capability is None or capability['version'] not in ('training-prices-1','flexible-specialization-1','foundational-progression-1','specialty-weapons-1','research-1')):
                raise ValueError('Running worker lacks training-prices-1. Install Upgrade 3.1, restart the existing launcher and refresh the existing plugin.')
            if spec.get('ruleset') == 'training-1' and (capability is None or capability['version'] not in ('training-1','training-prices-1','flexible-specialization-1','foundational-progression-1','specialty-weapons-1','research-1')):
                raise ValueError('Running worker lacks training-1. Install Upgrade 3, restart the existing launcher and refresh the existing plugin.')
            required_hp = spec.get('ruleset') if spec.get('ruleset') in ('hp-d20-1','hp-d20-2') else 'hp-d20-1'
            if spec.get('experiment_type') in HP_TYPES and (capability is None or
                    capability['version'] not in (('hp-d20-1','hp-d20-2','training-1','training-prices-1','flexible-specialization-1','foundational-progression-1','specialty-weapons-1','research-1') if required_hp == 'hp-d20-1' else ('hp-d20-2','training-1','training-prices-1','flexible-specialization-1','foundational-progression-1','specialty-weapons-1','research-1'))):
                raise ValueError(f"Running worker lacks {required_hp}. After review/installation refresh, finish active jobs and restart the existing launcher; refresh the existing plugin.")
            if spec.get("experiment_type") == "spatial_resolution_v1" and (capability is None or capability["version"] not in ("spatial-1", "hp-d20-1", "hp-d20-2", "training-1", "training-prices-1", "flexible-specialization-1", "foundational-progression-1", "specialty-weapons-1","research-1")):
                raise ValueError("Running worker lacks spatial-1. Install the reviewed build after active jobs finish; restart the existing launcher and refresh the plugin.")
            from .pyromancy_schema import present as flame_present
            zero_sr = any(m.get("magic",{}).get("typed_sr",{}).get("mr_weight") == 0 for m in spec.get("matchups",[]))
            if (flame_present(spec) or zero_sr) and (capability is None or capability["version"] not in ("flame-1", "spatial-1", "hp-d20-1", "hp-d20-2", "training-1", "training-prices-1", "flexible-specialization-1", "foundational-progression-1", "specialty-weapons-1","research-1")):
                raise ValueError("Running worker lacks flame-1 for three-flame Pyromancy / exact-zero SR. Finish active jobs and restart the reviewed build through the existing launcher; refresh the existing plugin.")
            from .targeting_schema import present
            if present(spec) and (capability is None or capability["version"] not in ("precision-1", "flame-1", "spatial-1", "hp-d20-1", "hp-d20-2", "training-1", "training-prices-1", "flexible-specialization-1", "foundational-progression-1", "specialty-weapons-1","research-1")):
                raise ValueError("Running worker lacks precision-1. Finish active jobs, then start the reviewed targeting build with the existing launcher; refresh the existing plugin.")
            if spec.get("experiment_type") not in HP_TYPES and spec.get("schema_version") == 2 and (capability is None or capability["version"] not in ("elemental-2","precision-1","flame-1","spatial-1","hp-d20-1", "hp-d20-2", "training-1", "training-prices-1", "flexible-specialization-1", "foundational-progression-1", "specialty-weapons-1","research-1")):
                raise ValueError("Running worker lacks elemental-2. Let active jobs finish, then Stop and Start the existing Combat Lab launcher; refresh the existing plugin.")
            if capability is None or capability["version"] not in ("magic-1", "elemental-2", "precision-1", "flame-1", "spatial-1", "hp-d20-1", "hp-d20-2", "training-1", "training-prices-1", "flexible-specialization-1", "foundational-progression-1", "specialty-weapons-1","research-1"):
                raise ValueError("Running worker predates Combat Speed initiative / magic-1. Stop and Start the existing Combat Lab launcher first.")
        counts = db.execute(
            "SELECT count(*), sum(state IN ('queued', 'running')) FROM jobs"
        ).fetchone()
        if counts[0] >= MAX_RECORDS or (counts[1] or 0) >= MAX_PENDING:
            raise ValueError("Experiment storage or queue is full")
        db.execute("INSERT INTO jobs (id, spec, state) VALUES (?, ?, 'queued')",
                   (job_id, canonical(spec)))
