from copy import deepcopy
import unittest
from combat_lab.hp_spatial import Session,prepare,trial
from combat_lab.hp_spatial_fixtures import scene,plan,column,flying_scene
from combat_lab.encounters import validate_scenario,encounter


def event(s,kind,actor='pilot',**data):
    return s.resolve(dict(kind=kind,id='test_'+str(len(s.used)),actor=actor,round=1,**data))


def start(s,actor='pilot'):return event(s,'turn_start',actor)


def operate(s):
    return event(s,'operate',machine='mech',burst=False,override=False,sustained_roll=20,burst_roll=20,stability_rolls=[20,20])


def move(s,body,destination,mode='walk'):
    return event(s,'move',body=body,destination=destination,mode=mode)


def attack(s,body='pilot',target='foe',actions=2,roll=20):
    return event(s,'attack',body=body,target=target,weapon='mounted' if body=='mech' else 'pilot_attack',
        actions=actions,roll=roll,confirmation=20,stability_rolls=[20,20],access_confirmed=True,anchor=None)


class SpatialAdapterTests(unittest.TestCase):
    def test_real_orders_move_body_using_paid_propulsion(self):
        d=scene();s=Session(d);r=trial(s,d,42,0,2,True,lambda:True)
        self.assertGreater(r['metrics']['mech']['movement_feet'],0)
        self.assertGreater(r['metrics']['mech']['mp_spent'],0)
        self.assertNotEqual(r['state']['spatial']['positions']['mech'],[1,1,0])

    def test_open_stationary_spatial_mode_matches_frozen_combat_exactly(self):
        d=scene(orders=False);s=Session(d);old=validate_scenario(d['encounter'])
        for index in (0,1):
            a=trial(s,d,42,index,2,True,lambda:True);b=encounter(old,d['encounter'],42,index,2,True,lambda:True)
            self.assertEqual((a['winner'],a['reason']), (b['winner'],b['reason']))
            for key in ('bodies','machines','guards','guard_links','resources','turns','budgets'):
                self.assertEqual(a['state'][key],b['state'][key],key)
            for body,metrics in b['metrics'].items():self.assertEqual({k:a['metrics'][body][k] for k in metrics},metrics)

    def test_wall_blocks_attack_before_attack_payment_or_offense_commit(self):
        d=scene(orders=False);d['world']['columns']=[column(4,y,wall=3,opaque=True) for y in range(8)]
        s=Session(d);start(s);before=s.network.snapshot();r=attack(s)
        self.assertFalse(r['committed']);self.assertEqual(before,s.network.snapshot())
        self.assertFalse(s.budget('pilot')['offensive_used']);self.assertEqual(s.metrics['pilot']['geometry_blocks'],1)

    def test_dash_spends_shared_controller_action_and_full_attack_rejects(self):
        s=Session(scene(orders=False));start(s)
        r=move(s,'pilot',[2,5,0],'dash');self.assertTrue(r['committed'])
        self.assertEqual(s.budget('pilot')['actions_remaining'],1)
        self.assertFalse(attack(s,actions=2)['committed'])
        self.assertEqual(s.budget('pilot')['actions_remaining'],1)

    def test_one_controller_cannot_move_pilot_and_machine_twice(self):
        s=Session(scene(orders=False));start(s);self.assertTrue(move(s,'pilot',[2,5,0])['committed'])
        operate(s);self.assertFalse(move(s,'mech',[2,1,0])['committed'])
        self.assertEqual(s.positions['mech'],(1,1,0))

    def test_machine_movement_requires_actual_paid_operation(self):
        s=Session(scene(orders=False));start(s)
        self.assertFalse(move(s,'mech',[2,1,0])['committed']);before=s.network.snapshot()
        self.assertTrue(operate(s)['committed']);self.assertNotEqual(s.network.snapshot(),before)
        self.assertTrue(move(s,'mech',[2,1,0])['committed'])

    def test_paid_auto_movement_does_not_charge_operation_twice(self):
        d=scene();a=trial(Session(d),d,42,0,1,True,lambda:True)
        d['orders']=[];b=trial(Session(d),d,42,0,1,True,lambda:True)
        self.assertEqual(a['metrics']['mech']['mp_spent'],b['metrics']['mech']['mp_spent'])
        self.assertGreater(a['metrics']['mech']['movement_feet'],0)

    def test_occupied_pilot_follows_shell_and_cannot_walk_independently(self):
        s=Session(scene('occupied',orders=False));start(s);operate(s)
        self.assertFalse(move(s,'pilot',[2,1,0])['committed'])
        self.assertTrue(move(s,'mech',[2,1,0])['committed'])
        self.assertEqual(s.positions['pilot'],s.positions['mech'])

    def test_actual_flight_propulsion_and_elevation_execute(self):
        d=flying_scene();s=Session(d);self.assertTrue(s.receipts['mech']['limiter_allows'])
        r=trial(s,d,42,0,1,True,lambda:True)
        self.assertEqual(r['state']['spatial']['positions']['mech'][2],2)
        self.assertGreater(r['metrics']['mech']['mp_spent'],0)

    def test_rotary_propulsion_cannot_claim_flight_or_fake_speed(self):
        for mutate in (lambda p:p.update(travel='flight'),lambda p:p.update(character_speed_feet=100)):
            d=scene();mutate(next(p for p in d['bodies'] if p['body']=='mech'))
            with self.assertRaises(ValueError):Session(d)

    def test_freeze_and_bound_leg_halve_movement_once_under_named_policy(self):
        s=Session(scene(orders=False));h=s.basis('pilot')
        s.conditions['pilot'].add('freeze',h,h,0)
        s.conditions['pilot'].add('binding',h,h,0,'leg')
        start(s);r=s.preview_move('pilot',[5,5,0],'walk')
        self.assertFalse(r['allowed']);self.assertEqual(r['allowance_feet'],15)

    def test_incapacitated_or_stunned_controller_cannot_move(self):
        s=Session(scene(orders=False));h=s.basis('pilot');s.conditions['pilot'].add('freeze',2*h,h,0)
        start(s);self.assertFalse(move(s,'pilot',[2,5,0])['committed'])

    def test_smoke_sense_requires_actual_purchased_or_innate_permission(self):
        d=scene();d['deliveries'][0].update(smoke_sense=True,smoke_sense_permission='unknown')
        with self.assertRaisesRegex(ValueError,'Smoke Sense'):Session(d)

    def test_footprints_are_real_unique_nonoverlapping_map_occupants(self):
        for mutate in (lambda d:d['bodies'].append(deepcopy(d['bodies'][0])),lambda d:d['bodies'][0].update(position=[1,5,0]),lambda d:d['bodies'][0].update(width=4,depth=4,height=4)):
            d=scene();mutate(d)
            with self.assertRaises(ValueError):Session(d)

    def test_missing_or_forged_delivery_and_double_controller_orders_reject(self):
        d=scene();d['deliveries'].pop()
        with self.assertRaises(ValueError):Session(d)
        d=scene();d['deliveries'][0]['source']='foe_attack'
        with self.assertRaises(ValueError):Session(d)
        d=scene();d['orders'].append(dict(body='pilot',round=1,destination=[2,5,0],mode='walk'))
        with self.assertRaisesRegex(ValueError,'one movement'):Session(d)

    def test_source_template_and_fresh_trials_do_not_share_positions_or_moves(self):
        d=scene();s=Session(d);a=trial(s,d,42,0,1,True,lambda:True);b=trial(s,d,42,0,1,True,lambda:True)
        self.assertEqual(a,b);self.assertEqual(s.positions['mech'],(1,1,0));self.assertFalse(s.moved)

    def test_spatial_waves_and_unqualified_work_reject_instead_of_simplifying(self):
        p=plan();p['base']['encounter']['phases'].append(deepcopy(p['base']['encounter']['phases'][0]))
        with self.assertRaises(ValueError):prepare(p)
        p=plan();p['max_work']=1
        with self.assertRaises(ValueError):prepare(p)
        p=plan();p['base']['world'].update(width=32,height=32,levels=8);p['max_rounds']=100
        with self.assertRaisesRegex(ValueError,'geometry'):prepare(p)

    def test_real_remote_range_blocks_endpoint_without_spending_movement(self):
        d=scene(orders=False);d['world']['width']=32;s=Session(d);start(s);operate(s)
        r=move(s,'mech',[24,1,0],'double_dash')
        self.assertFalse(r['committed']);self.assertIn('remote',r['reason'])
        self.assertEqual(s.positions['mech'],(1,1,0));self.assertEqual(s.budget('pilot')['actions_remaining'],2)

    def test_enemy_interposition_blocks_actual_remote_commands(self):
        s=Session(scene(orders=False));start(s,'foe')
        r=event(s,'move','foe',body='foe',destination=[1,3,0],mode='dash')
        self.assertTrue(r['committed'])
        event(s,'turn_end','foe',tick_stability=[])
        start(s);before=s.network.snapshot();r=operate(s)
        self.assertFalse(r['committed']);self.assertIn('remote control',r['reason'])
        self.assertEqual(s.network.snapshot(),before)

    def test_smoke_changes_accuracy_without_changing_natural_twenty_or_permanent_stats(self):
        d=scene(orders=False);d['world']['columns']=[column(1,5,smoke=True),column(6,1,smoke=True)]
        s=Session(d);start(s);bonus=s.interface('pilot')['stats']['physical_accuracy'];r=attack(s,roll=20)
        self.assertTrue(r['committed']);self.assertTrue(r['critical'])
        self.assertEqual(r['check']['attack_bonus'],bonus-4)
        self.assertEqual(s.interface('pilot')['stats']['physical_accuracy'],bonus)

    def test_qualified_smoke_sense_ignores_only_actual_two_endpoints(self):
        d=scene(orders=False);d['world']['columns']=[column(1,5,smoke=True),column(6,1,smoke=True)]
        k=d['encounter']['scene']['shared']['body']['kernel'];b=k['characters'][0]['build'];source=deepcopy(d['bodies'][0]['provenance'])
        b['sp_purchases'].append(dict(id='pyro',cost=1,category='craft',provenance=source))
        b['permissions'].append(dict(id='smoke_sense',kind='spell',source='sp_purchase',source_id='pyro',effects=['utility'],provenance=source))
        profile=next(p for p in d['deliveries'] if p['body']=='pilot')
        profile.update(smoke_sense=True,smoke_sense_permission='smoke_sense')
        s=Session(d);start(s);r=attack(s)
        self.assertEqual(r['geometry']['smoke_tiles'],0)
        self.assertEqual(r['check']['attack_bonus'],s.interface('pilot')['stats']['physical_accuracy'])
        self.assertEqual(s.characters['pilot']['receipt']['spent_sp'],1)

    def test_source_map_and_fresh_positions_are_immutable_snapshots(self):
        d=scene();s=Session(d);d['world']['width']=1;d['bodies'][0]['position']=[9,7,0]
        self.assertEqual(s.board.world['width'],10);self.assertEqual(s.positions['mech'],(1,1,0))
        clone=s.fresh();clone.positions['mech']=(2,1,0);clone.board.steps=100
        self.assertEqual(s.positions['mech'],(1,1,0));self.assertNotEqual(s.board.steps,100)

    def test_airborne_holds_pay_real_propulsion_each_body_turn(self):
        d=flying_scene()
        for st in d['encounter']['strategies']:
            actor=st['actor'];body=st['body'];st.clear();st.update(kind='hold',actor=actor,body=body)
        s=Session(d);expected=24.375  # Two real propulsion payments; held weapon MP is not charged.
        r=trial(s,d,42,0,2,True,lambda:True)
        self.assertEqual(r['state']['spatial']['positions']['mech'][2],2)
        self.assertEqual(r['metrics']['mech']['mp_spent'],expected)
        self.assertEqual(r['metrics']['mech']['moves'],1)
        pool=next(p for p in r['state']['resources'] if p['id']=='mech_codex')
        self.assertEqual(pool['total'],65.625)

    def test_airborne_failure_is_unsupported_instead_of_free_hovering(self):
        s=Session(flying_scene());s.positions['mech']=(3,1,2)
        with self.assertRaisesRegex(ValueError,'falling/collision'):
            s.damage('mech',10*s.vitals['mech']['maximum'],False,[20,20],structural=True)

    def test_bound_eyes_do_not_satisfy_a_required_visual_delivery(self):
        s=Session(scene(orders=False));h=s.basis('pilot');s.conditions['pilot'].add('binding',h,h,0,'eyes')
        start(s);before=s.network.snapshot();r=attack(s)
        self.assertFalse(r['committed']);self.assertIn('visual access',r['reason']);self.assertEqual(s.network.snapshot(),before)

    def test_arbitrary_nonvisual_ranged_attack_profile_rejects(self):
        d=scene();d['deliveries'][0]['requires_sight']=False
        with self.assertRaisesRegex(ValueError,'nonvisual'):Session(d)


if __name__=='__main__':unittest.main()
