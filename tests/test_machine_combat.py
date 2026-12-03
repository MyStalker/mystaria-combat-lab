from copy import deepcopy
from fractions import Fraction
import unittest

from combat_lab.engine import canonical
from combat_lab.machine_combat import Session,resolve_script
from combat_lab.machine_combat_fixtures import scene,script,full_output_scene,part,turn,operate,attack
from combat_lab.machine_construction import part_profile
from combat_lab.powered_fixtures import component


def start(s,actor='pilot',rnd=1):return s.resolve(turn(actor,rnd))
def end(s,actor='pilot',rnd=1):return s.resolve(turn(actor,rnd,True))
def control(mode='remote',occupied=False,identifier='control',rnd=1):
    return dict(kind='control',id=identifier,round=rnd,actor='pilot',machine='mech',mode=mode,occupied=occupied,access_confirmed=True)


def sync(data):
    for p in data['machines'][0]['recipe']['components']:
        c=next(c for c in data['engineering']['components'] if c['id']==p['id']);r=part_profile(p)
        c.update(material=p['material'],quality=p['quality'],size=p['size'],finished_weight=r['weight'])
        for k in ('sustained','burst','mp'):next(x for x in c['ratings'] if x['name']==k)['value']=r[k]


def set_codex(data,identifier='mech_codex',design='standard',contents=None):
    rates=dict(standard=(90,36,45),pulse=(67.5,108,33.75),reservoir=(180,18,33.75),rapid_cycle=(67.5,36,135))[design]
    p=next(p for p in data['engineering']['pools'] if p['id']==identifier)
    p.update(dict(zip(('capacity','discharge','recharge'),rates)))
    p['contents']=contents if contents is not None else [dict(color='red',amount=rates[0])]
    c=next(c for c in data['engineering']['components'] if c['id']==identifier)
    for r in c['ratings']:
        if r['name'] in ('capacity','discharge','recharge'):r['value']=p[r['name']]
    next(c for c in data['machines'][0]['codexes'] if c['pool']==identifier)['design']=design


def add_codex(data,identifier):
    m=data['machines'][0];p=deepcopy(next(p for p in data['engineering']['pools'] if p['id']=='mech_codex'));p['id']=identifier
    c=deepcopy(next(c for c in data['engineering']['components'] if c['id']=='mech_codex'));c['id']=identifier
    data['engineering']['components'].append(c);data['engineering']['pools'].append(p)
    a=next(a for a in data['engineering']['assemblies'] if a['id']=='machine')
    a['component_ids'].append(identifier);a['composite_component_ids'].append(identifier)
    m['recipe']['components'].append(part(identifier,'hardware',weight=3,material='Glassweave'))
    m['codexes'].append(dict(pool=identifier,component=identifier,design='standard',colored=False,base_weight=3,chamber=None))
    next(e for e in data['engineering']['entities'] if e['id']=='mech')['pool_ids'].append(identifier)
    data['pool_roles'].append(dict(pool=identifier,role='hardware'))


