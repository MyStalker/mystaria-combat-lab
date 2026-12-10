"""Launcher checks use disposable data only; never stop the user's live services."""
from contextlib import closing
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
import uuid

from combat_lab import launcher, launcher_windows as win, store
from combat_lab.lifecycle import read_json, write_json
from combat_lab.mcp import call, TOOLS


@unittest.skipUnless(sys.platform == 'win32', 'Windows launcher tests')
class LauncherTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.env = patch.dict(os.environ, LOCALAPPDATA=self.temp.name)
        self.env.start()
        self.addCleanup(self.env.stop)
        # Launcher validation must not depend on the developer's real interpreter,
        # tunnel executable or private profile. Tunnel execution is stubbed by the
        # tests that exercise start; the worker still uses the real interpreter.
        config = Path(self.temp.name) / 'fixture-profile.yaml'
        config.write_text('# Isolated test fixture, never a live tunnel profile\n')
        for name, value in (('PYTHON', Path(sys.executable)),
                            ('TUNNEL', Path(sys.executable)), ('CONFIG', config)):
            fixture = patch.object(launcher, name, value)
            fixture.start()
            self.addCleanup(fixture.stop)

    def test_dpapi_replace_and_remove(self):
        launcher.save_key('NOT-A-REAL-KEY-test-fixture')
        path = launcher.root() / 'runtime-key.dpapi'
        self.assertNotIn(b'NOT-A-REAL-KEY', path.read_bytes())
        self.assertEqual(win.protect(path.read_bytes(), True), b'NOT-A-REAL-KEY-test-fixture')
        launcher.save_key('replacement-test-fixture')
        self.assertEqual(win.protect(path.read_bytes(), True), b'replacement-test-fixture')
        path.unlink()
        self.assertFalse(path.exists())

    def test_native_process_identity(self):
        own = next(p for p in win.processes() if p['pid'] == os.getpid())
        self.assertTrue(own['args'])
        self.assertTrue(win.identity(os.getpid()))
        self.assertFalse(launcher.valid({'pid': os.getpid(), 'created': 1}))

    def test_missing_paths_and_key_fail_before_start(self):
        with patch.object(launcher, 'PYTHON', Path(self.temp.name) / 'missing.exe'):
            with self.assertRaisesRegex(RuntimeError, 'Missing installation'):
                launcher.start()
        with patch.object(launcher, 'tunnels', return_value=([], [])):
            with self.assertRaisesRegex(RuntimeError, 'Save the tunnel runtime key'):
                launcher.start()
        self.assertFalse((launcher.root() / 'worker-runtime.json').exists())

    def test_unknown_or_duplicate_tunnels_refused(self):
        for value in (([], [99]), ([{'pid': 1}, {'pid': 2}], [])):
            with patch.object(launcher, 'tunnels', return_value=value):
                with self.assertRaisesRegex(RuntimeError, 'No new tunnel'):
                    launcher.start()

    def test_operation_lock_prevents_concurrent_start_stop(self):
        with launcher.OperationLock():
            with self.assertRaisesRegex(RuntimeError, 'in progress'):
                with launcher.OperationLock():
                    pass

    def test_legacy_tunnel_not_terminated(self):
        with patch.object(launcher, 'tunnels', return_value=([{'pid': os.getpid()}], [])):
            with self.assertRaisesRegex(RuntimeError, 'started manually'):
                launcher.stop()

    def test_environment_only_tunnel_scope_is_not_guessed(self):
        with patch.object(win, 'processes', return_value=[dict(name='tunnel-client.exe',
                          pid=123, args=['tunnel-client.exe', 'run'])]):
            self.assertEqual(launcher.tunnels(), ([], [123]))

    def test_shortcut_installation_in_writable_folder(self):
        python_windowless = Path(sys.executable).with_name('pythonw.exe')
        result = subprocess.run(['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass',
                                 '-File', str(launcher.PROJECT / 'Install-Desktop-Shortcuts.ps1'),
                                 '-DesktopPath', self.temp.name,
                                 '-PythonWindowless', str(python_windowless)], capture_output=True, text=True,
                                creationflags=subprocess.CREATE_NO_WINDOW, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)
        expected = ['Mystaria Combat Lab', 'Stop Mystaria Combat Lab',
                    'Mystaria Combat Lab Status', 'Mystaria Combat Lab Credentials']
        for name in expected:
            self.assertTrue((Path(self.temp.name) / (name + '.lnk')).is_file())
        env = dict(os.environ, TEST_SHORTCUT=str(Path(self.temp.name) / 'Mystaria Combat Lab.lnk'))
        inspected = subprocess.run(['powershell.exe', '-NoProfile', '-Command',
                        '$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:TEST_SHORTCUT); '
                        '@{target=$s.TargetPath;arguments=$s.Arguments;directory=$s.WorkingDirectory}|ConvertTo-Json'],
                        capture_output=True, text=True, env=env, timeout=15,
                        creationflags=subprocess.CREATE_NO_WINDOW, check=True)
        value = json.loads(inspected.stdout)
        self.assertEqual(value['target'].lower(), str(python_windowless).lower())
        self.assertEqual(value['arguments'], '-m combat_lab.launcher start')
        self.assertEqual(Path(value['directory']), launcher.PROJECT)

    def test_readiness_uses_only_owned_loopback_ports(self):
        sample = ('TCP    127.0.0.1:1234    0.0.0.0:0    LISTENING    22\n'
                  'TCP    127.0.0.1:8080    0.0.0.0:0    LISTENING    33\n')
        with patch.object(subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, sample)):
            self.assertEqual(launcher.listening_urls(22), ['http://127.0.0.1:1234'])

    def test_worker_start_twice_graceful_stop_and_records(self):
        unrelated = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'],
                                     creationflags=subprocess.CREATE_NO_WINDOW)
        self.addCleanup(self.cleanup_process, unrelated)
        fake_tunnel = ([{'pid': 777}], [])
        record = None
        try:
            # Tunnel boundary is stubbed here. Worker and SQLite are real Windows services.
            with patch.object(launcher, 'tunnels', return_value=fake_tunnel), \
                 patch.object(launcher, 'ready', return_value=True):
                self.assertTrue(launcher.start()['worker']['online'])
                record = read_json(launcher.root() / 'worker-runtime.json')
                self.assertTrue(launcher.valid(record))
                self.assertTrue(launcher.start()['worker']['online'])
                self.assertEqual(read_json(launcher.root() / 'worker-runtime.json'), record)
            with closing(store.connect(launcher.root())) as db:
                experiment_id = str(uuid.uuid4())
                spec = dict(experiment_id=experiment_id, seed=42, trials=20000,
                            difficulty='average', attack_power=100, power_threshold=120)
                call(db, 'submit_experiment', spec)
                deadline = time.monotonic() + 10
                while call(db, 'experiment_status', {'experiment_id': experiment_id})['state'] != 'completed':
                    self.assertLess(time.monotonic(), deadline)
                    time.sleep(.05)
                result = call(db, 'experiment_results', {'experiment_id': experiment_id})['result']
                self.assertEqual(result['simulation_sha256'],
                                 'be0f843ab4ea04fa116eafecc2d99c2442156e9fb2e1ee9bbfa47b8002442a0c')
                # A stale shutdown token cannot stop this worker.
                write_json(launcher.root() / 'worker-stop.json', {'token': 'stale'})
                time.sleep(.4)
                self.assertTrue(launcher.database_status()['online'])
                active_id, queued_id = str(uuid.uuid4()), str(uuid.uuid4())
                call(db, 'submit_experiment', dict(spec, experiment_id=active_id, trials=2_000_000))
                deadline = time.monotonic() + 10
                while call(db, 'experiment_status', {'experiment_id': active_id})['state'] != 'running':
                    self.assertLess(time.monotonic(), deadline)
                    time.sleep(.01)
                call(db, 'submit_experiment', dict(spec, experiment_id=queued_id, trials=2_000_000))
                with patch.object(launcher, 'tunnels', return_value=([], [])):
                    self.assertFalse(launcher.stop()['worker']['online'])
                self.assertEqual(call(db, 'experiment_status', {'experiment_id': active_id})['state'], 'failed')
                self.assertEqual(call(db, 'experiment_status', {'experiment_id': queued_id})['state'], 'queued')
                self.assertEqual(call(db, 'experiment_results', {'experiment_id': experiment_id})['result'], result)
            self.assertIsNone(unrelated.poll(), 'Unrelated Python must survive Stop')
            self.assertEqual(set(TOOLS), {'submit_experiment', 'experiment_status',
                                         'experiment_results', 'cancel_experiment'})
        finally:
            if record and launcher.valid(record):
                launcher.request_stop('worker')
                launcher.wait_stopped(record)

    def test_failed_tunnel_launch_rolls_back_new_worker(self):
        launcher.save_key('fixture-only-not-an-api-key')
        real_popen = subprocess.Popen

        class ExitedSupervisor:
            def poll(self):
                return 1

        def launch(args, **kwargs):
            if '--supervise-tunnel' in args:
                return ExitedSupervisor()
            return real_popen(args, **kwargs)

        with patch.object(launcher, 'tunnels', return_value=([], [])), \
             patch.object(subprocess, 'Popen', side_effect=launch):
            with self.assertRaisesRegex(RuntimeError, 'tunnel failed to start'):
                launcher.start()
        self.assertFalse(launcher.database_status()['online'])
        self.assertFalse((launcher.root() / 'worker-runtime.json').exists())

    def test_failed_tunnel_launch_rolls_back_worker_behind_venv_style_redirector(self):
        # A venv python.exe is a redirector: the real interpreter runs as its child
        # with a different PID. Reproduce that shape and require token rollback.
        launcher.save_key('fixture-only-not-an-api-key')
        real_popen = subprocess.Popen
        redirector = []

        class ExitedSupervisor:
            def poll(self):
                return 1

        def launch(args, **kwargs):
            if '--supervise-tunnel' in args:
                return ExitedSupervisor()
            if args[1:] == ['-m', 'combat_lab.worker']:
                child = real_popen([args[0], '-c', 'import subprocess,sys;'
                                    'sys.exit(subprocess.call([sys.executable,"-m","combat_lab.worker"]))'], **kwargs)
                redirector.append(child)
                return child
            return real_popen(args, **kwargs)

        with patch.object(launcher, 'tunnels', return_value=([], [])), \
             patch.object(subprocess, 'Popen', side_effect=launch):
            with self.assertRaisesRegex(RuntimeError, 'tunnel failed to start'):
                launcher.start()
        self.assertFalse(launcher.database_status()['online'])
        self.assertFalse((launcher.root() / 'worker-runtime.json').exists())
        redirector[0].wait(timeout=10)

    def test_launch_nonce_matches_only_the_worker_this_launch_created(self):
        class Child:
            pid = 101
        record = dict(pid=202, created=1, token='t', launch='a' * 32)
        with patch.object(launcher, 'valid', return_value=True):
            self.assertTrue(launcher.launched_by(record, Child(), 'a' * 32))
            self.assertTrue(launcher.launched_by(dict(record, pid=101, launch=None), Child(), 'a' * 32))
            self.assertFalse(launcher.launched_by(record, Child(), 'b' * 32))
            self.assertFalse(launcher.launched_by(dict(record, launch=None), Child(), 'b' * 32))
        with patch.object(launcher, 'valid', return_value=False):
            self.assertFalse(launcher.launched_by(record, Child(), 'a' * 32))

    def test_worker_records_only_a_well_formed_launch_nonce(self):
        from combat_lab.lifecycle import WorkerControl, LAUNCH_VARIABLE
        root = Path(self.temp.name)
        for value, expected in (('c' * 32, 'c' * 32), ('not-a-nonce', None), ('', None)):
            with patch.dict(os.environ, {LAUNCH_VARIABLE: value}):
                WorkerControl(root)
            self.assertEqual(read_json(root / 'worker-runtime.json').get('launch'), expected)

    def test_supervisor_graceful_signal_and_owned_child_cleanup(self):
        # Python executes this file as a stand-in for `tunnel-client run ...`.
        # It never connects to the internet or uses a real key.
        temporary = Path(self.temp.name)
        marker = temporary / 'graceful.txt'
        adapter_pid = temporary / 'adapter.json'
        fake = temporary / 'run'
        fake.write_text(
            'import signal,subprocess,sys,time,json\n'
            'from pathlib import Path\n'
            'from combat_lab.launcher_windows import identity\n'
            f'marker=Path({str(marker)!r})\n'
            'def stop(*args):\n'
            '    marker.write_text("graceful")\n'
            '    sys.exit(0)\n'
            'signal.signal(signal.SIGBREAK,stop)\n'
            'child=subprocess.Popen([sys.executable,"-c","import time;time.sleep(60)"])\n'
            f'Path({str(adapter_pid)!r}).write_text(json.dumps(dict(pid=child.pid,created=identity(child.pid))))\n'
            'while True: time.sleep(.1)\n', encoding='utf-8')
        # Make imports available in the fixture's different working directory.
        env = dict(os.environ, PYTHONPATH=str(launcher.PROJECT))
        command = ('from pathlib import Path; import sys; from combat_lab import launcher; '
                   f'launcher.PROJECT=Path({str(temporary)!r}); '
                   'launcher.TUNNEL=Path(sys.executable); launcher.supervise()')
        launcher.save_key('fixture-only-not-an-api-key')
        supervisor = subprocess.Popen([sys.executable, '-c', command], cwd=launcher.PROJECT,
                                      env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                      **win.hidden_console())
        self.addCleanup(self.cleanup_process, supervisor)
        deadline = time.monotonic() + 10
        while not adapter_pid.exists():
            self.assertIsNone(supervisor.poll(), read_json(launcher.root() / 'tunnel-error.json'))
            self.assertLess(time.monotonic(), deadline)
            time.sleep(.05)
        adapter = read_json(adapter_pid)
        self.assertTrue(launcher.valid(adapter))
        record = launcher.request_stop('tunnel')
        self.assertTrue(record)
        supervisor.wait(timeout=20)
        self.assertEqual(marker.read_text(), 'graceful')
        deadline = time.monotonic() + 5
        while launcher.valid(adapter):
            self.assertLess(time.monotonic(), deadline, 'Owned adapter was orphaned')
            time.sleep(.05)

    @staticmethod
    def cleanup_process(process):
        if process.poll() is None:
            process.terminate()
        process.wait(timeout=5)


if __name__ == '__main__':
    unittest.main()
