"""Developer MCP/worker integration, deterministic regression and paced benchmarks.

Disposable data directory only. No real history, credential, tunnel, launcher or
Battleboard is opened or changed. This is not an experiment-management UI.
"""
import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from uuid import uuid4

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
from combat_lab import store, windows
from combat_lab.lifecycle import read_json, write_json
from combat_lab.magic_schema import TYPES
from duel_fixtures import spec as warrior_spec, variants
from magic_fixtures import spec, scenarios, coefficient_study
from build_magic_examples import progression_matrix


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--trials", type=int, default=10000)
    parser.add_argument("--output", type=Path, default=ROOT/"docs/magic-validation.json")
    args = parser.parse_args()
    report = {"transport": "existing four-tool MCP stdio adapter and independent Windows-protected worker",
              "live_chatgpt_tunnel": False, "seed": 42, "benchmark_trials_per_matchup": args.trials,
              "data_scope": "disposable isolated data; user history/tunnel/credentials untouched",
              "resource_limits": {"memory_target_bytes": windows.MEMORY_TARGET, "job_commit_ceiling_bytes": windows.MEMORY_CEILING,
                                  "priority": "below normal", "simulation_threads": 1,
                                  "pacing": "wait at least compute duration per checkpoint; no GPU"}}
    with tempfile.TemporaryDirectory(prefix="mystaria-magic-validation-") as temp:
        env = dict(os.environ, LOCALAPPDATA=temp)
        worker = subprocess.Popen([sys.executable,"-m","combat_lab.worker"],cwd=ROOT,env=env,
                                  stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
        def adapter_start():
            return subprocess.Popen([sys.executable,str(ROOT/"run_mcp.py")],cwd=ROOT,env=env,
                stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding="utf-8",creationflags=subprocess.CREATE_NO_WINDOW)
        adapter = adapter_start()
        root = Path(temp)/"MystariaCombatLab/v1"

        def rpc(method,params=None):
            adapter.stdin.write(json.dumps({"jsonrpc":"2.0","id":1,"method":method,"params":params or {}})+"\n")
            adapter.stdin.flush()
            line=adapter.stdout.readline()
            assert line, "adapter closed"
            response=json.loads(line)
            assert "error" not in response,response
            return response["result"]

        def call(name,arguments):
            r=rpc("tools/call",{"name":name,"arguments":arguments})
            assert not r.get("isError"),r
            return r["structuredContent"]

        def submit(s):
            parameters={"experiment_id":str(uuid4()),"seed":s["seed"],"trials":s["trials"]}
            if s.get("experiment_type"):
                parameters.update(experiment_type=s["experiment_type"],configuration={k:v for k,v in s.items() if k not in ("seed","trials","experiment_type")})
            else:
                parameters.update({k:v for k,v in s.items() if k not in ("seed","trials")})
            call("submit_experiment",parameters)
            return parameters["experiment_id"]

        def run(s):
            job=submit(s)
            deadline=time.monotonic()+180
            last_update=0
            while True:
                status=call("experiment_status",{"experiment_id":job})
                assert worker.poll() is None,"worker exited"
                assert time.monotonic()<deadline,status
                if status["state"] not in ("queued","running"):break
                if time.monotonic()-last_update>=15:
                    print(json.dumps(status),flush=True)
                    last_update=time.monotonic()
                time.sleep(.05)
            assert status["state"]=="completed",status
            return call("experiment_results",{"experiment_id":job})

        try:
            deadline=time.monotonic()+10
            while not (root/"worker-runtime.json").exists():
                assert worker.poll() is None,"worker failed to start"
                assert time.monotonic()<deadline,"worker startup timed out"
                time.sleep(.05)
            with closing(store.connect(root)) as db:
                while not store.online(db):
                    assert time.monotonic()<deadline
                    time.sleep(.05)
            report["server"]=rpc("initialize",{"protocolVersion":"2025-06-18"})["serverInfo"]
            discovery=rpc("tools/list")["tools"]
            report["tool_names"]=[x["name"] for x in discovery]
            modes=discovery[0]["inputSchema"]["properties"]["experiment_type"]["enum"]
            assert set(TYPES).issubset(modes)
            report["supported_experiment_types"]=modes
            old={"seed":42,"trials":20000,"difficulty":"average","attack_power":100,"power_threshold":120}
            legacy=run(old)
            assert legacy["result"]["simulation_sha256"]=="be0f843ab4ea04fa116eafecc2d99c2442156e9fb2e1ee9bbfa47b8002442a0c"
            report["legacy_digest"]=legacy["result"]["simulation_sha256"]
            w=variants(); w["trials"]=200
            report["warrior_smoke"]=run(w)["result"]
            s=scenarios(200)
            scenario=run(s)
            repeat=run(s)
            assert scenario["result"]["simulation_sha256"]==repeat["result"]["simulation_sha256"]
            report["magic_smoke"]=scenario["result"]
            report["deterministic_reproduction_verified"]=True
            matrix=progression_matrix(); matrix["trials"]=20
            report["progression_defense_matrix_smoke"]=run(matrix)["result"]
            # Benchmarks are diagnostics, not a study selecting a coefficient.
            benchmarks={"warrior":warrior_spec(args.trials),"pyromancer_vs_warrior":spec(args.trials),
                        "wakecrafter_vs_warrior":spec(args.trials,"wakecraft"),
                        "symmetric_casters":spec(args.trials,symmetric=True)}
            mixed=spec(args.trials)
            mixed["matchups"][0]["combatants"][0]["caster"]["strategy"]="spellblade"
            benchmarks["spellblade_vs_warrior"]=mixed
            report["benchmarks"]={}
            for name,sheet in benchmarks.items():
                report["benchmarks"][name]=run(sheet)["result"]
                print(json.dumps({"benchmark":name,"performance":report["benchmarks"][name]["performance"]}),flush=True)
            # All four new names reach actual worker dispatch.
            sweep=run(coefficient_study(100))
            report["coefficient_sweep_smoke"]=sweep["result"]
            report["experiment_types_completed"]=list(TYPES)
            # A running job must reach a progress checkpoint before cancellation.
            cancel=spec(2_000_000)
            job=submit(cancel)
            deadline=time.monotonic()+15
            while True:
                state=call("experiment_status",{"experiment_id":job})
                if state["state"]=="running" and state["completed_trials"]>0:break
                assert time.monotonic()<deadline,state
                time.sleep(.025)
            start=time.monotonic()
            cancelled=call("cancel_experiment",{"experiment_id":job})
            assert cancelled["state"]=="cancelled"
            assert "result" not in call("experiment_results",{"experiment_id":job})
            # This sentinel can complete only after the worker exits the cancelled
            # encounter loop and proceeds to its next queued job.
            run(spec(2))
            report["running_cancellation"]={"verified":True,"progress_before_cancel":state["completed_trials"],
                                             "seconds_to_next_completed_job":time.monotonic()-start,"partial_result_published":False}
            # Queue cancellation as a separate state-machine path.
            blocker=submit(spec(2_000_000)); queued=submit(spec(2))
            assert call("cancel_experiment",{"experiment_id":queued})["state"]=="cancelled"
            call("cancel_experiment",{"experiment_id":blocker})
            report["queued_cancellation_verified"]=True
            # Invalid unsupported mechanics return an MCP error without a job.
            invalid=spec(2); invalid["matchups"][0]["magic"]["direct_damage"]="invented_canon"
            params={"experiment_id":str(uuid4()),"seed":42,"trials":2,"experiment_type":invalid["experiment_type"],
                    "configuration":{k:v for k,v in invalid.items() if k not in ("seed","trials","experiment_type")}}
            assert rpc("tools/call",{"name":"submit_experiment","arguments":params})["isError"]
            report["unsupported_rule_rejection_verified"]=True
            # Restart adapter only and retrieve old/new records unchanged.
            adapter.stdin.close(); adapter.wait(timeout=5); adapter.stdout.close()
            adapter=adapter_start()
            assert call("experiment_results",{"experiment_id":scenario["experiment_id"]})["result"]==scenario["result"]
            assert call("experiment_results",{"experiment_id":legacy["experiment_id"]})["result"]==legacy["result"]
            report["adapter_restart_old_and_new_persistence_verified"]=True
        finally:
            record=read_json(root/"worker-runtime.json")
            if record:write_json(root/"worker-stop.json",{"token":record["token"]})
            try:worker.wait(timeout=5)
            except subprocess.TimeoutExpired:
                worker.terminate(); worker.wait(timeout=5)
            if adapter.poll() is None:
                adapter.stdin.close(); adapter.wait(timeout=5)
            adapter.stdout.close()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print("Validated: "+str(args.output),flush=True)


if __name__=="__main__":main()
