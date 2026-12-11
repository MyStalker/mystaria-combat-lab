"""Balance-study client for the INSTALLED Mystaria Combat Lab on this PC.

Talks to the same queue/worker the ChatGPT tunnel uses by calling
combat_lab.mcp.call() from the installed checkout. It never starts, stops or
restarts services, never changes resource limits, and opens SQLite read-only
for discovery queries.

Usage (run from anywhere, with the installed checkout's interpreter setup):
  python labcall.py --lab <installed checkout> call   <in.json> <out.json>
  python labcall.py --lab <installed checkout> wait   <out.json> <job_id> [<job_id> ...]
  python labcall.py --lab <installed checkout> sql    <out.json> "<SELECT ...>"
  python labcall.py --lab <installed checkout> status <out.json>

in.json for `call` is either {"tool": ..., "arguments": {...}} or a list of them.
`wait` polls research job.status every 20 s until every listed job is terminal,
then writes job.status + job.results(summary) for each job.
"""
import argparse
import json
import sqlite3
import sys
import time
import uuid
from pathlib import Path


def lab_modules(lab):
    sys.path.insert(0, str(Path(lab).resolve()))
    from combat_lab import mcp, store  # noqa: E402
    return mcp, store


def research(mcp, db, action, payload, command_id=None):
    args = dict(experiment_id=command_id or str(uuid.uuid4()), experiment_type="hp_d20_duel_v1", seed=0, trials=1,
                configuration=dict(schema_version=4, ruleset="research-1",
                                   request=dict(api_version=1, action=action, payload=payload)))
    return mcp.call(db, "submit_experiment", args)


def do_call(mcp, store, src, dst):
    reqs = json.loads(Path(src).read_text(encoding="utf-8"))
    single = isinstance(reqs, dict)
    out = []
    db = store.connect(store.data_dir())
    try:
        for r in ([reqs] if single else reqs):
            try:
                out.append(dict(ok=True, label=r.get("label"), response=mcp.call(db, r["tool"], r["arguments"])))
            except Exception as e:  # report and continue
                out.append(dict(ok=False, label=r.get("label"), error=f"{type(e).__name__}: {e}"))
    finally:
        db.close()
    Path(dst).write_text(json.dumps(out[0] if single else out, indent=1), encoding="utf-8")
    print(json.dumps([dict(label=o.get("label"), ok=o["ok"], error=o.get("error")) for o in out]))


def patient(fn, tries=40, pause=15):
    """Retry a lab call while the queue database is briefly locked by the worker."""
    for n in range(tries):
        try:
            return fn()
        except sqlite3.OperationalError as e:
            if "locked" not in str(e) and "busy" not in str(e) or n == tries - 1:
                raise
            print(time.strftime("%H:%M:%S"), f"retrying after: {e}", flush=True)
            time.sleep(pause)


def do_wait(mcp, store, dst, jobs):
    db = store.connect(store.data_dir())
    try:
        while True:
            st = {j: patient(lambda j=j: research(mcp, db, "job.status", dict(job_id=j))) for j in jobs}
            states = {j: s.get("state") for j, s in st.items()}
            print(time.strftime("%H:%M:%S"), json.dumps({j[:8]: (s.get("state"), s.get("completed_encounters"))
                                                         for j, s in st.items()}), flush=True)
            if all(v in ("completed", "failed", "cancelled") for v in states.values()):
                break
            time.sleep(20)
        out = {}
        for j in jobs:
            out[j] = dict(status=st[j])
            if states[j] == "completed":
                out[j]["summary"] = patient(lambda j=j: research(mcp, db, "job.results", dict(job_id=j, view="summary")))
        Path(dst).write_text(json.dumps(out, indent=1), encoding="utf-8")
    finally:
        db.close()


def do_sql(store, dst, query):
    if not query.lstrip().lower().startswith("select"):
        raise SystemExit("read-only SELECT only")
    path = store.data_dir() / "experiments.sqlite3"
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=10)
    try:
        cur = db.execute(query)
        cols = [c[0] for c in cur.description]
        rows = [dict(zip(cols, r)) for r in cur.fetchall()]
    finally:
        db.close()
    Path(dst).write_text(json.dumps(rows, indent=1), encoding="utf-8")
    print(f"{len(rows)} rows")


def do_status(mcp, store, dst):
    db = store.connect(store.data_dir())
    try:
        out = dict(capabilities=research(mcp, db, "capabilities", {}),
                   runtime=research(mcp, db, "runtime.status", {}),
                   online=store.online(db))
    finally:
        db.close()
    Path(dst).write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(dict(online=out["online"])))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lab", required=True)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("call"); c.add_argument("src"); c.add_argument("dst")
    w = sub.add_parser("wait"); w.add_argument("dst"); w.add_argument("jobs", nargs="+")
    s = sub.add_parser("sql"); s.add_argument("dst"); s.add_argument("query")
    t = sub.add_parser("status"); t.add_argument("dst")
    a = ap.parse_args()
    mcp, store = lab_modules(a.lab)
    if a.cmd == "call":
        do_call(mcp, store, a.src, a.dst)
    elif a.cmd == "wait":
        do_wait(mcp, store, a.dst, a.jobs)
    elif a.cmd == "sql":
        do_sql(store, a.dst, a.query)
    else:
        do_status(mcp, store, a.dst)


if __name__ == "__main__":
    main()
