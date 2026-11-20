"""Protected, disposable Windows MCP/worker validation; never the live queue.

No tunnel, launcher, credentials or original databases are read or changed.
"""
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

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from combat_lab import store, windows
from combat_lab.lifecycle import read_json, write_json


def main():
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,default=ROOT/"docs/ELEMENTAL_VALIDATION.json")
    args=parser.parse_args()
    report = {"transport": "isolated existing MCP stdio adapter + Windows resource-limited worker",
              "live_connected_chatgpt_mcp": False, "seed": 42, "trials_per_matchup": 200,
              "resource_limits": {"target": windows.MEMORY_TARGET, "ceiling": windows.MEMORY_CEILING,
                                  "threads": 1, "priority": "below normal", "pacing": "wait at least compute time"}}
    with tempfile.TemporaryDirectory(prefix="mystaria-elemental-validation-") as temp:
        env = dict(os.environ, LOCALAPPDATA=temp)
        root = Path(temp)/"MystariaCombatLab/v1"
        flags = subprocess.CREATE_NO_WINDOW
        worker = subprocess.Popen([sys.executable, "-m", "combat_lab.worker"], cwd=ROOT, env=env,
                                  creationflags=flags, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        def adapter_start():
            return subprocess.Popen([sys.executable, str(ROOT/"run_mcp.py")], cwd=ROOT, env=env,
                                    creationflags=flags, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                    text=True, encoding="utf-8")
        adapter = adapter_start()

        def call(name, args):
            adapter.stdin.write(json.dumps({"jsonrpc":"2.0", "id":1, "method":"tools/call",
                                            "params":{"name":name, "arguments":args}})+"\n")
            adapter.stdin.flush()
            response = json.loads(adapter.stdout.readline())
            result = response["result"]
            if result.get("isError"):
                raise RuntimeError(result["content"])
            return result["structuredContent"]

        def submit(spec):
            args = {"experiment_id": str(uuid4()), "seed": spec["seed"], "trials": spec["trials"],
                    "experiment_type":spec["experiment_type"], "configuration":{k:v for k,v in spec.items() if k not in ("experiment_type","seed","trials")}}
            call("submit_experiment", args)
            call("submit_experiment", args)  # idempotent exact retry
            return args["experiment_id"]

        def run(spec):
            job = submit(spec)
            deadline = time.monotonic()+120
            while True:
                status = call("experiment_status", {"experiment_id":job})
                if status["state"] not in ("queued", "running"):
                    break
                if time.monotonic()>deadline or worker.poll() is not None:
                    raise RuntimeError("Isolated worker timeout")
                time.sleep(.05)
            if status["state"] != "completed":
                raise RuntimeError(status)
            return job, call("experiment_results", {"experiment_id":job})["result"]

        def close_adapter():
            adapter.stdin.close()
            adapter.wait(timeout=5)
            adapter.stdout.close()

        try:
            deadline = time.monotonic()+15
            while not (root/"worker-runtime.json").exists():
                if worker.poll() is not None or time.monotonic()>deadline:
                    raise RuntimeError("Isolated worker startup failed")
                time.sleep(.05)
            with closing(store.connect(root)) as db:
                while not store.online(db):
                    if time.monotonic()>deadline: raise RuntimeError("No worker heartbeat")
                    time.sleep(.05)
            spec=json.loads((ROOT/"examples/elemental-smoke.json").read_text())
            spec["trace_trials"] = 2
            job, result = run(spec)
            _, repeat = run(spec)
            assert result["simulation_sha256"] == repeat["simulation_sha256"]
            assert all(m["outcomes"]["unresolved"]==0 for m in result["matchups"])
            report.update(ruleset=result["ruleset"], canon_commit=result["canon_commit"],
                          simulation_sha256=result["simulation_sha256"], reproduction_verified=True,
                          smoke_matchups=[])
            for m in result["matchups"]:
                report["smoke_matchups"].append({"name":m["name"], "encounters":m["encounters"], "outcomes":m["outcomes"],
                    "rounds":m["rounds"], "combatants":[{k:v for k,v in c.items() if k not in ("elemental_magnitude",)} for c in m["combatants"]]})
            # These features must actually occur, not merely parse successfully.
            indexed = {m["name"]:m for m in result["matchups"]}
            assert indexed["freeze_shatter"]["combatants"][0]["metric_totals"].get("shatters",0)>0
            assert indexed["cleanse_defense"]["combatants"][0]["metric_totals"].get("cleanse_uses",0)>0
            assert indexed["lightning_discharge"]["combatants"][1]["metric_totals"].get("lightning_successful_discharges",0)>0
            assert indexed["air_multi_element"]["combatants"][1]["metric_totals"].get("air_explosions",0)>0
            # All published schema-2 configurations reach real worker dispatch.
            report["configuration_smokes"] = []
            for path in sorted((ROOT/"examples").glob("elemental-*.json")):
                fixture=json.loads(path.read_text()); fixture["trials"]=20; fixture["trace_trials"]=0
                _, diagnostic=run(fixture)
                report["configuration_smokes"].append({"file":path.name, "digest":diagnostic["simulation_sha256"],
                    "encounters":diagnostic["performance"]["encounters"],
                    "unresolved":sum(m["outcomes"]["unresolved"] for m in diagnostic["matchups"])})
            close_adapter(); adapter=adapter_start()
            restored=call("experiment_results",{"experiment_id":job})["result"]
            assert restored["simulation_sha256"] == result["simulation_sha256"]
            report["adapter_restart_persistence_verified"] = True
            cancel=deepcopy(spec); cancel["matchups"]=cancel["matchups"][:1]; cancel["trials"]=2_000_000
            cancelled=submit(cancel)
            call("cancel_experiment",{"experiment_id":cancelled})
            state=call("experiment_results",{"experiment_id":cancelled})
            assert state["state"]=="cancelled" and "result" not in state
            report["cancellation_without_partial_result_verified"] = True
            report["worker_performance"] = result["performance"]
            target=args.output
            target.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
            for m in report["smoke_matchups"]:
                c=m["combatants"][0]
                print(json.dumps({"name":m["name"],"trials":m["encounters"],"win_rate":c["win_rate_all_encounters"],
                                  "ci95":c["uncertainty"]["ci95"],"outcomes":m["outcomes"]}),flush=True)
            print("Verified reproduction, persistence, cancellation and all elemental examples",flush=True)
        finally:
            record=read_json(root/"worker-runtime.json")
            if record: write_json(root/"worker-stop.json",{"token":record["token"]})
            try: worker.wait(timeout=5)
            except subprocess.TimeoutExpired:
                worker.terminate(); worker.wait(timeout=5)
            if adapter.poll() is None: close_adapter()


if __name__ == "__main__": main()
