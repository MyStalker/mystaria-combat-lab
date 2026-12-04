import unittest
from copy import deepcopy
from combat_lab.engine import canonical
from combat_lab.shared_status import Session,SharedStatuses,resolve_script
from combat_lab.shared_status_fixtures import scene,condition,counter,turn,operate,attack


def start(s,actor='pilot',rnd=1):return s.resolve(turn(actor,rnd))
def end(s,actor='pilot',rnd=1):return s.resolve(turn(actor,rnd,True))
def apply(s,body,name,amount,part=None):return s.conditions[body].add(name,amount,s.basis(body),s.round or 1,part)


class FuelAndDeliveryTests(unittest.TestCase):
    def test_paid_spell_miss_uses_real_mp_action_attack_and_channel(self):
        s=Session(scene());start(s,'foe');before=s.network.amounts['foe_mana']['blue'];r=s.resolve(condition(roll=1))
        self.assertTrue(r['committed']);self.assertFalse(r['hit']);self.assertEqual(s.network.amounts['foe_mana']['blue'],before-1)
        self.assertEqual(s.budget('foe')['personal_channel_used'],1);self.assertTrue(s.budget('foe')['offensive_used']);self.assertFalse(s.conditions['mech'].entries)

    def test_binding_spends_frayed_not_personal_mp_and_preserves_draped(self):
        s=Session(scene());start(s,'foe');mana=s.network.amounts['foe_mana']['blue'];r=s.resolve(condition(source='binding'))
        self.assertTrue(r['committed']);self.assertEqual(s.network.amounts['frayed']['neutral'],7);self.assertEqual(s.network.amounts['foe_mana']['blue'],mana)
        self.assertEqual(s.budget('foe')['personal_channel_used'],1);self.assertEqual(s.metrics['foe']['frayed_spent'],1);self.assertIn('draped',s.components)

    def test_no_actual_fuel_or_contact_is_atomic(self):
        for variant in ('mana','frayed','contact'):
            data=scene();e=condition(source='binding' if variant=='frayed' else 'freeze')
            if variant=='contact':e['access_confirmed']=False
            else:next(p for p in data['body']['kernel']['engineering']['pools'] if p['id']==('frayed' if variant=='frayed' else 'foe_mana'))['contents']=[]
            s=Session(data);start(s,'foe');before=canonical(s.snapshot());self.assertFalse(s.resolve(e)['committed']);self.assertEqual(canonical(s.snapshot()),before)

    def test_frayed_45_second_expiry_uses_declared_round_start_clock(self):
        s=Session(scene());start(s,'foe',9);self.assertEqual(s.network.amounts['frayed']['neutral'],0)
        self.assertFalse(s.resolve(condition(rnd=9,source='binding'))['committed'])

    def test_nominal_frayed_and_personal_costs_share_channel_without_fake_mp_debit(self):
        data=scene();next(s for s in data['sources'] if s['id']=='binding')['cost']=2
        s=Session(data);start(s,'foe');before=canonical(s.snapshot());self.assertFalse(s.resolve(condition(source='binding',actions=1))['committed']);self.assertEqual(canonical(s.snapshot()),before)

    def test_binding_requires_real_frayed_medium_and_pure_delivery(self):
        for key,value in [('fuel','personal_mp'),('medium',None),('delivery','hybrid')]:
            data=scene();next(s for s in data['sources'] if s['id']=='binding')[key]=value
            with self.assertRaises(ValueError):Session(data)

    def test_mounted_sonic_requires_actual_projector_and_rated_output(self):
        for variant in ('class','rating'):
            data=scene()
            if variant=='class':next(c for c in data['body']['kernel']['engineering']['components'] if c['id']=='mech_weapon')['classification']='weapon_body'
            else:next(s for s in data['sources'] if s['id']=='sonic')['power']+=1
            with self.assertRaises(ValueError):Session(data)

    def test_complete_cockpit_cover_blocks_personal_target_without_spending(self):
        s=Session(scene());start(s,'foe');before=canonical(s.snapshot());r=s.resolve(condition(target='pilot'))
        self.assertFalse(r['committed']);self.assertIn('complete cover',r['reason']);self.assertEqual(canonical(s.snapshot()),before)

    def test_pre_damage_hp_and_critical_buildup_are_exact(self):
        s=Session(scene());start(s,'foe');r=s.resolve(condition(confirmation=20))
        self.assertEqual(r['status_basis'],370);self.assertEqual(s.conditions['mech'].entries['freeze']['buildup'],750)
        self.assertEqual(s.vitals['mech']['hp'],370)

    def test_zero_power_does_not_rethreshold_after_ordinary_hp_loss(self):
        s=Session(scene(power=0));apply(s,'mech','freeze',300);s.vitals['mech']['hp']=100;start(s,'foe');r=s.resolve(condition())
        self.assertTrue(r['committed']);self.assertEqual(s.conditions['mech'].severity('freeze'),0);self.assertEqual(s.conditions['mech'].entries['freeze']['buildup'],300)


