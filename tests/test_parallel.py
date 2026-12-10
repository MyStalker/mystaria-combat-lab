"""Ordered multi-process trials must reproduce sequential results exactly."""
import unittest
from combat_lab import parallel
from combat_lab.resources import default_processes,simulation_processes,MAX_SIMULATION_PROCESSES
from combat_lab.research_jobs import simulate as research_simulate
from combat_lab.hp_barrier_jobs import simulate as barrier_simulate
from combat_lab.hp_barrier_fixtures import resume_plan as barrier_plan
from scripts.build_research_examples import study_plan


def run(simulate,plan,processes,checkpoint=lambda _:True,load=None,save=None):
    parallel.configure(processes)
    try:return simulate(dict(experiment_type='test',plan=plan),checkpoint,load,save)
    finally:parallel.shutdown()


class ParallelTrialTests(unittest.TestCase):
    def test_resource_policy_is_bounded(self):
        self.assertEqual(default_processes(20),10);self.assertEqual(default_processes(1),1);self.assertEqual(default_processes(64),MAX_SIMULATION_PROCESSES)
        self.assertTrue(1<=simulation_processes()<=MAX_SIMULATION_PROCESSES)

    def test_research_tournament_digest_is_identical(self):
        plan=study_plan(20)
        self.assertEqual(run(research_simulate,plan,1)['simulation_sha256'],run(research_simulate,plan,2)['simulation_sha256'])

    def test_prepared_engine_digest_is_identical(self):
        plan=barrier_plan()
        self.assertEqual(run(barrier_simulate,plan,1)['simulation_sha256'],run(barrier_simulate,plan,3)['simulation_sha256'])

    def test_cancel_and_resume_match_fresh_parallel_run(self):
        plan=study_plan(48);saved={}
        def save(i,a):saved[i]=a
        # Cancel deterministically right after the first saved 16-trial checkpoint.
        def stop_early(_):return not saved
        self.assertIsNone(run(research_simulate,plan,2,stop_early,saved.get,save))
        self.assertTrue(saved)
        resumed=run(research_simulate,plan,2,lambda _:True,saved.get,save)
        self.assertEqual(resumed['simulation_sha256'],run(research_simulate,plan,1)['simulation_sha256'])

    def test_sequential_path_without_pool(self):
        parallel.shutdown();self.assertEqual(parallel.processes(),1)
        s=parallel.Scheduler(None,(),[0],5,4)
        self.assertEqual(list(s.run(0,2,lambda i:i*i,lambda:True)),[(2,4),(3,9),(4,16)])


if __name__=='__main__':unittest.main()
