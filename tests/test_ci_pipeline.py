"""CI shortcuts must prove unchanged source or fall back to complete checks."""
from copy import deepcopy
from io import BytesIO
import json
from pathlib import Path
from unittest.mock import patch, MagicMock
import unittest
from zipfile import ZipFile
from urllib.error import HTTPError
from scripts.ci_plan import documents_only, route, gate, read_evidence, reusable_run, WORKFLOW, Api
from scripts import run_ci_lane

ROOT = Path(__file__).resolve().parent.parent
REPO = 'MyStalker/mystaria-combat-lab'
HEAD, TESTED, TREE = 'a'*40, 'b'*40, 'c'*40
FP = dict(workflow_sha256='d'*64, checks_sha256='e'*64)


def archive(data=None, name='ci-evidence.json'):
    data = data or dict(schema_version=1, mode='full', repository=REPO,
                        run_id=42, tested_commit=TESTED, source_tree=TREE, **FP)
    out = BytesIO()
    with ZipFile(out, 'w') as z:
        z.writestr(name, json.dumps(data))
    return out.getvalue()


class FakeApi:
    def __init__(self):
        self.pr = dict(base=dict(ref='main'), merged_at='approved', head=dict(sha=HEAD, repo=dict(full_name=REPO)))
        self.run = dict(id=42, status='completed', conclusion='success', event='pull_request', head_sha=HEAD,
                        head_repository=dict(full_name=REPO), path=WORKFLOW)
        self.item = dict(id=77, name='full-validation-evidence', expired=False, size_in_bytes=500)
        self.evidence = dict(schema_version=1, mode='full', repository=REPO, run_id=42,
                             tested_commit=TESTED, source_tree=TREE, **FP)
        self.commit_tree = TREE
        self.calls = []

    def json(self, path):
        self.calls.append(path)
        if '/commits/' in path and '/pulls' in path:
            return [self.pr]
        if '/actions/workflows/' in path:
            return dict(workflow_runs=[self.run])
        if '/artifacts?' in path:
            return dict(artifacts=[self.item])
        if '/git/commits/' in path:
            return dict(tree=dict(sha=self.commit_tree))
        raise AssertionError('Unexpected API request')

    def artifact(self, path):
        self.calls.append(path)
        return archive(self.evidence)


class RoutingTests(unittest.TestCase):
    def test_reviewed_status_document_paths_use_light_checks(self):
        self.assertTrue(documents_only(['README.md', 'docs/HP_PROJECTOR.md', 'docs/HP_PROJECTOR_VALIDATION_2026-12-05.md']))
        self.assertEqual(route('pull_request', 'feature', ['CHANGELOG.md']), 'docs')

    def test_code_data_workflow_canon_and_unknown_paths_require_full(self):
        for name in ['combat_lab/worker.py', 'scripts/ci_plan.py', WORKFLOW, 'tests/test_ci_pipeline.py',
                     'schemas/hp-projector-v1-plan.schema.json', 'examples/x.json',
                     'docs/hp-projector-canon-manifest.json', 'docs/canon/22_Combat.md',
                     'archives/pre-github-history.bundle', 'unknown.md', 'docs/../README.md']:
            with self.subTest(name=name):
                self.assertFalse(documents_only([name]))
                self.assertEqual(route('push', 'main', [name]), 'full')

    def test_mixed_deleted_or_unknown_diff_does_not_skip(self):
        self.assertFalse(documents_only(None))
        self.assertFalse(documents_only([]))
        self.assertFalse(documents_only(['README.md', 'combat_lab/engine.py']))
        self.assertEqual(route('pull_request', 'feature', None), 'full')

    def test_explicit_dispatch_is_full_and_historical_author_limit_is_retained(self):
        self.assertEqual(route('workflow_dispatch', 'main', ['README.md'], 42), 'full')
        self.assertEqual(route('workflow_dispatch', 'magical-shields-area-v1', ['x.py']), 'bounded')

    def test_only_main_push_can_reuse_proven_evidence(self):
        self.assertEqual(route('push', 'main', ['x.py'], 42), 'reused')
        self.assertEqual(route('pull_request', 'feature', ['x.py'], 42), 'full')

    def test_full_aggregate_requires_every_required_group(self):
        good=dict(plan='success', unit='success', integration='success', bounded='skipped')
        gate('full', good)
        for key in ('plan','unit','integration'):
            for value in ('failure','cancelled','skipped',''):
                with self.subTest(key=key,value=value), self.assertRaises(ValueError):
                    gate('full',dict(good,**{key:value}))

    def test_light_modes_are_explicit_not_full_validation_claims(self):
        for mode in ('docs','reused'):
            gate(mode,dict(plan='success',unit='skipped',integration='skipped',bounded='skipped'))
        gate('bounded',dict(plan='success',unit='skipped',integration='skipped',bounded='success'))
        with self.assertRaises(ValueError):gate('unknown',{})
        with self.assertRaises(ValueError):gate('bounded',dict(plan='success',unit='skipped',integration='skipped',bounded='skipped'))


