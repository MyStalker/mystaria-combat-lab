from contextlib import closing
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from uuid import uuid4

from combat_lab import store
from combat_lab.engine import rolls, simulate

SPEC = {"seed": 42, "trials": 20000, "difficulty": "average",
        "attack_power": 100, "power_threshold": 120}


class EngineTests(unittest.TestCase):
    def test_repeatable_and_paired(self):
        result = simulate(SPEC, lambda _: True)
        self.assertEqual(result, simulate(SPEC, lambda _: True))
        self.assertEqual(list(rolls(42, 0, 5)), [3, 7, 3, 5, 2])
        full, quick, power = result["attacks"].values()
        self.assertEqual(full["hits"], power["hits"])
        self.assertLess(quick["hits"], full["hits"])
        self.assertLess(abs(full["hits"] / SPEC["trials"] - 0.65), 0.02)
        self.assertEqual(power["final_power"], 125)
        self.assertEqual(power["hits_meeting_fixture_threshold"], power["hits"])
        self.assertEqual(full["hits_meeting_fixture_threshold"], 0)
        self.assertEqual(power["self_pressure_points"], 1)

    def test_certain_and_impossible(self):
        for difficulty, expected in (("certain", 100), ("impossible", 0)):
            result = simulate(dict(SPEC, difficulty=difficulty, trials=100), lambda _: True)
            self.assertEqual(result["attacks"]["full_attack"]["hits"], expected)
        self.assertIsNone(simulate(SPEC, lambda _: False))


@unittest.skipUnless(sys.platform == "win32", "Windows service smoke test")
class ServiceTests(unittest.TestCase):
    def test_stdio_and_worker(self):
        with tempfile.TemporaryDirectory() as temp:
            env = dict(os.environ, LOCALAPPDATA=temp)
            worker = subprocess.Popen([sys.executable, "-m", "combat_lab.worker"], env=env,
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self.addCleanup(self.stop, worker)
            adapter = subprocess.Popen([sys.executable, "run_mcp.py"], env=env,
                                       stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                       text=True, encoding="utf-8")
            self.addCleanup(self.stop, adapter)
            try:
                self.exercise(adapter, worker, Path(temp) / "MystariaCombatLab" / "v1")
            finally:
                self.doCleanups()

    @staticmethod
    def stop(process):
        if process.poll() is None:
            process.terminate()
        process.wait(timeout=5)
        for stream in (process.stdin, process.stdout):
            if stream:
                stream.close()

    def exercise(self, adapter, worker, root):
        def rpc(method, params=None):
            request = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}
            adapter.stdin.write(json.dumps(request) + "\n")
            adapter.stdin.flush()
            return json.loads(adapter.stdout.readline())["result"]

        def call(name, **args):
            result = rpc("tools/call", {"name": name, "arguments": args})
            return json.loads(result["content"][0]["text"])

        self.assertEqual(rpc("initialize", {"protocolVersion": "2025-06-18"})["protocolVersion"],
                         "2025-06-18")
        self.assertEqual(len(rpc("tools/list")["tools"]), 4)
        deadline = time.monotonic() + 10
        with closing(store.connect(root)) as db:
            while not store.online(db):
                self.assertIsNone(worker.poll(), "Worker exited during startup")
                self.assertLess(time.monotonic(), deadline)
                time.sleep(0.05)

        experiment_id = str(uuid4())
        ids = {"experiment_id": experiment_id}
        self.assertIn("error", call("submit_experiment", **ids, **dict(SPEC, seed=True)))
        self.assertIn(call("submit_experiment", **ids, **SPEC)["state"], ("queued", "running"))
        self.assertEqual(call("submit_experiment", **ids, **SPEC)["experiment_id"], experiment_id)
        self.assertIn("error", call("submit_experiment", **ids, **dict(SPEC, seed=1)))

        while (status := call("experiment_status", **ids))["state"] in ("queued", "running"):
            self.assertLess(time.monotonic(), deadline, status)
            time.sleep(0.03)
        self.assertEqual(status["state"], "completed", status)
        self.assertEqual(call("experiment_results", **ids)["result"], simulate(SPEC, lambda _: True))
        self.assertEqual(call("cancel_experiment", **ids)["state"], "completed")

        ids = {"experiment_id": str(uuid4())}
        call("submit_experiment", **ids, **dict(SPEC, trials=2_000_000))
        self.assertEqual(call("cancel_experiment", **ids)["state"], "cancelled")
        self.assertNotIn("result", call("experiment_results", **ids))
