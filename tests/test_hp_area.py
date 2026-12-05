from copy import deepcopy
import unittest
from combat_lab.hp_area import Session,prepare,trial
from combat_lab.hp_area_fixtures import scene,plan,wall
from combat_lab.hp_spatial import Session as SpatialSession,trial as spatial_trial


def event(s,kind,actor='pilot',**kw):
    return s.resolve(dict(kind=kind,id='t_'+str(len(s.used)),round=1,actor=actor,**kw))


def throw(s,center=(6,4,0),roll=10):
    return event(s,'grenade_throw',grenade='blast',center=list(center),roll=roll,confirmation=20,
        target_rolls=[dict(body=b,rolls=[20,20]) for b in s.entities])


def ready(**kw):
    d=scene(held=True,orders=False);d.update(kw);s=Session(d);event(s,'turn_start');return s


class AreaTests(unittest.TestCase):
    def test_draw_throw_spends_two_actions_one_stock_and_no_mana(self):
        s=Session(scene(orders=False));event(s,'turn_start');before=s.network.snapshot()
        self.assertTrue(event(s,'grenade_draw',grenade='blast')['committed'])
        r=throw(s);self.assertTrue(r['committed']);self.assertEqual(s.budget('pilot')['actions_remaining'],0)
        self.assertTrue(s.budget('pilot')['offensive_used']);self.assertEqual(s.grenades['blast']['quantity'],1)
        self.assertEqual(before,s.network.snapshot());self.assertFalse(throw(s)['committed'])

    def test_no_held_item_no_free_throw(self):
        s=Session(scene(orders=False));event(s,'turn_start');self.assertFalse(throw(s)['committed'])
        self.assertEqual(s.grenades['blast']['quantity'],2);self.assertFalse(s.budget('pilot')['offensive_used'])

    def test_shared_check_uses_printed_accuracy_and_quick_penalty(self):
        s=ready();r=throw(s,roll=10)
        self.assertTrue(r['recipients']);self.assertTrue(all(x['check']['attack_bonus']==6 for x in r['recipients']))
        self.assertEqual(r['attack_roll'],10)

    def test_same_die_compares_each_actual_agility_and_pressure(self):
        s=ready();original=s.interface
        def defenses(body,w=None):
            value=original(body,w)
            if body=='foe':value['stats']['evasive_defense']=20
            return value
        s.interface=defenses;r=throw(s,roll=10);hits={x['body']:x['check']['hit'] for x in r['recipients']}
        self.assertEqual(hits,dict(foe=False,foe2=True))
        s=ready();h=s.basis('foe');s.conditions['foe'].add('freeze',h,h,0)
        r=throw(s,roll=5);self.assertTrue(next(x for x in r['recipients'] if x['body']=='foe')['check']['hit'])

    def test_natural_twenty_confirmation_is_shared_and_miss_consumes_once(self):
        s=ready();r=throw(s,roll=20)
        self.assertTrue(all(x['check']['critical_confirmed'] for x in r['recipients']))
        self.assertEqual(s.grenades['blast']['quantity'],1)
        s=ready();r=throw(s,roll=1);self.assertTrue(r['committed']);self.assertEqual(s.grenades['blast']['quantity'],1)

    def test_shared_guard_and_sleep_damage_resolver_is_used(self):
        s=ready();s.vitals['foe2']['hp']=1
        s.sleep['foe2'].update(buildup=446,severity=2,refreshed=0,until=None)
        r=throw(s);target=next(x for x in r['recipients'] if x['body']=='foe2')
        self.assertEqual(s.vitals['foe2']['hp'],0);self.assertEqual(s.guards['foe2']['state'],'active')
        self.assertLess(s.guards['foe2']['remaining'],223);self.assertEqual(s.sleep['foe2']['severity'],0)
        self.assertEqual(target['damage_applied'],target['damage'])

    def test_cockpit_uses_actual_preblast_integrity(self):
        from combat_lab.hp_spatial_fixtures import scene as occupied
        d=scene(held=True,orders=False);d['spatial']=occupied('occupied',orders=False)
        d['grenades'][0]['body']='foe2';s=Session(d)
        preview=s.preview('blast',[2,1,0]);self.assertIn('pilot',preview['covered'])
        self.assertIn('mech',[x['body'] for x in preview['entities']])
        s.vitals['mech']['hp']=s.vitals['mech']['maximum']/2
        preview=s.preview('blast',[2,1,0]);self.assertEqual(next(x for x in preview['entities'] if x['body']=='pilot')['cover'],s.policy['improved_cover'])

    def test_empty_blast_is_still_a_paid_consumable_attack(self):
        s=ready();r=throw(s,center=(3,7,0));self.assertTrue(r['committed'])
        self.assertTrue(s.budget('pilot')['offensive_used']);self.assertEqual(s.grenades['blast']['quantity'],1)

    def test_smoke_endpoint_penalty_and_cutoff_are_geometry_not_natural_twenty(self):
        from combat_lab.hp_spatial_fixtures import column
        d=scene(held=True,orders=False);d['spatial']['world']['columns']=[column(1,5,smoke=True),column(6,4,smoke=True)]
        s=Session(d);event(s,'turn_start');r=throw(s)
        self.assertTrue(all(x['check']['attack_bonus']==2 for x in r['recipients']))
        d['spatial']['world']['columns']=[column(x,y,smoke=True) for x in range(10) for y in range(8)]
        s=Session(d);event(s,'turn_start');r=throw(s,roll=20);self.assertFalse(r['committed'])
        self.assertEqual(s.grenades['blast']['quantity'],2)

    def test_three_dimensional_area_boundary_and_no_corner_blast_leak(self):
        s=ready();g=s.grenades['blast'];cells=s.area(g,[4,4,0])
        self.assertIn((4,4,2),cells);self.assertNotIn((6,6,0),cells)
        from combat_lab.hp_spatial_fixtures import column
        d=scene(held=True,orders=False);d['spatial']['world']['columns']=[column(5,4,wall=3,opaque=True)]
        s=Session(d);self.assertFalse(s.reaches([4,4,0],{(5,5,0)}))

    def test_deduplicate_multi_voxel_target_and_independent_teams(self):
        d=scene(held=True,orders=False)
        next(b for b in d['spatial']['bodies'] if b['body']=='foe2').update(width=2,depth=2)
        s=Session(d);event(s,'turn_start');r=throw(s)
        ids=[x['body'] for x in r['recipients']];self.assertEqual(ids.count('foe2'),1)
        self.assertEqual(s.metrics['foe2']['blast_exposures'],1)
        # Friendly fire and the thrower are not filtered by enemy targeting.
        s=ready();r=throw(s,center=(2,5,0),roll=20)
        self.assertIn('pilot',[x['body'] for x in r['recipients']]);self.assertLess(s.vitals['pilot']['hp'],s.vitals['pilot']['maximum'])

    def test_anti_armor_defended_half_and_infantry_negation(self):
        s=ready();r=throw(s,roll=1);self.assertGreater(r['recipients'][0]['damage'],0)
        self.assertFalse(r['recipients'][0]['check']['hit'])
        d=scene(held=True,orders=False);d['grenades'][0].update(variant='anti_infantry',ap=0);s=Session(d);event(s,'turn_start')
        r=throw(s,roll=1);self.assertTrue(all(x['damage']==0 for x in r['recipients']))

    def test_item_output_does_not_scale_with_thrower(self):
        a=ready();b=ready()
        b.characters['pilot']['stats']['physical_accuracy']+=10000
        self.assertEqual([x['check']['attack_bonus'] for x in throw(a)['recipients']], [x['check']['attack_bonus'] for x in throw(b)['recipients']])

    def test_fixed_item_accuracy_retains_actual_drowsy_thrower_penalty(self):
        s=ready();s.sleep['pilot'].update(buildup=s.basis('pilot'),severity=1,refreshed=1,until=None)
        r=throw(s)
        self.assertTrue(r['committed'])
        self.assertEqual({x['body'] for x in r['recipients']},{'foe','foe2'})
        self.assertTrue(all(x['check']['attack_bonus']==4 for x in r['recipients']))

    def test_drowsiness_smoke_and_quick_penalties_stack_once(self):
        from combat_lab.hp_spatial_fixtures import column
        d=scene(held=True,orders=False)
        d['spatial']['world']['columns']=[column(1,5,smoke=True),column(6,4,smoke=True)]
        s=Session(d);event(s,'turn_start')
        s.sleep['pilot'].update(buildup=s.basis('pilot'),severity=1,refreshed=1,until=None)
        r=throw(s,roll=20)
        self.assertTrue(all(x['check']['attack_bonus']==0 for x in r['recipients']))
        self.assertTrue(all(x['check']['critical_confirmed'] for x in r['recipients']))

    def test_item_rating_excludes_personal_training_but_keeps_drowsy_confirmation(self):
        s=ready();s.characters['pilot']['stats']['physical_accuracy']+=10000
        s.sleep['pilot'].update(buildup=s.basis('pilot'),severity=1,refreshed=1,until=None)
        original=s.interface
        def defenses(body,w=None):
            value=original(body,w)
            if body in ('foe','foe2'):value['stats']['evasive_defense']=5
            return value
        s.interface=defenses
        r=event(s,'grenade_throw',grenade='blast',center=[6,4,0],roll=20,confirmation=10,
            target_rolls=[dict(body=b,rolls=[20,20]) for b in s.entities])
        self.assertTrue(all(x['check']['hit'] and not x['check']['critical_confirmed'] for x in r['recipients']))
        self.assertTrue(all(x['check']['attack_bonus']==4 for x in r['recipients']))

    def test_blocked_delivery_preserves_item_offense_and_held_state(self):
        from combat_lab.hp_spatial_fixtures import column
        d=scene(held=True,orders=False);d['spatial']['world']['columns']=[column(4,y,wall=3,opaque=True) for y in range(8)]
        s=Session(d);event(s,'turn_start');r=throw(s);self.assertFalse(r['committed'])
        self.assertTrue(s.grenades['blast']['held']);self.assertEqual(s.grenades['blast']['quantity'],2)
        self.assertFalse(s.budget('pilot')['offensive_used'])

    def test_solid_wall_shields_victim_and_dies_only_after_blast_snapshot(self):
        d=scene(held=True,orders=False);d['walls']=[wall([[5,y,z] for y in range(8) for z in range(3)],hp=1)]
        d['grenades'][0]['radius_cells']=3
        open_scene=deepcopy(d);open_scene['walls']=[]
        self.assertIn('foe2',[x['body'] for x in Session(open_scene).preview('blast',[4,4,0])['entities']])
        s=Session(d);event(s,'turn_start');r=throw(s,center=(4,4,0),roll=20)
        self.assertNotIn('foe2',[x['body'] for x in r['recipients']]);self.assertEqual(s.walls['stonewall']['remaining'],0)
        self.assertFalse(s.board.solid((5,4,0)))

    def test_shared_wall_pool_partial_half_full_once_and_no_tile_multiplier(self):
        for cells,expected in [([[7,4,0]],70),([[7,y,0] for y in range(1,7)],35)]:
            s=ready(walls=[wall(cells,hp=1000,armor=20)]);r=throw(s,roll=1)
            self.assertEqual(len(r['walls']),1);self.assertEqual(r['walls'][0]['damage'],expected)
            self.assertEqual(s.walls['stonewall']['remaining'],1000-expected)

    def test_zero_wall_has_no_ghost_solid_on_subsequent_queries(self):
        s=ready(walls=[wall([[7,4,0]],hp=1)]);throw(s)
        self.assertFalse(s.board.solid((7,4,0)));self.assertFalse(s.preview('blast',[6,4,0])['walls'])

    def test_bound_arm_blind_sleep_and_stun_cannot_throw(self):
        for status in ('binding','freeze','sonic'):
            s=ready();h=s.basis('pilot');s.conditions['pilot'].add(status,2*h,h,0,'arm' if status=='binding' else None)
            self.assertFalse(throw(s)['committed']);self.assertEqual(s.grenades['blast']['quantity'],2)
        s=ready();h=s.basis('pilot');s.conditions['pilot'].add('binding',h,h,0,'eyes');self.assertFalse(throw(s)['committed'])

    def test_failed_damage_transaction_rolls_back_inventory_and_walls(self):
        s=ready(walls=[wall([[7,4,0]])]);before=deepcopy(s.grenades);hp=deepcopy(s.vitals)
        def broken(*a,**k):raise ValueError('forced actual resolver failure')
        s.damage=broken
        with self.assertRaisesRegex(ValueError,'forced actual'):throw(s)
        self.assertEqual(s.grenades,before);self.assertEqual(s.vitals,hp);self.assertEqual(s.walls['stonewall']['remaining'],60)

    def test_fresh_trial_owns_inventory_wall_and_board(self):
        s=ready(walls=[wall([[7,4,0]])]);a=s.fresh();b=s.fresh()
        a.grenades['blast']['quantity']=0;a.walls['stonewall']['remaining']=0
        self.assertEqual(b.grenades['blast']['quantity'],2);self.assertTrue(b.board.solid((7,4,0)))
        self.assertIs(a.board.walls,a.walls)

    def test_orders_run_on_actual_worker_path_and_repeat(self):
        d=scene();s=Session(d);a=trial(s,d,42,0,2,True,lambda:True);b=trial(s,d,42,0,2,True,lambda:True)
        self.assertEqual(a,b);self.assertEqual(a['metrics']['pilot']['grenades_thrown'],1)
        self.assertEqual(a['state']['area']['grenades'][0]['quantity'],1)

    def test_no_area_inputs_match_frozen_spatial_damage_resources_and_budgets(self):
        d=scene(orders=False);d['grenades']=[];s=Session(d)
        a=trial(s,d,42,0,2,True,lambda:True);b=spatial_trial(SpatialSession(d['spatial']),d['spatial'],42,0,2,True,lambda:True)
        for key in ('bodies','machines','guards','resources','turns','budgets','spatial'):self.assertEqual(a['state'][key],b['state'][key],key)

    def test_invalid_ownership_overlap_floating_wall_and_work_reject(self):
        for change in (lambda d:d['grenades'][0].update(body='mech'),lambda d:d.update(walls=[wall([[1,5,0]])]),lambda d:d.update(walls=[wall([[7,4,1]])])):
            d=scene();change(d)
            with self.assertRaises(ValueError):Session(d)
        p=plan();p['max_work']=1
        with self.assertRaises(ValueError):prepare(p)


if __name__=='__main__':unittest.main()