class EvidenceTests(unittest.TestCase):
    def test_successful_same_repository_full_run_and_exact_tree_reuse(self):
        api=FakeApi()
        self.assertEqual(reusable_run(api,REPO,HEAD,TREE,FP),42)
        self.assertTrue(any('/git/commits/'+TESTED in p for p in api.calls))

    def test_failed_cancelled_running_or_other_workflow_runs_reject(self):
        for change in [dict(conclusion='failure'),dict(conclusion='cancelled'),dict(status='in_progress'),
                       dict(event='push'),dict(path='other.yml'),dict(head_sha='f'*40),
                       dict(head_repository=dict(full_name='fork/repo'))]:
            api=FakeApi();api.run.update(change)
            self.assertIsNone(reusable_run(api,REPO,HEAD,TREE,FP))

    def test_wrong_evidence_identity_workflow_tree_and_check_manifest_reject(self):
        for key,value in [('schema_version',2),('schema_version',True),('mode','docs'),('repository','fork/repo'),
                          ('run_id',43),('source_tree','f'*40),('workflow_sha256','f'*64),
                          ('checks_sha256','f'*64),('tested_commit','invalid')]:
            with self.subTest(key=key):
                api=FakeApi();api.evidence[key]=value
                self.assertIsNone(reusable_run(api,REPO,HEAD,TREE,FP))

    def test_server_commit_tree_must_independently_match(self):
        api=FakeApi();api.commit_tree='f'*40
        self.assertIsNone(reusable_run(api,REPO,HEAD,TREE,FP))

    def test_unmerged_wrong_base_deleted_and_fork_repository_reject(self):
        for change in [dict(merged_at=None),dict(base=dict(ref='other')),
                       dict(head=dict(sha=HEAD,repo=None)),dict(head=dict(sha=HEAD,repo=dict(full_name='fork/repo')))]:
            api=FakeApi();api.pr.update(change)
            self.assertIsNone(reusable_run(api,REPO,HEAD,TREE,FP))

    def test_expired_wrong_name_or_oversized_artifact_reject(self):
        for change in [dict(expired=True),dict(name='unrelated'),dict(size_in_bytes=65537)]:
            api=FakeApi();api.item.update(change)
            self.assertIsNone(reusable_run(api,REPO,HEAD,TREE,FP))

    def test_archive_reader_never_extracts_unexpected_paths_or_large_payloads(self):
        for data in [archive(name='../ci-evidence.json'),archive(name='other.json'),b'x'*65537,archive(dict(value='x'*16385))]:
            with self.assertRaises(ValueError):read_evidence(data)

    def test_extra_artifact_fields_do_not_become_trusted_inputs(self):
        api=FakeApi();api.evidence['arbitrary']='ignored'
        self.assertIsNone(reusable_run(api,REPO,HEAD,TREE,FP))


