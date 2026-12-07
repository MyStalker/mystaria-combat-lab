from copy import deepcopy
from fractions import Fraction
from unittest.mock import patch
import unittest
from combat_lab.engine import canonical
from combat_lab.hp_hardlight import Session, RATES, MULTIPLIERS, prepare
from combat_lab.hp_hardlight_fixtures import scene, plan, kernel
from combat_lab.hp_spatial import Session as SpatialSession

def event(s,kind,actor='pilot',rnd=1,**kw):
    if kind=='turn_end':kw.setdefault('tick_stability',[dict(body=b,rolls=[20,20]) for b in s.tick_roll_bodies(actor)])
    return s.resolve(dict(kind=kind,id='e_'+str(len(s.used)),actor=actor,round=rnd,**kw))

def select(s,**choices):
    return event(s,'hardlight_control',rig='loadout',selections=[dict(projector='hl_'+k,form=v) for k,v in choices.items()])

def ready(**choices):
    s=Session(scene(orders=False));event(s,'turn_start')
    assert select(s,**(choices or dict(armor='medium',shield='medium',weapon='sword')))['committed']
    return s

def strike(s,actor='foe',target='pilot',weapon='foe_attack',roll=20):
    return event(s,'attack',actor,body=actor,target=target,weapon=weapon,actions=1,
        access_confirmed=True,roll=roll,confirmation=roll,stability_rolls=[20,20],anchor=None)

def mana(s):return s.network.amounts['hl_power']['white']

