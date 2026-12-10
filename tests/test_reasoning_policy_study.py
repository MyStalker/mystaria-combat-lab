import unittest
from scripts.reasoning_policy_study import CASES,run,summarize


class ReasoningPolicyStudyTests(unittest.TestCase):
    def test_every_engine_control_runs_paired_and_reports_changes(self):
        rows=[run((e,CASES[e][0],m,i,1)) for e in sorted(CASES) for m in ('enabled','disabled') for i in (0,1)]
        report=summarize(rows)
        self.assertEqual([r['engine'] for r in report],['hp-countersensors-1','hp-links-1','hp-sensors-1','hp-team-1'])
        for r in report:
            self.assertEqual(r['trials'],2);self.assertLessEqual(r['changed_outcomes'],2)
            self.assertEqual(sum(r['enabled']['winners'].values()),2);self.assertEqual(sum(r['disabled']['winners'].values()),2)

    def test_repeated_runs_are_seed_identical(self):
        job=('team','focus','enabled',1,2)
        self.assertEqual(run(job),run(job))


if __name__=='__main__':
    unittest.main()
