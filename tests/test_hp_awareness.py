from copy import deepcopy
import unittest
from combat_lab.engine import canonical
from combat_lab.hp_awareness import Session,trial,prepare
from combat_lab.hp_awareness_policy import decide
from combat_lab.hp_awareness_fixtures import scene,plan
from combat_lab.hp_tactics import Session as TacticsSession,trial as tactics_trial
from combat_lab.hp_defense import spatial
from combat_lab.encounter_random import Rolls

def sp(d):return spatial(d['tactics']['scenario']['environment']['defense'])
def run(d,rounds=3,index=0):return trial(Session(d),d,20261208,index,rounds,True,lambda:True)
def remembered():
    s=Session(scene());s.round=1;s.decision('foe2','offense',True)
    s.positions['foe']=(7,2,0);s.round=2
    return s
def opened(name='report'):
    s=Session(scene(name));s.round=1;s.open.add('pilot');return s

class AwarenessTests(unittest.TestCase):
    def test_actual_hidden_target_is_investigated_without_a_new_direct_sighting(self):
        s=remembered();o=s.awareness_observe('foe2')
        self.assertNotIn('foe',{v['id'] for v in o['local']['visible']})
        m=next(m for m in o['memories'] if m['id']=='foe')
        self.assertEqual(m['position'],[6,5,0]);self.assertEqual(m['observed_round'],1)
        r=s.decision('foe2','movement');self.assertEqual(r['memory_target'],'foe');self.assertEqual(r['destination'],[3,6,0])

    def test_runtime_memory_and_expiry_controls_use_actual_native_movement(self):
        for index in [0,1]:
            a=run(scene(),index=index);b=run(scene('expiry'),index=index)
            self.assertGreater(a['metrics']['foe2']['awareness_memory_moves'],0)
            self.assertEqual(b['metrics']['foe2']['awareness_memory_moves'],0)
            self.assertGreater(b['metrics']['foe2']['awareness_expired'],0)

    def test_ttl_boundary_is_explicit_and_stale_data_never_tracks_current_state(self):
        s=remembered();s.round=3;self.assertEqual(s.decision('foe2','movement')['kind'],'move')
        s.round=4;self.assertEqual(s.decision('foe2','movement')['kind'],'hold')
        s.decision('foe2','movement',True);self.assertNotIn('foe',s.memories['foe2'])

    def test_hidden_positions_hp_resources_intent_and_future_rng_do_not_refresh_memory(self):
        a=remembered();b=remembered()
        for s in [a,b]:s.reactive['foe2']['vision_range_feet']=0
        b.positions['foe']=(0,0,0);b.vitals['foe']['hp']=0;b.characters['foe']['stats']['armor']=99999
        b.characters['foe']['stats']['str_damage']=99999;b.rolls=Rolls(5,1,['blue','red'])
        b.spatial_scene['encounter']['strategies'].reverse()
        self.assertEqual(a.awareness_observe('foe2'),b.awareness_observe('foe2'))
        self.assertEqual(a.decision('foe2','movement'),b.decision('foe2','movement'))
        self.assertTrue(b.memories['foe2']['foe']['targetable'])

    def test_memory_and_reports_never_grant_a_blind_physical_attack(self):
        s=remembered();s.reactive['foe2']['weapon']='foe2_foe_attack'
        self.assertEqual(s.decision('foe2','offense')['kind'],'hold')
        s=opened();s.reactive['foe2']['weapon']='foe2_foe_attack';s.send_report('pilot')
        self.assertIn('foe',s.memories['foe2']);self.assertEqual(s.decision('foe2','offense')['kind'],'hold')

    def test_no_memory_fallback_when_a_current_hostile_is_visible(self):
        s=Session(scene());r=s.decision('foe2','movement')
        self.assertEqual(r['kind'],'move');self.assertIsNone(r['memory_target'])

    def test_actual_unseen_body_blocks_remembered_step_without_retry(self):
        d=scene('report');d['reports']=[]
        for body,pos in [('pilot',[0,0,0]),('mech',[1,0,0]),('foe2',[1,3,0]),('foe',[2,3,0])]:
            next(b for b in sp(d)['bodies'] if b['body']==body)['position']=pos
        sp(d)['world']['columns']=[dict(x=x,y=y,floor=0,wall=1,opaque=True,smoke=False,cost=1) for x in range(8) for y in (2,4)]
        s=Session(d);s.round=1;s.open.add('foe2')
        s.memories['foe2']['foe']=dict(id='foe',team='red',position=[3,3,0],profile=s.shape_view('foe'),targetable=True,observed_round=0,source='foe2',source_kind='own_sight')
        self.assertEqual(s.decision('foe2','movement')['kind'],'move')
        out=s.automatic_move('foe2');self.assertFalse(out['committed'])
        self.assertEqual(s.positions['foe2'],(1,3,0));self.assertEqual(s.metrics['foe2']['tactic_moves_blocked'],1)
        self.assertEqual(s.metrics['foe2']['tactic_moves_selected'],1)

    def test_read_only_previews_do_not_sample_expire_or_pay(self):
        s=remembered();s.round=4;before=s.snapshot()
        s.awareness_observe('foe2');s.decision('foe2','movement');after=s.snapshot()
        before['spatial'].pop('geometry_steps');after['spatial'].pop('geometry_steps')
        self.assertEqual(before,after)

    def test_pure_selector_does_not_mutate_inputs_and_is_seed_independent(self):
        s=remembered();o=s.awareness_observe('foe2');p=s.reactive['foe2'];policy=s.awareness_policy;before=canonical([o,p,policy])
        a=decide(o,p,policy,'movement');self.assertEqual(canonical([o,p,policy]),before)
        for seed in [0,1,2**32-1]:s.rolls=Rolls(seed,1,['blue','red']);self.assertEqual(s.decision('foe2','movement'),a)

    def test_extra_hidden_fields_future_timestamps_and_duplicate_memory_reject(self):
        s=remembered();o=s.awareness_observe('foe2');p=s.reactive['foe2'];policy=s.awareness_policy
        for edit in [lambda d:d.update(future_rng=[20]),lambda d:d['memories'].append(deepcopy(d['memories'][0])),
            lambda d:d['memories'][0].update(observed_round=3),lambda d:d['memories'][0].update(hp=100),
            lambda d:d['memories'][0].update(source_kind='ally_report')]:
            d=deepcopy(o);edit(d)
            with self.assertRaises(ValueError):decide(d,p,policy,'movement')

    def test_remembered_non_targetable_body_cannot_drive_a_move(self):
        s=remembered();s.memories['foe2']['foe']['targetable']=False
        self.assertEqual(s.decision('foe2','movement')['kind'],'hold')

    def test_paid_report_delivers_actual_current_sight_snapshot(self):
        s=opened();r=s.send_report('pilot')
        self.assertTrue(r['committed']);self.assertEqual(r['delivered'],['foe2'])
        m=s.memories['foe2']['foe'];self.assertEqual(m['position'],[6,2,0]);self.assertEqual(m['source'],'pilot')
        self.assertEqual(m['source_kind'],'ally_report');self.assertEqual(m['observed_round'],1)
        self.assertEqual(s.budget('pilot')['actions_remaining'],1);self.assertEqual(s.budget('foe2')['actions_remaining'],2)

    def test_one_scheduled_attempt_per_sender_round_cannot_duplicate_actions_or_reports(self):
        s=opened();s.send_report('pilot');first=canonical(s.snapshot())
        self.assertIsNone(s.send_report('pilot'));self.assertEqual(canonical(s.snapshot()),first)
        s.round=2;s.send_report('pilot');self.assertEqual(s.metrics['pilot']['awareness_report_actions'],2)

    def test_blocked_or_out_of_range_report_still_pays_and_does_not_deliver(self):
        for name in ['blocked_report','report']:
            s=opened(name)
            if name=='report':s.report_plans['pilot']['range_feet']=1
            r=s.send_report('pilot');self.assertTrue(r['committed']);self.assertEqual(r['delivered'],[])
            self.assertEqual(s.budget('pilot')['actions_remaining'],1);self.assertNotIn('foe',s.memories['foe2'])

    def test_normal_smoke_cutoff_stops_report_route_after_payment(self):
        d=scene('report')
        sp(d)['world']['columns']=[dict(x=1,y=y,floor=0,wall=0,opaque=False,smoke=True,cost=1) for y in range(2,7)]
        s=Session(d);s.round=1;s.open.add('pilot');r=s.send_report('pilot')
        self.assertTrue(r['committed']);self.assertEqual(r['delivered'],[])

    def test_unconscious_or_bound_eyes_receiver_cannot_receive(self):
        for effect in ['sleep','eyes']:
            s=opened()
            if effect=='sleep':s.sleep['foe2']['severity']=2
            else:s.conditions['foe2'].add('binding',s.basis('foe2'),s.basis('foe2'),0,'eyes')
            self.assertEqual(s.send_report('pilot')['delivered'],[]);self.assertNotIn('foe',s.memories['foe2'])

    def test_sender_requires_own_open_turn_action_consciousness_mouth_and_eyes(self):
        for effect in ['closed','no_actions','sleep','mouth','eyes']:
            s=opened()
            if effect=='closed':s.open.clear()
            elif effect=='no_actions':s.budgets[(1,'pilot')]=dict(actions_remaining=0,offensive_used=False,personal_channel_used=0)
            elif effect=='sleep':s.sleep['pilot']['severity']=2
            else:s.conditions['pilot'].add('binding',s.basis('pilot'),s.basis('pilot'),0,effect)
            before=s.budget('pilot')['actions_remaining'];r=s.send_report('pilot')
            self.assertFalse(r['committed']);self.assertEqual(s.budget('pilot')['actions_remaining'],before)

    def test_report_cost_preserves_channel_and_offensive_state_and_blocks_full_attack(self):
        d=scene('report');d['policy']['investigate']=[]
        d['reports'][0].update(sender='foe2',recipients=['pilot'])
        d['tactics']['actors'][0].update(vision_range_feet=60,movement='hold',weapon='foe2_foe_attack',attack_actions=2)
        s=Session(d);s.round=1;s.open.add('foe2');s.budgets[(1,'foe2')]=dict(actions_remaining=2,offensive_used=False,personal_channel_used=7)
        s.send_report('foe2');self.assertEqual(s.budget('foe2'),dict(actions_remaining=1,offensive_used=False,personal_channel_used=7))
        self.assertEqual(s.decision('foe2','offense')['kind'],'hold')
        s.reactive['foe2']['attack_actions']=1;self.assertEqual(s.decision('foe2','offense')['kind'],'attack')

    def test_cached_or_received_knowledge_is_not_relayed_as_current_sight(self):
        s=opened();s.sample('pilot',s.observe('pilot'));self.assertIn('foe',s.memories['pilot'])
        s.reactive['pilot']['vision_range_feet']=0;r=s.send_report('pilot')
        self.assertEqual(r['sightings'],0);self.assertNotIn('foe',s.memories['foe2'])

    def test_direct_sight_wins_equal_round_report_tie_but_newer_report_updates(self):
        s=opened();local=s.observe('pilot');row=deepcopy(next(v for v in local['visible'] if v['id']=='foe'))
        row.update(position=[7,2,0],observed_round=1,source='foe2',source_kind='own_sight');s.memories['foe2']['foe']=row
        s.send_report('pilot');self.assertEqual(s.memories['foe2']['foe']['position'],[7,2,0])
        s.round=2;s.send_report('pilot');self.assertEqual(s.memories['foe2']['foe']['position'],[6,2,0])

    def test_actual_native_report_control_moves_blind_receiver_without_attacking(self):
        for index in [0,1]:
            r=run(scene('report'),2,index)
            self.assertGreater(r['metrics']['pilot']['awareness_report_actions'],0)
            self.assertGreater(r['metrics']['foe2']['awareness_memory_moves'],0)
            self.assertEqual(r['metrics']['foe2']['attempts'],0)

    def test_blind_sender_and_blocked_link_cannot_invent_destination(self):
        for name in ['blind_sender','blocked_report']:
            r=run(scene(name),2);self.assertEqual(r['metrics']['foe2']['awareness_memory_moves'],0)
            self.assertEqual(r['metrics']['foe2']['moves'],0)

    def test_disabled_awareness_reproduces_complete_frozen_tactics_result(self):
        d=scene();d['policy']['investigate']=[]
        self.assertEqual(run(d),tactics_trial(TacticsSession(d['tactics']),d['tactics'],20261208,0,3,True,lambda:True))

    def test_fresh_trials_do_not_share_memory_reports_or_schedule(self):
        s=opened();s.send_report('pilot');f=s.fresh()
        self.assertTrue(all(not rows for rows in f.memories.values()));self.assertEqual(f.report_log,[]);self.assertEqual(f.report_done,set())
        self.assertTrue(s.memories['foe2']);self.assertEqual(f.metrics['pilot']['awareness_report_actions'],0)

    def test_report_diagnostics_are_bounded_while_scheduled_actions_continue(self):
        s=opened('blind_sender')
        for clock in range(1,101):s.round=clock;s.send_report('pilot')
        self.assertEqual(len(s.report_log),96);self.assertTrue(s.reports_truncated);self.assertEqual(s.metrics['pilot']['awareness_report_actions'],100)

    def test_unknown_duplicate_cross_team_unqualified_and_self_reports_reject(self):
        edits=[lambda d:d['reports'].append(deepcopy(d['reports'][0])),lambda d:d['reports'][0].update(sender='missing'),
            lambda d:d['reports'][0].update(recipients=['pilot']),lambda d:d['reports'][0].update(recipients=['foe']),
            lambda d:d['reports'][0].update(recipients=['foe2','foe2']),lambda d:d['reports'][0].update(qualification_confirmed=False)]
        for edit in edits:
            d=scene('report');edit(d)
            with self.assertRaises(ValueError):Session(d)

    def test_unknown_nonapproach_duplicate_investigators_and_unbounded_work_reject(self):
        for names in [['pilot'],['foe2','foe2'],['missing']]:
            d=scene();d['policy']['investigate']=names
            with self.assertRaises(ValueError):Session(d)
        for change in [dict(max_work=1),dict(trials=3)]:
            p=plan();p.update(change)
            with self.assertRaises(ValueError):prepare(p)

if __name__=='__main__':unittest.main()