class HardlightTests(unittest.TestCase):
    def test_qv_personal_three_medium_loadout_actually_lasts_thirty_turns(self):
        s=ready()
        for turn in range(2,31):
            event(s,'turn_end',rnd=turn-1);event(s,'turn_start',rnd=turn)
        self.assertEqual(mana(s),0)
        self.assertTrue(all(st['form'] is not None for st in s.hardlight_states.values()))
        event(s,'turn_end',rnd=30);event(s,'turn_start',rnd=31)
        self.assertTrue(all(st['form'] is None for st in s.hardlight_states.values()))
        self.assertEqual(s.metrics['pilot']['hardlight_mp_spent'],45)

    def test_one_qi_handheld_projector_exhausts_exactly_after_ninety_fractional_turns(self):
        s=Session(scene(orders=False,quality=1,size='handheld'));event(s,'turn_start')
        r=select(s,armor='medium');self.assertEqual(r['transaction']['mp_exact'],[1,12])
        for turn in range(2,91):
            event(s,'turn_end',rnd=turn-1);event(s,'turn_start',rnd=turn)
        self.assertEqual(mana(s),0)
        self.assertEqual(s.network.amounts['hl_waste']['neutral'],Fraction('7.5'))
        event(s,'turn_end',rnd=90);event(s,'turn_start',rnd=91)
        self.assertIsNone(s.hardlight_states['hl_armor']['form'])

    def test_one_action_activates_three_actual_projectors_and_pays_real_hex(self):
        s=ready();self.assertEqual(mana(s),Fraction('43.5'))
        self.assertEqual(s.network.amounts['hl_waste']['neutral'],Fraction('1.5'))
        self.assertEqual(s.budget('pilot')['actions_remaining'],1)
        self.assertFalse(s.budget('pilot')['offensive_used'])
        self.assertEqual(sum(st['form'] is not None for st in s.hardlight_states.values()),3)

    def test_independent_classes_and_inactive_projectors_change_actual_rate(self):
        s=Session(scene(orders=False))
        self.assertEqual(s.preview('loadout',[dict(projector='hl_armor',form='heavy'),dict(projector='hl_weapon',form='sword')])['mp_per_round'],1.25)
        self.assertEqual(s.preview('loadout',[dict(projector='hl_armor',form='medium')])['mp_per_round'],.5)
        self.assertEqual(mana(s),45)

    def test_each_owner_turn_pays_exact_complete_upkeep_once(self):
        s=ready();event(s,'turn_end');event(s,'turn_start',rnd=2)
        self.assertEqual(mana(s),42)
        self.assertEqual(s.metrics['pilot']['hardlight_upkeeps'],1)
        with self.assertRaises(ValueError):event(s,'turn_start',rnd=2)
        self.assertEqual(mana(s),42)

    def test_shield_is_finite_with_real_overflow_and_zero_per_hit_mana(self):
        s=ready();event(s,'turn_end');event(s,'turn_start','foe')
        native=deepcopy(s);bank=mana(s);r=strike(s)
        self.assertTrue(r['committed']);self.assertTrue(r['hit'])
        shield=r['hardlight_shield'];self.assertEqual(shield['absorbed'],100)
        self.assertEqual(shield['remaining'],0);self.assertGreater(shield['overflow'],0)
        SpatialSession.damage(native,'pilot',shield['overflow'],r['critical'],[20,20])
        self.assertEqual(s.vitals,native.vitals);self.assertEqual(s.guards,native.guards)
        self.assertEqual(mana(s),bank);self.assertEqual(shield['per_hit_mp'],0)
        self.assertEqual(s.hardlight_states['hl_shield']['form'],'medium')

    def test_next_paid_owner_turn_refreshes_shield(self):
        s=ready();s.hardlight_states['hl_shield']['shield_hp']=3
        event(s,'turn_end');event(s,'turn_start',rnd=2)
        self.assertEqual(s.hardlight_states['hl_shield']['shield_hp'],100)
        self.assertEqual(mana(s),42)

    def test_reshaping_does_not_refresh_or_raise_remaining_shield_hp(self):
        s=ready();s.hardlight_states['hl_shield']['shield_hp']=7
        r=select(s,shield='heavy');self.assertTrue(r['committed'])
        self.assertEqual(s.hardlight_states['hl_shield']['shield_hp'],7)
        self.assertEqual(r['transaction']['mp'],.25)
        self.assertEqual(s.budget('pilot')['actions_remaining'],0)

    def test_deactivation_reactivation_does_not_refresh_same_turn(self):
        s=ready(shield='medium');s.hardlight_states['hl_shield']['shield_hp']=4
        select(s,shield=None);self.assertEqual(mana(s),Fraction('44.5'))
        s.budgets[(1,'pilot')]['actions_remaining']=1 # Explicit extra-action probe, not an engine grant.
        select(s,shield='medium');self.assertEqual(s.hardlight_states['hl_shield']['shield_hp'],4)
        self.assertEqual(mana(s),44)

    def test_two_handed_form_and_separate_shield_reject_without_debit(self):
        s=ready();before=mana(s);state=deepcopy(s.hardlight_states)
        with self.assertRaises(ValueError):select(s,weapon='greatsword')
        self.assertEqual(mana(s),before);self.assertEqual(s.hardlight_states,state)

    def test_weapon_can_switch_to_shield_but_cannot_duplicate_shields(self):
        s=ready();before=mana(s)
        with self.assertRaises(ValueError):select(s,weapon='shield')
        self.assertEqual(mana(s),before)
        self.assertTrue(select(s,shield=None,weapon='shield')['committed'])
        self.assertFalse(strike(s,'pilot','foe','pilot_attack')['committed'])

    def test_two_handed_weapon_uses_native_reference_ap_and_damage(self):
        s=ready(weapon='greatsword');native=s.characters['pilot']['profiles']
        raw=next(p['raw_damage'] for p in native if p['id']=='hl_heavy')
        r=strike(s,'pilot','foe','pilot_attack')
        self.assertTrue(r['committed']);self.assertEqual(r['raw_damage'],raw)
        self.assertEqual(s.weapons['pilot_attack']['ap'],28) # Immutable native definition restored.
        self.assertTrue(s.budget('pilot')['offensive_used'])

    def test_projection_and_melee_reach_gate_native_attack(self):
        s=ready(weapon='sword');s.positions['foe']=(6,5,0)
        bank=mana(s);r=strike(s,'pilot','foe','pilot_attack')
        self.assertFalse(r['committed']);self.assertEqual(mana(s),bank)
        self.assertFalse(s.budget('pilot')['offensive_used'])

    def test_inactive_weapon_has_no_free_fallback(self):
        s=Session(scene(orders=False));event(s,'turn_start')
        self.assertFalse(strike(s,'pilot','foe','pilot_attack')['committed'])
        self.assertEqual(s.metrics['pilot']['attempts'],0)

    def test_projected_armor_preserves_training_and_stronger_worn_layer(self):
        d=scene(orders=False);k=kernel(d);b=next(c['build'] for c in k['characters'] if c['build']['id']=='pilot')
        b['equipment'][0]['armor']=120;d['rigs'][0]['armor_equipment']=[b['equipment'][0]['id']]
        s=Session(d);base=s.interface('pilot')['stats']['armor'];event(s,'turn_start');select(s,armor='medium')
        self.assertEqual(s.interface('pilot')['stats']['armor'],base)
        s2=ready(armor='medium');self.assertEqual(s2.interface('pilot')['stats']['armor'],s2.characters['pilot']['stats']['armor']+40)
        self.assertEqual(s2.interface('pilot')['stats']['energy_resistance'],s2.characters['pilot']['stats']['energy_resistance'])

    def test_low_activation_fuel_is_atomic_with_no_spent_action(self):
        s=Session(scene(orders=False));event(s,'turn_start');s.network.amounts['hl_power']['white']=Fraction(1)
        before=deepcopy(s.network.amounts);r=select(s,armor='medium',shield='medium',weapon='sword')
        self.assertFalse(r['committed']);self.assertEqual(s.network.amounts,before)
        self.assertEqual(s.budget('pilot')['actions_remaining'],2)
        self.assertTrue(all(st['form'] is None for st in s.hardlight_states.values()))

    def test_unpayable_later_upkeep_ends_all_equipment_without_partial_debit(self):
        s=ready();s.network.amounts['hl_power']['white']=Fraction(1);event(s,'turn_end');event(s,'turn_start',rnd=2)
        self.assertEqual(mana(s),1)
        self.assertTrue(all(st['form'] is None for st in s.hardlight_states.values()))
        self.assertEqual(s.interface('pilot')['stats']['armor'],s.characters['pilot']['stats']['armor'])

    def test_competing_draw_uses_same_actual_discharge_budget(self):
        s=Session(scene(orders=False));event(s,'turn_start')
        s.network.execute(dict(id='other',step=1,actor='pilot',reason='competing qualified hardware test',operations=[dict(kind='consume',pool='hl_power',color='white',amount=17,waste=[])]))
        before=mana(s);r=select(s,armor='medium',shield='medium',weapon='sword')
        self.assertFalse(r['committed']);self.assertEqual(mana(s),before)

    def test_native_failure_rolls_back_candidate_fuel_and_equipment(self):
        s=ready(weapon='sword');bank=mana(s);hp=deepcopy(s.vitals)
        with patch.object(SpatialSession,'attack',side_effect=ValueError('native packet failure')):
            with self.assertRaises(ValueError):strike(s,'pilot','foe','pilot_attack')
        self.assertEqual(s.vitals,hp);self.assertEqual(mana(s),bank)
        self.assertEqual(s.weapons['pilot_attack']['profile'],'main')

    def test_form_uses_only_its_actual_governing_requirement(self):
        d=scene(orders=False);f=d['rigs'][0]['projectors'][0]['forms'][0];f['minimum']=100000
        s=Session(d);event(s,'turn_start')
        with self.assertRaises(ValueError):select(s,armor='medium')
        self.assertEqual(mana(s),45)

    def test_missing_or_duplicate_mount_focus_and_wrong_quality_reject(self):
        mutations=[lambda r:r['projectors'][1].update(mount=r['projectors'][0]['mount']),
            lambda r:r['projectors'][0].update(focuser='missing'),lambda r:r.update(fabrication_mount_allowance=2)]
        for mutate in mutations:
            d=scene();mutate(d['rigs'][0])
            with self.assertRaises(ValueError):Session(d)
        d=scene();next(c for c in kernel(d)['engineering']['components'] if c['id']=='hl_armor')['quality']=1
        with self.assertRaises(ValueError):Session(d)

    def test_missing_real_power_connection_rejects(self):
        d=scene();a=next(a for a in kernel(d)['engineering']['assemblies'] if a['id']=='hl_assembly')
        a['connections']=[c for c in a['connections'] if not(c['kind']=='power' and c['target']=='hl_shield_module')]
        with self.assertRaises(ValueError):Session(d)

    def test_magic_handling_unsupported_is_explicit(self):
        d=scene();d['rigs'][0]['projectors'][0]['forms'][0]['governing']='magic_handling'
        with self.assertRaisesRegex(ValueError,'Magic Handling'):Session(d)

    def test_fresh_trial_resets_fuel_hp_equipment_and_metrics(self):
        s=ready();s.hardlight_states['hl_shield']['shield_hp']=1;fresh=s.fresh()
        self.assertEqual(mana(fresh),45);self.assertTrue(all(st['form'] is None for st in fresh.hardlight_states.values()))
        self.assertEqual(fresh.metrics['pilot']['hardlight_mp_spent'],0)

    def test_owner_defeat_ends_projected_equipment(self):
        s=ready();s.guards['pilot']['state']='depleted';s.guards['pilot']['remaining']=0;s.vitals['pilot']['hp']=0
        event(s,'turn_end');self.assertTrue(all(st['form'] is None for st in s.hardlight_states.values()))

    def test_even_trials_work_limits_and_unknown_properties_reject(self):
        for key,val in [('trials',3),('max_work',1)]:
            p=plan();p[key]=val
            with self.assertRaises(ValueError):prepare(p)
        d=scene();d['free_projectiles']=True
        with self.assertRaises(ValueError):Session(d)

    def test_unmodified_spatial_engine_still_executes_original_scene(self):
        from combat_lab.hp_spatial_fixtures import scene as old_scene
        from combat_lab.hp_spatial import trial
        d=old_scene(orders=False);a=trial(SpatialSession(d),d,42,0,1,False,lambda:True)
        b=trial(SpatialSession(d),d,42,0,1,False,lambda:True)
        self.assertEqual(canonical(a),canonical(b));self.assertNotIn('hardlight',canonical(a))

if __name__=='__main__':unittest.main()
