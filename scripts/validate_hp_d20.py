"""Small protected-worker integration; disposable state, no tunnel or live jobs."""
from contextlib import closing
from copy import deepcopy
import ctypes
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
from combat_lab.experiments import simulate
from combat_lab.lifecycle import read_json, write_json
from scripts.validate_examples import arguments


def main():
    if os.name != "nt":
        raise RuntimeError("Real protected worker verification requires Windows")
    with tempfile.TemporaryDirectory(prefix="mystaria-hp-d20-check-") as temporary:
        env = dict(os.environ, LOCALAPPDATA=temporary)
        data = Path(temporary)/"MystariaCombatLab/v1"
        worker = subprocess.Popen([sys.executable,"-m","combat_lab.worker"], cwd=ROOT, env=env,
            creationflags=subprocess.CREATE_NO_WINDOW, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        adapter = None
        def start_adapter():
            return subprocess.Popen([sys.executable,str(ROOT/"run_mcp.py")],cwd=ROOT,env=env,
                creationflags=subprocess.CREATE_NO_WINDOW,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                text=True,encoding="utf-8")
        def stop_adapter():
            if adapter:
                if adapter.poll() is None:
                    adapter.stdin.close()
                    adapter.wait(timeout=5)
                adapter.stdout.close()
        def rpc(method, params):
            adapter.stdin.write(json.dumps(dict(jsonrpc="2.0",id=1,method=method,params=params))+"\n")
            adapter.stdin.flush()
            # The outer development command is time-bounded by its caller.
            line = adapter.stdout.readline()
            if not line:
                raise RuntimeError("Isolated MCP adapter exited")
            reply = json.loads(line)
            if "error" in reply:
                raise RuntimeError(reply["error"])
            return reply["result"]
        def call(name, args):
            reply = rpc("tools/call",dict(name=name,arguments=args))
            if reply.get("isError"):
                raise RuntimeError(reply["content"])
            return reply["structuredContent"]
        def await_job(job_id):
            deadline = time.monotonic()+30
            while True:
                status = call("experiment_status",dict(experiment_id=job_id))
                if status["state"] not in ("queued","running"):
                    return status
                if worker.poll() is not None or time.monotonic()>deadline:
                    raise RuntimeError("Isolated HP/d20 check timed out")
                time.sleep(.02)
        def run(spec):
            args = arguments(spec)
            call("submit_experiment",args)
            call("submit_experiment",args)
            status = await_job(args["experiment_id"])
            if status["state"] != "completed":
                raise RuntimeError(status)
            result = call("experiment_results",dict(experiment_id=args["experiment_id"]))["result"]
            assert status["completed_trials"] == spec["trials"]*len(spec.get('matchups',spec.get('build_generation',{}).get('matchups',[])))
            assert status["worker_capability"] == "specialty-weapons-1"
            assert status['worker_runtime']['engine_version']=='0.13.0'
            assert status['worker_runtime']['source']['engine_source_sha256']==result['provenance']['engine_source_sha256']
            assert result["simulation_sha256"] == simulate(spec,lambda _: True)["simulation_sha256"]
            return args["experiment_id"], result
        try:
            deadline = time.monotonic()+15
            while not (data/"worker-runtime.json").exists():
                if worker.poll() is not None or time.monotonic()>deadline:
                    raise RuntimeError("Isolated protected worker startup failed")
                time.sleep(.05)
            with closing(store.connect(data)) as db:
                while not store.online(db):
                    if worker.poll() is not None or time.monotonic()>deadline:
                        raise RuntimeError("Isolated heartbeat failed")
                    time.sleep(.05)
            windows.kernel.GetPriorityClass.argtypes = [ctypes.c_void_p]
            windows.kernel.GetPriorityClass.restype = ctypes.c_uint32
            assert windows.kernel.GetPriorityClass(int(worker._handle)) == 0x4000
            adapter = start_adapter()
            assert len(rpc("tools/list",{})["tools"]) == 4
            legacy = dict(experiment_id=str(uuid4()),seed=42,trials=20000,
                          difficulty="average",attack_power=1000,power_threshold=500)
            call("submit_experiment",legacy)
            assert await_job(legacy["experiment_id"])["state"] == "completed"
            legacy_result = call("experiment_results",dict(experiment_id=legacy["experiment_id"]))["result"]
            assert legacy_result["simulation_sha256"] == "14cc883cde7fb886d082f3e0375f13e4bbb600c485bee84fe8faeac08a0180cd"
            print("PASS: protected worker, below-normal priority, four tools, frozen seed-42 legacy digest",flush=True)
            for filename in ("hp-d20-attack.json","hp-d20-duel.json","hp-d20-2-attack.json","hp-d20-2-duel.json","hp-d20-2-critical.json","hp-d20-2-coordination.json","training-1-attack.json","training-1-duel.json","training-3.1-attack.json","training-3.1-duel.json","training-3.2-attack.json","training-3.2-duel.json","training-3.2-generated.json","training-3.3-attack.json","training-3.3-duel.json","training-3.3-generated.json","training-3.3-races.json","training-3.3-attributes.json"):
                spec = json.loads((ROOT/"examples"/filename).read_text(encoding="utf-8"))
                spec["trials"] = 20
                job, result = run(spec)
                _, repeated = run(spec)
                assert result["simulation_sha256"] == repeated["simulation_sha256"]
                if spec['ruleset'] == 'training-1':
                    assert result['ruleset'] == 'training-1'
                    assert result['provenance']['engine_version'] == '0.13.0'
                    assert result['output_schema'] == 3
                    for matchup in result['resolved_configuration']['matchups']:
                        assert all(f['ledger']['tp_unspent'] >= 0 for f in matchup['resolved'])
                if spec['ruleset'] == 'hp-d20-2':
                    assert result['ruleset'] == 'hp-d20-2'
                    assert result['provenance']['engine_version'] == '0.13.0'
                    assert result['provenance']['output_schema'] == 2
                    if filename == 'hp-d20-2-critical.json':
                        events=[e for m in result['matchups'] for t in m['traces'] for e in t['trace']]
                        assert any(e['critical'] for e in events), 'fixture needs confirmed crit trace'
                        assert any(e['critical_threat'] and not e['critical'] for e in events), 'fixture needs failed confirmation trace'
                    if filename == 'hp-d20-2-coordination.json':
                        assert any(c['metrics']['coordination_switches'] for m in result['matchups'] for c in m['combatants'])
                print('DIGEST:',filename,result['simulation_sha256'],flush=True)
                stop_adapter()
                adapter = start_adapter()
                assert call("experiment_results",dict(experiment_id=job))["result"]["simulation_sha256"] == result["simulation_sha256"]
                print(f"PASS: {filename}, 20 trials per matchup, repeat/in-process digests and adapter-restart history",flush=True)
            # Bounded cancellation fixture; it is cancelled as soon as it starts.
            cancelled = deepcopy(json.loads((ROOT/"examples/hp-d20-attack.json").read_text()))
            cancelled["matchups"] = cancelled["matchups"][:1]
            cancelled["trials"] = 200
            cancelled["matchups"][0]["max_attempts"] = 1000
            cancelled["matchups"][0]["combatants"][1]["armor"]["rating"] = 1000000
            args = arguments(cancelled)
            call("submit_experiment",args)
            deadline = time.monotonic()+5
            while call("experiment_status",dict(experiment_id=args["experiment_id"]))["state"] == "queued":
                if time.monotonic()>deadline:
                    raise RuntimeError("Cancellation fixture never started")
                time.sleep(.002)
            status = call("cancel_experiment",dict(experiment_id=args["experiment_id"]))
            assert status["state"] == "cancelled", status
            time.sleep(.3)
            assert call("experiment_results",dict(experiment_id=args["experiment_id"]))["state"] == "cancelled"
            assert call("experiment_results",dict(experiment_id=legacy["experiment_id"]))["result"] == legacy_result
            print("PASS: running-job cancellation and retained legacy result; disposable state only",flush=True)
            print("Resource implementation unchanged: one worker; 4 GiB target / 6 GiB Job Object ceiling; existing pacing",flush=True)
            from combat_lab.specialty_fixtures import examples as specialty_examples
            for name,spec in specialty_examples().items():
                first_id,first=run(spec)
                second_id,second=run(spec)
                assert first['simulation_sha256']==second['simulation_sha256'],name
                assert first['diagnostic_version']=='specialty-weapons-1'
                print('PASS specialty '+name+': seed-42 repeat, protected Windows worker',flush=True)
        finally:
            record = read_json(data/"worker-runtime.json")
            if record:
                write_json(data/"worker-stop.json",dict(token=record["token"]))
            try:
                worker.wait(timeout=5)
            except subprocess.TimeoutExpired:
                worker.terminate()
                worker.wait(timeout=5)
            stop_adapter()


if __name__ == "__main__":
    main()
