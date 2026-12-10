"""Run the CI acceptance commands locally, in order, with one summary.

Use the base interpreter, not a venv python.exe: a venv redirector runs the real
interpreter under another PID, which the protected-worker gates reject. Point
--site-packages at a folder that provides jsonschema (for example the checkout's
.venv/Lib/site-packages) instead.

    C:\\Python315\\python.exe scripts\\local_acceptance.py --site-packages .venv\\Lib\\site-packages

Every command gets a fresh disposable LOCALAPPDATA, so no live queue, records or
credentials are touched. Nothing is installed, restarted or published.
"""
import argparse
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent.parent


def lanes():
    checks = json.loads((ROOT / 'scripts/ci_checks.json').read_text())
    return dict(unit=[checks['unit']], **checks['lanes'])


def select(names):
    available = lanes()
    unknown = [n for n in names if n not in available]
    if unknown:
        raise SystemExit('Unknown lane(s): ' + ', '.join(unknown) + '. Choose from: ' + ', '.join(available))
    chosen = names or list(available)
    out = []
    for name in chosen:
        for command in available[name]:
            args = shlex.split(command)
            if args[0] != 'python':
                raise ValueError('Only explicit Python acceptance commands are admitted')
            out.append((name, command, args[1:]))
    return out


def in_venv():
    return sys.prefix != getattr(sys, 'base_prefix', sys.prefix)


def environment(site_packages, local_appdata):
    env = dict(os.environ, LOCALAPPDATA=str(local_appdata), PYTHONUTF8='1')
    for key in ('CONTROL_PLANE_API_KEY', 'OPENAI_API_KEY'):
        env.pop(key, None)
    if site_packages:
        env['PYTHONPATH'] = os.pathsep.join([str(Path(site_packages).resolve())] + ([env['PYTHONPATH']] if env.get('PYTHONPATH') else []))
    return env


def probe(env):
    code = 'import json,sys\ntry:\n import jsonschema;v=jsonschema.__version__\nexcept Exception:v=None\nprint(json.dumps(dict(python=sys.version.split()[0],jsonschema=v)))'
    result = subprocess.run([sys.executable, '-c', code], cwd=ROOT, env=env, capture_output=True, text=True, check=True)
    return json.loads(result.stdout)


def source():
    def git(*args):
        try:
            return subprocess.run(['git', *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
        except (OSError, subprocess.CalledProcessError):
            return None
    status = git('status', '--porcelain')
    return dict(commit=git('rev-parse', 'HEAD'), tree=git('rev-parse', 'HEAD^{tree}'), branch=git('rev-parse', '--abbrev-ref', 'HEAD'),
                clean=None if status is None else status == '')


def run(commands, site_packages, stop_on_failure=False, runner=subprocess.run):
    results = []
    for lane, command, args in commands:
        with tempfile.TemporaryDirectory(prefix='mystaria-acceptance-') as data:
            print('== [' + lane + '] ' + command, flush=True)
            started = time.monotonic()
            code = runner([sys.executable, *args], cwd=ROOT, env=environment(site_packages, data)).returncode
            results.append(dict(lane=lane, command=command, returncode=code, seconds=round(time.monotonic() - started, 2)))
            print('   ' + ('passed' if code == 0 else 'FAILED (exit %d)' % code) + ' in %.1f s' % results[-1]['seconds'], flush=True)
        if code and stop_on_failure:
            break
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--lane', action='append', default=[], help='Run only this lane (repeatable): unit or a ci_checks.json lane')
    parser.add_argument('--site-packages', help='Folder that provides jsonschema, added to PYTHONPATH')
    parser.add_argument('--report', help='Also write the JSON summary to this path')
    parser.add_argument('--stop-on-failure', action='store_true')
    parser.add_argument('--allow-venv', action='store_true', help='Run under a venv interpreter anyway (protected-worker PID checks may fail)')
    parser.add_argument('--list', action='store_true', help='List the commands without running them')
    options = parser.parse_args(argv)
    commands = select(options.lane)
    if options.list:
        for lane, command, _ in commands:
            print('[' + lane + '] ' + command)
        return 0
    if in_venv() and not options.allow_venv:
        raise SystemExit('Run this with the base interpreter (for example C:\\Python315\\python.exe), not a venv python.exe; '
                         'pass --site-packages for jsonschema. Use --allow-venv to override.')
    with tempfile.TemporaryDirectory(prefix='mystaria-acceptance-') as data:
        runtime = probe(environment(options.site_packages, data))
    if runtime['jsonschema'] is None and any('--external-schemas' in c for _, c, _ in commands):
        raise SystemExit('jsonschema is not importable; pass --site-packages pointing at a folder that provides it.')
    started = time.monotonic()
    results = run(commands, options.site_packages, options.stop_on_failure)
    failed = [r for r in results if r['returncode']]
    summary = dict(source=source(), runtime=dict(runtime, executable=sys.executable, platform=sys.platform, processors=os.cpu_count()),
                   commands=results, passed=len(results) - len(failed), failed=len(failed), skipped=len(commands) - len(results),
                   seconds=round(time.monotonic() - started, 2))
    print(json.dumps(summary, indent=2))
    if options.report:
        Path(options.report).write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    return 1 if failed or summary['skipped'] else 0


if __name__ == '__main__':
    sys.exit(main())
