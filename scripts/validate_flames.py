"""Protected local MCP integration and balance suite. Never deploys or uses live data.

One disposable worker executes all experiments through the existing four MCP
tools, with unchanged limits and pacing. No direct Monte Carlo shortcut.
"""
from contextlib import closing
from copy import deepcopy
from hashlib import sha256
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from uuid import uuid4

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab import store,windows,VERSION
from combat_lab.lifecycle import read_json,write_json
from scripts.validate_examples import arguments
from scripts.build_flame_examples import batches


def summary(r):
    return {k:r[k] for k in ("ruleset","simulation_sha256","performance","provenance","paired_comparisons","matchups")}


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--primary-trials",type=int,default=5000)
    p.add_argument("--secondary-trials",type=int,default=1000)
    p.add_argument("--group",default="all")
    p.add_argument("--output",type=Path,default=ROOT/"validation-output/flame-1")
    args=p.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    if os.name!="nt":raise RuntimeError("Protected Windows worker required")
    report=dict(transport="isolated MCP stdio + protected local Windows worker",live_connected_chatgpt_mcp=False,
        engine_version=VERSION,seed=42,resource_limits=dict(target=windows.MEMORY_TARGET,ceiling=windows.MEMORY_CEILING,
        threads=1,priority="below normal",pacing="wait at least compute time"),batches=[])
    report["source_sha256"]=sha256(b"".join(str(f.relative_to(ROOT)).replace("\\","/").encode()+b"\0"+
        f.read_text(encoding="utf-8").encode() for f in sorted((ROOT/"combat_lab").rglob("*.py")))).hexdigest()
    def save():
        (args.output/"validation.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="mystaria-flame-validation-") as temporary:
        env=dict(os.environ,LOCALAPPDATA=temporary);data=Path(temporary)/"MystariaCombatLab/v1"
        flags=subprocess.CREATE_NO_WINDOW
        worker=subprocess.Popen([sys.executable,"-m","combat_lab.worker"],cwd=ROOT,env=env,
            creationflags=flags,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        adapter=None
        def start_adapter():
            return subprocess.Popen([sys.executable,str(ROOT/"run_mcp.py")],cwd=ROOT,env=env,
                creationflags=flags,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding="utf-8")
        def call(name,payload):
            adapter.stdin.write(json.dumps(dict(jsonrpc="2.0",id=1,method="tools/call",
                params=dict(name=name,arguments=payload)))+"\n");adapter.stdin.flush()
            value=json.loads(adapter.stdout.readline())["result"]
            if value.get("isError"):raise RuntimeError(value["content"])
            return value["structuredContent"]
        def run(s):
            payload=arguments(s);call("submit_experiment",payload);call("submit_experiment",payload)
            deadline=time.monotonic()+14400;last=time.monotonic()
            while True:
                st=call("experiment_status",dict(experiment_id=payload["experiment_id"]))
                if st["state"] not in ("queued","running"):break
                if worker.poll() is not None or time.monotonic()>deadline:raise RuntimeError("Worker unavailable or deadline exceeded")
                if time.monotonic()-last>30:
                    print(json.dumps(dict(progress=st["completed_trials"],total=st["trials"])),flush=True);last=time.monotonic()
                time.sleep(.15)
            if st["state"]!="completed":raise RuntimeError(st)
            r=call("experiment_results",dict(experiment_id=payload["experiment_id"]))["result"]
            return payload["experiment_id"],r
        try:
            deadline=time.monotonic()+20
            while not (data/"worker-runtime.json").exists():
                if worker.poll() is not None or time.monotonic()>deadline:raise RuntimeError("Worker startup failed")
                time.sleep(.05)
            with closing(store.connect(data)) as db:
                while not store.online(db):
                    if time.monotonic()>deadline:raise RuntimeError("Worker heartbeat failed")
                    time.sleep(.05)
            adapter=start_adapter()
            # Small smoke before expensive comparisons; exact rerun and retry.
            smoke=deepcopy(next(iter(batches().values())));smoke["trials"]=10
            job,a=run(smoke);_,b=run(smoke)
            assert a["simulation_sha256"]==b["simulation_sha256"]
            assert all(not m["outcomes"]["unresolved"] for m in a["matchups"])
            report["smoke"]=dict(encounters=sum(m["encounters"] for m in a["matchups"]),
                digest=a["simulation_sha256"],reproduction_verified=True,idempotent_retry_verified=True)
            # Freeze old elemental, precision and original-attack outcomes.
            old=json.loads((ROOT/"examples/elemental-smoke.json").read_text());old["trials"]=200;old["trace_trials"]=2
            _,r=run(old)
            assert r["simulation_sha256"]=="b7972660394c04a2d16c0ca348cfc84bd6be3ee1eb9c09e12a0028b315620487"
            report["legacy_elemental_digest"]=r["simulation_sha256"]
            old=json.loads((ROOT/"examples/precision-pyromancer-nullporcelain.json").read_text());old["trials"]=20
            _,r=run(old)
            assert r["simulation_sha256"]=="1b861d6dd30b863997d489e79db0a3b7ef2905392fd2d06d875f06f761b13ff1"
            report["legacy_precision_digest"]=r["simulation_sha256"]
            for name,s in batches().items():
                if args.group!="all" and not name.startswith(args.group):continue
                s["trials"]=args.primary_trials if name.startswith("primary") else args.secondary_trials
                print(json.dumps(dict(start=name,trials_per_matchup=s["trials"],matchups=len(s["matchups"]))),flush=True)
                job,r=run(s)
                assert all(not m["outcomes"]["unresolved"] for m in r["matchups"])
                (args.output/(name+".json")).write_text(json.dumps(r,indent=2)+"\n",encoding="utf-8")
                report["batches"].append(dict(name=name,**summary(r)));save()
                print(json.dumps(dict(completed=name,encounters=sum(m["encounters"] for m in r["matchups"]),
                    wall=r["performance"]["wall_seconds"])),flush=True)
            adapter.stdin.close();adapter.wait(timeout=5);adapter.stdout.close();adapter=start_adapter()
            assert call("experiment_results",dict(experiment_id=job))["result"]["simulation_sha256"]==r["simulation_sha256"]
            report["adapter_restart_persistence_verified"]=True
            cancellation=deepcopy(smoke);cancellation["trials"]=2000000;cancellation["matchups"]=cancellation["matchups"][:1]
            payload=arguments(cancellation);call("submit_experiment",payload)
            call("cancel_experiment",dict(experiment_id=payload["experiment_id"]))
            st=call("experiment_status",dict(experiment_id=payload["experiment_id"]))
            assert st["state"]=="cancelled"
            assert "result" not in call("experiment_results",dict(experiment_id=payload["experiment_id"]))
            report["cancellation_no_partial_result_verified"]=True;save()
        finally:
            record=read_json(data/"worker-runtime.json")
            if record:write_json(data/"worker-stop.json",dict(token=record["token"]))
            try:worker.wait(timeout=10)
            except subprocess.TimeoutExpired:worker.terminate();worker.wait(timeout=5)
            if adapter and adapter.poll() is None:
                adapter.stdin.close();adapter.wait(timeout=5);adapter.stdout.close()


if __name__=="__main__":main()
