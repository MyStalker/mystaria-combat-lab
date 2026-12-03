import unittest
from copy import deepcopy
from fractions import Fraction
from combat_lab.engine import canonical
from combat_lab.body_interface_fixtures import scene,construction_request,turn,cast,use,operate,attack
from combat_lab.body_interface import Session,resolve_script
from combat_lab.implants import evaluate
from combat_lab.character_rules import construct
from combat_lab.character_fixtures import enhancement
from combat_lab.machine_combat_fixtures import part
from combat_lab.machine_construction import part_profile


def start(s,actor='pilot',rnd=1):return s.resolve(turn(actor,rnd))
def end(s,actor='pilot',rnd=1):return s.resolve(turn(actor,rnd,True))


class ImplantConstructionTests(unittest.TestCase):
    def test_all_six_passive_tiers_and_hacking_ranges(self):
        for q,bonus,distance in zip(range(1,7),(3,6,10,14,18,22),(10,30,100,300,1000,3000)):
            r=evaluate(construction_request(quality=q));x=r['systems'][0]
            self.assertEqual((x['bonus'],x['special']['hacking_range']),(bonus,distance))
            self.assertEqual(r['constructed']['attributes']['enhancement_sources'],1)
            self.assertEqual((x['passive_mp'],x['ordinary_soul_strain']),(0,0))

    def test_multiple_functional_parts_average_once_without_module_stat_stacking(self):
        p=construction_request();a=p['engineering']['assemblies'][-1];a['composite_component_ids']=['neural','implant_filter']
        next(c for c in p['engineering']['components'] if c['id']=='implant_filter')['quality']=4
        r=evaluate(p);self.assertEqual(r['systems'][0]['quality'],3);self.assertEqual(r['systems'][0]['bonus'],10)

    def test_skeleton_extra_qualification_does_not_become_attack_stats(self):
        for profile,attr,qualification in [('reinforced_skeleton','str','weight_capacity'),('lightweight_skeleton','dex','handling')]:
            p=construction_request(profile,5);base=construct(p['character']);r=evaluate(p)['constructed']
            self.assertEqual(r['attributes']['effective'][attr]-base['attributes']['effective'][attr],18)
            self.assertEqual(r['stats'][qualification]-base['stats'][qualification],36)

    def test_wired_reflexes_initiative_has_no_extra_reflex_or_action_grant(self):
        p=construction_request('wired_reflexes',5);base=construct(p['character']);r=evaluate(p)['constructed']
        self.assertEqual((r['stats']['initiative']-r['stats']['agility']),5)
        self.assertEqual(r['stats']['reflex'],r['stats']['agility'])
        self.assertGreater(r['stats']['initiative'],base['stats']['initiative'])

    def test_restorative_system_grants_no_attribute_or_enhancement_slot(self):
        r=evaluate(construction_request('restorative'));self.assertEqual(r['constructed']['attributes']['enhancement_sources'],0)
        self.assertFalse(r['systems'][0]['counts_as_enhancement'])

    def test_enhanced_skill_generates_no_progression_currency(self):
        p=construction_request();s=p['rig']['systems'][0];s.update(profile='dermal_armor',attribute='skill')
        plate=part('neural','plating',quality=3,size='personal',design='light');r=part_profile(plate);s['plating']=plate
        c=next(c for c in p['engineering']['components'] if c['id']=='neural');c.update(material=plate['material'],size=plate['size'],finished_weight=r['weight']/4)
        before=construct(p['character']);after=evaluate(p)['constructed']
        self.assertEqual((before['receipt']['earned_sp'],before['receipt']['earned_tp']),(after['receipt']['earned_sp'],after['receipt']['earned_tp']))

    def test_dermal_armor_uses_own_plating_material_quality_and_quarter_weight(self):
        p=construction_request();s=p['rig']['systems'][0];plate=part('neural','plating',material='Adamantite',quality=5,size='personal',design='heavy');r=part_profile(plate)
        s.update(profile='dermal_armor',attribute='end',plating=plate);c=next(c for c in p['engineering']['components'] if c['id']=='neural');c.update(material='Adamantite',quality=5,size='personal',finished_weight=r['weight']/4)
        before=construct(p['character']);out=evaluate(p);after=out['constructed'];self.assertEqual(out['systems'][0]['special']['armor'],61)
        self.assertEqual(after['stats']['max_hp'],before['stats']['max_hp']);self.assertEqual(after['stats']['hp_allowance'],before['stats']['hp_allowance'])
        self.assertEqual(after['stats']['mana_capacity']-before['stats']['mana_capacity'],18)

    def test_biological_penalties_add_and_do_not_reprice_health_training(self):
        p=construction_request();before=evaluate(p);p['rig']['biology'].update(displacement_fraction=.1,inoculation_fraction=.2);after=evaluate(p)
        self.assertEqual(after['constructed']['stats']['max_hp'],int(Fraction(before['constructed']['stats']['max_hp'])*Fraction('.7')))
        self.assertEqual(after['constructed']['stats']['hp_allowance'],before['constructed']['stats']['hp_allowance'])
        self.assertEqual(after['constructed']['stats']['max_hp'],after['constructed']['stats']['max_reserve'])

    def test_cybernetic_end_preserves_moontouched_zero_usable_mana_exception(self):
        p=construction_request();p['character']['build']['race']='moontouched';system=p['rig']['systems'][0]
        plate=part('neural','plating',quality=3,size='personal',design='light');r=part_profile(plate);system.update(profile='dermal_armor',attribute='end',plating=plate)
        c=next(c for c in p['engineering']['components'] if c['id']=='neural');c.update(material=plate['material'],size=plate['size'],finished_weight=r['weight']/4)
        before=construct(p['character'])['stats'];after=evaluate(p)['constructed']['stats']
        self.assertEqual(after['usable_personal_mp'],0);self.assertEqual(after['mana_capacity']-before['mana_capacity'],10)
        self.assertEqual(after['max_hp'],before['max_hp'])

    def test_unqualified_uninstalled_junk_or_false_mastercraft_reject(self):
        for key in ('installed','qualification_confirmed'):
            p=construction_request();p['rig']['systems'][0][key]=False
            with self.assertRaises(ValueError):evaluate(p)
        for q in (0,6):
            p=construction_request(quality=q);p['rig']['systems'][0]['mastercraft']['orbcraft']=0
            with self.assertRaises(ValueError):evaluate(p)

    def test_generated_stats_cannot_launder_existing_cybernetic_or_exceed_shared_cap(self):
        p=construction_request();p['character']['build']['enhancements']=[enhancement()]
        with self.assertRaises(ValueError):evaluate(p)
        p=construction_request();p['character']['build']['enhancements']=[enhancement('ench_'+str(i),'enchantment',str=1) for i in range(15)]
        with self.assertRaisesRegex(ValueError,'15'):evaluate(p)

    def test_duplicate_physical_system_site_or_missing_profile_reject(self):
        p=construction_request();second=deepcopy(p['rig']['systems'][0]);second['id']='duplicate';p['rig']['systems'].append(second)
        with self.assertRaises(ValueError):evaluate(p)
        p=construction_request();p['rig']['systems'][0]['profile']='pain_editor'
        with self.assertRaises(ValueError):evaluate(p)

    def test_evaluation_does_not_mutate_input_and_discloses_unmodeled_rejection(self):
        p=construction_request();before=canonical(p);r=evaluate(p)
        self.assertEqual(canonical(p),before);self.assertIn('unmodeled',r['unsupported'][0]);self.assertFalse(r['catalogue_legality_certified'])

    def test_inventory_cannot_claim_a_different_hero_identity(self):
        p=construction_request();p['engineering']['entities'][0]['hero']=False
        with self.assertRaises(ValueError):evaluate(p)