class SharedConditionTests(unittest.TestCase):
    def test_freeze_one_copies_shell_threshold_and_only_two_pressure(self):
        s=Session(scene());before=s.interface('mech')['stats']['evasive_defense'];start(s,'foe');s.resolve(condition())
        self.assertEqual(s.conditions['mech'].entries,s.conditions['pilot'].entries);self.assertEqual(s.effects('mech')['pressure'],2)
        self.assertTrue(s.effects('mech')['half_movement']);self.assertFalse(s.effects('mech')['incapacitated'])
        self.assertEqual(s.interface('mech')['stats']['evasive_defense'],before-4)

    def test_advanced_freeze_blocks_actual_controller_without_automatic_guard_break(self):
        s=Session(scene(power=500));start(s,'foe');s.resolve(condition());end(s,'foe');start(s)
        before=canonical(s.snapshot());self.assertFalse(s.resolve(operate())['committed']);self.assertEqual(canonical(s.snapshot()),before)
        self.assertEqual(s.guards['pilot']['state'],'dormant');self.assertTrue(s.persistent_incapacitation('mech'))

    def test_three_pressure_does_not_forbid_an_otherwise_legal_attack(self):
        s=Session(scene());apply(s,'foe','freeze',250);apply(s,'foe','binding',250,'leg')
        self.assertEqual(s.effects('foe')['pressure'],3);self.assertTrue(s.effects('foe')['trapped']);start(s,'foe')
        r=s.resolve(attack('physical',actor='foe',body='foe',target='mech',weapon='foe_attack'))
        self.assertTrue(r['committed'])

    def test_pressure_caps_at_six_and_changes_reflex_not_initiative(self):
        s=Session(scene());before=s.interface('foe')['stats'];apply(s,'foe','freeze',250);apply(s,'foe','sonic',250);apply(s,'foe','binding',250,'leg');after=s.interface('foe')['stats']
        self.assertEqual(after['evasive_defense'],before['evasive_defense']-6);self.assertEqual(after['reflex'],before['reflex']-6);self.assertEqual(after['initiative'],before['initiative'])

    def test_bound_arm_blocks_its_actual_weapon_but_not_neural_operation(self):
        s=Session(scene());start(s,'foe');s.resolve(condition(source='binding'));end(s,'foe');start(s)
        self.assertTrue(s.resolve(operate())['committed']);r=s.resolve(condition('gun',source='sonic',actor='pilot',target='foe'))
        self.assertFalse(r['committed']);self.assertIn('body part',r['reason'])

    def test_mouth_blocks_only_actual_speech_dependent_spells(self):
        for speech in (True,False):
            data=scene();next(r for r in data['requirements'] if r['kind']=='spell' and r['id']=='freeze')['speech']=speech
            s=Session(data);apply(s,'foe','binding',250,'mouth');start(s,'foe');r=s.resolve(condition())
            self.assertEqual(r['committed'],not speech)

    def test_blind_accuracy_applies_once_and_visual_requirement_still_blocks(self):
        data=scene();s=Session(data);base=s.interface('mech')['stats']['physical_accuracy'];apply(s,'pilot','binding',250,'eyes');apply(s,'mech','binding',375,'eyes')
        self.assertEqual(s.interface('mech')['stats']['physical_accuracy'],base-4)
        data=scene();next(r for r in data['requirements'] if r['kind']=='weapon' and r['id']=='mounted')['sight']=True
        s=Session(data);apply(s,'pilot','binding',250,'eyes');start(s);s.resolve(operate());before=canonical(s.snapshot());r=s.resolve(condition(source='sonic',actor='pilot',target='foe'))
        self.assertFalse(r['committed']);self.assertEqual(canonical(s.snapshot()),before)

    def test_binding_part_persists_through_upgrade_and_downgrade_then_resets(self):
        st=SharedStatuses({});st.add('binding',100,100,1,'arm');st.add('binding',100,100,1,'eyes');self.assertEqual(st.entries['binding']['part'],'arm')
        st.reduce('binding',30,100);self.assertEqual(st.severity('binding'),1);self.assertEqual(st.entries['binding']['part'],'arm')
        st.reduce('binding',100,100);self.assertEqual(st.severity('binding'),0);st.add('binding',50,100,2,'leg');self.assertEqual(st.entries['binding']['part'],'leg')

    def test_condition_does_not_cleanse_on_exit_or_ordinary_three_round_expiry(self):
        s=Session(scene());start(s,'foe');s.resolve(condition());end(s,'foe');start(s)
        s.resolve(dict(kind='control',id='exit',round=1,actor='pilot',machine='mech',mode='remote',occupied=False,access_confirmed=True));end(s)
        start(s,rnd=5);self.assertEqual(s.conditions['pilot'].severity('freeze'),1);self.assertEqual(s.conditions['mech'].severity('freeze'),1)

    def test_direct_pilot_application_has_personal_basis_and_no_shell_copy(self):
        s=Session(scene(mode='remote'));start(s,'foe');r=s.resolve(condition(target='pilot'))
        self.assertEqual(r['status_basis'],s.vitals['pilot']['maximum']);self.assertFalse(s.conditions['mech'].entries)

    def test_missing_or_unqualified_capability_requirements_reject(self):
        data=scene();data['requirements'].pop()
        with self.assertRaises(ValueError):Session(data)
        data=scene();data['requirements'][0]['qualification_confirmed']=False
        with self.assertRaises(ValueError):Session(data)

    def test_fresh_trials_reset_conditions_and_keep_exact_inventory(self):
        s=Session(scene());before=canonical(s.snapshot());start(s,'foe');s.resolve(condition(source='binding'));fresh=s.fresh()
        self.assertIsInstance(fresh,Session);self.assertEqual(canonical(fresh.snapshot()),before)


