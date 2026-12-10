from copy import deepcopy
import unittest
from combat_lab.engine import canonical
from combat_lab.hp_tactics import Session,trial,prepare
from combat_lab.hp_tactics_policy import decide
from combat_lab.hp_tactics_fixtures import scene,plan,actor,SOURCE
from combat_lab.hp_scenario import Session as ScenarioSession,trial as scenario_trial
from combat_lab.hp_defense import spatial
from combat_lab.encounter_random import Rolls

def sp(d):return spatial(d['scenario']['environment']['defense'])
def run(d,rounds=2,index=0):return trial(Session(d),d,20261207,index,rounds,True,lambda:True)

class TacticsTests(unittest.TestCase):
    def test_visible_target_is_selected_and_real_native_attack_is_paid(self):
        d=scene();s=Session(d);decision=s.decision('foe2','offense')
        self.assertEqual(decision['target'],'foe');r=run(d)
        self.assertEqual(r['metrics']['foe2']['attempts'],2);self.assertEqual(r['metrics']['foe2']['tactic_attacks_selected'],2)

    def test_opaque_obstruction_hides_target_and_prevents_a_policy_attack(self):
        d=scene('hidden');s=Session(d)
        self.assertNotIn('foe',{v['id'] for v in s.observe('foe2')['visible']})
        self.assertEqual(s.decision('foe2','offense')['kind'],'hold')
        self.assertEqual(run(d)['metrics']['foe2']['attempts'],0)

    def test_hidden_positions_sheets_resources_intents_and_rng_do_not_change_input_or_choice(self):
        a=Session(scene('hidden'));b=Session(scene('hidden'))
        b.positions['foe']=(7,5,0);b.vitals['foe']['hp']=1;b.characters['foe']['stats']['armor']=99999
        b.characters['foe']['stats']['physical_accuracy']=99999;b.characters['foe']['configuration']['build']['permissions']=[]
        b.rolls=Rolls(9,1,['blue','red'])
        b.spatial_scene['encounter']['strategies'][0]['kind']='hold'
        oa=a.observe('foe2');ob=b.observe('foe2');self.assertEqual(oa,ob)
        for phase in ['movement','offense']:self.assertEqual(decide(oa,a.reactive['foe2'],phase),decide(ob,b.reactive['foe2'],phase))

    def test_visible_enemy_exact_hp_armor_mana_and_damage_do_not_enter_observation(self):
        a=Session(scene());b=Session(scene());b.vitals['foe']['hp']=1;b.characters['foe']['stats']['armor']=9999
        b.characters['foe']['stats']['str_damage']=99999
        self.assertEqual(a.observe('foe2'),b.observe('foe2'))
        row=next(v for v in a.observe('foe2')['visible'] if v['id']=='foe')
        self.assertEqual(set(row),{'id','team','position','profile','targetable'})

    def test_selector_rejects_extra_hidden_or_future_input_fields(self):
        s=Session(scene());o=s.observe('foe2');o['rng_future']=[20,20]
        with self.assertRaises(ValueError):decide(o,s.reactive['foe2'],'offense')
        o=s.observe('foe2');o['visible'][0]['mana']=100
        with self.assertRaises(ValueError):decide(o,s.reactive['foe2'],'offense')

    def test_selector_does_not_mutate_observation_or_policy(self):
        s=Session(scene());o=s.observe('foe2');p=s.reactive['foe2'];before=canonical([o,p])
        decide(o,p,'movement');decide(o,p,'offense');self.assertEqual(canonical([o,p]),before)

    def test_future_seed_never_enters_pure_decisions(self):
        s=Session(scene());o=s.observe('foe2');first=decide(o,s.reactive['foe2'],'offense')
        for seed in [0,1,20261207,4294967295]:
            s.rolls=Rolls(seed,1,['blue','red']);self.assertEqual(first,s.decision('foe2','offense'))

    def test_bound_eyes_and_sleep_prevent_visual_targeting(self):
        for effect in ['eyes','sleep']:
            s=Session(scene())
            if effect=='eyes':s.conditions['foe2'].add('binding',s.basis('foe2'),s.basis('foe2'),0,'eyes')
            else:s.sleep['foe2']['severity']=2
            self.assertEqual(s.observe('foe2')['visible'],[]);self.assertEqual(s.decision('foe2','offense')['kind'],'hold')

    def test_bound_arm_and_advanced_restraint_prevent_attack_selection(self):
        for effect in ['arm','freeze','buried']:
            s=Session(scene())
            if effect=='arm':s.conditions['foe2'].add('binding',s.basis('foe2'),s.basis('foe2'),0,'arm')
            elif effect=='freeze':s.conditions['foe2'].add('freeze',2*s.basis('foe2'),s.basis('foe2'),0)
            else:s.burial['foe2'].update(buildup=1000,severity=2)
            self.assertEqual(s.decision('foe2','offense')['kind'],'hold')

    def test_vision_range_is_an_actual_limit(self):
        d=scene();d['actors'][0]['vision_range_feet']=0;s=Session(d)
        self.assertEqual(s.observe('foe2')['visible'],[]);self.assertEqual(s.decision('foe2','offense')['kind'],'hold')

    def test_native_smoke_cutoff_applies_to_observer_vision(self):
        for count,visible in [(4,True),(5,False)]:
            d=scene()
            sp(d)['world']['columns']=[dict(x=x,y=6,floor=0,wall=0,opaque=False,smoke=True,cost=1) for x in range(1,count+1)]
            s=Session(d);s.positions['foe2']=(0,6,0);s.positions['foe']=(6,6,0)
            self.assertEqual('foe' in {v['id'] for v in s.observe('foe2')['visible']},visible)

    def test_intact_cockpit_hides_occupant_and_exposed_pair_remains_targetable(self):
        s=Session(scene());s.machine_states['mech']['occupant']='foe';s.positions['foe']=s.positions['mech']
        self.assertNotIn('foe',{v['id'] for v in s.observe('foe2')['visible']})
        s.vitals['mech']['hp']=s.vitals['mech']['maximum']/2
        self.assertIn('foe',{v['id'] for v in s.observe('foe2')['visible']})
        self.assertEqual(s.decision('foe2','offense')['target'],'foe')

    def test_duplicate_or_observer_visible_identity_is_rejected(self):
        s=Session(scene())
        for identity in ['foe','foe2']:
            o=s.observe('foe2');row=deepcopy(next(v for v in o['visible'] if v['id']=='foe'));row['id']=identity;o['visible'].append(row)
            with self.assertRaisesRegex(ValueError,'unique observed'):decide(o,s.reactive['foe2'],'offense')

    def test_transparent_solid_can_be_seen_through_without_granting_delivery(self):
        d=scene('hidden')
        for c in sp(d)['world']['columns']:c['opaque']=False
        s=Session(d);self.assertIn('foe',{v['id'] for v in s.observe('foe2')['visible']})
        self.assertEqual(s.decision('foe2','offense')['kind'],'hold')

    def test_nearest_and_identifier_ties_are_deterministic_from_observed_data(self):
        s=Session(scene());o=s.observe('foe2');p=s.reactive['foe2']
        target=deepcopy(next(v for v in o['visible'] if v['id']=='foe'));target['id']='aaa';target['position']=[6,7,0]
        o['visible'].append(target)
        self.assertEqual(decide(o,p,'offense')['target'],'aaa')
        o['visible'].reverse();self.assertEqual(decide(o,p,'offense')['target'],'aaa')

    def test_friendly_bodies_are_not_attack_candidates(self):
        s=Session(scene());o=s.observe('foe2')
        for v in o['visible']:v['team']=o['own']['team']
        self.assertEqual(decide(o,s.reactive['foe2'],'offense')['kind'],'hold')

    def test_offensive_commitment_and_real_remaining_actions_are_respected(self):
        s=Session(scene());o=s.observe('foe2');p=deepcopy(s.reactive['foe2']);p['attack_actions']=2
        o['own']['actions_remaining']=1;self.assertEqual(decide(o,p,'offense')['kind'],'hold')
        o['own'].update(actions_remaining=2,offensive_used=True);self.assertEqual(decide(o,p,'offense')['kind'],'hold')

    def test_waypoint_moves_to_a_real_goal_without_spending_extra_offense(self):
        r=run(scene('waypoint'));self.assertEqual(r['winner'],0);self.assertEqual(r['reason'],'objective_complete')
        self.assertEqual(r['metrics']['pilot']['movement_feet'],15);self.assertEqual(r['metrics']['pilot']['attempts'],0)
        self.assertEqual(r['state']['tactics']['waypoint_indices']['pilot'],1)

    def test_approach_and_retreat_execute_actual_orthogonal_movement(self):
        r=run(scene('approach'),4);self.assertEqual(r['metrics']['foe2']['moves'],4);self.assertEqual(r['metrics']['foe2']['attempts'],1)
        r=run(scene('retreat'),4);self.assertEqual(r['winner'],0);self.assertEqual(r['rounds'],3)
        self.assertEqual(r['state']['spatial']['positions']['foe2'],[1,6,0])

    def test_actual_unseen_obstacle_can_stop_perceived_legal_movement_without_retry(self):
        d=scene();p=d['actors'][0];p.update(vision_range_feet=0,movement='waypoints',waypoints=[[3,3,0]],weapon=None)
        for body,pos in [('pilot',[0,0,0]),('mech',[1,0,0]),('foe2',[1,3,0]),('foe',[2,3,0])]:next(b for b in sp(d)['bodies'] if b['body']==body)['position']=pos
        sp(d)['world']['columns']=[dict(x=x,y=y,floor=0,wall=1,opaque=True,smoke=False,cost=1) for x in range(8) for y in (2,4)]
        s=Session(d);self.assertEqual(s.decision('foe2','movement')['kind'],'move')
        r=run(d,1);self.assertEqual(r['metrics']['foe2']['tactic_moves_blocked'],1)
        self.assertEqual(r['metrics']['foe2']['moves'],0);self.assertEqual(r['state']['spatial']['positions']['foe2'],[1,3,0])
        self.assertEqual(r['state']['tactics']['waypoint_indices']['foe2'],0)

    def test_double_dash_uses_shared_actions_before_offense(self):
        d=scene();d['actors'][0].update(movement='waypoints',movement_mode='double_dash',waypoints=[[3,6,0]])
        r=run(d,1);self.assertEqual(r['metrics']['foe2']['move_actions'],2);self.assertEqual(r['metrics']['foe2']['attempts'],0)

    def test_preview_does_not_change_native_resources_goal_progress_or_decision_memory(self):
        s=Session(scene('waypoint'));before=s.snapshot();s.decision('pilot','movement');s.decision('pilot','offense');after=s.snapshot()
        before['spatial'].pop('geometry_steps');after['spatial'].pop('geometry_steps');self.assertEqual(before,after)

    def test_disabled_policy_preserves_native_scenario_behavior(self):
        d=scene('waypoint');d['actors']=[];a=run(d);b=scenario_trial(ScenarioSession(d['scenario']),d['scenario'],20261207,0,2,True,lambda:True)
        for key in ['winner','reason','rounds','trace','blocked_actions']:self.assertEqual(a[key],b[key])
        for body in a['metrics']:
            self.assertEqual({k:v for k,v in a['metrics'][body].items() if not k.startswith('tactic_')},b['metrics'][body])

    def test_fresh_trials_do_not_share_memory_or_diagnostics(self):
        s=Session(scene());s.decision('foe2','offense',True);s.waypoint_indices['foe2']=1
        fresh=s.fresh();self.assertEqual(fresh.decision_log,[]);self.assertEqual(fresh.waypoint_indices['foe2'],0)

    def test_diagnostic_records_are_bounded_without_stopping_real_decisions(self):
        s=Session(scene())
        for _ in range(100):s.decision('foe2','offense',True)
        self.assertEqual(len(s.decision_log),96);self.assertTrue(s.decisions_truncated);self.assertEqual(s.metrics['foe2']['tactic_decisions'],100)

    def test_duplicate_unknown_unqualified_observers_and_invalid_sources_reject(self):
        edits=[lambda d:d['actors'].append(deepcopy(d['actors'][0])),lambda d:d['actors'][0].update(actor='missing'),
            lambda d:d['actors'][0].update(vision_qualified=False),lambda d:d['actors'][0].update(weapon='mounted'),
            lambda d:d['actors'][0].update(weapon='pilot_attack'),lambda d:d['actors'][0].update(waypoints=[[3,3,0]])]
        for edit in edits:
            d=scene();edit(d)
            with self.assertRaises(ValueError):Session(d)

    def test_machine_observer_and_unbounded_waypoint_are_not_silently_supported(self):
        d=scene();d['actors'][0].update(actor='mech',weapon=None)
        with self.assertRaises(ValueError):Session(d)
        d=scene('waypoint');d['actors'][0]['waypoints']=[[31,31,0]]
        with self.assertRaises(ValueError):Session(d)

    def test_work_budget_and_unpaired_trials_reject_before_execution(self):
        for change in [dict(max_work=1),dict(trials=3)]:
            p=plan();p.update(change)
            with self.assertRaises(ValueError):prepare(p)

if __name__=='__main__':unittest.main()
