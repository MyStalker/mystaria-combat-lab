from copy import deepcopy
from math import floor
import unittest
from combat_lab.hp_hostile import Session,prepare,trial
from combat_lab.hp_hostile_fixtures import scene,plan
from combat_lab.hp_interception import Session as OldSession,trial as old_trial
from combat_lab.hp_spatial import F
from combat_lab.hp_spatial_fixtures import column
from combat_lab.hp_collimation_fixtures import scene as wall_scene
from tests.test_hp_interception import event,cast,mana,status_amount,boundary_roll
from tests.test_hp_projection import attack,second_projector


def spatial(d):return d['interception']['projection']['barrier']['launcher']['area']['spatial']
def kernel(d):return spatial(d)['encounter']['scene']['shared']['body']['kernel']
def position(d,body,p):next(b for b in spatial(d)['bodies'] if b['body']==body)['position']=p
def anchor(s,rolls=(1,20),mode=None,target='foe'):
    return event(s,'anchor_hostile',barrier='ward',target=target,mode=mode or s.barriers['ward']['mode'],reflex_rolls=list(rolls))
def willing(s,target='foe2',mode='energy'):
    return event(s,'anchor_activate',barrier='ward',target=target,willing_confirmed=True,mode=mode)
def ready(d=None,mode=None):
    s=Session(d or scene(orders=False));event(s,'turn_start');anchor(s,mode=mode);event(s,'turn_end');event(s,'turn_start','foe');return s