class MachineConstructionBindingTests(unittest.TestCase):
    def test_machine_has_frame_hp_without_character_progression_or_personal_reserve(self):
        s=Session(scene());self.assertEqual(s.vitals['mech'],dict(hp=370,maximum=370))
        self.assertNotIn('mech',s.characters);self.assertNotIn('mech',s.guards)
        self.assertEqual(set(s.guards),{'pilot','foe'})

    def test_structure_and_frame_materials_remain_independent(self):
        data=scene(material='Adamantite');s=Session(data)
        self.assertEqual(s.vitals['mech']['maximum'],370);self.assertEqual(s.receipts['mech']['capacities']['sustained'],384)
        next(p for p in data['machines'][0]['recipe']['components'] if p['id']=='frame')['material']='Adamantite';sync(data)
        s=Session(data);self.assertEqual(s.vitals['mech']['maximum'],740);self.assertEqual(s.receipts['mech']['capacities']['sustained'],384)

    def test_real_component_mismatch_cannot_mint_weight_or_statistics(self):
        data=scene();next(c for c in data['engineering']['components'] if c['id']=='actuator')['finished_weight']=0
        with self.assertRaisesRegex(ValueError,'actual component'):Session(data)

    def test_operator_int_is_bound_to_actual_build(self):
        data=scene();data['machines'][0]['recipe']['control']['capability']=1000
        with self.assertRaisesRegex(ValueError,'actual effective operator INT'):Session(data)

    def test_machine_attributes_replace_pilot_attributes_and_training_applies_once(self):
        s=Session(scene());stats=s.interface('mech')['stats'];self.assertEqual(stats['physical_accuracy'],10)
        data=scene();data['characters'][0]['build']['allocated']['str']=60;t=Session(data)
        self.assertEqual(t.interface('mech')['stats']['physical_accuracy'],stats['physical_accuracy'])
        self.assertEqual(t.interface('mech',t.weapons['mounted'])['profiles'][0]['raw_damage'],194)
        self.assertEqual(stats['poise'],6)

    def test_prismind_uses_real_taught_training_without_noncombat_int_damage(self):
        s=Session(scene('prismind',mind=True));self.assertEqual(s.interface('mech')['stats']['physical_accuracy'],10)
        self.assertEqual(s.interface('mech',s.weapons['mounted'])['profiles'][0]['raw_damage'],194)
        self.assertEqual(s.control_actor('mech'),'pilot')
        data=scene('prismind',mind=True);data['minds'][0]['uncaged']=True
        with self.assertRaises(ValueError):Session(data)

    def test_autonomy_does_not_borrow_operator_training(self):
        s=Session(scene('autonomous'));self.assertEqual(s.interface('mech')['stats']['physical_accuracy'],8)
        data=scene('autonomous');data['machines'][0]['training_source']='operator'
        with self.assertRaisesRegex(ValueError,'no remote operator training'):Session(data)

    def test_prismind_inherits_recorded_integration_without_free_pilot_discount(self):
        data=scene('prismind',mind=True);data['machines'][0]['recipe']['control']['requirement']=400
        s=Session(data);op=s.operation('mech');self.assertEqual(op['performance'],.625)
        self.assertEqual(op['mana_multiplier'],1);self.assertEqual(op['piloting_multiplier'],1);self.assertEqual(op['computation_mp'],12)

    def test_remote_actual_piloting_receives_same_half_cost(self):
        s=Session(full_output_scene('remote'));start(s);r=s.resolve(operate())
        self.assertEqual(r['operating_mp'],6.5)
        self.assertEqual(s.resolve(attack())['transaction']['mp'],2.5)

    def test_unknown_material_profiles_and_unpaid_hardening_reject(self):
        data=scene();data['machines'][0]['recipe']['components'][0]['material']='InventedMaterial'
        with self.assertRaises(ValueError):Session(data)
        data=scene();data['machines'][0]['recipe']['hardening']=2
        with self.assertRaisesRegex(ValueError,'Anchor'):Session(data)


