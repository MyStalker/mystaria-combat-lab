"""Validate published files, optionally smoke-test them through isolated MCP/worker.

Developer verification only; never opens the live queue or tunnel.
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

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from combat_lab import mcp, store
from combat_lab.lifecycle import read_json, write_json


def arguments(spec):
    if "configuration" in spec:
        args = deepcopy(spec)
        args["experiment_id"] = str(uuid4())
        return args
    return dict(experiment_id=str(uuid4()), seed=spec['seed'], trials=spec['trials'],
                experiment_type=spec['experiment_type'], configuration={
                    k: v for k, v in spec.items()
                    if k not in ('seed', 'trials', 'experiment_type')})


def smoke(examples):
    if os.name != 'nt':
        raise RuntimeError('Protected worker smoke requires Windows')
    with tempfile.TemporaryDirectory(prefix='mystaria-example-check-') as temporary:
        env = dict(os.environ, LOCALAPPDATA=temporary)
        flags = subprocess.CREATE_NO_WINDOW
        worker = subprocess.Popen([sys.executable, '-m', 'combat_lab.worker'],
                                  cwd=ROOT, env=env, creationflags=flags,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        adapter = subprocess.Popen([sys.executable, str(ROOT / 'run_mcp.py')],
                                   cwd=ROOT, env=env, creationflags=flags,
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   text=True, encoding='utf-8')
        data = Path(temporary) / 'MystariaCombatLab/v1'

        def rpc(method, params):
            adapter.stdin.write(json.dumps(dict(jsonrpc='2.0', id=1,
                                               method=method, params=params)) + '\n')
            adapter.stdin.flush()
            reply = json.loads(adapter.stdout.readline())
            if 'error' in reply:
                raise RuntimeError(reply['error'])
            return reply['result']

        def call(name, args):
            reply = rpc('tools/call', dict(name=name, arguments=args))
            if reply.get('isError'):
                raise RuntimeError(reply)
            return reply['structuredContent']

        try:
            deadline = time.monotonic() + 15
            while not (data / 'worker-runtime.json').exists():
                if worker.poll() is not None or time.monotonic() > deadline:
                    raise RuntimeError('Isolated worker failed to start')
                time.sleep(.05)
            with closing(store.connect(data)) as db:
                while not store.online(db):
                    if worker.poll() is not None or time.monotonic() > deadline:
                        raise RuntimeError('Isolated worker heartbeat failed to start')
                    time.sleep(.05)
            rpc('initialize', dict(protocolVersion='2025-06-18'))
            for filename in ('mage-symmetric.json', 'mage-pyromancer.json'):
                spec = deepcopy(examples[filename])
                spec['trials'] = 20
                args = arguments(spec)
                call('submit_experiment', args)
                deadline = time.monotonic() + 45
                while True:
                    status = call('experiment_status', dict(experiment_id=args['experiment_id']))
                    if status['state'] not in ('queued', 'running'):
                        break
                    if worker.poll() is not None or time.monotonic() > deadline:
                        raise RuntimeError('Isolated example run timed out')
                    time.sleep(.05)
                if status['state'] != 'completed':
                    raise RuntimeError(status)
                result = call('experiment_results', dict(experiment_id=args['experiment_id']))
                if not result.get('result'):
                    raise RuntimeError('Completed example has no result')
                print(f'{filename}: {spec["experiment_type"]}, seed 42, 20 trials completed')
        finally:
            record = read_json(data / 'worker-runtime.json')
            if record:
                write_json(data / 'worker-stop.json', dict(token=record['token']))
            try:
                worker.wait(timeout=5)
            except subprocess.TimeoutExpired:
                worker.terminate()
                worker.wait(timeout=5)
            if adapter.poll() is None:
                adapter.stdin.close()
                try:
                    adapter.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    adapter.terminate()
                    adapter.wait(timeout=5)
            adapter.stdout.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--smoke', action='store_true')
    args = parser.parse_args()
    exported = json.loads((ROOT / 'schemas/submit_experiment.schema.json').read_text(encoding='utf-8'))
    if exported != json.loads(json.dumps(mcp.TOOLS['submit_experiment']['inputSchema'])):
        raise RuntimeError('Exported submission schema differs from MCP discovery')
    examples = {}
    paths = sorted((ROOT / 'examples').glob('*.json')) + sorted((ROOT / 'examples/flame-1').glob('*.json'))
    for path in paths:
        spec = json.loads(path.read_text(encoding='utf-8'))
        mcp.validate('submit_experiment', arguments(spec))
        examples[path.name] = spec
    print(f'Validated {len(examples)} example JSON files and exported MCP schema')
    if args.smoke:
        smoke(examples)


if __name__ == '__main__':
    main()
