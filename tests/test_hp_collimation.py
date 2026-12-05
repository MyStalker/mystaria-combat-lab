from copy import deepcopy
from math import floor
import unittest
from combat_lab.hp_collimation import Session,prepare,trial,segment_cells,contact,F
from combat_lab.hp_collimation_fixtures import scene,plan
from combat_lab.hp_interception_fixtures import sonic_scene
from combat_lab.hp_interception import Session as OldSession,trial as old_trial
from combat_lab.hp_geometry import ray_cells
from combat_lab.hp_spatial_fixtures import column
from tests.test_hp_interception import event,cast,mana,status_amount,boundary_roll
from tests.test_hp_projection import attack


def spatial(d):return d['interception']['projection']['barrier']['launcher']['area']['spatial']
def kernel(d):return spatial(d)['encounter']['scene']['shared']['body']['kernel']
def position(d,body,p):next(b for b in spatial(d)['bodies'] if b['body']==body)['position']=p
def activate(s,placement='screen',mode=None):return event(s,'wall_activate',barrier='ward',placement=placement,mode=mode or s.barriers['ward']['mode'])
def ready(d=None,mode=None):
    s=Session(d or scene(orders=False));event(s,'turn_start');activate(s,mode=mode);event(s,'turn_end');event(s,'turn_start','foe');return s