class MachineOperatingTests(unittest.TestCase):
    def test_full_output_qv_piloted_reference_spends_nine_not_eighteen(self):
        s=Session(full_output_scene());start(s);r=s.resolve(operate());hit=s.resolve(attack(roll=1))
        self.assertEqual(r['operating_mp'],6.5);self.assertEqual(hit['transaction']['mp'],2.5)
        self.assertEqual(s.network.snapshot()[0]['total'],81);self.assertEqual(s.network.snapshot()[1]['total'],9)

    def test_autonomous_reference_has_real_activation_and_three_round_fuel(self):
        s=Session(full_output_scene('autonomous'));start(s);r=s.resolve(operate(activate=True));self.assertEqual(r['operating_mp'],25)
        self.assertEqual(s.budget('pilot')['actions_remaining'],1);end(s)
        for rnd in (1,2,3):
            start(s,'mech',rnd)
            if rnd>1:self.assertTrue(s.resolve(operate('op'+str(rnd),rnd,actor='mech'))['allowed'])
            self.assertTrue(s.resolve(attack('a'+str(rnd),rnd,actor='mech',roll=1))['committed']);end(s,'mech',rnd)
        self.assertEqual(s.network.snapshot()[0]['total'],0);self.assertEqual(s.network.snapshot()[1]['total'],90)
        start(s,'mech',4);self.assertFalse(s.resolve(operate('empty',4,actor='mech'))['committed'])
        self.assertFalse(s.resolve(attack('no_free_shot',4,actor='mech'))['committed'])

    def test_autonomous_body_cannot_act_before_activation(self):
        s=Session(scene('autonomous'))
        with self.assertRaisesRegex(ValueError,'genuinely activated'):start(s,'mech')

    def test_failed_payment_restores_actions_fuel_and_containment(self):
        data=scene();set_codex(data,contents=[dict(color='red',amount=1)])
        s=Session(data);start(s);before=canonical(s.snapshot())
        self.assertFalse(s.resolve(operate())['committed']);self.assertEqual(canonical(s.snapshot()),before)

    def test_misses_pay_actual_native_weapon_mp(self):
        s=Session(full_output_scene());start(s);s.resolve(operate());r=s.resolve(attack(roll=1))
        self.assertFalse(r['hit']);self.assertTrue(r['committed']);self.assertEqual(s.metrics['mech']['mp_spent'],9)

    def test_one_attack_budget_is_shared_with_the_operator(self):
        s=Session(scene());start(s);s.resolve(operate());s.resolve(attack(actions=1,roll=1))
        r=s.resolve(attack('pilot_try',body='pilot',weapon='pilot_attack',actions=1))
        self.assertFalse(r['committed']);self.assertIn('one offensive',r['reason'])

    def test_bandwidth_is_real_and_cannot_be_replaced_by_more_operator_int(self):
        data=scene();next(r for c in data['engineering']['components'] if c['id']=='mech_weapon' for r in c['ratings'] if r['name']=='bandwidth_demand')['value']=17
        s=Session(data);start(s);r=s.resolve(operate());self.assertFalse(r['committed']);self.assertIn('Orb Bandwidth',r['reason'])

    def test_partial_integration_can_fire_without_arbitrary_weapon_gate(self):
        data=scene();data['machines'][0]['recipe']['control']['requirement']=400;set_codex(data,design='pulse')
        s=Session(data);start(s);r=s.resolve(operate());self.assertTrue(r['allowed']);self.assertEqual(r['operation']['performance'],.625)
        hit=s.resolve(attack());self.assertTrue(hit['committed']);self.assertEqual(hit['raw_damage'],121)

    def test_below_quarter_integration_has_no_free_function(self):
        data=scene();data['machines'][0]['occupant']=None;data['machines'][0]['recipe']['control']['mode']='remote'
        data['machines'][0]['recipe']['control']['requirement']=401;data['engineering']['entities'][-1]['controller']['mode']='remote'
        s=Session(data);start(s);self.assertFalse(s.resolve(operate())['committed'])

    def test_full_hex_cell_releases_overflow_without_shutdown(self):
        data=full_output_scene();next(p for p in data['engineering']['pools'] if p['id']=='mech_hex')['contents']=[dict(color='neutral',amount=180)]
        s=Session(data);start(s);r=s.resolve(operate());self.assertTrue(r['allowed'])
        self.assertEqual(r['transaction']['escaped_hex'],6.5);self.assertEqual(s.network.snapshot()[1]['total'],180)

    def test_lower_quality_filter_releases_actual_fraction_only(self):
        data=scene();p=next(p for p in data['machines'][0]['recipe']['components'] if p['id']=='filter');p['quality']=4;sync(data)
        s=Session(data);start(s);r=s.resolve(operate())
        self.assertAlmostEqual(r['transaction']['escaped_hex'],r['operating_mp']/3)

    def test_fresh_encounter_resets_runtime_without_reconstructing_training(self):
        s=Session(scene());start(s);s.resolve(operate());s.resolve(attack(roll=1));fresh=s.fresh()
        self.assertEqual(fresh.network.snapshot()[0]['total'],90);self.assertEqual(fresh.turns['mech'],0)
        self.assertEqual(fresh.metrics['mech']['attempts'],0)


