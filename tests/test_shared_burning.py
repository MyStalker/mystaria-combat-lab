from copy import deepcopy
from math import ceil
import unittest
from combat_lab.engine import canonical
from combat_lab.shared_burning import Session,resolve_script
from combat_lab.shared_burning_fixtures import scene,script,turn,condition,counter,operate


def start(s,actor='pilot',rnd=1):return s.resolve(turn(actor,rnd))
def end(s,actor='pilot',rnd=1,rolls=None):
    e=turn(actor,rnd,True,s.tick_roll_bodies(actor))
    if rolls:
        for row in e['tick_stability']:row['rolls']=list(rolls)
    return s.resolve(e)
def burn(s,body,amount):s.conditions[body].add('burning',amount,s.basis(body),max(1,s.round))
def apply(s,target='mech',source='fire',actor='foe',**kw):
    start(s,actor);r=s.resolve(condition(source=source,actor=actor,target=target,**kw));end(s,actor);return r


class SharedBurningTests(unittest.TestCase):
    def test_full_pure_power_and_shell_copy_have_no_immediate_damage(self):
        s=Session(scene());before=deepcopy(s.vitals);r=apply(s)
        self.assertEqual(r['buildup'],600);self.assertEqual(r['affected'],['mech','pilot']);self.assertEqual(s.vitals,before)
        self.assertEqual(s.conditions['pilot'].severity('burning'),1);self.assertEqual(s.guards['pilot']['state'],'dormant')

    def test_critical_doubles_buildup_once_without_an_incapacitation_discount(self):
        s=Session(scene());r=apply(s,confirmation=20)
        self.assertTrue(r['critical']);self.assertEqual(r['buildup'],1200);self.assertEqual(s.conditions['mech'].severity('burning'),2)
        start(s);self.assertTrue(s.resolve(operate())['committed'])

    def test_miss_pays_real_mp_and_offensive_commitment(self):
        s=Session(scene());start(s,'foe');before=s.network.amounts['foe_mana']['red'];r=s.resolve(condition(source='fire',roll=1))
        self.assertTrue(r['committed']);self.assertFalse(r['hit']);self.assertEqual(s.network.amounts['foe_mana']['red'],before-1)
        self.assertTrue(s.budget('foe')['offensive_used']);self.assertFalse(s.conditions['mech'].entries)

    def test_empty_supply_and_failed_access_are_atomic(self):
        for access in (True,False):
            s=Session(scene());start(s,'foe');s.network.amounts['foe_mana']['red']=0;before=canonical(s.snapshot())
            self.assertFalse(s.resolve(condition(source='fire',access_confirmed=access))['committed']);self.assertEqual(canonical(s.snapshot()),before)

    def test_personal_spell_channel_and_native_single_offense_are_real(self):
        data=scene();data['sources'][0]['cost']=100;s=Session(data);start(s,'foe');self.assertFalse(s.resolve(condition(source='fire'))['committed'])
        s=Session(scene());start(s);s.resolve(operate());r=s.resolve(condition(source='flame',actor='pilot',target='foe'))
        self.assertTrue(r['committed']);self.assertGreater(r['transaction']['mp'],0)
        self.assertFalse(s.resolve(condition('again',source='flame',actor='pilot',target='foe'))['committed'])

    def test_mounted_flame_has_energy_damage_and_full_rated_status_power(self):
        s=Session(scene());start(s);s.resolve(operate());before=s.vitals['foe']['hp'];r=s.resolve(condition(source='flame',actor='pilot',target='foe'))
        self.assertEqual(r['buildup'],200);self.assertLessEqual(s.vitals['foe']['hp'],before);self.assertGreater(r['damage_applied'],0)

    def test_missing_actual_hardware_rating_and_fire_qualification_reject(self):
        for mutate in (lambda d:d['sources'][1].update(power=201),lambda d:d.update(burning_qualified=['foe']),
            lambda d:d['requirements'].pop()):
            d=scene();mutate(d)
            if d['burning_qualified']==['foe']:
                s=Session(d);start(s,'foe');before=canonical(s.snapshot())
                with self.assertRaisesRegex(ValueError,'susceptible'):s.resolve(condition(source='fire'))
                self.assertEqual(canonical(s.snapshot()),before)
            else:
                with self.assertRaises(ValueError):Session(d)

    def test_first_tick_then_every_other_proper_turn_and_no_hp_escalation(self):
        s=Session(scene(mode='remote'));burn(s,'foe',s.basis('foe'))
        hp=s.vitals['foe']['hp'];tick=ceil(s.vitals['foe']['maximum']/3)
        for rnd,expected in ((1,tick),(2,0),(3,tick)):
            start(s,'foe',rnd);before=s.vitals['foe']['hp'];r=end(s,'foe',rnd)
            self.assertEqual(before-s.vitals['foe']['hp'],expected);self.assertEqual(len(r['burning_ticks']),int(bool(expected)))
            self.assertEqual(s.conditions['foe'].severity('burning'),1)

    def test_advanced_ticks_every_turn_and_can_be_absorbed_by_active_shimmer(self):
        s=Session(scene());burn(s,'pilot',2*s.basis('pilot'));s.guards['pilot']['state']='active';s.vitals['pilot']['hp']=0
        before=s.guards['pilot']['remaining'];tick=ceil(s.vitals['pilot']['maximum']/3)
        for rnd in (1,2):start(s,rnd=rnd);end(s,rnd=rnd)
        self.assertEqual(s.guards['pilot']['remaining'],before-2*tick);self.assertEqual(s.vitals['pilot']['hp'],0)

    def test_copied_body_ticks_use_independent_maxima_and_one_conserved_reserve(self):
        s=Session(scene());apply(s);s.guards['pilot']['state']='active';s.vitals['pilot']['hp']=s.vitals['mech']['hp']=0
        before=s.guards['pilot']['remaining'];start(s);r=end(s)
        self.assertEqual([t['body'] for t in r['burning_ticks']],['mech','pilot'])
        self.assertEqual(s.guards['pilot']['remaining'],before-ceil(370/3)-ceil(223/3))
        self.assertEqual(r['burning_ticks'][0]['guard_after'],r['burning_ticks'][1]['guard_before'])

    def test_repeated_or_unopened_turn_end_cannot_tick_or_spend_guard(self):
        s=Session(scene());burn(s,'pilot',s.basis('pilot'));before=canonical(s.snapshot())
        with self.assertRaises(ValueError):s.resolve(dict(turn(end=True),id='unopened'))
        self.assertEqual(canonical(s.snapshot()),before);start(s);end(s);before=canonical(s.snapshot())
        with self.assertRaises(ValueError):s.resolve(dict(turn(end=True),id='duplicate_end'))
        self.assertEqual(canonical(s.snapshot()),before)

    def test_exact_mechanical_stability_rolls_are_required_atomically(self):
        s=Session(scene());apply(s);start(s);before=canonical(s.snapshot())
        with self.assertRaisesRegex(ValueError,'exact actual'):s.resolve(turn(end=True))
        self.assertEqual(canonical(s.snapshot()),before)

    def test_tick_crossing_half_structural_hp_executes_actual_stability_failure(self):
        s=Session(scene());burn(s,'mech',s.basis('mech'));s.vitals['mech']['hp']=200;start(s)
        r=end(s,rolls=[1,1]);self.assertFalse(r['burning_ticks'][0]['stability']['success']);self.assertEqual(s.metrics['mech']['stability_failures'],1)
        self.assertTrue(s.disabled('mech'))

    def test_downgrade_restarts_next_proper_turn_without_refreshing_buildup(self):
        s=Session(scene());burn(s,'pilot',2*s.basis('pilot'));start(s);st=s.conditions['pilot'];refreshed=st.entries['burning']['refreshed']
        st.reduce('burning',s.basis('pilot')/4,s.basis('pilot'));self.assertEqual(st.severity('burning'),1)
        self.assertEqual(end(s)['burning_ticks'],[]);start(s,rnd=2);self.assertEqual(len(end(s,rnd=2)['burning_ticks']),1)
        self.assertEqual(st.entries['burning']['refreshed'],refreshed)

    def test_upgrade_phase_is_explicit_preserve_or_reset(self):
        for policy,due in (('preserve_test',False),('reset_test',True)):
            data=scene();data['policy']['upgrade_clock']=policy;s=Session(data);burn(s,'pilot',s.basis('pilot'));start(s);end(s)
            s.conditions['pilot'].add('burning',s.basis('pilot'),s.basis('pilot'),1)
            start(s,rnd=2);self.assertEqual(bool(end(s,rnd=2)['burning_ticks']),due)

    def test_on_turn_application_waits_for_next_proper_turn(self):
        s=Session(scene());start(s,'foe');burn(s,'foe',s.basis('foe'));self.assertFalse(end(s,'foe')['burning_ticks'])
        start(s,'foe',2);self.assertTrue(end(s,'foe',2)['burning_ticks'])

    def test_water_full_clear_prevents_ticks_and_consumes_actual_stock(self):
        s=Session(scene());apply(s);start(s);before=s.network.amounts['water_stock']['neutral'];r=s.resolve(counter(name='douse'))
        self.assertTrue(r['committed']);self.assertEqual(s.network.amounts['water_stock']['neutral'],before-1)
        self.assertNotIn('burning',s.conditions['pilot'].entries);self.assertNotIn('burning',s.conditions['mech'].entries);self.assertFalse(end(s)['burning_ticks'])

    def test_failed_water_attempt_still_pays_and_does_not_cure(self):
        s=Session(scene());apply(s);start(s);r=s.resolve(counter(name='douse',success_confirmed=False))
        self.assertTrue(r['committed']);self.assertEqual(s.network.amounts['water_stock']['neutral'],2);self.assertTrue(s.conditions['mech'].severity('burning'))
        self.assertEqual(len(end(s)['burning_ticks']),2)

    def test_water_exhaustion_is_atomic_and_unrelated_supply_rejects(self):
        s=Session(scene());apply(s);start(s);s.network.amounts['water_stock']['neutral']=0;before=canonical(s.snapshot())
        self.assertFalse(s.resolve(counter(name='douse'))['committed']);self.assertEqual(canonical(s.snapshot()),before)
        d=scene();d['counters'][0]['stock']='cure_stock'
        with self.assertRaises(ValueError):Session(d)

    def test_qualified_water_can_clear_latent_fire_under_declared_policy(self):
        s=Session(scene());burn(s,'pilot',1);start(s);self.assertTrue(s.resolve(counter(name='douse',target='pilot'))['committed']);self.assertNotIn('burning',s.conditions['pilot'].entries)

    def test_legitimate_ally_reduction_uses_current_standard_or_advanced_ratio(self):
        for severity in (1,2):
            s=Session(scene());burn(s,'mech',severity*s.basis('mech'));start(s);r=s.resolve(counter(name='fire_rescue'))
            self.assertEqual(r['reduction'],370/(4 if severity==2 else 2));self.assertEqual(s.conditions['mech'].severity('burning'),severity-1)

    def test_physical_self_reduction_is_not_a_free_dousing_counter(self):
        s=Session(scene());burn(s,'pilot',s.basis('pilot'));start(s)
        with self.assertRaisesRegex(ValueError,'requires an ally'):s.resolve(counter(name='fire_rescue',target='pilot'))

    def test_closed_cockpit_blocks_direct_pilot_but_remote_personal_basis_does_not_copy(self):
        s=Session(scene());start(s,'foe');self.assertFalse(s.resolve(condition(source='fire',target='pilot'))['committed'])
        s=Session(scene(mode='remote'));r=apply(s,target='pilot');self.assertEqual(r['status_basis'],223);self.assertFalse(s.conditions['mech'].entries)

    def test_leaving_shell_preserves_burning_and_already_open_body_clocks(self):
        s=Session(scene());apply(s);start(s);s.resolve(dict(kind='control',id='exit',round=1,actor='pilot',machine='mech',mode='remote',occupied=False,access_confirmed=True))
        r=end(s);self.assertEqual(len(r['burning_ticks']),2);self.assertEqual(s.conditions['mech'].severity('burning'),1)

    def test_remote_link_protects_actual_end_tick_then_expires(self):
        s=Session(scene(mode='remote'));start(s);s.command('mech');end(s)
        burn(s,'mech',s.basis('mech'));s.vitals['mech']['hp']=0;s.guards['pilot']['state']='active';before=s.guards['pilot']['remaining']
        start(s,rnd=2);r=end(s,rnd=2);self.assertTrue(r['burning_ticks']);self.assertNotIn('mech',s.links)
        self.assertLess(r['burning_ticks'][0]['guard_after']['remaining'],before)

    def test_tick_damage_wakes_sleep_without_curing_fire(self):
        s=Session(scene());s.sleep['pilot']=dict(buildup=600,severity=2,refreshed=1,until=11);burn(s,'pilot',s.basis('pilot'));start(s);end(s)
        self.assertEqual(s.sleep['pilot']['severity'],0);self.assertEqual(s.conditions['pilot'].severity('burning'),1)

    def test_ended_or_destroyed_body_does_not_receive_extra_ticks(self):
        s=Session(scene());burn(s,'mech',s.basis('mech'));start(s);s.machine_states['mech']['destroyed']=True
        self.assertEqual(end(s)['burning_ticks'],[])

    def test_fresh_trials_clear_owners_conditions_and_packet_metrics(self):
        s=Session(scene());apply(s);start(s);end(s);fresh=s.fresh()
        self.assertFalse(fresh.tick_owners);self.assertFalse(fresh.conditions['mech'].entries);self.assertEqual(fresh.metrics['mech']['burning_packet_total'],0)
        self.assertEqual(fresh.network.amounts['water_stock']['neutral'],3)

    def test_complete_script_receipts_preserve_explicit_gaps_and_source(self):
        r=resolve_script(script());self.assertEqual(r['engine'],'shared-burning-1');self.assertEqual(len(r['trace'][-1]['burning_ticks']),2)
        self.assertFalse(r['receipts']['canonical_legality_certified']);self.assertTrue(r['receipts']['burning_sources']);self.assertTrue(r['provenance']['engine_source_sha256'])
        self.assertTrue(any('Emergency status Break' in x for x in r['unsupported']))


if __name__=='__main__':unittest.main()