class CollimationTests(unittest.TestCase):
    def test_rational_closed_supercover_matches_native_integer_rays(self):
        for a,b in (((0,0,0),(7,3,1)),((7,5,0),(3,5,0)),((0,0,0),(3,3,3)),((4,3,2),(0,0,0))):
            self.assertEqual(set(segment_cells(a,b)),set(ray_cells(a,b)))

    def test_half_face_and_parallel_boundary_include_both_closed_sides(self):
        self.assertEqual(set(segment_cells((0,0,0),(F('1.5'),0,0))),{(0,0,0),(1,0,0),(2,0,0)})
        self.assertEqual(set(segment_cells((F('.5'),0,0),(F('.5'),2,0))),{(x,y,0) for x in (0,1) for y in (0,1,2)})

    def test_incoming_outgoing_same_side_and_around_edge(self):
        p=scene()['placements'][0]
        self.assertTrue(contact(p,(7,5,0),(3,5,0))['crossing'])
        for a,b in (((3,5,0),(7,5,0)),((3,5,0),(2,5,0)),((7,6,0),(3,6,0)),((7,5,1),(3,5,1))):
            self.assertFalse(contact(p,a,b)['crossing'])

    def test_exact_closed_edge_and_rotated_planes(self):
        p=scene()['placements'][0]
        self.assertTrue(contact(p,(7,5,0),(2,6,0))['crossing'])
        self.assertFalse(contact(p,(7,6,0),(2,6,0))['crossing'])
        p.update(axis=2,boundary=1,low=[3,4],span=[2,2],protected_sign=1)
        self.assertTrue(contact(p,(3,5,0),(3,5,2))['crossing'])
        self.assertFalse(contact(p,(3,5,2),(3,5,0))['crossing'])

    def test_actual_collimator_burden_is_paid_and_personal_target_is_absent(self):
        s=Session(scene(orders=False));event(s,'turn_start');r=activate(s)
        self.assertTrue(r['committed']);self.assertEqual(mana(s),6.75);self.assertEqual(r['budget_after']['actions_remaining'],1)
        self.assertIsNone(s.barrier_states['ward']['target']);self.assertEqual(s.preview_wall('ward')['collimator'],'wall_collimator')
        self.assertFalse(s.preview_wall('ward')['solid']);self.assertIsNone(s.preview_wall('ward')['shield_hp'])

    def test_incoming_physical_damage_loses_br_before_armor_and_critical(self):
        s=ready(scene(orders=False,status=False));s.characters['foe2']['stats']['armor']=20;r=attack(s,confirmation=20)
        self.assertTrue(r['barrier_interception']['paid']);self.assertTrue(r['collimated_wall']['crossing']);self.assertEqual(mana(s),6)
        receipt=r['barrier_interception'];self.assertEqual(r['damage_applied'],2*floor(max(0,receipt['raw_before']-50-max(0,20-s.weapons['foe_attack']['ap']))))
        self.assertIsNone(s.barrier_states['ward']['target']);self.assertEqual(s.metrics['pilot']['collimated_contacts'],1)

    def test_hybrid_status_and_damage_share_one_real_wall_payment(self):
        s=ready();r=cast(s)
        self.assertTrue(r['barrier_interception']['paid']);self.assertEqual(mana(s),6);self.assertEqual(status_amount(s,'burning'),30)
        self.assertEqual(s.metrics['pilot']['barrier_intercepts'],1);self.assertEqual(s.metrics['pilot']['collimated_contacts'],1)
        self.assertIsNone(s.barrier_states['ward']['target'])

    def test_critical_buildup_retains_native_multiplier_before_test_br(self):
        s=ready();r=cast(s,confirmation=20)
        self.assertTrue(r['critical']);self.assertEqual(status_amount(s,'burning'),110);self.assertEqual(mana(s),6)
        self.assertEqual(s.metrics['pilot']['collimated_contacts'],1)

    def test_outward_fire_passes_without_interception_or_personal_protection(self):
        d=scene(orders=False);position(d,'foe',[3,5,0]);position(d,'foe2',[7,5,0]);s=ready(d);r=cast(s)
        self.assertTrue(r['hit']);self.assertFalse(r['collimated_wall']['crossing']);self.assertIsNone(r['barrier_interception']);self.assertEqual(mana(s),6.75)
        self.assertEqual(status_amount(s,'burning'),80)

    def test_same_side_and_around_wall_attacks_do_not_spend_field_fuel(self):
        for foe,target in (([4,5,0],[3,5,0]),([7,7,0],[3,7,0])):
            d=scene(orders=False);position(d,'foe',foe);position(d,'foe2',target);s=ready(d);r=cast(s)
            self.assertIsNone(r['barrier_interception']);self.assertFalse(r['collimated_wall']['crossing']);self.assertEqual(mana(s),6.75)

    def test_wrong_type_and_natural_miss_pay_no_contact_cost(self):
        for mode,roll in (('kinetic',20),('energy',1)):
            s=ready(mode=mode);r=cast(s,roll=roll);self.assertIsNone(r['barrier_interception']);self.assertEqual(mana(s),6.75)

    def test_programmable_cover_can_cause_miss_before_wall_payment(self):
        s=ready(scene(orders=False,cover=True));roll=boundary_roll(s);r=cast(s,roll=roll)
        self.assertFalse(r['hit']);self.assertEqual(r['cover']['bonus'],2);self.assertEqual(mana(s),6.75);self.assertIsNone(r['barrier_interception'])

    def test_native_pure_freeze_and_real_binding_keep_their_packet_semantics(self):
        for source in ('freeze','binding'):
            s=ready(scene(orders=False,source=source,delivery='pure'));before=s.vitals['foe2']['hp'];r=cast(s,source)
            self.assertTrue(r['barrier_interception']['paid']);self.assertEqual(status_amount(s,source),70);self.assertEqual(s.vitals['foe2']['hp'],before)
            if source=='binding':self.assertEqual(r['frayed_spent'],1)

    def test_fully_blocked_binding_does_not_leave_a_phantom_window(self):
        d=scene(orders=False,source='binding',delivery='pure');b=next(c['build'] for c in kernel(d)['characters'] if c['build']['id']=='foe')
        next(p for p in b['profiles'] if p['id']=='binding_power')['inherent_damage']=20
        s=ready(d);r=cast(s,'binding');self.assertEqual(r['affected'],[]);self.assertNotIn('binding',s.conditions['foe2'].entries);self.assertEqual(mana(s),6)

    def test_hybrid_physical_ice_matches_components_independently(self):
        for mode,damage,buildup in (('kinetic',10,40),('energy',60,0)):
            d=scene(orders=False,source='freeze');next(x for x in spatial(d)['encounter']['scene']['shared']['sources'] if x['id']=='freeze')['damage_type']='physical'
            s=ready(d,mode=mode);s.characters['foe2']['stats']['armor']=20;hp=s.vitals['foe2']['hp'];cast(s,'freeze')
            self.assertEqual(hp-s.vitals['foe2']['hp'],damage);self.assertEqual(status_amount(s,'freeze'),buildup);self.assertEqual(mana(s),6)

    def test_actual_mounted_sonic_fuel_and_physical_typing_are_preserved(self):
        d=scene(orders=False,inner=sonic_scene());position(d,'mech',[7,5,0]);position(d,'foe',[7,7,0])
        next(w for w in kernel(d)['weapons'] if w['id']=='mounted')['damage_type']='energy';s=Session(d)
        event(s,'turn_start');activate(s);event(s,'operate',machine='mech',burst=False,override=False,sustained_roll=20,burst_roll=20,stability_rolls=[20,20])
        r=cast(s,'sonic',actor='pilot',actions=1);self.assertTrue(r['committed']);self.assertTrue(r['barrier_interception']['damage_eligible']);self.assertGreater(s.metrics['mech']['mp_spent'],0)
        self.assertEqual(status_amount(s,'sonic'),0);self.assertEqual(mana(s),6)

    def test_insufficient_interception_fuel_passes_complete_packet_without_partial_debit(self):
        s=ready();s.network.amounts['barrier_power']['white']=F('.5');r=cast(s)
        self.assertFalse(r['barrier_interception']['paid']);self.assertEqual(status_amount(s,'burning'),80);self.assertEqual(mana(s),.5);self.assertEqual(s.metrics['pilot']['collimated_contacts'],0)

    def test_source_payment_failure_rolls_back_candidate_wall_spending(self):
        s=ready();s.network.amounts['foe_mana']['red']=F(0);old=s.network.snapshot();states=deepcopy(s.barrier_states);r=cast(s)
        self.assertFalse(r['committed']);self.assertEqual(s.network.snapshot(),old);self.assertEqual(s.barrier_states,states)

    def test_damage_failure_is_atomic_and_clears_transient_target(self):
        s=ready();old=s.network.snapshot();vitals=deepcopy(s.vitals);metrics=deepcopy(s.metrics)
        def broken(*a,**kw):raise ValueError('forced wall damage failure')
        s.damage=broken
        with self.assertRaisesRegex(ValueError,'forced wall'):cast(s)
        self.assertEqual(s.network.snapshot(),old);self.assertEqual(s.vitals,vitals);self.assertEqual(s.metrics,metrics);self.assertIsNone(s.barrier_states['ward']['target'])

    def test_status_failure_rolls_back_already_applied_hybrid_damage(self):
        s=ready();old=s.network.snapshot();vitals=deepcopy(s.vitals)
        def broken(*a,**kw):raise ValueError('forced wall status failure')
        s.conditions['foe2'].add=broken
        with self.assertRaisesRegex(ValueError,'forced wall status'):cast(s)
        self.assertEqual(s.network.snapshot(),old);self.assertEqual(s.vitals,vitals);self.assertIsNone(s.barrier_states['ward']['target'])

    def test_one_wall_upkeep_covers_multiple_bodies_without_per_ally_draw(self):
        s=Session(scene(orders=False));event(s,'turn_start');activate(s);self.assertEqual(s.metrics['pilot']['barrier_upkeeps'],1)
        event(s,'turn_end');event(s,'turn_start','foe2');event(s,'turn_end','foe2');event(s,'turn_start',rnd=2)
        self.assertEqual(s.metrics['pilot']['barrier_upkeeps'],2);self.assertEqual(mana(s),6)

    def test_automatic_nested_wall_controls_rebind_status_receivers(self):
        s=Session(scene());r=event(s,'turn_start');self.assertTrue(r['wall_controls'][0]['result']['committed']);event(s,'turn_end');event(s,'turn_start','foe');cast(s)
        self.assertEqual(status_amount(s,'burning'),30);self.assertIs(s.conditions['foe2'].session,s)

    def test_moving_owner_leaves_the_face_fixed_in_world(self):
        s=Session(scene(orders=False));event(s,'turn_start');activate(s);p=deepcopy(s.placements['screen'])
        r=event(s,'move',body='pilot',destination=[1,2,0],mode='walk');self.assertTrue(r['committed']);self.assertTrue(s.barrier_states['ward']['active']);self.assertEqual(s.placements['screen'],p)

    def test_creatures_can_walk_through_the_nonstructural_face(self):
        s=Session(scene(orders=False));event(s,'turn_start');activate(s);event(s,'turn_end');event(s,'turn_start','foe2')
        r=event(s,'move','foe2',body='foe2',destination=[6,5,0],mode='walk')
        self.assertTrue(r['committed']);self.assertTrue(s.barrier_states['ward']['active']);self.assertEqual(s.positions['foe2'],(6,5,0))

    def test_intermediate_path_light_break_ends_wall_even_with_clear_endpoints(self):
        d=scene(orders=False);spatial(d)['world']['columns'].append(column(4,3,wall=1,opaque=True));s=Session(d)
        event(s,'turn_start');self.assertTrue(activate(s)['committed']);r=event(s,'move',body='pilot',destination=[6,2,0],mode='walk')
        self.assertTrue(r['committed']);self.assertFalse(s.barrier_states['ward']['active']);self.assertTrue(s.wall_projection(s.barrier('ward'),'screen')['allowed'])
        s.refresh_links();self.assertFalse(s.barrier_states['ward']['active']);self.assertGreater(s.metrics['pilot']['projection_link_ends'],0)

    def test_45ft_collimated_range_exceeds_normal_range_and_rejects_beyond(self):
        d=scene(orders=False);spatial(d)['world']['width']=16;position(d,'pilot',[0,5,0]);position(d,'foe2',[3,7,0]);position(d,'foe',[7,7,0]);d['placements'][0]['boundary']=9
        s=Session(d);self.assertTrue(s.wall_projection(s.barrier('ward'),'screen')['allowed'])
        d['placements'][0]['boundary']=10;s=Session(d);self.assertFalse(s.wall_projection(s.barrier('ward'),'screen')['allowed'])
        event(s,'turn_start');self.assertFalse(activate(s)['committed']);self.assertEqual(mana(s),7.5)

    def test_opaque_light_break_ends_wall_without_upkeep_or_reattachment(self):
        s=Session(scene(orders=False));event(s,'turn_start');activate(s);before=mana(s)
        s.board.columns[(3,3)]=column(3,3,wall=1,opaque=True);self.assertTrue(s.refresh_links());self.assertFalse(s.barrier_states['ward']['active']);self.assertEqual(mana(s),before)
        s.board.columns.pop((3,3));s.refresh_links();self.assertFalse(s.barrier_states['ward']['active'])

    def test_transparent_solid_transmits_projection_light(self):
        d=scene(orders=False);spatial(d)['world']['columns'].append(column(3,3,wall=1,opaque=False));s=Session(d)
        self.assertTrue(s.wall_projection(s.barrier('ward'),'screen')['allowed'])

    def test_all_face_tiles_need_light_not_only_the_first_tile(self):
        d=scene(orders=False);d['placements'][0]['span']=[3,1];position(d,'foe2',[2,7,0]);s=Session(d)
        first=set(segment_cells(s.positions['pilot'],s.face_points['screen'][0]));second=set(segment_cells(s.positions['pilot'],s.face_points['screen'][-1]))
        c=next(c for c in second-first-s.face_cells['screen'] if c!=s.positions['pilot']);s.board.columns[c[:2]]=column(*c[:2],wall=1,opaque=True)
        self.assertFalse(s.wall_projection(s.barrier('ward'),'screen')['allowed'])

    def test_intervening_body_blocks_link_but_face_touching_body_can_pass(self):
        d=scene(orders=False);position(d,'foe2',[3,3,0]);s=Session(d);self.assertFalse(s.wall_projection(s.barrier('ward'),'screen')['allowed'])
        position(d,'foe2',[4,5,0]);s=Session(d);self.assertTrue(s.wall_projection(s.barrier('ward'),'screen')['allowed'])

    def test_active_reorientation_requires_deactivation_and_new_activation(self):
        d=scene(orders=False);other=deepcopy(d['placements'][0]);other.update(id='reverse',protected_sign=1);d['placements'].append(other);s=Session(d)
        event(s,'turn_start');activate(s);before=mana(s);self.assertFalse(activate(s,'reverse')['committed']);self.assertEqual(mana(s),before)
        event(s,'wall_deactivate',barrier='ward');self.assertFalse(activate(s,'reverse')['committed'])
        event(s,'turn_end');event(s,'turn_start',rnd=2);self.assertTrue(activate(s,'reverse')['committed']);self.assertEqual(s.barrier_states['ward']['placement'],'reverse')

    def test_start_turn_free_mode_and_later_paid_mode_share_actual_budget(self):
        s=Session(scene(orders=False));event(s,'turn_start');activate(s);event(s,'turn_end');event(s,'turn_start',rnd=2)
        r=event(s,'wall_mode',barrier='ward',mode='kinetic',free=True);self.assertTrue(r['committed']);self.assertEqual(r['budget_after']['actions_remaining'],2)
        self.assertFalse(event(s,'wall_mode',barrier='ward',mode='energy',free=True)['committed'])
        self.assertTrue(event(s,'wall_mode',barrier='ward',mode='energy',free=False)['committed']);self.assertEqual(s.budget('pilot')['actions_remaining'],1)

    def test_upkeep_failure_and_owner_defeat_end_wall(self):
        s=Session(scene(orders=False));event(s,'turn_start');activate(s);event(s,'turn_end');s.network.amounts['barrier_power']['white']=F('.5');event(s,'turn_start',rnd=2)
        self.assertFalse(s.barrier_states['ward']['active']);self.assertEqual(mana(s),.5)
        s=ready();s.vitals['pilot']['hp']=F(0);s.refresh_links();self.assertFalse(s.barrier_states['ward']['active'])

    def test_passive_collimator_requires_actual_owned_equipped_weight_and_rating(self):
        mutations=[lambda d:next(c for c in kernel(d)['engineering']['components'] if c['id']=='wall_collimator').update(classification='weapon_body'),
            lambda d:next(c for c in kernel(d)['engineering']['components'] if c['id']=='wall_collimator').update(finished_weight=0),
            lambda d:next(c for c in kernel(d)['engineering']['components'] if c['id']=='wall_collimator')['ratings'][0].update(value=2),
            lambda d:next(a for a in kernel(d)['engineering']['assemblies'] if a['id']=='collimator_attachment').update(owner='foe'),
            lambda d:next(e for b in kernel(d)['characters'] if b['build']['id']=='pilot' for e in b['build']['equipment'] if e['id']=='barrier_equipment').update(burden=0)]
        for mutate in mutations:
            d=scene();mutate(d)
            with self.assertRaises(ValueError):Session(d)

    def test_placement_dimensions_bounds_solids_and_duplicates_reject(self):
        for mutate in (lambda d:d['placements'][0].update(span=[16,16]),lambda d:d['placements'][0].update(boundary=31),
            lambda d:d['placements'].append(deepcopy(d['placements'][0])),lambda d:spatial(d)['world']['columns'].append(column(4,5,wall=1,opaque=True))):
            d=scene();mutate(d)
            with self.assertRaises(ValueError):Session(d)

    def test_personal_anchors_and_scripted_area_packets_reject_before_queue(self):
        d=scene();d['interception']['projection']['orders']=[dict(body='pilot',round=1,actions=[dict(kind='activate',barrier='ward',target='foe2',willing_confirmed=True,mode='energy')])]
        with self.assertRaisesRegex(ValueError,'wall controls'):Session(d)
        s=Session(scene(orders=False))
        for kind in ('projection_activate','grenade_throw','launcher_fire'):
            with self.assertRaisesRegex(ValueError,'direct packets only'):event(s,kind)

    def test_ongoing_burning_is_not_reintercepted(self):
        s=ready();cast(s);before=mana(s);s.conditions['foe2'].add('burning',300,s.basis('foe2'),1)
        event(s,'turn_end','foe');event(s,'turn_start','foe2');event(s,'turn_end','foe2');self.assertEqual(mana(s),before)

    def test_inactive_wall_is_exactly_the_native_interception_combat(self):
        d=scene(orders=False);s=Session(d);inner=d['interception'];old=OldSession(inner);p=plan();a=trial(s,d,p['seed'],0,1,True,lambda:True);b=old_trial(old,inner,p['seed'],0,1,True,lambda:True)
        for key in ('bodies','machines','guards','resources','turns','budgets','conditions','spatial','area','launchers'):
            self.assertEqual(a['state'][key],b['state'][key],key)
        for body,m in b['metrics'].items():
            for key,value in m.items():self.assertEqual(a['metrics'][body][key],value)

    def test_fresh_trials_have_no_active_face_or_stale_receiver(self):
        s=ready();fresh=s.fresh();self.assertFalse(fresh.barrier_states['ward']['active']);self.assertIsNone(fresh.barrier_states['ward']['placement'])
        self.assertIs(fresh.conditions['foe2'].session,fresh);self.assertEqual(mana(fresh),7.5)

    def test_combined_work_limits_and_odd_or_duplicate_studies_reject(self):
        p=plan();self.assertGreater(prepare(p)[1],0)
        for mutate in (lambda p:p.update(trials=3),lambda p:p.update(max_work=1),lambda p:p['cases'][1].update(label='wall'),
            lambda p:p.update(max_rounds=100)):
            p=plan();mutate(p)
            with self.assertRaises(ValueError):prepare(p)


if __name__=='__main__':unittest.main()