class NativeFunctionTests(unittest.TestCase):
    def test_native_cost_receives_integration_but_never_piloting_half_discount(self):
        s=Session(scene());start(s);r=s.resolve(use());self.assertTrue(r['committed']);self.assertAlmostEqual(r['mp'],1.95)
        self.assertEqual(s.network.snapshot()[-3]['total'],28.05);self.assertEqual(s.network.snapshot()[-2]['total'],1.95)
        self.assertEqual(s.budget('pilot')['actions_remaining'],1)
        self.assertIn('opposed hacking',r['outcome'])

    def test_native_miss_access_or_supply_failure_preserves_entire_mutable_state(self):
        for mode in ('access','supply'):
            data=scene();e=use()
            if mode=='access':e['access_confirmed']=False
            else:next(p for p in data['kernel']['engineering']['pools'] if p['id']=='implant_power')['contents']=[]
            s=Session(data);start(s);before=canonical(s.snapshot());self.assertFalse(s.resolve(e)['committed']);self.assertEqual(canonical(s.snapshot()),before)

    def test_native_use_does_not_add_attack_or_allow_second_free_activation(self):
        s=Session(scene());start(s);s.resolve(use());before=canonical(s.snapshot())
        self.assertFalse(s.resolve(use('again'))['committed']);self.assertEqual(canonical(s.snapshot()),before)
        self.assertFalse(s.budget('pilot')['offensive_used'])

    def test_no_enchantment_reserve_can_fund_native_implant(self):
        data=scene();next(p for p in data['kernel']['pool_roles'] if p['pool']=='implant_power')['role']='enchantment_native_only'
        with self.assertRaises(ValueError):Session(data)

    def test_native_component_cost_and_qualified_profile_cannot_be_inflated(self):
        for key,value in [('mp',1),('requirement',1),('bandwidth',1),('qualification_confirmed',False)]:
            data=scene();data['functions'][0][key]=value
            with self.assertRaises(ValueError):Session(data)

    def test_shared_bandwidth_rejects_in_both_payment_orders(self):
        for first in ('implant','machine'):
            data=scene();f=data['functions'][0];f['bandwidth']=10
            c=next(c for c in data['kernel']['engineering']['components'] if c['id']=='neural');next(r for r in c['ratings'] if r['name']=='bandwidth_demand')['value']=10
            s=Session(data);start(s)
            if first=='implant':self.assertTrue(s.resolve(use())['committed']);r=s.resolve(operate())
            else:self.assertTrue(s.resolve(operate())['committed']);r=s.resolve(use())
            self.assertFalse(r['committed']);self.assertIn('Bandwidth',r['reason'])

    def test_filter_overflow_escapes_without_automatic_shutdown_or_body_hex(self):
        data=scene();next(p for p in data['kernel']['engineering']['pools'] if p['id']=='implant_waste')['contents']=[dict(color='neutral',amount=60)]
        s=Session(data);start(s);r=s.resolve(use());self.assertTrue(r['committed']);self.assertAlmostEqual(r['escaped_environmental_hex'],1.95)
        self.assertEqual(r['medical_exposure'],'unresolved_not_simulated')

    def test_function_aliases_and_excluded_quality_parts_reject(self):
        data=scene();duplicate=deepcopy(data['functions'][0]);duplicate['id']='alias';data['functions'].append(duplicate)
        with self.assertRaises(ValueError):Session(data)

    def test_filter_uses_supply_codex_quality_and_direct_feed_module_quality(self):
        data=scene();next(c for c in data['kernel']['engineering']['components'] if c['id']=='implant_power')['quality']=5
        s=Session(data);start(s);r=s.resolve(use());self.assertAlmostEqual(r['escaped_environmental_hex'],1.3)
        data=scene();data['functions'][0]['draws']=[dict(pool='personal',color='red',share=1)]
        s=Session(data);start(s);r=s.resolve(use());self.assertEqual(r['escaped_environmental_hex'],0)
        data=scene();data['kernel']['engineering']['assemblies'][-1]['composite_component_ids']=['implant_filter']
        with self.assertRaises(ValueError):Session(data)

    def test_fresh_trial_preserves_adjusted_hp_and_resets_only_encounter_state(self):
        data=scene();data['rigs'][0]['biology']['displacement_fraction']=.2;s=Session(data);before=canonical(s.snapshot());start(s);s.resolve(use());fresh=s.fresh()
        self.assertIsInstance(fresh,Session);self.assertEqual(canonical(fresh.snapshot()),before)
        self.assertEqual(fresh.receipts_report()['implants']['pilot']['constructed']['stats']['max_hp'],fresh.vitals['pilot']['maximum'])