class CommandCoverageTests(unittest.TestCase):
    def test_every_preexisting_full_gate_is_preserved_once(self):
        d=json.loads((ROOT/'scripts/ci_checks.json').read_text())
        commands=[d['unit']]+[c for lane in d['lanes'].values() for c in lane]
        expected_scripts=('validate_examples.py --smoke','validate_hp_d20.py','verify_training_exports.py',
            'validate_specialty_weapons.py','inspect_mcp_discovery.py','validate_research.py',
            'validate_engineering.py','validate_character.py','validate_powered.py','validate_technology.py',
            'validate_machines.py','validate_runtime.py','validate_technology_combat.py --external-schemas',
            'validate_machine_combat.py --external-schemas','validate_body_interface.py --external-schemas',
            'validate_shared_status.py --external-schemas','validate_shared_burning.py --external-schemas',
            'validate_encounters.py --external-schemas','validate_component_search.py --external-schemas',
            'validate_hp_spatial.py --external-schemas','validate_hp_area.py --external-schemas',
            'validate_hp_launcher.py --external-schemas','validate_hp_barrier.py --external-schemas',
            'validate_hp_projection.py --external-schemas','validate_hp_interception.py --external-schemas',
            'validate_hp_collimation.py --external-schemas','validate_hp_hostile.py --external-schemas',
            'validate_hp_projector.py --external-schemas')
        self.assertEqual(len(commands),len(set(commands)))
        for command in ['python -m unittest discover -s tests -q']+['python scripts/'+s for s in expected_scripts]:
            self.assertEqual(commands.count(command),1,command)

    def test_guarded_installer_stage_runs_every_ci_gate_script(self):
        # 4.3 release review: the installer's own list had drifted from the CI manifest.
        import tempfile
        from combat_lab.deployment import LocalInstallation
        d=json.loads((ROOT/'scripts/ci_checks.json').read_text())
        scripts={c.split()[1] for lane in d['lanes'].values() for c in lane}
        with tempfile.TemporaryDirectory() as temporary:
            temp=Path(temporary);(temp/'data').mkdir();stage_root=temp/'stage'
            installer=LocalInstallation.__new__(LocalInstallation)
            installer.expected='a'*40;installer.previous='b'*40;installer.data=temp/'data';installer.stage_root=stage_root;installer.log_path=None
            calls=[]
            def git_run(*args,**kwargs):
                if args[:1]==('worktree',):(Path(args[3])/'scripts').mkdir(parents=True)
                for script in scripts:
                    if args[:1]==('worktree',):(Path(args[3])/script).touch()
                return installer.expected if args[:1]==('rev-parse',) else ''
            installer.git_run=git_run
            installer.python_run=lambda *args,cwd=None:calls.append(args)
            installer.validate_stage()
        ran={a[0] for a in calls}
        self.assertEqual(sorted(s for s in scripts if s not in ran),[])
        self.assertIn(('-m','unittest','discover','-s','tests','-q'),calls)

    def test_lane_runner_uses_fixed_python_and_no_shell(self):
        with patch('sys.argv',['run_ci_lane.py','hostile-attachments']),patch('scripts.run_ci_lane.subprocess.run') as run:
            run_ci_lane.main()
        self.assertEqual(run.call_count,4)
        for call in run.call_args_list:
            self.assertIsInstance(call.args[0],list)
            self.assertTrue(call.kwargs['check'])
            self.assertNotIn('shell',call.kwargs)

    def test_workflow_matrix_runs_every_declared_lane_on_one_python(self):
        import re
        d=json.loads((ROOT/'scripts/ci_checks.json').read_text());text=(ROOT/WORKFLOW).read_text()
        matrix=re.search(r'lane: \[([^\]]*)\]',text).group(1)
        self.assertEqual([x.strip() for x in matrix.split(',')],list(d['lanes']))
        self.assertGreaterEqual(int(re.search(r'max-parallel: (\d+)',text).group(1)),len(d['lanes']))
        self.assertEqual(set(re.findall(r"python-version: '([^']+)'",text)),{'3.15'})

    def test_unknown_lane_is_not_executed(self):
        with patch('sys.argv',['run_ci_lane.py','unknown']),patch('scripts.run_ci_lane.subprocess.run') as run:
            with self.assertRaises(SystemExit):run_ci_lane.main()
            run.assert_not_called()

    def test_unit_command_uses_same_declared_manifest(self):
        with patch('sys.argv',['run_ci_lane.py','unit']),patch('scripts.run_ci_lane.subprocess.run') as run:
            run_ci_lane.main()
        self.assertEqual(run.call_count,1)
        self.assertEqual(run.call_args.args[0][1:],['-m','unittest','discover','-s','tests','-q'])


class ApiBoundaryTests(unittest.TestCase):
    def test_api_origin_and_request_budget_are_bounded(self):
        api=Api('test-token')
        with self.assertRaises(ValueError):api.request('https://other.example/')
        for _ in range(16):
            request=api.request('/repos/'+REPO+'/actions/runs')
            self.assertTrue(request.full_url.startswith('https://api.github.com/'))
        with self.assertRaises(ValueError):api.request('/repos/'+REPO+'/actions/runs')

    def test_artifact_redirect_never_forwards_api_authorization(self):
        opener=MagicMock();opener.open.side_effect=HTTPError('https://api.github.com/',302,'Found',{'Location':'https://example.blob.core.windows.net/evidence'},None)
        response=MagicMock();response.__enter__.return_value.read.return_value=b'archive'
        with patch('scripts.ci_plan.build_opener',return_value=opener),patch('scripts.ci_plan.urlopen',return_value=response) as storage:
            self.assertEqual(Api('test-token').artifact('/repos/'+REPO+'/actions/artifacts/77/zip'),b'archive')
        request=storage.call_args.args[0]
        self.assertFalse(any(k.lower()=='authorization' for k in request.headers))

    def test_unknown_redirect_storage_host_is_rejected(self):
        opener=MagicMock();opener.open.side_effect=HTTPError('https://api.github.com/',302,'Found',{'Location':'https://unrelated.example/evidence'},None)
        with patch('scripts.ci_plan.build_opener',return_value=opener),patch('scripts.ci_plan.urlopen') as storage:
            with self.assertRaises(ValueError):Api('test-token').artifact('/repos/'+REPO+'/actions/artifacts/77/zip')
            storage.assert_not_called()


if __name__=='__main__':unittest.main()