class HostileTests(unittest.TestCase):
    def test_actual_lowest_reflex_roll_and_quick_attack_dc(self):
        s=Session(scene(orders=False));p=s.hostile_check('ward','foe',[20,1])
        self.assertEqual(p['selected_roll'],1);self.assertEqual(p['dc'],10+s.interface('pilot')['stats']['magical_accuracy']-2)
        self.assertEqual(p['reflex_modifier'],s.interface('foe')['stats']['reflex']);self.assertFalse(p['saved'])

    def test_reflex_uses_native_modifier_not_poise_evasion_or_cover(self):
        s=Session(scene(orders=False));s.characters['foe']['stats'].update(evasive_defense=200,poise=300,reflex=2)
        p=s.hostile_check('ward','foe',[10,20]);self.assertEqual(p['save_total'],12);self.assertFalse(p['saved'])

    def test_save_ties_succeed_and_raw_extremes_have_no_automatic_override(self):
        s=Session(scene(orders=False));dc=s.hostile_check('ward','foe',[1,1])['dc'];s.characters['foe']['stats']['reflex']=dc-10
        self.assertTrue(s.hostile_check('ward','foe',[10,20])['saved'])
        s.characters['foe']['stats']['reflex']=100;self.assertTrue(s.hostile_check('ward','foe',[1,1])['saved'])
        s.characters['foe']['stats']['reflex']=-100;self.assertFalse(s.hostile_check('ward','foe',[20,20])['saved'])

    def test_declared_actual_attack_basis_ignores_unrelated_profile_bonus(self):
        for basis in ('physical_accuracy','magical_accuracy'):
            d=scene(orders=False);d['operators'][0]['attack_basis']=basis;s=Session(d)
            s.characters['pilot']['profiles'][0]['accuracy_bonus']=100
            self.assertEqual(s.hostile_check('ward','foe',[1,1])['dc'],10+s.interface('pilot')['stats'][basis]-2)
            self.assertEqual(s.preview_field('ward')['br'],50)

    def test_smoke_penalty_enters_modified_attack_dc_once(self):
        d=scene(orders=False);spatial(d)['world']['columns'].append(column(3,3,smoke=True));s=Session(d);p=s.hostile_check('ward','foe',[1,1])
        self.assertEqual(p['projection']['smoke_tiles'],1);self.assertEqual(p['dc'],10+s.interface('pilot')['stats']['magical_accuracy']-4)

    def test_actual_status_pressure_affects_reflex(self):
        s=Session(scene(orders=False));before=s.hostile_check('ward','foe',[1,1])['reflex_modifier']
        s.conditions['foe'].add('freeze',s.basis('foe'),s.basis('foe'),1)
        self.assertEqual(s.hostile_check('ward','foe',[1,1])['reflex_modifier'],before-4)

    def test_successful_anchor_spends_one_action_attack_and_first_upkeep(self):
        s=Session(scene(orders=False));event(s,'turn_start');r=anchor(s)
        self.assertTrue(r['committed']);self.assertTrue(r['anchored']);self.assertEqual(mana(s),6.75)
        self.assertEqual(r['budget_after']['actions_remaining'],1);self.assertTrue(r['budget_after']['offensive_used'])
        self.assertEqual(s.barrier_states['ward']['bound_target'],'foe');self.assertEqual(s.metrics['pilot']['barrier_upkeeps'],1)
        self.assertEqual(r['transaction']['mp'],.75);self.assertEqual(s.metrics['pilot']['hostile_anchors'],1)

    def test_resisted_anchor_spends_offense_without_debit_refund_or_hex(self):
        s=Session(scene(orders=False));event(s,'turn_start');before=s.network.snapshot();r=anchor(s,(20,20))
        self.assertTrue(r['committed']);self.assertFalse(r['anchored']);self.assertIsNone(r['transaction']);self.assertEqual(s.network.snapshot(),before)
        self.assertTrue(s.budget('pilot')['offensive_used']);self.assertEqual(s.budget('pilot')['actions_remaining'],1)
        self.assertFalse(s.barrier_states['ward']['active']);self.assertEqual(s.metrics['pilot']['hostile_resists'],1)
        again=anchor(s);self.assertFalse(again['committed']);self.assertIn('one offensive',again['reason']);self.assertEqual(s.network.snapshot(),before)

    def test_first_upkeep_must_be_fully_available_even_for_resisted_attempt(self):
        s=Session(scene(orders=False));event(s,'turn_start');s.network.amounts['barrier_power']['white']=F('.5');before=s.network.snapshot();budget=deepcopy(s.budget('pilot'));r=anchor(s,(20,20))
        self.assertFalse(r['committed']);self.assertEqual(s.budget('pilot'),budget);self.assertEqual(s.network.snapshot(),before);self.assertEqual(s.metrics['pilot']['hostile_attempts'],0)

    def test_unavailable_discharge_rejects_attempt_without_partial_debit(self):
        d=scene(orders=False);k=kernel(d);next(p for p in k['engineering']['pools'] if p['id']=='barrier_power')['discharge']=.5
        next(r for c in k['engineering']['components'] if c['id']=='barrier_power' for r in c['ratings'] if r['name']=='discharge')['value']=.5
        s=Session(d);event(s,'turn_start');r=anchor(s);self.assertFalse(r['committed']);self.assertEqual(mana(s),7.5);self.assertFalse(s.budget('pilot')['offensive_used'])

    def test_willing_activation_retains_nonoffensive_action_budget(self):
        s=Session(scene(orders=False));event(s,'turn_start');r=willing(s)
        self.assertTrue(r['committed']);self.assertFalse(s.budget('pilot')['offensive_used']);self.assertEqual(s.budget('pilot')['actions_remaining'],1)
        self.assertEqual(s.barrier_states['ward']['anchor_kind'],'willing');self.assertEqual(mana(s),6.75)

    def test_friendly_and_hostile_target_paths_cannot_bypass_consent_or_save(self):
        s=Session(scene(orders=False));event(s,'turn_start')
        with self.assertRaisesRegex(ValueError,'opposing independent'):anchor(s,target='foe2')
        with self.assertRaisesRegex(ValueError,'actual hostile contest'):willing(s,target='foe')
        self.assertEqual(mana(s),7.5)

    def test_hostile_machine_and_occupied_pilot_targets_reject(self):
        d=scene(orders=False);next(e for e in kernel(d)['engineering']['entities'] if e['id']=='mech')['team']='red';s=Session(d)
        with self.assertRaisesRegex(ValueError,'biological'):s.anchor_target(s.barrier('ward'),'mech',True)
        s.machine_states['mech']['occupant']='foe'
        with self.assertRaisesRegex(ValueError,'occupied'):s.anchor_target(s.barrier('ward'),'foe',True)

    def test_actual_open_owner_turn_and_owned_device_are_required(self):
        s=Session(scene(orders=False))
        with self.assertRaisesRegex(ValueError,'actual open'):anchor(s)
        event(s,'turn_start','foe')
        with self.assertRaises(ValueError):event(s,'anchor_hostile','foe',barrier='ward',target='pilot',mode='energy',reflex_rolls=[1,1])

    def test_bound_arm_blind_selection_and_incapacitated_operator_reject(self):
        for part in ('arm','eyes'):
            s=Session(scene(orders=False));event(s,'turn_start');s.conditions['pilot'].add('binding',s.basis('pilot'),s.basis('pilot'),1,part)
            r=anchor(s);self.assertFalse(r['committed']);self.assertEqual(mana(s),7.5)
        s=Session(scene(orders=False));event(s,'turn_start');s.sleep['pilot']['severity']=2
        self.assertFalse(anchor(s)['committed'])

    def test_outgoing_hybrid_keeps_native_source_fuel_and_one_field_charge(self):
        s=ready();before=s.network.amounts['foe_mana']['red'];hp=s.vitals['foe2']['hp'];r=cast(s)
        self.assertEqual(r['anchor_crossing']['direction'],'outgoing');self.assertTrue(r['barrier_interception']['paid']);self.assertEqual(mana(s),6)
        self.assertEqual(status_amount(s,'burning'),30);self.assertEqual(hp-s.vitals['foe2']['hp'],floor(30-s.characters['foe2']['stats']['energy_resistance']))
        self.assertEqual(before-s.network.amounts['foe_mana']['red'],1);self.assertEqual(s.metrics['pilot']['hostile_outgoing_intercepts'],1)
        self.assertEqual(s.barrier_states['ward']['target'],'foe')

    def test_outgoing_receiver_distance_does_not_replace_actual_anchor_link(self):
        d=scene(orders=False);spatial(d)['world']['width']=16;position(d,'foe2',[12,5,0]);s=ready(d);r=cast(s)
        self.assertTrue(r['committed']);self.assertTrue(r['barrier_interception']['paid']);self.assertTrue(s.barrier_states['ward']['active'])
        self.assertEqual(s.barrier_states['ward']['bound_target'],'foe');self.assertEqual(status_amount(s,'burning'),30)

    def test_outgoing_physical_critical_loses_br_before_armor_and_multiplier(self):
        s=ready(scene(orders=False,status=False));s.characters['foe2']['stats']['armor']=20;r=attack(s,confirmation=20)
        receipt=r['barrier_interception'];self.assertTrue(receipt['paid']);self.assertEqual(r['anchor_crossing']['direction'],'outgoing')
        expected=2*floor(max(0,receipt['raw_before']-50-max(0,20-s.weapons['foe_attack']['ap'])))
        self.assertEqual(r['damage_applied'],expected);self.assertEqual(mana(s),6)

    def test_outgoing_critical_buildup_uses_existing_declared_order(self):
        s=ready();r=cast(s,confirmation=20);self.assertTrue(r['critical']);self.assertEqual(status_amount(s,'burning'),110);self.assertEqual(mana(s),6)

    def test_physical_ice_and_freeze_outgoing_components_match_independently(self):
        for mode,damage,buildup in (('kinetic',10,40),('energy',60,0)):
            d=scene(orders=False,source='freeze');next(x for x in spatial(d)['encounter']['scene']['shared']['sources'] if x['id']=='freeze')['damage_type']='physical'
            s=ready(d,mode=mode);s.characters['foe2']['stats']['armor']=20;hp=s.vitals['foe2']['hp'];cast(s,'freeze')
            self.assertEqual(hp-s.vitals['foe2']['hp'],damage);self.assertEqual(status_amount(s,'freeze'),buildup);self.assertEqual(mana(s),6)

    def test_real_frayed_binding_outgoing_and_zero_window(self):
        for power,buildup in ((80,70),(20,0)):
            d=scene(orders=False,source='binding',delivery='pure');b=next(c['build'] for c in kernel(d)['characters'] if c['build']['id']=='foe')
            next(p for p in b['profiles'] if p['id']=='binding_power')['inherent_damage']=power;s=ready(d);r=cast(s,'binding')
            self.assertEqual(r['frayed_spent'],1);self.assertEqual(status_amount(s,'binding'),buildup);self.assertEqual(mana(s),6)
            if not buildup:self.assertNotIn('binding',s.conditions['foe2'].entries)

    def test_hostile_anchor_also_protects_enemy_from_incoming_matching_attacks(self):
        s=Session(scene(orders=False,status=False));event(s,'turn_start');anchor(s);event(s,'turn_end');event(s,'turn_start','foe2')
        r=attack(s,target='foe',actor='foe2',weapon='foe2_foe_attack')
        self.assertTrue(r['committed']);self.assertTrue(r['barrier_interception']['paid']);self.assertEqual(r['anchor_crossing']['direction'],'incoming')
        self.assertEqual(s.metrics['pilot']['hostile_incoming_intercepts'],1);self.assertEqual(mana(s),6)

    def test_willing_target_outgoing_fire_passes_freely(self):
        d=scene(orders=False)
        for e in kernel(d)['engineering']['entities']:
            if e['id']=='foe':e['team']='blue'
            elif e['id']=='foe2':e['team']='red'
        s=Session(d);event(s,'turn_start');willing(s,'foe');event(s,'turn_end');event(s,'turn_start','foe');r=cast(s)
        self.assertTrue(r['committed']);self.assertIsNone(r['barrier_interception']);self.assertIsNone(r['anchor_crossing']['direction']);self.assertEqual(status_amount(s,'burning'),80);self.assertEqual(mana(s),6.75)

    def test_willing_incoming_protection_uses_unchanged_native_packet(self):
        s=Session(scene(orders=False));event(s,'turn_start');willing(s);event(s,'turn_end');event(s,'turn_start','foe');r=cast(s)
        self.assertTrue(r['barrier_interception']['paid']);self.assertEqual(status_amount(s,'burning'),30);self.assertEqual(s.metrics['pilot']['hostile_incoming_intercepts'],0)

    def test_native_self_target_rejection_is_atomic_without_field_charge(self):
        s=ready();before=s.network.snapshot();state=deepcopy(s.barrier_states)
        with self.assertRaisesRegex(ValueError,'real distinct target'):cast(s,target='foe')
        self.assertEqual(s.network.snapshot(),before);self.assertEqual(s.barrier_states,state)

    def test_miss_wrong_type_and_cover_induced_miss_pay_no_intercept(self):
        for mode,roll in (('kinetic',20),('energy',1)):
            s=ready(mode=mode);r=cast(s,roll=roll);self.assertIsNone(r['barrier_interception']);self.assertEqual(mana(s),6.75)
        s=ready();r=cast(s,roll=boundary_roll(s));self.assertFalse(r['hit']);self.assertEqual(r['cover']['bonus'],2);self.assertEqual(mana(s),6.75)

    def test_insufficient_hit_payment_passes_whole_packet_without_partial_debit(self):
        s=ready();s.network.amounts['barrier_power']['white']=F('.5');r=cast(s)
        self.assertFalse(r['barrier_interception']['paid']);self.assertEqual(status_amount(s,'burning'),80);self.assertEqual(mana(s),.5)

    def test_source_failure_rolls_back_candidate_outgoing_payment_and_state(self):
        s=ready();s.network.amounts['foe_mana']['red']=F(0);before=s.network.snapshot();states=deepcopy(s.barrier_states);r=cast(s)
        self.assertFalse(r['committed']);self.assertEqual(s.network.snapshot(),before);self.assertEqual(s.barrier_states,states)

    def test_damage_and_status_exceptions_are_atomic(self):
        for where in ('damage','status'):
            s=ready();before=s.network.snapshot();hp=deepcopy(s.vitals);metrics=deepcopy(s.metrics)
            def broken(*a,**kw):raise ValueError('forced outgoing transaction failure')
            if where=='damage':s.damage=broken
            else:s.conditions['foe2'].add=broken
            with self.assertRaisesRegex(ValueError,'forced outgoing'):cast(s)
            self.assertEqual(s.network.snapshot(),before);self.assertEqual(s.vitals,hp);self.assertEqual(s.metrics,metrics);self.assertEqual(s.barrier_states['ward']['target'],'foe')

    def test_startup_sampling_uses_actual_native_rolls_and_rebinds_receivers(self):
        p=plan();r=trial(Session(p['base']),p['base'],p['seed'],0,1,True,lambda:True)
        controls=[x['result']['anchor_controls'] for x in r['trace'] if x['event']['kind']=='turn_start' and x['event']['actor']=='pilot']
        self.assertEqual(len(controls[0][0]['event']['reflex_rolls']),2);self.assertTrue(controls[0][0]['result']['committed'])
        s=ready();self.assertIs(s.conditions['foe2'].session,s)

    def test_active_retargeting_requires_deactivation_and_new_contest(self):
        s=Session(scene(orders=False));event(s,'turn_start');anchor(s);before=mana(s)
        self.assertFalse(anchor(s)['committed']);self.assertEqual(mana(s),before)
        event(s,'anchor_deactivate',barrier='ward');event(s,'turn_end');event(s,'turn_start',rnd=2)
        self.assertTrue(anchor(s)['anchored']);self.assertEqual(mana(s),6)

    def test_mode_owner_rules_and_upkeep_preserve_hostile_anchor(self):
        s=ready();event(s,'turn_end','foe');event(s,'turn_start',rnd=2)
        r=event(s,'anchor_mode',barrier='ward',mode='kinetic',free=True);self.assertTrue(r['committed']);self.assertEqual(s.budget('pilot')['actions_remaining'],2)
        self.assertFalse(event(s,'anchor_mode',barrier='ward',mode='energy',free=True)['committed']);self.assertEqual(mana(s),6)
        self.assertEqual(s.barrier_states['ward']['anchor_kind'],'hostile')

    def test_target_can_move_and_break_range_without_grapple_or_reattachment(self):
        d=scene(orders=False);spatial(d)['world']['width']=16;s=ready(d)
        self.assertEqual(s.conditions['foe'].entries,{})
        r=event(s,'move','foe',body='foe',destination=[9,5,0],mode='walk');self.assertTrue(r['committed']);self.assertFalse(s.barrier_states['ward']['active'])
        event(s,'turn_end','foe');event(s,'turn_start','foe',rnd=2);self.assertTrue(event(s,'move','foe',body='foe',destination=[7,5,0],mode='walk')['committed'])
        self.assertTrue(s.projection(s.barrier('ward'),'foe')['allowed']);self.assertFalse(s.barrier_states['ward']['active'])

    def test_intermediate_route_light_break_ends_anchor_with_clear_endpoints(self):
        d=scene(orders=False);spatial(d)['world']['columns'].append(column(3,4,wall=1,opaque=True));s=Session(d)
        event(s,'turn_start');self.assertTrue(anchor(s)['anchored']);r=event(s,'move',body='pilot',destination=[2,6,0],mode='walk')
        self.assertTrue(r['committed']);self.assertTrue(s.projection(s.barrier('ward'),'foe')['allowed']);self.assertFalse(s.barrier_states['ward']['active'])

    def test_upkeep_failure_or_source_target_defeat_ends_anchor(self):
        s=ready();event(s,'turn_end','foe');s.network.amounts['barrier_power']['white']=F('.5');event(s,'turn_start',rnd=2)
        self.assertFalse(s.barrier_states['ward']['active']);self.assertEqual(mana(s),.5)
        for body in ('pilot','foe'):
            s=ready();s.vitals[body]['hp']=F(0);s.refresh_links();self.assertFalse(s.barrier_states['ward']['active'])

    def test_outside_source_body_is_not_blanket_suppressed(self):
        d=scene(orders=False,status=False);position(d,'mech',[1,7,0]);s=Session(d);event(s,'turn_start');anchor(s);event(s,'turn_end');event(s,'turn_start',rnd=2)
        event(s,'operate',machine='mech',burst=False,override=False,sustained_roll=20,burst_roll=20,stability_rolls=[20,20])
        r=event(s,'attack',body='mech',target='foe2',weapon='mounted',actions=1,roll=20,confirmation=1,stability_rolls=[20,20],access_confirmed=True,anchor=None)
        self.assertTrue(r['committed']);self.assertIsNone(r['barrier_interception']);self.assertIsNone(r['anchor_crossing']['direction']);self.assertEqual(mana(s),6)

    def test_ongoing_burning_is_not_outgoing_or_retroactive_interception(self):
        s=ready();cast(s);before=mana(s);s.conditions['foe2'].add('burning',300,s.basis('foe2'),1)
        event(s,'turn_end','foe');event(s,'turn_start','foe2');event(s,'turn_end','foe2');self.assertEqual(mana(s),before)

    def test_inactive_mode_has_native_body_resource_and_packet_parity(self):
        d=scene(orders=False);inner=d['interception'];a=trial(Session(d),d,42,0,1,True,lambda:True);b=old_trial(OldSession(inner),inner,42,0,1,True,lambda:True)
        for key in ('bodies','machines','guards','resources','turns','budgets','conditions','spatial','area','launchers'):self.assertEqual(a['state'][key],b['state'][key],key)
        for body,m in b['metrics'].items():
            for key,value in m.items():self.assertEqual(a['metrics'][body][key],value)

    def test_fresh_state_has_no_hostile_binding_or_stale_receiver(self):
        s=ready();fresh=s.fresh();self.assertFalse(fresh.barrier_states['ward']['active']);self.assertIsNone(fresh.barrier_states['ward']['bound_target']);self.assertIsNone(fresh.barrier_states['ward']['anchor_kind'])
        self.assertEqual(mana(fresh),7.5);self.assertIs(fresh.conditions['foe2'].session,fresh)

    def test_multiple_fields_collimator_and_old_control_routes_reject(self):
        d=scene();second_projector(d['interception']['projection'])
        with self.assertRaisesRegex(ValueError,'one actual projector'):Session(d)
        d=scene();d['interception']=wall_scene()['interception']
        with self.assertRaisesRegex(ValueError,'Collimator'):Session(d)
        s=Session(scene(orders=False))
        for kind in ('projection_activate','wall_activate','grenade_throw','launcher_fire'):
            with self.assertRaisesRegex(ValueError,'direct packets only'):event(s,kind)

    def test_invalid_rolls_basis_and_combined_work_limits_reject(self):
        d=scene();d['operators'][0]['attack_basis']='poise'
        with self.assertRaises(ValueError):Session(d)
        s=Session(scene(orders=False));event(s,'turn_start')
        with self.assertRaises(ValueError):anchor(s,(0,20))
        for mutate in (lambda p:p.update(trials=3),lambda p:p.update(max_work=1),lambda p:p['cases'][1].update(label='hostile'),lambda p:p.update(max_rounds=100)):
            p=plan();mutate(p)
            with self.assertRaises(ValueError):prepare(p)


if __name__=='__main__':unittest.main()