class OccupiedSleepTests(unittest.TestCase):
    def test_shell_contact_uses_one_machine_threshold_for_shell_and_occupant(self):
        s=Session(scene());start(s,'foe');r=s.resolve(cast());self.assertEqual(r['status_basis'],370)
        self.assertEqual(s.sleep['pilot'],s.sleep['mech']);self.assertEqual(s.sleep['pilot']['severity'],1)
        self.assertEqual(s.sleep_effects('pilot')['d20_penalty'],-2);self.assertEqual(s.interface('pilot')['stats']['evasive_defense'],s.characters['pilot']['stats']['evasive_defense']-2)

    def test_pure_sleep_has_no_hp_damage_and_consumes_actual_spell_mana(self):
        s=Session(scene());start(s,'foe');before=deepcopy(s.vitals);mana=s.network.amounts['foe_mana']['blue'];r=s.resolve(cast())
        self.assertEqual(s.vitals,before);self.assertEqual(r['damage_applied'],0);self.assertEqual(s.network.amounts['foe_mana']['blue'],mana-1)

    def test_paid_miss_consumes_action_attack_channel_and_mana_without_buildup(self):
        s=Session(scene());start(s,'foe');mana=s.network.amounts['foe_mana']['blue'];r=s.resolve(cast(roll=1))
        self.assertTrue(r['committed']);self.assertFalse(r['hit']);self.assertEqual(s.network.amounts['foe_mana']['blue'],mana-1)
        self.assertTrue(s.budget('foe')['offensive_used']);self.assertEqual(s.budget('foe')['personal_channel_used'],1);self.assertEqual(s.sleep['pilot']['buildup'],0)

    def test_failed_spell_supply_or_contact_is_atomic(self):
        for mode in ('supply','access'):
            data=scene();e=cast()
            if mode=='supply':next(p for p in data['kernel']['engineering']['pools'] if p['id']=='foe_mana')['contents']=[]
            else:e['access_confirmed']=False
            s=Session(data);start(s,'foe');before=canonical(s.snapshot());self.assertFalse(s.resolve(e)['committed']);self.assertEqual(canonical(s.snapshot()),before)

    def test_advanced_sleep_blocks_pilot_commands_and_occupied_automatic_body(self):
        s=Session(scene(power=500));start(s,'foe');s.resolve(cast());end(s,'foe');start(s)
        self.assertEqual(s.sleep['pilot']['severity'],2);before=canonical(s.snapshot());self.assertFalse(s.resolve(operate())['committed']);self.assertEqual(canonical(s.snapshot()),before)

    def test_exit_or_remote_transition_never_cleanses_existing_condition(self):
        s=Session(scene());start(s,'foe');s.resolve(cast());end(s,'foe');start(s)
        r=s.resolve(dict(kind='control',id='exit',round=1,actor='pilot',machine='mech',mode='remote',occupied=False,access_confirmed=True))
        self.assertTrue(r['committed']);self.assertEqual(s.sleep['pilot']['severity'],1);self.assertEqual(s.sleep['mech']['severity'],1)

    def test_complete_cockpit_cover_blocks_direct_sleep_without_spending(self):
        s=Session(scene());start(s,'foe');before=canonical(s.snapshot());r=s.resolve(cast(target='pilot'))
        self.assertFalse(r['committed']);self.assertIn('complete cover',r['reason']);self.assertEqual(canonical(s.snapshot()),before)

    def test_direct_pilot_contact_uses_personal_hp_and_does_not_copy_to_shell(self):
        data=scene(mode='remote');s=Session(data);start(s,'foe');r=s.resolve(cast(target='pilot'))
        self.assertEqual(r['status_basis'],s.vitals['pilot']['maximum']);self.assertEqual(s.sleep['mech']['buildup'],0)

    def test_unoccupied_machine_sleep_is_rejected_without_biology_assumption(self):
        s=Session(scene(mode='remote'));start(s,'foe')
        with self.assertRaisesRegex(ValueError,'unoccupied'):s.resolve(cast())

    def test_actual_remote_controller_check_penalty_applies_once_without_copying_status(self):
        s=Session(scene(mode='remote'));before=s.interface('mech')['stats']['physical_accuracy'];start(s,'foe');s.resolve(cast(target='pilot'))
        self.assertEqual(s.sleep['pilot']['severity'],1);self.assertEqual(s.sleep['mech']['severity'],0)
        self.assertEqual(s.interface('mech')['stats']['physical_accuracy'],before-2)
        s.sleep['mech'].update(severity=1)
        self.assertEqual(s.interface('mech')['stats']['physical_accuracy'],before-2)

    def test_damage_wakes_already_unconscious_linked_bodies(self):
        s=Session(scene(power=500));start(s,'foe');s.resolve(cast());self.assertEqual(s.sleep['pilot']['severity'],2)
        s.damage('mech',1,False,[20,20]);self.assertEqual((s.sleep['pilot']['severity'],s.sleep['mech']['severity']),(0,0))

    def test_ordinary_shaking_requires_actual_other_ally_and_access(self):
        data=scene(power=500);data['kernel']['engineering']['entities'][1]['team']='blue';s=Session(data);start(s,'foe');s.resolve(cast());end(s,'foe');start(s,'foe',2)
        r=s.resolve(dict(kind='wake',id='shake',round=2,actor='foe',target='pilot',access_confirmed=True))
        self.assertTrue(r['committed']);self.assertEqual(s.budget('foe')['actions_remaining'],1);self.assertEqual(s.sleep['mech']['severity'],0)

    def test_buildup_expiry_does_not_cleanse_active_sleep(self):
        s=Session(scene());start(s,'foe');s.resolve(cast());end(s,'foe');start(s,'foe',5)
        self.assertEqual(s.sleep['pilot']['severity'],1)

    def test_advanced_sleep_uses_explicit_ten_round_minute(self):
        s=Session(scene(power=500));start(s,'foe');s.resolve(cast());end(s,'foe');start(s,'foe',10);self.assertEqual(s.sleep['pilot']['severity'],2)
        end(s,'foe',10);start(s,'foe',11);self.assertEqual(s.sleep['pilot']['severity'],0)

    def test_critical_status_doubles_once_and_uses_hero_hp_floor(self):
        s=Session(scene());s.vitals['mech']['hp']=1;start(s,'foe');r=s.resolve(cast(confirmation=20))
        self.assertEqual(r['status_basis'],92.5);self.assertEqual(s.sleep['mech']['buildup'],750)

    def test_hostile_spell_shares_actual_actors_one_offensive_allowance(self):
        s=Session(scene());start(s,'foe');s.resolve(cast(actions=1));before=canonical(s.snapshot())
        self.assertFalse(s.resolve(attack('second',actor='foe',body='foe',target='mech',weapon='foe_attack',actions=1))['committed']);self.assertEqual(canonical(s.snapshot()),before)

    def test_zero_power_does_not_rethreshold_or_refresh_existing_buildup(self):
        s=Session(scene(power=0));s.sleep['mech'].update(buildup=300,severity=0,refreshed=0);s.vitals['mech']['hp']=100
        start(s,'foe');before=deepcopy(s.sleep);r=s.resolve(cast());self.assertTrue(r['committed']);self.assertEqual(r['affected'],[]);self.assertEqual(s.sleep,before)

    def test_script_reports_source_policy_and_complete_receipts(self):
        data=dict(config_version=1,scene=scene(),events=[turn(),use()]);out=resolve_script(data)
        self.assertEqual(out['engine'],'body-interface-1');self.assertIn('pilot',out['receipts']['implants']);self.assertIn('engine_source_sha256',out['provenance'])


if __name__=='__main__':unittest.main()
