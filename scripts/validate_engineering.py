"""Portable numerical milestone validation; no live worker/queue access."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts.build_engineering_examples import exports, examples
from combat_lab.engineering import evaluate


def main():
    for name, text in exports().items():
        if (ROOT / name).read_text(encoding='utf-8') != text:
            raise ValueError('Export out of sync: ' + name)
    for value in examples().values():
        result = evaluate(value)
        assert result['resource_failures'] == 0
        assert result['construction']['feasible']
        assert not result['construction']['catalogue_legality_certified']
    subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests',
                    '-p', 'test_engineering.py', '-q'], cwd=ROOT, check=True)
    print('Engineering-1 numerical milestone verified; no Windows deployment claimed.')


if __name__ == '__main__':
    main()
