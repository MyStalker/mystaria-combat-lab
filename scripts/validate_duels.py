"""Developer validation through the SAME four MCP operations and protected worker.

Uses disposable data only. Never opens the user's real experiment database,
credentials, tunnel profile, or Battleboards. No experiment UI is installed.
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
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from combat_lab import store
from combat_lab.lifecycle import read_json, write_json
from duel_fixtures import spec, variants


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--trials", type=int, default=10000)
    parser.add_argument("--output", type=Path, default=ROOT / "docs/validation-results.json")
    args = parser.parse_args()
    report = {"transport": "local newline-delimited MCP stdio + independent Windows-protected worker",
              "live_chatgpt_tunnel": False, "benchmark_trials": args.trials}
    with tempfile.TemporaryDirectory(prefix="mystaria-duel-validation-") as temp:
        env = dict(os.environ, LOCALAPPDATA=temp)
        worker = subprocess.Popen([sys.executable, "-m", "combat_lab.worker"], cwd=ROOT, env=env,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                  creationflags=subprocess.CREATE_NO_WINDOW)
        adapter = subprocess.Popen([sys.executable, str(ROOT / "run_mcp.py")], cwd=ROOT, env=env,
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8",
                                   creationflags=subprocess.CREATE_NO_WINDOW)
        root = Path(temp) / "MystariaCombatLab/v1"
        def rpc(method, params=None):
            adapter.stdin.write(json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}})+"\n")
            adapter.stdin.flush()
            response = json.loads(adapter.stdout.readline())
            assert "error" not in response, response
            return response["result"]

        def call(name, arguments):
            r = rpc("tools/call", {"name": name, "arguments": arguments})
            assert not r.get("isError"), r
            return r["structuredContent"]

        def run(s):
            experiment_id = str(uuid4())
            parameters = {"experiment_id": experiment_id, "seed": s["seed"], "trials": s["trials"]}
            if s.get("experiment_type"):
                parameters.update(experiment_type=s["experiment_type"],
                                  configuration={k: v for k, v in s.items() if k not in ("experiment_type", "seed", "trials")})
            else:
                parameters.update({k: v for k, v in s.items() if k not in ("seed", "trials")})
            call("submit_experiment", parameters)
            last_print = 0
            while True:
                status = call("experiment_status", {"experiment_id": experiment_id})
                assert worker.poll() is None, "worker exited"
                if status["state"] not in ("queued", "running"):
                    break
                if time.monotonic() - last_print >= 15:
                    print(json.dumps(status), flush=True)
                    last_print = time.monotonic()
                time.sleep(.1)
            assert status["state"] == "completed", status
            return call("experiment_results", {"experiment_id": experiment_id})

        try:
            deadline = time.monotonic() + 10
            while not (root / "worker-runtime.json").exists():
                assert worker.poll() is None
                assert time.monotonic() < deadline
                time.sleep(.05)
            with closing(store.connect(root)) as db:
                while not store.online(db):
                    assert time.monotonic() < deadline
                    time.sleep(.05)
            report["tool_names"] = [t["name"] for t in rpc("tools/list")["tools"]]
            old = {"seed": 42, "trials": 20000, "difficulty": "average", "attack_power": 100, "power_threshold": 120}
            legacy = run(old)
            assert legacy["result"]["simulation_sha256"] == "be0f843ab4ea04fa116eafecc2d99c2442156e9fb2e1ee9bbfa47b8002442a0c"
            report["legacy_digest"] = legacy["result"]["simulation_sha256"]
            test = variants()
            test["trials"] = 2000
            scenarios = run(test)
            repeat = run(test)
            assert scenarios["result"]["simulation_sha256"] == repeat["result"]["simulation_sha256"]
            report["scenario_digest"] = scenarios["result"]["simulation_sha256"]
            report["scenario_results"] = scenarios["result"]
            benchmark = spec(args.trials)
            bench = run(benchmark)
            report["benchmark_result"] = bench["result"]
            # Queue, cancel, and retain no partial result.
            cancel = spec(1_000_000)
            cancel_args = {"experiment_id": str(uuid4()), "experiment_type": "warrior_duel_v1",
                           "seed": cancel.pop("seed"), "trials": cancel.pop("trials"),
                           "configuration": {k:v for k,v in cancel.items() if k != "experiment_type"}}
            call("submit_experiment", cancel_args)
            cancelled = call("cancel_experiment", {"experiment_id": cancel_args["experiment_id"]})
            assert cancelled["state"] == "cancelled"
            assert "result" not in call("experiment_results", {"experiment_id": cancel_args["experiment_id"]})
            report["cancellation_verified"] = True
            # Restart just the local adapter; persisted results must be byte-equivalent.
            adapter.stdin.close()
            adapter.wait(timeout=5)
            adapter.stdout.close()
            adapter = subprocess.Popen([sys.executable, str(ROOT / "run_mcp.py")], cwd=ROOT, env=env,
                                       stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8",
                                       creationflags=subprocess.CREATE_NO_WINDOW)
            assert call("experiment_results", {"experiment_id": bench["experiment_id"]})["result"] == bench["result"]
            report["adapter_restart_persistence_verified"] = True
        finally:
            record = read_json(root / "worker-runtime.json")
            if record:
                write_json(root / "worker-stop.json", {"token": record["token"]})
            try:
                worker.wait(timeout=5)
            except subprocess.TimeoutExpired:
                worker.terminate()
                worker.wait(timeout=5)
            if adapter.poll() is None:
                adapter.stdin.close()
                adapter.wait(timeout=5)
            adapter.stdout.close()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("Validated: " + str(args.output), flush=True)


if __name__ == "__main__":
    main()
