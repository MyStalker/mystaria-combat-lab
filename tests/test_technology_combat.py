from copy import deepcopy
from fractions import Fraction
import unittest

from combat_lab.engine import canonical
from combat_lab.hp_status import Statuses, threshold
from combat_lab.technology_combat import Session, resolve_script
from combat_lab.technology_combat_fixtures import scene, script, payload_script, policy, attack, turn, stock, add_field
from combat_lab.technology_combat_schema import schema
from combat_lab.technology_combat_fixtures import personal,utility


def start(s,actor='hero',rnd=1):
    return s.resolve(turn(actor,rnd))


def end(s,actor='hero',rnd=1):
    return s.resolve(turn(actor,rnd,True))


def ammo_scene(kind='inferno',investment=2):
    data=scene(mode='direct');stock(data)
    ammo=dict(kind=kind,investment=investment,funding='hero_codex',color='red',stock='cartridges')
    if kind=='entanglement':ammo['binding_part']='leg'
    return data,ammo


class StatusTests(unittest.TestCase):
    def test_hero_floor_is_exact_and_excludes_reserve(self):
        self.assertEqual(threshold(0,101,True),Fraction(101,4))
        self.assertEqual(threshold(60,100,True),60)
        with self.assertRaisesRegex(ValueError,'zero-HP'):threshold(0,100,False)

    def test_no_escalation_from_hp_loss_without_new_contact(self):
        s=Statuses(policy());s.add('freeze',100,Fraction(100),1)
        self.assertEqual(s.effects(Fraction(25))['incapacitated'],False)
        s.add('freeze',1,Fraction(25),2)
        self.assertEqual(s.severity('freeze'),2)

    def test_pending_buildup_expires_after_three_rounds(self):
        s=Statuses(policy());s.add('freeze',50,Fraction(100),1);s.start(3)
        self.assertIn('freeze',s.entries);s.start(4);self.assertNotIn('freeze',s.entries)

    def test_new_contact_before_victim_turn_cannot_revive_expired_buildup(self):
        s=Statuses(policy());s.add('freeze',60,Fraction(100),1)
        s.add('freeze',60,Fraction(100),4)
        self.assertEqual(s.entries['freeze']['buildup'],60)
        self.assertEqual(s.severity('freeze'),0)

    def test_new_contact_refreshes_pending_window(self):
        s=Statuses(policy());s.add('freeze',25,Fraction(100),1);s.add('freeze',25,Fraction(100),3)
        s.start(4);self.assertEqual(s.entries['freeze']['buildup'],50)

    def test_active_condition_is_not_implicitly_cured_by_buildup_window(self):
        s=Statuses(policy());s.add('binding',200,Fraction(100),1,'arm');s.start(50)
        self.assertEqual(s.severity('binding'),2)

    def test_burning_first_tick_and_every_other_proper_turn_round_up(self):
        s=Statuses(policy());s.add('burning',100,Fraction(100),1)
        s.start(1);self.assertEqual(s.end(100),34)
        s.start(2);self.assertEqual(s.end(100),0)
        s.start(3);self.assertEqual(s.end(100),34)

    def test_burning_downgrade_resets_clock_without_refreshing_buildup(self):
        s=Statuses(policy());s.add('burning',200,Fraction(100),1);s.start(1)
        self.assertEqual(s.end(90),30);s.reduce('burning',50,Fraction(100))
        self.assertEqual(s.entries['burning']['refreshed'],1)
        s.start(2);self.assertEqual(s.end(90),30);s.start(3);self.assertEqual(s.end(90),0)

    def test_binding_part_survives_reapplication_and_downgrade(self):
        s=Statuses(policy());s.add('binding',100,Fraction(100),1,'leg')
        s.add('binding',100,Fraction(100),2,'eyes');s.reduce('binding',25,Fraction(100))
        self.assertEqual(s.effects(Fraction(100))['binding_part'],'leg')

    def test_sonic_scramble_pressure_stun_deafness_and_hearing_restoration(self):
        s=Statuses(policy());s.add('sonic',50,Fraction(100),1)
        self.assertTrue(s.effects(Fraction(100))['acoustic_scrambled'])
        s.add('sonic',50,Fraction(100),1);self.assertEqual(s.effects(Fraction(100))['pressure'],2)
        s.add('sonic',100,Fraction(100),1);s.start(1)
        self.assertTrue(s.effects(Fraction(100))['stunned'])
        self.assertTrue(s.add('sonic',100,Fraction(100),2)['immune'])
        s.start(2);self.assertFalse(s.effects(Fraction(100))['stunned'])
        self.assertTrue(s.deafened);s.restore_hearing();self.assertFalse(s.deafened)

    def test_pressure_caps_at_three(self):
        s=Statuses(policy());s.add('sonic',100,Fraction(100),1);s.add('freeze',100,Fraction(100),1)
        e=s.effects(Fraction(100));self.assertEqual(e['agility_penalty'],-6);self.assertTrue(e['trapped'])


