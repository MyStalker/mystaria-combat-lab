"""Run the real protected Windows worker with disposable development state.

This is explicitly not the connected live queue. It never reads credentials,
changes the tunnel or touches historical experiment records.
"""
import argparse
from contextlib import closing
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from uuid import uuid4
from hashlib import sha256

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab import store, windows
from combat_lab.lifecycle import read_json, write_json
from scripts.validate_examples import arguments


def summary(result):
    return {"ruleset":result["ruleset"],"simulation_sha256":result["simulation_sha256"],
        "performance":result["performance"],"paired_comparisons":result.get("paired_comparisons",[]),
        "matchups":[{"name":m["name"],"encounters":m["encounters"],"outcomes":m["outcomes"],
            "rounds":m["rounds"]["mean"],"combatants":[{k:c[k] for k in
                ("name","wins","win_rate_all_encounters","uncertainty","metric_totals","targeting","resources")}
                for c in m["combatants"]]} for m in result["matchups"]]}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--trials",type=int,default=10000)
    parser.add_argument("--secondary-trials",type=int,default=1000)
    args=parser.parse_args()
    if os.name!="nt":raise RuntimeError("Protected worker verification requires Windows")
    report={"transport":"isolated MCP stdio and real protected Windows worker",
        "live_connected_chatgpt_mcp":False,"seed":42,
        "resource_limits":{"target":windows.MEMORY_TARGET,"ceiling":windows.MEMORY_CEILING,
            "threads":1,"priority":"below normal","pacing":"wait at least compute time"}}
    report["engine_source_sha256"]=sha256(b"".join(
        str(p.relative_to(ROOT)).replace("\\","/").encode()+b"\0"+p.read_text(encoding="utf-8").encode()
        for p in sorted((ROOT/"combat_lab").rglob("*.py")))).hexdigest()
    with tempfile.TemporaryDirectory(prefix="mystaria-precision-validation-") as temp:
        env=dict(os.environ,LOCALAPPDATA=temp)
        data=Path(temp)/"MystariaCombatLab/v1"
        worker=subprocess.Popen([sys.executable,"-m","combat_lab.worker"],cwd=ROOT,env=env,
            creationflags=subprocess.CREATE_NO_WINDOW,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        adapter=None

        def start_adapter():
            return subprocess.Popen([sys.executable,str(ROOT/"run_mcp.py")],cwd=ROOT,env=env,
                creationflags=subprocess.CREATE_NO_WINDOW,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                text=True,encoding="utf-8")

        def call(name,payload):
            adapter.stdin.write(json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
                "params":{"name":name,"arguments":payload}})+"\n")
            adapter.stdin.flush()
            value=json.loads(adapter.stdout.readline())["result"]
            if value.get("isError"):raise RuntimeError(value["content"])
            return value["structuredContent"]

        def run(spec):
            payload=arguments(spec)
            call("submit_experiment",payload)
            call("submit_experiment",payload)  # exact retry must remain idempotent
            last=time.monotonic()
            while True:
                status=call("experiment_status",{"experiment_id":payload["experiment_id"]})
                if status["state"] not in ("queued","running"):break
                if worker.poll() is not None:raise RuntimeError("Isolated worker exited")
                if time.monotonic()-last>5:
                    print(json.dumps({"progress":status["completed_trials"],"total":status["trials"]}),flush=True)
                    last=time.monotonic()
                time.sleep(.1)
            if status["state"]!="completed":raise RuntimeError(status)
            return payload["experiment_id"],call("experiment_results",{"experiment_id":payload["experiment_id"]})["result"]

        try:
            deadline=time.monotonic()+15
            while not (data/"worker-runtime.json").exists():
                if worker.poll() is not None or time.monotonic()>deadline:raise RuntimeError("Isolated worker startup failed")
                time.sleep(.05)
            with closing(store.connect(data)) as db:
                while not store.online(db):
                    if time.monotonic()>deadline:raise RuntimeError("Isolated heartbeat failed")
                    time.sleep(.05)
            adapter=start_adapter()
            legacy={"experiment_id":str(uuid4()),"seed":42,"trials":20000,
                "difficulty":"average","attack_power":1000,"power_threshold":500}
            call("submit_experiment",legacy)
            while call("experiment_status",{"experiment_id":legacy["experiment_id"]})["state"] in ("queued","running"):
                time.sleep(.05)
            report["legacy_attack_digest"]=call("experiment_results",{"experiment_id":legacy["experiment_id"]})["result"].get("simulation_sha256")
            assert report["legacy_attack_digest"]=="14cc883cde7fb886d082f3e0375f13e4bbb600c485bee84fe8faeac08a0180cd"
            primary=json.loads((ROOT/"examples/precision-pyromancer-nullporcelain.json").read_text())
            smoke=deepcopy(primary);smoke["trials"]=20
            job,a=run(smoke);_,b=run(smoke)
            assert a["simulation_sha256"]==b["simulation_sha256"]
            report["reproduction_verified"]=True
            report["reproduction_smoke_digest"]=a["simulation_sha256"]
            report["batches"]=[]
            for filename,trials in (("precision-pyromancer-nullporcelain.json",args.trials),
                    ("precision-materials-and-wakecraft.json",args.secondary_trials),
                    ("precision-progression.json",args.secondary_trials)):
                spec=json.loads((ROOT/"examples"/filename).read_text());spec["trials"]=trials
                job,result=run(spec)
                assert all(m["outcomes"]["unresolved"]==0 for m in result["matchups"])
                if filename.startswith("precision-pyromancer"):
                    ordinary,no_open=result["matchups"][0],result["matchups"][3]
                    assert ordinary["outcomes"]==no_open["outcomes"]
                    assert ordinary["combatants"][0]["wins"]==no_open["combatants"][0]["wins"]
                report["batches"].append({"file":filename,**summary(result)})
                (ROOT/"docs/PRECISION_VALIDATION.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
                for m in result["matchups"]:
                    c=m["combatants"][0]
                    print(json.dumps({"name":m["name"],"trials":m["encounters"],"win_rate":c["win_rate_all_encounters"],
                        "ci95":c["uncertainty"]["ci95"],"rounds":m["rounds"]["mean"],"outcomes":m["outcomes"]}),flush=True)
            adapter.stdin.close();adapter.wait(timeout=5);adapter.stdout.close()
            adapter=start_adapter()
            restored=call("experiment_results",{"experiment_id":job})["result"]
            assert restored["simulation_sha256"]==result["simulation_sha256"]
            report["adapter_restart_persistence_verified"]=True
            cancellation=deepcopy(primary);cancellation["matchups"]=cancellation["matchups"][:1];cancellation["trials"]=2000000
            cancel=arguments(cancellation);call("submit_experiment",cancel)
            call("cancel_experiment",{"experiment_id":cancel["experiment_id"]})
            assert call("experiment_results",{"experiment_id":cancel["experiment_id"]})["state"]=="cancelled"
            report["cancellation_verified"]=True
            (ROOT/"docs/PRECISION_VALIDATION.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
            print("Protected targeting verification completed",flush=True)
        finally:
            record=read_json(data/"worker-runtime.json")
            if record:write_json(data/"worker-stop.json",{"token":record["token"]})
            try:worker.wait(timeout=5)
            except subprocess.TimeoutExpired:worker.terminate();worker.wait(timeout=5)
            if adapter:
                if adapter.poll() is None:
                    adapter.stdin.close()
                    try:adapter.wait(timeout=5)
                    except subprocess.TimeoutExpired:adapter.terminate();adapter.wait(timeout=5)
                adapter.stdout.close()


if __name__=="__main__":main()
