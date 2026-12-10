"""The local acceptance wrapper mirrors the CI manifest and never uses live data."""
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from scripts import local_acceptance as la

ROOT = Path(__file__).resolve().parent.parent


class Result:
    def __init__(self, code):
        self.returncode = code


class LocalAcceptanceTests(unittest.TestCase):
    def test_default_selection_is_unit_then_every_ci_lane_in_order(self):
        d = json.loads((ROOT / 'scripts/ci_checks.json').read_text())
        expected = [d['unit']] + [c for lane in d['lanes'].values() for c in lane]
        self.assertEqual([c for _, c, _ in la.select([])], expected)
        self.assertEqual({l for l, _, _ in la.select(['reasoning'])}, {'reasoning'})
        with self.assertRaises(SystemExit):
            la.select(['unknown'])

    def test_each_command_gets_fresh_disposable_data_and_no_secrets(self):
        seen = []

        def runner(args, cwd, env):
            seen.append((args, env['LOCALAPPDATA'], env))
            self.assertTrue(Path(env['LOCALAPPDATA']).is_dir())
            return Result(0)
        with patch.dict(os.environ, CONTROL_PLANE_API_KEY='x', OPENAI_API_KEY='y', LOCALAPPDATA='live'):
            commands = la.select(['unit', 'reasoning'])
            results = la.run(commands, 'site', runner=runner)
        self.assertEqual(len(results), len(commands))
        self.assertEqual(len({s[1] for s in seen}), len(commands))
        for args, data, env in seen:
            self.assertEqual(args[0], sys.executable)
            self.assertNotEqual(data, 'live')
            self.assertFalse(Path(data).exists())
            self.assertNotIn('CONTROL_PLANE_API_KEY', env)
            self.assertNotIn('OPENAI_API_KEY', env)
            self.assertTrue(env['PYTHONPATH'].startswith(str(Path('site').resolve())))

    def test_failures_are_reported_and_can_stop_early(self):
        commands = la.select(['unit', 'reasoning'])
        codes = iter([0, 3] + [0] * (len(commands) - 2))
        results = la.run(commands, None, runner=lambda *a, **k: Result(next(codes)))
        self.assertEqual([r['returncode'] for r in results], [0, 3] + [0] * (len(commands) - 2))
        results = la.run(la.select(['unit', 'reasoning']), None, True, runner=lambda *a, **k: Result(1))
        self.assertEqual(len(results), 1)

    def test_venv_interpreter_is_refused_unless_overridden(self):
        with patch.object(la, 'in_venv', return_value=True):
            with self.assertRaisesRegex(SystemExit, 'base interpreter'):
                la.main(['--lane', 'unit'])

    def test_list_prints_without_running(self):
        with patch.object(la, 'run') as run, patch('builtins.print'):
            self.assertEqual(la.main(['--list']), 0)
        run.assert_not_called()


if __name__ == '__main__':
    unittest.main()