class EffectsTests(unittest.TestCase):
    def test_specialized_power_overcharge_respects_its_own_output_rating(self):
        data=scene();data['technology'][0]['power']=150
        drive=data['kernel']['engineering']['components'][1]
        next(r for r in drive['ratings'] if r['name']=='status_power')['value']=150
        s=Session(data);start(s);before=canonical(s.snapshot())
        self.assertFalse(s.resolve(attack(data,overcharge=2))['committed'])
        self.assertEqual(canonical(s.snapshot()),before)

    def test_fresh_encounter_reuses_validated_construction_and_resets_mutable_state(self):
        data=scene();s=Session(data);start(s);s.resolve(attack(data));fresh=s.fresh()
        self.assertEqual(fresh.kernel.network.snapshot()[0]['total'],7.5)
        self.assertEqual(fresh.statuses['target'].entries,{})
        self.assertEqual(fresh.open_turns,set())
        self.assertEqual(fresh.kernel.metrics['hero']['attempts'],0)

    def test_technological_profiles_are_supported_but_spell_profiles_reject(self):
        data=scene()
        for c in data['kernel']['characters']:
            for p in c['build']['profiles']:p['kind']='technological'
        # The only fallback checked as physical belongs to the conventional
        # target, which remains a physical profile in this fixture.
        for p in data['kernel']['characters'][1]['build']['profiles']:p['kind']='physical'
        self.assertTrue(Session(data))
        data=scene();data['kernel']['characters'][0]['build']['profiles'][0]['kind']='magical'
        with self.assertRaises(ValueError):Session(data)

    def test_pure_sonic_zero_damage_and_critical_buildup(self):
        data=scene();s=Session(data);start(s)
        r=s.resolve(attack(data,confirmation=20))
        self.assertEqual(r['damage_applied'],0);self.assertEqual(r['status']['applied'],150)

    def test_hybrid_half_power_and_real_damage(self):
        data=scene(mode='sonic_hybrid');s=Session(data);start(s)
        r=s.resolve(attack(data));self.assertEqual(r['status']['applied'],25)
        self.assertGreater(r['raw_damage'],0)

    def test_cost_is_paid_on_miss_without_buildup(self):
        data=scene();s=Session(data);start(s);r=s.resolve(attack(data,roll=1))
        self.assertTrue(r['committed']);self.assertIsNone(r['status'])
        self.assertEqual(s.kernel.network.snapshot()[0]['total'],7.25)

    def test_duplicate_turn_cannot_refill_actions(self):
        data=scene();s=Session(data);start(s);s.resolve(attack(data));end(s)
        with self.assertRaisesRegex(ValueError,'one start'):s.resolve(dict(turn(),id='duplicate'))

    def test_attack_requires_open_real_turn(self):
        data=scene();s=Session(data)
        with self.assertRaisesRegex(ValueError,'open actor turn'):s.resolve(attack(data))

    def test_one_offensive_attack_and_full_action_commitment(self):
        data=scene();s=Session(data);start(s);s.resolve(attack(data))
        before=canonical(s.snapshot());r=s.resolve(attack(data,'second'))
        self.assertFalse(r['committed']);self.assertEqual(canonical(s.snapshot()),before)

    def test_incapacitation_blocks_attacks_without_payment(self):
        data=scene();s=Session(data);s.statuses['hero'].add('freeze',2*s.basis('hero'),s.basis('hero'),1)
        start(s);before=canonical(s.snapshot());self.assertFalse(s.resolve(attack(data))['committed'])
        self.assertEqual(canonical(s.snapshot()),before)

    def test_breach_targets_actual_barrier_and_never_overflows_to_creature(self):
        r=resolve_script(script('disruptor_breach'));hit=r['trace'][1]
        self.assertEqual(hit['field']['damage'],70);self.assertEqual(hit['damage_applied'],0)
        self.assertEqual(hit['target_before'],hit['target_after'])

    def test_interference_is_temporary_suppression_not_damage(self):
        r=resolve_script(script('disruptor_interference'));hit=r['trace'][1]
        self.assertTrue(hit['field']['suppressed']);self.assertEqual(hit['field']['until'],2)
        self.assertEqual(r['state']['fields']['barrier']['hp'],80)

    def test_physical_shield_cannot_be_labeled_disruptible(self):
        data=scene(mode='disruptor_breach');add_field(data)
        next(c for c in data['kernel']['engineering']['components'] if c['id']=='barrier')['classification']='physical_shield'
        with self.assertRaisesRegex(ValueError,'physical matter'):Session(data)

    def test_field_ratings_cannot_be_invented(self):
        data=scene(mode='disruptor_breach');add_field(data);data['fields'][0]['hp']=8000
        with self.assertRaisesRegex(ValueError,'matching'):Session(data)

    def test_burning_tick_uses_active_shimmer_without_new_break(self):
        s=Session(scene());st=s.kernel.states['target'];st.update(hp=10,reserve=100,guard='dormant')
        s.tick_damage('target',40)
        self.assertEqual((st['hp'],st['reserve'],st['guard']),(0,70,'active'))
        self.assertEqual(s.kernel.metrics['target']['breaks'],0)

    def test_level_one_to_one_hundred_use_real_budgets(self):
        for level in (1,5,25,50,75,100):
            for c in Session(scene(level)).characters.values():
                r=c['receipt'];self.assertGreaterEqual(r['unspent_tp'],0);self.assertGreaterEqual(r['unspent_sp'],0)
                self.assertEqual(c['configuration']['build']['grants']['tp'],0)

    def test_caller_cannot_inflate_personal_channel(self):
        data=scene();s=Session(data);start(s)
        e=attack(data);e['full_channel_limit']+=100
        with self.assertRaisesRegex(ValueError,'INT-only'):s.resolve(e)

    def test_unknown_policy_and_unimplemented_white_payload_reject(self):
        data=scene();data['policy']['active_expiry']='auto_cure'
        with self.assertRaises(ValueError):Session(data)
        p=payload_script();p['events'][1]['ammunition']['kind']='white_range'
        with self.assertRaises(ValueError):resolve_script(p)


