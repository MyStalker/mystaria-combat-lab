"""Conservative CI routing and exact-tree reuse of successful full PR evidence.

Unknown changes, unavailable history, missing artifacts and API failures all run
the full suite. No benchmark, runtime limit, database or game mechanic changes.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
from urllib.error import HTTPError, URLError
from urllib.request import Request, build_opener, HTTPRedirectHandler, urlopen
from urllib.parse import urlsplit
from zipfile import ZipFile, BadZipFile

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = '.github/workflows/validate.yml'
CHECKS = 'scripts/ci_checks.json'
EVIDENCE_NAME = 'full-validation-evidence'
EVIDENCE_FILE = 'ci-evidence.json'
SHA = re.compile(r'^[0-9a-f]{40}$')
DOCUMENTS = {
    'README.md', 'CHANGELOG.md', 'AGENTS.md',
    'docs/GITHUB_WORKFLOW.md', 'docs/ENGINEERING_ROADMAP.md',
    'docs/DEVELOPMENT_WORKFLOW.md', 'docs/PERFORMANCE_AUDIT.md',
    'docs/HP_SPATIAL.md', 'docs/HP_AREA.md', 'docs/HP_LAUNCHER.md',
    'docs/HP_BARRIER.md', 'docs/HP_PROJECTION.md', 'docs/HP_INTERCEPTION.md',
    'docs/HP_COLLIMATION.md', 'docs/HP_HOSTILE.md', 'docs/HP_PROJECTOR.md', 'docs/HP_HARDLIGHT.md', 'docs/HP_DEFENSE.md', 'docs/HP_ENVIRONMENT.md', 'docs/HP_SCENARIO.md', 'docs/HP_TACTICS.md', 'docs/HP_AWARENESS.md', 'docs/HP_PLANNING.md', 'docs/HP_SENSORS.md', 'docs/HP_COUNTERSENSORS.md', 'docs/HP_LINKS.md', 'docs/HP_TEAM.md', 'docs/HP_MISSION.md',
}
VALIDATION_NOTE = re.compile(r'^docs/[A-Z0-9_]+_VALIDATION_\d{4}-\d{2}-\d{2}\.md$')


def documents_only(paths):
    """Only reviewed prose paths qualify; JSON/canon/unknown paths never do."""
    return bool(paths) and all(
        isinstance(p, str) and '..' not in PurePosixPath(p).parts
        and (p in DOCUMENTS or VALIDATION_NOTE.fullmatch(p)) for p in paths)


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, text=True).strip()


def changed_paths(event_name, event, head):
    if not SHA.fullmatch(head):
        return None
    base = (event.get('pull_request', {}).get('base', {}).get('sha')
            if event_name == 'pull_request' else event.get('before'))
    if not isinstance(base, str) or not SHA.fullmatch(base) or base == '0' * 40:
        return None
    try:
        raw = subprocess.check_output(
            ['git', 'diff', '--name-only', '--no-renames', '-z', base, head], cwd=ROOT)
    except subprocess.CalledProcessError:
        return None
    try:
        return [p.decode('utf-8') for p in raw.split(b'\0') if p]
    except UnicodeDecodeError:
        return None


def gate(mode, results):
    required = {'plan': 'success', 'unit': 'skipped',
                'integration': 'skipped', 'bounded': 'skipped'}
    if mode == 'full':
        required.update(unit='success', integration='success')
    elif mode == 'bounded':
        required['bounded'] = 'success'
    elif mode not in ('docs', 'reused'):
        raise ValueError('Unknown validation mode')
    if results != required:
        raise ValueError('Required validation did not pass: ' + repr(results))


def fingerprints():
    return {name: sha256((ROOT / path).read_bytes().replace(b'\r\n', b'\n')).hexdigest()
            for name, path in [('workflow_sha256', WORKFLOW), ('checks_sha256', CHECKS)]}


def make_evidence(repository, run_id):
    if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', repository):
        raise ValueError('Repository identity required')
    return dict(schema_version=1, mode='full', repository=repository,
                run_id=int(run_id), tested_commit=git('rev-parse', 'HEAD'),
                source_tree=git('rev-parse', 'HEAD^{tree}'), **fingerprints())


def read_evidence(data):
    if len(data) > 65536:
        raise ValueError('Oversized evidence archive')
    with ZipFile(BytesIO(data)) as archive:
        info = archive.infolist()
        if len(info) != 1 or info[0].filename != EVIDENCE_FILE or info[0].file_size > 16384:
            raise ValueError('Unexpected evidence archive')
        return json.loads(archive.read(info[0]))


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Api:
    """Fixed GitHub REST origin, bounded reads; never forward auth to storage."""
    def __init__(self, token):
        self.token = token
        self.remaining = 16

    def request(self, path):
        if not path.startswith('/repos/') or '://' in path:
            raise ValueError('Fixed repository API path required')
        self.remaining -= 1
        if self.remaining < 0:
            raise ValueError('Evidence lookup budget exhausted')
        return Request('https://api.github.com' + path, headers={
            'Authorization': 'Bearer ' + self.token,
            'Accept': 'application/vnd.github+json',
            'X-GitHub-Api-Version': '2022-11-28'})

    def json(self, path):
        with urlopen(self.request(path), timeout=5) as response:
            data = response.read(1048577)
        if len(data) > 1048576:
            raise ValueError('Oversized GitHub response')
        return json.loads(data)

    def artifact(self, path):
        request = self.request(path)
        try:
            with build_opener(NoRedirect).open(request, timeout=5) as response:
                return response.read(65537)
        except HTTPError as error:
            if error.code != 302:
                raise
            location = error.headers.get('Location', '')
        parsed = urlsplit(location)
        allowed = ('.blob.core.windows.net', '.githubusercontent.com',
                   '.actions.githubusercontent.com')
        if parsed.scheme != 'https' or not parsed.hostname or not parsed.hostname.endswith(allowed):
            raise ValueError('Unexpected artifact storage origin')
        # This new request has no GitHub Authorization header.
        with urlopen(Request(location), timeout=5) as response:
            return response.read(65537)


def reusable_run(api, repository, head, tree, expected):
    """Accept server-confirmed success plus exact workflow/commit/tree evidence."""
    prefix = '/repos/' + repository
    for pr in api.json(prefix + '/commits/' + head + '/pulls?per_page=4')[:4]:
        if pr.get('base', {}).get('ref') != 'main' or not pr.get('merged_at'):
            continue
        if (pr.get('head', {}).get('repo') or {}).get('full_name') != repository:
            continue
        pr_head = pr.get('head', {}).get('sha', '')
        if not isinstance(pr_head, str) or not SHA.fullmatch(pr_head):
            continue
        runs = api.json(prefix + '/actions/workflows/validate.yml/runs?event=pull_request&head_sha=' + pr_head + '&per_page=5')
        for run in runs.get('workflow_runs', [])[:5]:
            if (run.get('status') != 'completed' or run.get('conclusion') != 'success'
                    or run.get('event') != 'pull_request' or run.get('head_sha') != pr_head
                    or (run.get('head_repository') or {}).get('full_name') != repository
                    or run.get('path') != WORKFLOW):
                continue
            rid = run.get('id')
            if type(rid) is not int or rid <= 0:
                continue
            artifacts = api.json(prefix + f'/actions/runs/{rid}/artifacts?per_page=5')
            for artifact in artifacts.get('artifacts', [])[:5]:
                if artifact.get('name') != EVIDENCE_NAME or artifact.get('expired'):
                    continue
                aid = artifact.get('id')
                if type(aid) is not int or aid <= 0 or artifact.get('size_in_bytes', 65537) > 65536:
                    continue
                evidence = read_evidence(api.artifact(prefix + f'/actions/artifacts/{aid}/zip'))
                fields = {'schema_version', 'mode', 'repository', 'run_id', 'source_tree',
                          'tested_commit', 'workflow_sha256', 'checks_sha256'}
                if (not isinstance(evidence, dict) or set(evidence) != fields
                        or type(evidence.get('schema_version')) is not int
                        or type(evidence.get('run_id')) is not int):
                    continue
                valid = dict(schema_version=1, mode='full', repository=repository,
                             run_id=rid, source_tree=tree, **expected)
                if any(evidence.get(k) != v for k, v in valid.items()):
                    continue
                tested = evidence.get('tested_commit', '')
                if not isinstance(tested, str) or not SHA.fullmatch(tested):
                    continue
                commit = api.json(prefix + '/git/commits/' + tested)
                if commit.get('tree', {}).get('sha') == tree:
                    return rid
    return None


def route(event_name, branch, paths, reused=None):
    if branch == 'magical-shields-area-v1':
        return 'bounded'
    if event_name == 'workflow_dispatch':
        return 'full'
    if documents_only(paths):
        return 'docs'
    if event_name == 'push' and branch == 'main' and reused:
        return 'reused'
    return 'full'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--event-file')
    parser.add_argument('--output')
    parser.add_argument('--assert-results', action='store_true')
    parser.add_argument('--write-evidence')
    args = parser.parse_args()
    if args.assert_results:
        results = {name: os.environ.get(name.upper() + '_RESULT', '')
                   for name in ('plan', 'unit', 'integration', 'bounded')}
        gate(os.environ.get('VALIDATION_MODE'), results)
        print('Required validation gate passed:', os.environ['VALIDATION_MODE'])
        return
    if args.write_evidence:
        if os.environ.get('VALIDATION_MODE') != 'full':
            raise ValueError('Only completed full validation creates reusable evidence')
        out = Path(args.write_evidence)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(make_evidence(os.environ['GITHUB_REPOSITORY'], os.environ['GITHUB_RUN_ID']), sort_keys=True) + '\n')
        return
    event = json.loads(Path(args.event_file).read_text())
    event_name = os.environ.get('GITHUB_EVENT_NAME', '')
    branch = os.environ.get('GITHUB_HEAD_REF') or os.environ.get('GITHUB_REF_NAME', '')
    head = git('rev-parse', 'HEAD')
    paths = changed_paths(event_name, event, head)
    reused = None
    if (event_name == 'push' and branch == 'main' and not documents_only(paths)
            and os.environ.get('GITHUB_TOKEN')):
        try:
            reused = reusable_run(Api(os.environ['GITHUB_TOKEN']), os.environ['GITHUB_REPOSITORY'],
                                  head, git('rev-parse', 'HEAD^{tree}'), fingerprints())
        except Exception as error:
            # Reuse is optional. A broken lookup must run checks, never bypass them.
            print('Prior exact-tree evidence unavailable (' + type(error).__name__ + '); full validation required.')
    mode = route(event_name, branch, paths, reused)
    print('Validation mode:', mode)
    if reused:
        print('Exact-tree full PR evidence:', reused)
    if args.output:
        with open(args.output, 'a') as output:
            output.write('mode=' + mode + '\n')
            output.write('reused_run=' + str(reused or '') + '\n')


if __name__ == '__main__':
    main()