class StructuralAndStabilityTests(unittest.TestCase):
    def overloaded(self,amount=12,hard=False):
        data=scene(hardening=hard);data['machines'][0]['recipe']['cargo_weight']=amount;return data

    def test_safety_limiter_rejects_without_action_or_fuel(self):
        s=Session(self.overloaded());start(s);before=canonical(s.snapshot());r=s.resolve(operate())
        self.assertFalse(r['committed']);self.assertEqual(canonical(s.snapshot()),before)

    def test_failed_flat_structure_check_consumes_action_mp_and_quarter_max_hp(self):
        s=Session(self.overloaded());start(s);r=s.resolve(operate(override=True,sustained_roll=9))
        self.assertTrue(r['committed']);self.assertFalse(r['allowed']);self.assertEqual(s.vitals['mech']['hp'],278)
        self.assertEqual(s.guards['pilot']['remaining'],370);self.assertEqual(s.budget('pilot')['actions_remaining'],1)
        self.assertGreater(s.metrics['mech']['mp_spent'],0)

    def test_above_two_hundred_percent_fails_even_on_twenty(self):
        data=scene();parts=data['machines'][0]['recipe']['components']
        next(p for p in parts if p['id']=='actuator').update(design='high_force',variant='industrial')
        next(p for p in parts if p['id']=='articulation')['design']='hyperarticulated'
        next(p for p in parts if p['id']=='engine').update(design='racing',variant='rotor')
        data['machines'][0]['recipe']['components']=[p for p in parts if p['id']!='plating']
        data['engineering']['components']=[c for c in data['engineering']['components'] if c['id']!='plating']
        a=next(a for a in data['engineering']['assemblies'] if a['id']=='machine')
        for k in ('component_ids','composite_component_ids'):a[k].remove('plating')
        sync(data);s=Session(data);start(s);r=s.resolve(operate(override=True,sustained_roll=20))
        self.assertFalse(r['allowed']);self.assertEqual(r['checks'][0]['threshold'],21)

    def test_unsupported_static_overload_rejects_without_invented_collapse(self):
        s=Session(self.overloaded(300));start(s);before=canonical(s.snapshot());r=s.resolve(operate(override=True))
        self.assertFalse(r['committed']);self.assertIn('static overload',r['reason']);self.assertEqual(canonical(s.snapshot()),before)

    def test_ordinary_legal_attacks_do_not_roll_structure_or_add_weapon_load(self):
        s=Session(scene());start(s);self.assertFalse(s.resolve(operate(sustained_roll=1,burst_roll=1))['checks'][0]['checked'])
        r=s.resolve(attack());self.assertTrue(r['committed']);self.assertEqual(s.metrics['mech']['structure_failures'],0)

    def test_low_quarter_mana_automatically_passes_stability(self):
        data=scene();set_codex(data,contents=[dict(color='red',amount=22.5)])
        s=Session(data);r=s.stability('mech',[1,1]);self.assertTrue(r['success']);self.assertTrue(r['automatic'])

    def test_full_codex_takes_worse_and_loses_half_without_creating_hex(self):
        s=Session(scene());r=s.stability('mech',[20,1]);self.assertFalse(r['success']);self.assertEqual(r['roll'],1)
        self.assertEqual(s.network.snapshot()[0]['total'],45);self.assertEqual(s.network.snapshot()[1]['total'],0)

    def test_middle_codex_uses_one_roll(self):
        data=scene();set_codex(data,contents=[dict(color='red',amount=45)])
        s=Session(data);self.assertTrue(s.stability('mech',[20,1])['success'])

    def test_multiple_codexes_and_no_natural_twenty_success(self):
        data=scene()
        for i in range(5):add_codex(data,'extra'+str(i))
        s=Session(data);r=s.stability('mech',[20,20]);self.assertEqual(r['score'],0);self.assertFalse(r['success'])
        self.assertEqual(r['hp_loss'],92);self.assertEqual(s.vitals['mech']['hp'],278)

    def test_stabilizing_chamber_has_real_weight_discharge_and_flat_bonus(self):
        data=scene();m=data['machines'][0]
        p=next(p for p in m['recipe']['components'] if p['id']=='mech_codex');p['weight']=3.75
        m['recipe']['components'].append(part('chamber','hardware',weight=0));m['codexes'][0]['chamber']='chamber'
        c=component('chamber','stabilizing_chamber',0,dict(mp=0,sustained=0,burst=0));c.update(quality=5,size='vehicle')
        data['engineering']['components'].append(c)
        a=next(a for a in data['engineering']['assemblies'] if a['id']=='machine')
        for key in ('component_ids','composite_component_ids'):a[key].append('chamber')
        data['engineering']['pools'][0]['discharge']=32.4
        codex=next(c for c in data['engineering']['components'] if c['id']=='mech_codex')
        next(r for r in codex['ratings'] if r['name']=='discharge')['value']=32.4
        sync(data);s=Session(data);r=s.stability('mech',[8,8]);self.assertTrue(r['success']);self.assertEqual(r['modifier'],2)

    def test_critical_and_half_hp_trigger_one_nonrecursive_stability_check(self):
        s=Session(scene());s.vitals['mech']['hp']=200
        r=s.damage('mech',60,True,[1,1],structural=True)
        self.assertFalse(r['success']);self.assertEqual(s.network.snapshot()[0]['total'],45)
        self.assertEqual(s.metrics['mech']['stability_failures'],1)

    def test_exact_half_hp_is_not_a_crossing_below_half(self):
        s=Session(scene());s.vitals['mech']['hp']=200
        self.assertIsNone(s.damage('mech',15,False,[1,1],structural=True));self.assertEqual(s.network.snapshot()[0]['total'],90)

    def test_stability_does_not_erase_stored_hex(self):
        data=scene();next(p for p in data['engineering']['pools'] if p['id']=='mech_hex')['contents']=[dict(color='neutral',amount=10)]
        s=Session(data);s.stability('mech',[1,1]);self.assertEqual(s.network.snapshot()[1]['total'],10)

    def test_failed_codex_retains_color_proportions(self):
        data=scene();p=data['engineering']['pools'][0];p['colors']=['red','blue'];p['contents']=[dict(color='red',amount=30),dict(color='blue',amount=60)]
        s=Session(data);s.stability('mech',[1,1]);self.assertEqual([x['amount'] for x in s.network.snapshot()[0]['contents']],[15,30])