class AmmunitionTests(unittest.TestCase):
    def test_quick_personal_ammo_uses_half_int_channel_and_shared_native_total(self):
        data,a=ammo_scene('inferno',1);personal(data)
        data['policy']['channel_per_int']=.5;a['funding']='personal'
        s=Session(data);start(s)
        self.assertTrue(s.resolve(attack(data,actions=1,ammunition=a,roll=1))['committed'])
        self.assertEqual(s.kernel.network.snapshot()[-1]['total'],3)
        self.assertEqual(s.kernel.budgets[(1,'hero')]['personal_channel_used'],1)
        data,a=ammo_scene('inferno',2);personal(data);data['policy']['channel_per_int']=.5;a['funding']='personal'
        data['kernel']['weapons'][0]['draws']=[dict(pool='personal',color='red',share=1)]
        s=Session(data);start(s);before=canonical(s.snapshot())
        # Full limit 3 at INT 6; Quick cap 1. The 2-MP payload plus
        # native .25 MP cannot masquerade as an externally funded attack.
        self.assertFalse(s.resolve(attack(data,actions=1,ammunition=a))['committed'])
        self.assertEqual(canonical(s.snapshot()),before)

    def test_missed_payload_pays_native_fuel_payload_fuel_stock_and_hex(self):
        p=payload_script();s=Session(p['scene']);start(s);r=s.resolve(p['events'][1])
        self.assertTrue(r['committed']);self.assertIsNone(r['status'])
        self.assertEqual([x['total'] for x in s.kernel.network.snapshot()],[31.75,8.25,11])
        self.assertEqual(s.kernel.metrics['hero']['mp_spent'],8.25)

    def test_late_native_fuel_failure_rolls_back_earlier_payload_payment(self):
        data,a=ammo_scene();p=data['kernel']['engineering']['pools'][0];p['contents'][0]['amount']=8
        s=Session(data);start(s);before=canonical(s.snapshot())
        r=s.resolve(attack(data,ammunition=a));self.assertFalse(r['committed'])
        self.assertEqual(canonical(s.snapshot()),before)

    def test_stock_failure_rolls_back_fuel_and_actions(self):
        data,a=ammo_scene();data['kernel']['engineering']['pools'][-1]['contents'][0]['amount']=0
        s=Session(data);start(s);before=canonical(s.snapshot())
        self.assertFalse(s.resolve(attack(data,ammunition=a))['committed']);self.assertEqual(canonical(s.snapshot()),before)

    def test_black_bonus_uses_inherent_only_and_doubles_real_hex(self):
        data,a=ammo_scene('black_destructive');s=Session(data);start(s);r=s.resolve(attack(data,ammunition=a))
        raw=s.characters['hero']['profiles'][0]['raw_damage']
        self.assertEqual(r['raw_damage'],raw+25)
        self.assertEqual(s.kernel.network.snapshot()[1]['total'],16.5)

    def test_blue_precision_bonus_and_red_inherent_bonus(self):
        for kind,bonus in (('blue_precision',2),('red_impact',12.5)):
            data,a=ammo_scene(kind);s=Session(data);start(s);r=s.resolve(attack(data,ammunition=a))
            if kind=='blue_precision':self.assertEqual(r['attack_bonus'],s.characters['hero']['stats']['physical_accuracy']+bonus)
            else:self.assertEqual(r['raw_damage'],s.characters['hero']['profiles'][0]['raw_damage']+bonus)

    def test_auto_uses_stock_five_but_payload_and_mana_once(self):
        data,a=ammo_scene('frost');s=Session(data);start(s)
        r=s.resolve(attack(data,firing_mode='concentrated_auto',ammunition=a))
        self.assertEqual(r['status']['applied'],50)
        self.assertEqual([x['total'] for x in s.kernel.network.snapshot()],[30.75,9.25,7])

    def test_fixed_healing_replaces_every_damage_contribution(self):
        data,a=ammo_scene('lifeburst');s=Session(data);s.kernel.states['target']['hp']=20;start(s)
        r=s.resolve(attack(data,confirmation=20,ammunition=a))
        self.assertEqual(r['damage_applied'],0);self.assertEqual(r['healing'],40);self.assertEqual(r['target_after']['hp'],60)

    def test_entanglement_requires_and_keeps_explicit_part(self):
        data,a=ammo_scene('entanglement');s=Session(data);start(s)
        s.kernel.states['target']['hp']=20;r=s.resolve(attack(data,ammunition=a))
        self.assertEqual(s.statuses['target'].entries['binding']['part'],'leg')
        data,a=ammo_scene('entanglement');del a['binding_part'];s=Session(data);start(s)
        with self.assertRaisesRegex(ValueError,'Binding target'):s.resolve(attack(data,ammunition=a))

    def test_overcharge_cannot_stack_with_ammunition(self):
        data,a=ammo_scene();s=Session(data);start(s)
        with self.assertRaisesRegex(ValueError,'single supernatural'):s.resolve(attack(data,overcharge=1,ammunition=a))

    def test_enchantment_reserve_cannot_fund_payload(self):
        data,a=ammo_scene();data['pool_roles'][0]['role']='enchantment_native_only';s=Session(data);start(s)
        with self.assertRaisesRegex(ValueError,'enchantment'):s.resolve(attack(data,ammunition=a))

    def test_armor_and_energy_supplement_are_separate_and_single_break(self):
        data,a=ammo_scene('ruin');s=Session(data);start(s)
        r=s.resolve(attack(data,ammunition=a,confirmation=20))
        self.assertGreaterEqual(r['supplemental_damage'],0)
        self.assertLessEqual(s.kernel.metrics['target']['breaks'],1)


