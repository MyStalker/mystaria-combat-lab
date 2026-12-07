from copy import deepcopy
import unittest
from combat_lab.engine import canonical
from combat_lab.hp_scenario import Session,trial,prepare
from combat_lab.hp_scenario_fixtures import scene,plan,catalogue,SOURCE
from combat_lab.hp_defense import spatial
from combat_lab.hp_environment import Session as EnvironmentSession,trial as environment_trial

def run(d,rounds=2,index=0):return trial(Session(d),d,20261207,index,rounds,True,lambda:True)
def complete(s,round_number=1):
    s.round=round_number;s.objective_roster=set();return s.evaluate_objectives(True)
def hold(d,rounds=2):
    d['objectives']=[dict(id='hold',team='blue',kind='hold',zone='destination',subjects=['pilot'],minimum=1,rounds=rounds)]
    return d

class ScenarioTests(unittest.TestCase):
    def test_six_templates_execute_real_goals_for_both_paired_seats(self):
        self.assertEqual(len(catalogue()),6)
        for name in ['open','corridor','urban','fort','escort','retreat']:
            for index in [0,1]:
                with self.subTest(name=name,index=index):
                    r=run(scene(name),index=index)
                    self.assertEqual(r['winner'],0);self.assertEqual(r['reason'],'objective_complete')
                    self.assertTrue(all(g['satisfied'] for g in r['objectives']))

    def test_empty_goals_delegate_to_exact_native_combat_not_an_automatic_win(self):
        d=scene();d['objectives']=[]
        a=run(d);b=environment_trial(EnvironmentSession(d['environment']),d['environment'],20261207,0,2,True,lambda:True)
        for key in ['winner','reason','rounds','metrics','trace','blocked_actions','actual_encounters']:self.assertEqual(a[key],b[key])
        a['state'].pop('scenario');self.assertEqual(a['state'],b['state']);self.assertEqual(a['reason'],'round_limit')

    def test_query_never_advances_rounds_hold_counters_or_native_state(self):
        s=Session(hold(scene()));before=canonical(s.snapshot())
        s.zone_preview('destination');s.evaluate_objectives(False);s.evaluate_objectives(False)
        self.assertEqual(canonical(s.snapshot()),before);self.assertEqual(s.hold_progress['hold'],0)

    def test_no_objective_completion_before_the_first_full_round(self):
        d=scene();d['zones'][0]['cells']=[[1,5,0]];s=Session(d)
        self.assertTrue(s.evaluate_objectives(False)[0]['satisfied']);self.assertEqual(s.objective_round,0)
        r=run(d,1);self.assertEqual(r['rounds'],1)

    def test_actual_blocked_route_cannot_teleport_to_a_goal(self):
        d=scene();sp=spatial(d['environment']['defense'])
        sp['world']['columns']=[dict(x=3,y=y,floor=0,wall=1,opaque=True,smoke=False,cost=1) for y in range(10)]
        r=run(d);self.assertIsNone(r['winner']);self.assertFalse(r['objectives'][0]['satisfied'])
        self.assertEqual(r['state']['spatial']['positions']['pilot'],[1,5,0])

    def test_multivoxel_subject_requires_the_entire_footprint_inside(self):
        d=scene();sp=spatial(d['environment']['defense'])
        next(b for b in sp['bodies'] if b['body']=='foe2')['width']=2
        d['objectives'][0]['subjects']=['foe2'];sp['orders']=[dict(body='foe2',round=1,destination=[4,5,0],mode='walk')]
        r=run(d);self.assertIsNone(r['winner']);self.assertFalse(r['objectives'][0]['satisfied'])

    def test_frozen_sleeping_buried_or_knocked_out_subject_does_not_reach(self):
        for condition in ['freeze','sleep','buried','knockout']:
            s=Session(scene());s.positions['pilot']=(4,5,0)
            if condition=='freeze':s.conditions['pilot'].add('freeze',1000,s.basis('pilot'),0)
            elif condition=='sleep':s.sleep['pilot']['severity']=2
            elif condition=='buried':s.burial['pilot'].update(buildup=1000,severity=2)
            else:s.knocked_out.add('pilot')
            self.assertFalse(s.evaluate_objectives(False)[0]['satisfied'])

    def test_protection_uses_real_survival_and_waits_for_the_declared_round(self):
        s=Session(scene('fort'));self.assertFalse(complete(s)[0]['satisfied'])
        self.assertTrue(complete(s,2)[0]['satisfied'])

    def test_protection_can_keep_a_living_buried_subject_safe(self):
        s=Session(scene('fort'));s.burial['foe2'].update(buildup=9999,severity=2);s.round=2
        self.assertTrue(s.evaluate_objectives(False)[0]['satisfied'])

    def test_protection_does_not_confuse_hp_zero_with_active_shimmer_defeat(self):
        d=scene('fort');d['objectives'][0]['subjects']=['pilot'];s=Session(d)
        s.vitals['pilot']['hp']=0;s.guards['pilot']['state']='active';s.round=2
        self.assertTrue(s.evaluate_objectives(False)[0]['satisfied'])
        s.guards['pilot'].update(state='depleted',remaining=0)
        self.assertTrue(s.evaluate_objectives(False)[0]['failed'])

    def test_required_subject_failure_wins_over_a_simultaneous_reach_goal(self):
        d=scene();d['objectives'].append(dict(id='protect',team='blue',kind='protect',subjects=['foe2'],rounds=1))
        d['environment']['hazards']=[dict(id='danger',kind='fall',round=1,body='foe2',distance_feet=510,deep_water=False,provenance=SOURCE)]
        r=run(d);self.assertEqual(r['winner'],1);self.assertEqual(r['reason'],'objective_failure')

    def test_two_teams_reaching_goals_simultaneously_is_a_draw(self):
        d=scene();d['zones'].append(dict(id='red_goal',cells=[[6,5,0]],provenance=SOURCE))
        d['objectives'].append(dict(id='red_reach',team='red',kind='reach',zone='red_goal',subjects=['foe']))
        r=run(d);self.assertIsNone(r['winner']);self.assertEqual(r['reason'],'simultaneous_objectives')

    def test_both_teams_failing_required_subjects_is_a_draw(self):
        d=scene('fort');d['objectives'].append(dict(id='red_protect',team='red',kind='protect',subjects=['foe'],rounds=1))
        d['environment']['hazards']=[dict(id=b,kind='fall',round=1,body=b,distance_feet=1000,deep_water=False,provenance=SOURCE) for b in ['foe2','foe']]
        r=run(d);self.assertIsNone(r['winner']);self.assertEqual(r['reason'],'mutual_failure')

    def test_hold_is_consecutive_and_resets_when_a_subject_leaves(self):
        s=Session(hold(scene()));s.positions['pilot']=(4,5,0)
        self.assertEqual(complete(s)[0]['consecutive_rounds'],1)
        s.positions['pilot']=(3,5,0);self.assertEqual(complete(s,2)[0]['consecutive_rounds'],0)
        s.positions['pilot']=(4,5,0);self.assertFalse(complete(s,3)[0]['satisfied'])
        self.assertTrue(complete(s,4)[0]['satisfied'])

    def test_any_operable_enemy_intersection_contests_a_zone(self):
        d=hold(scene());d['zones'][0]['cells'] += [[5,5,0]]
        s=Session(d);s.positions['pilot']=(4,5,0);s.positions['foe']=(5,5,0);s.profiles['foe']['width']=2
        r=complete(s)[0];self.assertTrue(r['contested']);self.assertEqual(r['consecutive_rounds'],0)

    def test_dead_or_incapacitated_enemies_do_not_contest(self):
        for status in ['dead','sleep']:
            d=hold(scene());d['zones'][0]['cells'] += [[5,5,0]];s=Session(d)
            s.positions['pilot']=(4,5,0);s.positions['foe']=(5,5,0)
            if status=='dead':s.vitals['foe']['hp']=0
            else:s.sleep['foe']['severity']=2
            self.assertFalse(complete(s)[0]['contested'])

    def test_shared_controller_cannot_be_counted_as_two_holders(self):
        d=hold(scene());d['objectives'][0].update(subjects=['pilot','mech'],minimum=2)
        with self.assertRaisesRegex(ValueError,'controller'):Session(d)

    def test_inactive_machine_does_not_supply_free_objective_credit(self):
        s=Session(scene());self.assertFalse(s.ready('mech'))

    def test_escort_requires_actual_nearby_operable_distinct_escort(self):
        s=Session(scene('escort'));s.positions['foe2']=(4,6,0);s.positions['pilot']=(4,5,0)
        self.assertTrue(s.evaluate_objectives(False)[0]['satisfied'])
        s.positions['pilot']=(1,5,0);self.assertFalse(s.evaluate_objectives(False)[0]['satisfied'])
        s.positions['pilot']=(4,5,0);s.sleep['pilot']['severity']=2
        self.assertFalse(s.evaluate_objectives(False)[0]['satisfied'])

    def test_goals_do_not_remove_bodies_or_grant_resources(self):
        d=scene();r=run(d);s=Session(d)
        self.assertEqual(set(r['state']['spatial']['positions']),set(s.entities))
        self.assertEqual(r['metrics']['pilot']['mp_spent'],0)
        self.assertEqual(r['state']['spatial']['positions']['pilot'],[4,5,0])

    def test_goal_evaluation_waits_for_all_owed_body_clocks(self):
        s=Session(scene());s.round=1;s.open.add('foe')
        with self.assertRaises(ValueError):s.evaluate_objectives(True)
        s.open.clear();s.tick_owners['foe']=(1,'foe')
        with self.assertRaises(ValueError):s.evaluate_objectives(True)
        s.tick_owners.clear();s.objective_roster={'foe'}
        with self.assertRaises(ValueError):s.evaluate_objectives(True)
        s.started.add((1,'foe'));s.evaluate_objectives(True)
        with self.assertRaises(ValueError):s.evaluate_objectives(True)

    def test_terminal_goal_does_not_skip_opponent_end_phase(self):
        r=run(scene());starts={e['event']['actor'] for e in r['trace'] if e['event']['kind']=='turn_start'}
        ends={e['event']['actor'] for e in r['trace'] if e['event']['kind']=='turn_end'}
        self.assertEqual(starts,ends);self.assertIn('foe',ends)

    def test_real_burning_end_damage_precedes_protection_result(self):
        # Seed a real ongoing condition on the fresh native session, then let
        # its actual owned body clock deliver the packet before goal evaluation.
        class BurningSession(Session):
            def fresh(self):
                out=super().fresh();out.__class__=BurningSession
                out.vitals['foe2']['hp']=1
                guard=out.guards.get(out.guard_owner('foe2'))
                if guard:guard.update(state='broken',remaining=0)
                out.conditions['foe2'].add('burning',1000,out.basis('foe2'),0)
                return out
        d=scene('fort');d['objectives'][0]['rounds']=1
        result=trial(BurningSession(d),d,20261207,0,1,True,lambda:True)
        self.assertGreater(result['metrics']['foe2']['burning_ticks'],0)
        self.assertEqual(result['winner'],1);self.assertEqual(result['reason'],'objective_failure')
        self.assertTrue(result['objectives'][0]['failed'])

    def test_future_incident_and_protection_goal_resolve_before_retreat_victory(self):
        r=run(scene('retreat'));self.assertEqual(r['rounds'],2)
        self.assertEqual(r['metrics']['pilot']['environment_exposures'],1);self.assertEqual(r['metrics']['pilot']['burial_added'],50)

    def test_false_stationary_control_times_out_and_does_not_claim_success(self):
        p=plan();d=deepcopy(p['base']);spatial(d['environment']['defense'])['orders']=[]
        r=run(d);self.assertEqual(r['reason'],'round_limit');self.assertIsNone(r['winner'])

    def test_fresh_trials_never_share_hold_progress(self):
        s=Session(hold(scene()));s.positions['pilot']=(4,5,0);complete(s)
        self.assertEqual(s.fresh().hold_progress['hold'],0)

    def test_unknown_or_duplicate_zone_goal_team_and_subjects_reject(self):
        edits=[lambda d:d['zones'].append(deepcopy(d['zones'][0])),lambda d:d['objectives'].append(deepcopy(d['objectives'][0])),
            lambda d:d['objectives'][0].update(team='unknown'),lambda d:d['objectives'][0].update(zone='unknown'),
            lambda d:d['objectives'][0].update(subjects=['pilot','pilot']),lambda d:d['objectives'][0].update(subjects=['foe'])]
        for edit in edits:
            d=scene();edit(d)
            with self.assertRaises(ValueError):Session(d)

    def test_solid_outside_and_repeated_zone_voxels_reject(self):
        for cells in [[[31,31,7]],[[4,5,0],[4,5,0]]]:
            d=scene();d['zones'][0]['cells']=cells
            with self.assertRaises(ValueError):Session(d)
        d=scene('urban');d['zones'][0]['cells']=[[3,5,0]]
        with self.assertRaises(ValueError):Session(d)

    def test_self_escort_and_unknown_template_reject(self):
        d=scene('escort');d['objectives'][0]['escorts']=['foe2']
        with self.assertRaises(ValueError):Session(d)
        with self.assertRaises(ValueError):scene('unknown')

    def test_work_budget_and_odd_trial_count_reject_before_simulation(self):
        for edit in [lambda p:p.update(max_work=1),lambda p:p.update(trials=3),lambda p:p['cases'].append(deepcopy(p['cases'][0]))]:
            p=plan();edit(p)
            with self.assertRaises(ValueError):prepare(p)

if __name__=='__main__':unittest.main()
