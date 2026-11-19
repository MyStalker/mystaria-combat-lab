"""Pre-publication check of staged tracked paths/content, without printing secrets.

Heuristic defense, not a guarantee: reviewers must inspect intended files too.
"""
from pathlib import Path
from hashlib import sha256
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
PATTERNS = [
    rb'sk-[A-Za-z0-9_-]{20,}', rb'gh[pousr]_[A-Za-z0-9]{20,}',
    rb'github_pat_[A-Za-z0-9_]{20,}',
    rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',
    rb'https?://[^\s/@:]+:[^\s/@]+@', rb'tunnel_[A-Za-z0-9]{12,}',
]


def main():
    names = subprocess.check_output(['git', 'ls-files', '-z'], cwd=ROOT).decode().split('\0')
    issues = []
    for name in filter(None, names):
        p = Path(name)
        if (p.name.startswith('.env') and p.name != '.env.example' or
            p.suffix.lower() in ('.dpapi', '.key', '.pem', '.pfx', '.p12', '.lnk', '.log', '.db') or
            '.sqlite' in p.name.lower() or p.name in ('stdout', 'DesktopShortCutsBackup.cmd') or
            any(x in p.parts for x in ('local-data', 'outputs', 'results', 'validation-output',
                                      'credentials', 'secrets', 'tunnel-client', 'local-config')) or
            ('tunnel' in p.name.lower() and p.suffix.lower() in ('.yaml', '.yml', '.json'))):
            issues.append((name, 'private/local path'))
        # The fixed audited Git bundle has compressed objects. Its complete source
        # history was scanned before creation; never treat it as a generic exception.
        if name == 'archives/pre-github-history.bundle':
            data = subprocess.check_output(['git', 'show', ':' + name], cwd=ROOT)
            if sha256(data).hexdigest() != '956ba902625324fa8f83a1bc70c4f0fb0dc3c8d27dc5a9d8c0ae0052bc23cb55':
                issues.append((name, 'original audited history archive changed'))
            continue
        data = subprocess.check_output(['git', 'show', ':' + name], cwd=ROOT)
        if any(re.search(pattern, data) for pattern in PATTERNS):
            issues.append((name, 'possible credential or tunnel identifier'))
    if issues:
        for name, reason in issues:
            print(f'BLOCKED: {name}: {reason}')
        sys.exit(1)
    print('Tracked/staged file policy check passed (heuristic scan; review still required)')


if __name__ == '__main__':
    main()