class CounterTests(unittest.TestCase):
    def event(self):
        return dict(kind='counter',id='rescue_action',round=1,actor='hero',target='target',utility='rescue')

    def test_ally_rescue_uses_current_hp_quarter_at_advanced_and_one_action(self):
        data=scene();utility(data);s=Session(data);basis=s.basis('target')
        s.statuses['target'].add('binding',2*basis,basis,1,'leg');start(s)
        r=s.resolve(self.event());self.assertTrue(r['committed'])
        self.assertEqual(s.statuses['target'].entries['binding']['buildup'],float(basis*Fraction(7,4)))
        self.assertEqual(s.statuses['target'].severity('binding'),1)
        self.assertEqual(s.kernel.budgets[(1,'hero')]['actions_remaining'],1)
        self.assertEqual(s.kernel.network.snapshot()[-1]['total'],3)

    def test_extinguish_clears_burning_and_consumes_actual_water_supply(self):
        data=scene();utility(data,'extinguish','burning');s=Session(data)
        s.statuses['target'].add('burning',s.basis('target'),s.basis('target'),1);start(s)
        self.assertTrue(s.resolve(self.event())['committed'])
        self.assertEqual(s.statuses['target'].severity('burning'),0)

    def test_actual_hearing_restoration_clears_persistent_deafness(self):
        data=scene();utility(data,'restore_hearing','sonic');s=Session(data)
        s.statuses['target'].add('sonic',2*s.basis('target'),s.basis('target'),1);start(s)
        self.assertTrue(s.resolve(self.event())['committed']);self.assertFalse(s.statuses['target'].deafened)

    def test_missing_rescue_stock_preserves_status_and_actions(self):
        data=scene();utility(data);data['kernel']['engineering']['pools'][-1]['contents'][0]['amount']=0
        s=Session(data);s.statuses['target'].add('binding',s.basis('target'),s.basis('target'),1,'leg');start(s)
        before=canonical(s.snapshot());self.assertFalse(s.resolve(self.event())['committed'])
        self.assertEqual(canonical(s.snapshot()),before)

    def test_unqualified_tool_and_self_escape_are_rejected(self):
        data=scene();utility(data);data['utilities'][0]['component']='hero_body'
        with self.assertRaisesRegex(ValueError,'rescue_tool'):Session(data)
        data=scene();utility(data);s=Session(data);start(s)
        e=self.event();e['target']='hero'
        with self.assertRaisesRegex(ValueError,'requires an ally'):s.resolve(e)


if __name__=='__main__':unittest.main()
