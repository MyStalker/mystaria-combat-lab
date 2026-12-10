"""Run an explicit, finite set of existing acceptance commands in one CI VM."""
import json
from pathlib import Path
import shlex
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent


def main():
    checks = json.loads((ROOT / 'scripts/ci_checks.json').read_text())
    lanes = dict(checks['lanes'], unit=[checks['unit']])
    if len(sys.argv) != 2 or sys.argv[1] not in lanes:
        raise SystemExit('Select one declared CI lane: ' + ', '.join(lanes))
    for command in lanes[sys.argv[1]]:
        args = shlex.split(command)
        if args[0] != 'python':
            raise ValueError('Only explicit Python acceptance commands are admitted')
        print('::group::' + command, flush=True)
        subprocess.run([sys.executable, *args[1:]], cwd=ROOT, check=True)
        print('::endgroup::', flush=True)


if __name__ == '__main__':
    main()
