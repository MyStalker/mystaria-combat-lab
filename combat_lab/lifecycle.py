"""Token-scoped cooperative worker shutdown; independent of simulation rules."""
import json
import os
import re
import secrets

# A launcher may set this per-launch nonce so it can recognize the worker it
# started even when the executable it ran (for example a venv python.exe
# redirector) spawns the real interpreter under a different PID.
LAUNCH_VARIABLE = 'MYSTARIA_WORKER_LAUNCH'
LAUNCH_NONCE = re.compile(r'^[0-9a-f]{32}$')


def write_json(path, value):
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value), encoding='utf-8')
    temporary.replace(path)


def read_json(path):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}


class WorkerControl:
    def __init__(self, root):
        from .launcher_windows import identity
        self.path = root / 'worker-runtime.json'
        self.stop_path = root / 'worker-stop.json'
        self.token = secrets.token_hex(24)
        record = dict(pid=os.getpid(), created=identity(os.getpid()), token=self.token)
        launch = os.environ.get(LAUNCH_VARIABLE, '')
        if LAUNCH_NONCE.fullmatch(launch):
            record['launch'] = launch
        write_json(self.path, record)

    def stopped(self):
        return read_json(self.stop_path).get('token') == self.token

    def close(self):
        self.path.unlink(missing_ok=True)
        self.stop_path.unlink(missing_ok=True)
