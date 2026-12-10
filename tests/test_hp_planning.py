from copy import deepcopy
import unittest
from combat_lab.engine import canonical
from combat_lab.hp_planning import Session,trial,prepare
from combat_lab.hp_planning_policy import decide
from combat_lab.hp_planning_fixtures import scene,plan
from combat_lab.hp_awareness import Session as AwarenessSession,trial as awareness_trial
from combat_lab.hp_awareness_fixtures import scene as awareness_scene
from combat_lab.hp_defense import spatial
from combat_lab.encounter_random import Rolls

def sp(d):return spatial(d['awareness']['tactics']['scenario']['environment']['defense'])
def run(d,rounds=1,index=0):return trial(Session(d),d,20261208,index,rounds,True,lambda:True)
def attacks(r,actor='foe2'):return [e for e in r['trace'] if e['event']['kind']=='attack' and e['event']['actor']==actor and e['result']['committed']]

class PlanningTests(unittest.TestCase):
    def test_real_public_goal_is_completed_in_both_paired_seats(self):
        for seat in [0,1]:
            r=run(scene('goal'),2,seat);self.assertEqual(r['winner'],0);self.assertEqual(r['reason'],'objective_complete')
            self.assertEqual(r['rounds'],1);self.assertEqual(r['state']['spatial']['positions']['pilot'],[4,5,0])

    def test_reachable_firing_position_leads_to_actual_full_attack(self):
        s=Session(scene());d=s.decision('foe2','movement')
        self.assertEqual(d['destination'],[6,6,0]);self.assertEqual(d['planned_attack']['actions'],2)
        r=run(scene());self.assertEqual(r['metrics']['foe2']['attempts'],1);self.assertEqual(attacks(r)[0]['event']['actions'],2)

    def test_dash_and_quick_attack_use_the_same_two_actions(self):
        s=Session(scene('dash_attack'));d=s.decision('foe2','movement')
        self.assertEqual(d['mode'],'dash');self.assertEqual(d['planned_attack']['actions'],1)
        r=run(scene('dash_attack'));self.assertEqual(r['metrics']['foe2']['move_actions'],1)
        self.assertEqual(len(attacks(r)),1);self.assertEqual(attacks(r)[0]['event']['actions'],1)

    def test_holding_a_good_position_keeps_full_commitment(self):
        s=Session(scene('conserve'));d=s.decision('foe2','movement')
        self.assertEqual(d['kind'],'hold');self.assertEqual(d['planned_attack']['actions'],2)
        r=run(scene('conserve'));self.assertEqual(r['metrics']['foe2']['moves'],0);self.assertEqual(attacks(r)[0]['event']['actions'],2)

    def test_offense_reobserves_real_budget_after_paid_report(self):
        s=Session(scene('report_budget'));self.assertEqual(s.decision('foe2','movement')['planned_attack']['actions'],2)
        r=run(scene('report_budget'));self.assertEqual(r['metrics']['foe2']['awareness_report_actions'],1)
        self.assertEqual(r['metrics']['foe2']['planning_full_attacks'],0);self.assertEqual(attacks(r)[0]['event']['actions'],1)

    def test_hidden_targets_do_not_become_planning_candidates(self):
        s=Session(scene('hidden'));self.assertEqual(s.decision('foe2','movement')['kind'],'hold')
        self.assertEqual(run(scene('hidden'))['metrics']['foe2']['attempts'],0)

    def test_loss_of_current_sight_preserves_prior_memory_investigation(self):
        d=scene();d['awareness']=awareness_scene();s=Session(d);s.round=1
        s.decision('foe2','offense',True);s.positions['foe']=(7,2,0);s.round=2
        r=s.decision('foe2','movement',True)
        self.assertEqual(r['memory_target'],'foe');self.assertIn('planning_bypass',r)
        self.assertEqual(s.metrics['foe2']['awareness_memory_moves'],1);self.assertEqual(s.decision('foe2','offense')['kind'],'hold')

    def test_hidden_positions_sheets_resources_intent_and_future_rng_do_not_affect_choice(self):
        a=Session(scene('hidden'));b=Session(scene('hidden'))
        b.positions['foe']=(7,5,0);b.vitals['foe']['hp']=1;b.characters['foe']['stats']['armor']=99999
        b.characters['foe']['stats']['str_damage']=99999;b.rolls=Rolls(1,1,['blue','red']);b.spatial_scene['encounter']['strategies'].reverse()
        self.assertEqual(a.planning_observe('foe2'),b.planning_observe('foe2'))
        for phase in ['movement','offense']:self.assertEqual(a.decision('foe2',phase),b.decision('foe2',phase))

    def test_visible_enemy_exact_hp_armor_and_damage_never_enter_scoring(self):
        a=Session(scene());b=Session(scene());b.vitals['foe']['hp']=1;b.characters['foe']['stats']['armor']=99999;b.characters['foe']['stats']['str_damage']=99999
        self.assertEqual(a.planning_observe('foe2'),b.planning_observe('foe2'))
        self.assertEqual(a.decision('foe2','movement'),b.decision('foe2','movement'))

    def test_pure_inputs_do_not_mutate_and_future_seed_does_not_change_selection(self):
        s=Session(scene());o=s.planning_observe('foe2');p=s.reactive['foe2'];planner=s.planners['foe2'];policy=s.awareness_policy
        before=canonical([o,p,planner,policy]);r=decide(o,p,planner,policy,'movement');self.assertEqual(before,canonical([o,p,planner,policy]))
        for seed in [0,42,2**32-1]:s.rolls=Rolls(seed,1,['blue','red']);self.assertEqual(s.decision('foe2','movement'),r)

    def test_candidate_input_order_does_not_change_score_or_ties(self):
        a=Session(scene());b=Session(scene());b.planners['foe2']['offsets'].reverse();b.planners['foe2']['modes'].reverse()
        self.assertEqual(a.decision('foe2','movement'),b.decision('foe2','movement'))

    def test_zero_preferences_keep_stable_hold_instead_of_wasting_actions(self):
        d=scene();d['planners'][0]['weights']={k:0 for k in d['planners'][0]['weights']};s=Session(d)
        self.assertEqual(s.decision('foe2','movement')['kind'],'hold')

    def test_top_choices_are_bounded_and_scores_have_auditable_terms(self):
        s=Session(scene());r=s.decision('foe2','movement')
        self.assertLessEqual(len(r['top_choices']),3);self.assertLessEqual(r['candidates'],37)
        self.assertLessEqual(r['policy_geometry_steps'],s.geometry_ceiling('foe2'))
        for c in r['top_choices']:self.assertEqual(c['score'],sum(c['terms'].values()))
        self.assertEqual(r['score'],r['top_choices'][0]['score'])

    def test_observed_friendly_footprints_block_candidate_positions(self):
        d=scene();next(b for b in sp(d)['bodies'] if b['body']=='mech')['position']=[6,6,0]
        s=Session(d);r=s.decision('foe2','movement')
        self.assertNotEqual(r.get('destination'),[6,6,0])

    def test_actual_unseen_body_blocks_selected_move_without_replanning(self):
        d=scene();d['awareness']['tactics']['actors'][0].update(vision_range_feet=0,weapon=None)
        for body,pos in [('pilot',[0,0,0]),('mech',[1,0,0]),('foe2',[1,3,0]),('foe',[2,3,0])]:next(b for b in sp(d)['bodies'] if b['body']==body)['position']=pos
        sp(d)['world']['columns']=[dict(x=x,y=y,floor=0,wall=1,opaque=True,smoke=False,cost=1) for x in range(8) for y in (2,4)]
        d['awareness']['tactics']['scenario']['zones']=[dict(id='known_goal',cells=[[3,3,0]],provenance=deepcopy(d['planners'][0]['provenance']))]
        d['planners'][0].update(goal_zone='known_goal',offsets=[[2,0],[0,1]],modes=['walk'])
        s=Session(d);self.assertEqual(s.decision('foe2','movement')['destination'],[3,3,0])
        r=run(d);self.assertEqual(r['metrics']['foe2']['tactic_moves_blocked'],1)
        self.assertEqual(r['metrics']['foe2']['tactic_moves_selected'],1);self.assertEqual(r['state']['spatial']['positions']['foe2'],[1,3,0])

    def test_public_goal_anchors_require_whole_footprint(self):
        d=scene();next(b for b in sp(d)['bodies'] if b['body']=='foe2')['width']=2
        d['awareness']['tactics']['scenario']['zones']=[dict(id='wide',cells=[[4,6,0],[5,6,0]],provenance=deepcopy(d['planners'][0]['provenance']))]
        d['planners'][0]['goal_zone']='wide';s=Session(d);self.assertEqual(s.goal_anchors['foe2'],[[4,6,0]])
        d['awareness']['tactics']['scenario']['zones'][0]['cells']=[[4,6,0]]
        with self.assertRaisesRegex(ValueError,'whole actual footprint'):Session(d)

    def test_known_smoke_can_make_a_clearer_firing_position_more_useful(self):
        d=scene('conserve');d['planners'][0]['weights']['smoke']=20
        sp(d)['world']['columns']=[dict(x=x,y=y,floor=0,wall=0,opaque=False,smoke=True,cost=1) for x,y in [(3,6),(4,6),(4,5)]]
        r=Session(d).decision('foe2','movement');self.assertEqual(r['kind'],'move');self.assertEqual(r['planned_attack']['smoke_tiles'],0)

    def test_only_current_position_is_considered_during_offense(self):
        s=Session(scene());r=s.decision('foe2','offense');self.assertEqual(r['candidates'],1);self.assertEqual(r['kind'],'hold')

    def test_hypothetical_attack_also_requires_own_normal_vision_at_destination(self):
        d=scene('conserve');d['awareness']['tactics']['actors'][0]['vision_range_feet']=25
        d['awareness']['tactics']['scenario']['zones']=[dict(id='near',cells=[[0,6,0]],provenance=deepcopy(d['planners'][0]['provenance']))]
        d['planners'][0].update(goal_zone='near',offsets=[[-2,0]]);d['planners'][0]['weights']['goal']=1000
        r=Session(d).decision('foe2','movement');self.assertEqual(r['destination'],[0,6,0]);self.assertIsNone(r['planned_attack'])
        self.assertEqual(run(d)['metrics']['foe2']['attempts'],0)

    def test_fixed_quick_and_full_when_available_commitments_remain_legal(self):
        s=Session(scene('conserve'))
        for choice,want in [('fixed',1),('quick',1),('full_when_available',2)]:
            s.planners['foe2']['commitment']=choice;self.assertEqual(s.decision('foe2','offense')['actions'],want)
        s.budgets[(0,'foe2')]=dict(actions_remaining=1,offensive_used=False,personal_channel_used=0)
        self.assertEqual(s.decision('foe2','offense')['actions'],1)
        s.budgets[(0,'foe2')]['offensive_used']=True;self.assertEqual(s.decision('foe2','offense')['kind'],'hold')

    def test_low_actions_and_half_movement_limit_perceived_routes(self):
        s=Session(scene('dash_attack'));o=s.planning_observe('foe2');own=o['awareness']['local']['own'];own.update(actions_remaining=0,half_movement=True)
        r=decide(o,s.reactive['foe2'],s.planners['foe2'],s.awareness_policy,'movement')
        self.assertEqual(r['kind'],'hold');self.assertIsNone(r['planned_attack'])

    def test_incapped_actor_has_no_plans_or_free_moves(self):
        s=Session(scene());s.sleep['foe2']['severity']=2;r=s.decision('foe2','movement')
        self.assertEqual(r['kind'],'hold');self.assertEqual(r['candidates'],0)

    def test_extra_hidden_fields_duplicate_ids_and_future_memory_reject(self):
        s=Session(scene());o=s.planning_observe('foe2')
        edits=[lambda d:d.update(future_rng=[20]),lambda d:d['awareness']['local']['visible'][0].update(hp=100),
            lambda d:d['awareness']['memories'][0].update(observed_round=1),lambda d:d['awareness']['memories'].append(deepcopy(d['awareness']['memories'][0]))]
        for edit in edits:
            d=deepcopy(o);edit(d)
            with self.assertRaises(ValueError):decide(d,s.reactive['foe2'],s.planners['foe2'],s.awareness_policy,'movement')

    def test_previews_do_not_pay_move_sample_or_record(self):
        s=Session(scene());before=s.snapshot();s.planning_observe('foe2');s.decision('foe2','movement');s.decision('foe2','offense');after=s.snapshot()
        before['spatial'].pop('geometry_steps');after['spatial'].pop('geometry_steps');self.assertEqual(before,after)

    def test_disabled_planners_reproduce_complete_frozen_awareness_trial(self):
        d=scene('report_budget');d['planners']=[]
        self.assertEqual(run(d),awareness_trial(AwarenessSession(d['awareness']),d['awareness'],20261208,0,1,True,lambda:True))

    def test_fresh_trial_diagnostics_do_not_share_with_template(self):
        s=Session(scene());s.decision('foe2','movement',True);fresh=s.fresh()
        self.assertEqual(fresh.decision_log,[]);self.assertEqual(fresh.metrics['foe2']['planning_decisions'],0)
        self.assertEqual(len(s.decision_log),1)

    def test_bounded_diagnostics_do_not_stop_real_decisions(self):
        s=Session(scene('conserve'));s.planners['foe2']['offsets']=[]
        for _ in range(100):s.decision('foe2','offense',True)
        self.assertEqual(len(s.decision_log),96);self.assertTrue(s.decisions_truncated);self.assertEqual(s.metrics['foe2']['planning_decisions'],100)

    def test_duplicate_unknown_nonapproach_planner_and_malformed_candidates_reject(self):
        edits=[lambda d:d['planners'].append(deepcopy(d['planners'][0])),lambda d:d['planners'][0].update(actor='missing'),
            lambda d:d['awareness']['tactics']['actors'][0].update(movement='hold'),lambda d:d['planners'][0].update(offsets=[[0,0]]),
            lambda d:d['planners'][0].update(offsets=[[1,0],[1,0]]),lambda d:d['planners'][0].update(modes=['walk','walk']),
            lambda d:d['planners'][0].update(goal_zone='missing')]
        for edit in edits:
            d=scene();edit(d)
            with self.assertRaises(ValueError):Session(d)

    def test_worst_case_geometry_and_total_work_reject_before_execution(self):
        d=scene();sp(d)['world'].update(width=32,height=32,levels=8)
        with self.assertRaisesRegex(ValueError,'geometry ceiling'):Session(d)
        for change in [dict(max_work=1),dict(trials=3)]:
            p=plan();p.update(change)
            with self.assertRaises(ValueError):prepare(p)

if __name__=='__main__':unittest.main()