class SonicAndCounterTests(unittest.TestCase):
    def test_native_sonic_pays_real_miss_cost_and_one_offensive_allowance(self):
        s=Session(scene());start(s);s.resolve(operate());before=s.network.amounts['mech_codex']['red'];r=s.resolve(condition(source='sonic',actor='pilot',target='foe',roll=1))
        self.assertTrue(r['committed']);self.assertEqual(float(before-s.network.amounts['mech_codex']['red']),2.4375)
        self.assertFalse(s.resolve(attack('extra',actions=1))['committed'])

    def test_pure_sonic_has_no_hp_damage_and_critical_status_doubles_once(self):
        data=scene();next(x for x in data['sources'] if x['id']=='sonic')['delivery']='pure';s=Session(data);start(s);s.resolve(operate());before=deepcopy(s.vitals);r=s.resolve(condition(source='sonic',actor='pilot',target='foe',confirmation=20))
        self.assertEqual(s.vitals,before);self.assertEqual(s.conditions['foe'].entries['sonic']['buildup'],750);self.assertTrue(r['critical'])

    def test_deafened_immunity_does_not_prevent_physical_sonic_damage(self):
        s=Session(scene());apply(s,'foe','sonic',500);start(s);s.resolve(operate());before=s.vitals['foe']['hp'];r=s.resolve(condition(source='sonic',actor='pilot',target='foe'))
        self.assertTrue(r['hit']);self.assertTrue(r['status']['immune']);self.assertLess(s.vitals['foe']['hp'],before)

    def test_stun_consumes_one_proper_turn_and_deafened_pressure_persists(self):
        s=Session(scene());apply(s,'foe','sonic',500);start(s,'foe');self.assertTrue(s.effects('foe')['stunned']);self.assertFalse(s.resolve(condition())['committed']);end(s,'foe')
        start(s,'foe',2);self.assertFalse(s.effects('foe')['stunned']);self.assertTrue(s.effects('foe')['deafened']);self.assertEqual(s.effects('foe')['pressure'],2)
        self.assertTrue(s.resolve(condition('after_stun',rnd=2))['committed'])

    def test_independent_binding_sources_cannot_merge_unapproved_captive_pools(self):
        data=scene();other=deepcopy(next(s for s in data['sources'] if s['id']=='binding'));other['id']='other_binding';other['profile']='other_power'
        profile=deepcopy(next(p for p in data['body']['kernel']['characters'][1]['build']['profiles'] if p['id']=='binding_power'));profile['id']='other_power';data['body']['kernel']['characters'][1]['build']['profiles'].append(profile)
        data['sources'].append(other);req=deepcopy(next(r for r in data['requirements'] if r['kind']=='spell' and r['id']=='binding'));req['id']='other_binding';data['requirements'].append(req)
        s=Session(data);start(s,'foe');s.resolve(condition(source='binding'));end(s,'foe');start(s,'foe',2);before=canonical(s.snapshot())
        with self.assertRaisesRegex(ValueError,'independent'):s.resolve(condition('independent',source='other_binding',rnd=2,binding_part='eyes'))
        self.assertEqual(canonical(s.snapshot()),before)

    def test_only_selected_acoustic_sensor_is_scrambled_at_half_threshold(self):
        for acoustic in (False,True):
            data=scene();c=next(c for c in data['body']['kernel']['engineering']['components'] if c['id']=='sensor');c['classification']='acoustic_sensor' if acoustic else 'physical_sensor'
            s=Session(data);apply(s,'mech','sonic',185);start(s);r=s.resolve(operate())
            self.assertEqual(r['committed'],not acoustic)

    def test_unoccupied_machine_sonic_rejects_unknown_biology(self):
        data=scene(mode='remote');src=next(s for s in data['sources'] if s['id']=='freeze');src.update(status='sonic',damage_type='physical')
        s=Session(data);start(s,'foe')
        with self.assertRaisesRegex(ValueError,'unoccupied'):s.resolve(condition())

    def test_unqualified_hearing_susceptibility_never_gets_assumed(self):
        data=scene();data['sonic_qualified'].remove('foe');s=Session(data);start(s);s.resolve(operate());before=canonical(s.snapshot())
        with self.assertRaisesRegex(ValueError,'susceptibility'):s.resolve(condition(source='sonic',actor='pilot',target='foe'))
        self.assertEqual(canonical(s.snapshot()),before)

    def test_successful_allied_reduction_uses_current_threshold_once_for_shared_bodies(self):
        s=Session(scene());start(s,'foe');s.resolve(condition());end(s,'foe');start(s);r=s.resolve(counter())
        self.assertEqual(r['reduction'],185);self.assertEqual(s.conditions['mech'].entries,s.conditions['pilot'].entries);self.assertEqual(s.conditions['mech'].severity('freeze'),0)

    def test_advanced_counter_uses_quarter_and_immediately_downgrades(self):
        data=scene();data['body']['kernel']['engineering']['entities'][1]['team']='blue';s=Session(data);apply(s,'foe','freeze',450);start(s);r=s.resolve(counter(target='foe'))
        self.assertEqual(r['reduction'],55.75);self.assertEqual(s.conditions['foe'].severity('freeze'),1)

    def test_successful_self_escape_frees_binding_without_consuming_medium(self):
        s=Session(scene(mode='remote',power=500));start(s,'foe');s.resolve(condition(source='binding',target='pilot'));end(s,'foe');start(s);r=s.resolve(counter(name='escape',target='pilot'))
        self.assertTrue(r['committed']);self.assertEqual(s.conditions['pilot'].severity('binding'),0);self.assertIn('draped',s.components);self.assertEqual(s.network.amounts['frayed']['neutral'],7)

    def test_failed_counter_is_paid_and_does_not_remove_condition(self):
        s=Session(scene());apply(s,'foe','sonic',500);start(s);r=s.resolve(counter(name='hearing',target='foe',success_confirmed=False))
        self.assertTrue(r['committed']);self.assertEqual(s.network.amounts['cure_stock']['neutral'],1);self.assertTrue(s.conditions['foe'].deafened);self.assertEqual(s.budget('pilot')['actions_remaining'],1)

    def test_magic_hearing_cure_requires_actual_stock_and_clears_only_sonic(self):
        s=Session(scene());apply(s,'foe','sonic',500);apply(s,'foe','binding',250,'leg');start(s);r=s.resolve(counter(name='hearing',target='foe'))
        self.assertTrue(r['committed']);self.assertFalse(s.conditions['foe'].deafened);self.assertEqual(s.conditions['foe'].severity('binding'),1)

    def test_failed_counter_stock_is_atomic_and_nonmagical_sonic_reduction_rejects(self):
        data=scene();next(p for p in data['body']['kernel']['engineering']['pools'] if p['id']=='cure_stock')['contents']=[];s=Session(data);apply(s,'foe','sonic',500);start(s);before=canonical(s.snapshot())
        self.assertFalse(s.resolve(counter(name='hearing',target='foe'))['committed']);self.assertEqual(canonical(s.snapshot()),before)
        data=scene();data['counters'][0]['status']='sonic'
        with self.assertRaises(ValueError):Session(data)

    def test_script_preserves_sleep_and_reports_immutable_source(self):
        from combat_lab.body_interface_fixtures import cast
        s=scene();r=resolve_script(dict(config_version=1,scene=s,events=[turn('foe'),cast()]))
        self.assertEqual(r['engine'],'shared-status-1');self.assertEqual(r['state']['sleep']['pilot']['severity'],1);self.assertIn('engine_source_sha256',r['provenance'])


if __name__=='__main__':unittest.main()