class GuardCoverAndControlTests(unittest.TestCase):
    def test_shared_guard_rebase_preserves_exact_fraction_and_broken_state(self):
        s=Session(scene());s.guards['pilot']['remaining']=Fraction(123,7)
        for _ in range(100):s.link('mech',False);s.link('mech',True)
        self.assertEqual(s.guards['pilot']['remaining'],Fraction(123,7))
        s.guards['pilot'].update(state='broken',remaining=0);s.link('mech',False);s.link('mech',True)
        self.assertEqual(s.guards['pilot']['state'],'broken');self.assertEqual(s.guards['pilot']['remaining'],0)

    def test_shell_and_pilot_hp_remain_independent(self):
        s=Session(scene());pilot=s.vitals['pilot']['hp'];s.damage('mech',10,False,[20,20])
        self.assertEqual(s.vitals['pilot']['hp'],pilot);self.assertEqual(s.vitals['mech']['hp'],360)

    def test_enclosed_pilot_full_cover_then_improved_cover_uses_personal_defenses(self):
        data=scene();s=Session(data);start(s,'foe')
        e=attack(actor='foe',body='foe',target='pilot',weapon='foe_attack')
        self.assertFalse(s.resolve(e)['committed']);s.vitals['mech']['hp']=185
        r=s.resolve(dict(e,id='exposed'));self.assertTrue(r['committed'])
        self.assertEqual(r['check']['defense_target'],10+s.characters['pilot']['stats']['evasive_defense']+4)

    def test_remote_upkeep_is_not_a_free_meaningful_command(self):
        s=Session(scene('remote'));start(s);s.resolve(operate());self.assertNotIn('mech',s.links)
        s.resolve(attack(actions=1,roll=1));self.assertEqual(s.links['mech'],'pilot');end(s)
        start(s,rnd=2);end(s,rnd=2);self.assertNotIn('mech',s.links)

    def test_remote_attack_renewal_extends_through_next_operator_turn(self):
        s=Session(scene('remote'))
        for rnd in (1,2):
            start(s,rnd=rnd);s.resolve(operate('op'+str(rnd),rnd));s.resolve(attack('a'+str(rnd),rnd,roll=1));end(s,rnd=rnd)
        self.assertIn('mech',s.links);self.assertEqual(s.machine_states['mech']['remote_until'],3)

    def test_onboard_auto_keeps_one_shared_guard_and_pays_activation_once(self):
        s=Session(full_output_scene());start(s);r=s.resolve(operate(activate=True));self.assertTrue(r['allowed'])
        self.assertEqual(s.machine_states['mech']['mode'],'autonomous');self.assertIn('mech',s.links)
        self.assertEqual(s.budget('pilot')['actions_remaining'],1);self.assertEqual(set(s.guards),{'pilot','foe'})

    def test_unlinked_autonomy_has_no_shared_guard(self):
        s=Session(scene('autonomous'));self.assertNotIn('mech',s.links)
        s.damage('mech',400,False,[20,20]);self.assertFalse(s.alive('mech'))

    def test_unpaid_machine_has_no_free_active_evasion(self):
        s=Session(scene());self.assertEqual(s.interface('mech')['stats']['evasive_defense'],0)
        start(s);s.resolve(operate());self.assertGreater(s.interface('mech')['stats']['evasive_defense'],0)

    def test_stability_disable_cannot_be_cleared_by_switching_controller_clock(self):
        s=Session(scene());s.stability('mech',[1,1]);start(s);s.resolve(control())
        self.assertTrue(s.disabled('mech'));self.assertFalse(s.resolve(operate())['committed'])

    def test_duplicate_turn_cannot_refill_budget(self):
        s=Session(scene());start(s);end(s)
        with self.assertRaisesRegex(ValueError,'one actual start'):s.resolve(dict(turn(),id='duplicate'))

    def test_remote_geometry_is_not_inferred(self):
        data=scene('remote');data['machines'][0]['remote_path']=False
        with self.assertRaisesRegex(ValueError,'actual connected remote'):Session(data)


