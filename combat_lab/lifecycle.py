"""Token-scoped cooperative worker shutdown; independent of simulation rules."""
import json
import os
import secrets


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
        write_json(self.path, dict(pid=os.getpid(), created=identity(os.getpid()), token=self.token))

    def stopped(self):
        return read_json(self.stop_path).get('token') == self.token

    def close(self):
        self.path.unlink(missing_ok=True)
        self.stop_path.unlink(missing_ok=True)