class HardeningAndRechargeTests(unittest.TestCase):
    def test_failed_structure_check_removes_hardening_then_stops_without_cascade(self):
        data=scene(hardening=True);data['machines'][0]['recipe']['cargo_weight']=200
        s=Session(data);start(s)
        s.resolve(dict(kind='support',id='support',round=1,actor='pilot',machine='mech',qualified=True))
        r=s.resolve(operate(override=True,sustained_roll=9))
        self.assertTrue(r['committed']);self.assertFalse(r['allowed']);self.assertFalse(s.machine_states['mech']['hardened'])
        self.assertEqual(s.vitals['mech']['hp'],278);self.assertEqual(s.structural_receipt('mech')['capacities']['sustained'],192)

    def test_hardening_requires_real_upkeep_and_drops_if_not_sustained(self):
        s=Session(scene(hardening=True));start(s);r=s.resolve(operate())
        self.assertTrue(r['committed']);self.assertFalse(r['allowed']);self.assertFalse(s.machine_states['mech']['hardened'])
        self.assertEqual(s.structural_receipt('mech')['capacities']['sustained'],192)

    def test_actual_personal_support_spends_mana_and_channel(self):
        s=Session(scene(hardening=True));start(s);before=s.network.snapshot()[-1]['total']
        r=s.resolve(dict(kind='support',id='support',round=1,actor='pilot',machine='mech',qualified=True))
        self.assertTrue(r['committed']);self.assertEqual(s.network.snapshot()[-1]['total'],before-1)
        self.assertEqual(s.budget('pilot')['personal_channel_used'],1);self.assertTrue(s.resolve(operate())['allowed'])

    def test_stability_failure_breaks_hardening_without_extra_free_cascade(self):
        s=Session(scene(hardening=True));s.stability('mech',[1,1]);self.assertFalse(s.machine_states['mech']['hardened'])
        self.assertEqual(s.vitals['mech']['hp'],370)

    def test_actual_anchor_attack_has_ordinary_substrate_hp(self):
        s=Session(scene(hardening=True));start(s,'foe')
        r=s.resolve(attack(actor='foe',body='foe',target='mech',weapon='foe_attack',anchor='anchor'))
        self.assertTrue(r['anchor']);self.assertEqual(r['damage_applied'],10);self.assertEqual(s.machine_states['mech']['anchor_hp'],0)
        self.assertFalse(s.machine_states['mech']['hardened']);self.assertEqual(s.vitals['mech']['hp'],370)

    def test_rapid_recharge_transfers_and_releases_only_existing_hex(self):
        data=scene();set_codex(data,contents=[dict(color='red',amount=70)])
        next(p for p in data['engineering']['pools'] if p['id']=='mech_hex')['contents']=[dict(color='neutral',amount=7)]
        s=Session(data);start(s);r=s.resolve(dict(kind='recharge',id='refuel',round=1,actor='pilot',machine='mech',source='personal',target='mech_codex',color='red',amount=5,access_confirmed=True))
        self.assertTrue(r['committed']);self.assertEqual(r['released_existing_hex'],7);self.assertEqual(r['new_transfer_hex'],0)
        self.assertEqual(s.network.snapshot()[0]['total'],75);self.assertEqual(s.network.snapshot()[1]['total'],0);self.assertEqual(s.budget('pilot')['actions_remaining'],1)

    def test_control_permission_does_not_grant_refuel_access_or_support_qualification(self):
        data=scene('remote');set_codex(data,contents=[dict(color='red',amount=70)])
        s=Session(data);start(s);before=canonical(s.snapshot())
        r=s.resolve(dict(kind='recharge',id='no_remote_fuel',round=1,actor='pilot',machine='mech',source='personal',target='mech_codex',color='red',amount=5,access_confirmed=False))
        self.assertFalse(r['committed']);self.assertEqual(canonical(s.snapshot()),before)
        s=Session(scene(hardening=True));start(s);before=canonical(s.snapshot())
        self.assertFalse(s.resolve(dict(kind='support',id='unqualified',round=1,actor='pilot',machine='mech',qualified=False))['committed'])
        self.assertEqual(canonical(s.snapshot()),before)


if __name__=='__main__':unittest.main()
