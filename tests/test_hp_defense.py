from copy import deepcopy
from fractions import Fraction as F
from unittest.mock import patch
import unittest
from combat_lab.engine import canonical
from combat_lab.hp_defense import Session,PacketSession,prepare,trial
from combat_lab.hp_defense_fixtures import scene,plan,kernel,spatial
from combat_lab.hp_hardlight import Session as HardlightSession
from combat_lab.hp_area import Session as AreaSession
from combat_lab.hp_area_fixtures import wall
from tests.test_hp_hardlight import event,select,strike
from tests.test_hp_interception import activate,cast

def ready(d=None,field=True,light=True,target='pilot'):
    s=Session(d or scene(orders=False));event(s,'turn_start')
    if field:assert activate(s,target=target,mode=s.barriers['ward']['mode'])['committed']
    if light:assert select(s,armor='medium',shield='medium')['committed']
    event(s,'turn_end');event(s,'turn_start','foe')
    return s

def burst(s,roll=20,confirmation=1,center=(2,5,0),launcher=False):
    kw=dict(center=list(center),roll=roll,confirmation=confirmation,target_rolls=[dict(body=b,rolls=[20,20]) for b in s.entities])
    return event(s,'launcher_fire' if launcher else 'grenade_throw','foe',**dict(kw,**(dict(launcher='launcher',slot=0) if launcher else dict(grenade='blast'))))

def bank(s,pool='barrier_power',color='white'):return s.network.amounts[pool][color]
def recipient(r,body='pilot'):return next(t for t in r['recipients'] if t['body']==body)
def buildup(s,name='freeze'):return s.conditions['pilot'].entries.get(name,{}).get('buildup',0)

class DefenseTests(unittest.TestCase):
    def test_physical_burst_uses_br_then_armor_then_finite_shield_once(self):
        s=ready();r=burst(s);p=recipient(r)
        self.assertEqual(p['barrier_interception']['raw_after'],250)
        self.assertEqual(p['damage'],219)
        self.assertEqual(p['hardlight_shield']['absorbed'],100)
        self.assertEqual(p['hardlight_shield']['overflow'],119)
        self.assertEqual(bank(s),6);self.assertEqual(bank(s,'hl_power'),44)
        self.assertEqual(s.metrics['pilot']['barrier_area_intercepts'],1)
        self.assertEqual(s.metrics['pilot']['hardlight_absorbed'],100)

    def test_amplifier_economizer_dual_burst_pay_the_complete_enhanced_tariff(self):
        for output,raw,bank_value in [('amplifier',225,F('5.25')),('economizer',255,F('6.375')),('dual_field',250,F('4.5'))]:
            with self.subTest(output=output):
                s=ready(scene(output=output,orders=False));p=recipient(burst(s))
                self.assertEqual(p['barrier_interception']['raw_after'],raw)
                self.assertEqual(bank(s),bank_value)
                self.assertEqual(p['hardlight_shield']['overflow'],raw-31-100)
                self.assertEqual(s.metrics['pilot']['barrier_intercepts'],1)

    def test_author_approved_amplifier_economizer_policy_multiplies_and_defaults_reject(self):
        d=scene(output=('amplifier','economizer'),orders=False)
        with self.assertRaisesRegex(ValueError,'unresolved stacking'):Session(d)
        d['policy']['enhancements']='amplifier_times_economizer_multiplicative_author_approved_2026_12_10'
        s=Session(d);b=s.barriers['ward'];self.assertEqual(s.field_outputs['ward'],'amplifier+economizer')
        self.assertEqual((s.field_rating(b),s.field_cost(b)),(F(135,2),F(27,32)))
        d=scene(output=('amplifier','dual_field'),orders=False);d['policy']['enhancements']='amplifier_times_economizer_multiplicative_author_approved_2026_12_10'
        with self.assertRaisesRegex(ValueError,'unresolved stacking'):Session(d)

    def test_launcher_routes_through_same_snapshot_without_creating_stock(self):
        s=ready(scene(kind='launcher',orders=False));before=s.grenades['blast']['quantity']
        r=burst(s,launcher=True);self.assertTrue(r['committed'])
        self.assertEqual(recipient(r)['hardlight_shield']['overflow'],119)
        self.assertEqual(s.grenades['blast']['quantity'],before-1);self.assertIsNone(s.launchers['launcher']['slots'][0])
        self.assertEqual(s.metrics['foe']['launcher_shots'],1);self.assertEqual(s.metrics['foe']['attempts'],1)
        self.assertTrue(s.budget('foe')['offensive_used']);self.assertEqual(s.budget('foe')['actions_remaining'],1)

    def test_half_damage_miss_keeps_native_packet_and_pays_no_field_hit_cost(self):
        s=ready();p=recipient(burst(s,roll=1))
        self.assertFalse(p['check']['hit']);self.assertIsNone(p['barrier_interception'])
        self.assertEqual(p['damage'],134);self.assertEqual(p['hardlight_shield']['overflow'],34)
        self.assertEqual(bank(s),F('6.75'));self.assertEqual(s.metrics['pilot']['barrier_intercepts'],0)

    def test_anti_infantry_miss_does_not_deplete_shield(self):
        s=ready(scene(variant='anti_infantry',orders=False));p=recipient(burst(s,roll=1))
        self.assertEqual(p['damage'],0);self.assertEqual(s.hardlight_states['hl_shield']['shield_hp'],100)
        self.assertEqual(bank(s),F('6.75'))

    def test_center_inside_body_has_no_crossing_shield_or_field(self):
        s=ready();p=recipient(burst(s,center=(1,5,0)))
        self.assertIsNone(p['barrier_interception']);self.assertIsNone(p['hardlight_shield'])
        self.assertEqual(s.hardlight_states['hl_shield']['shield_hp'],100)
        self.assertEqual(p['damage'],269);self.assertEqual(bank(s),F('6.75'))

    def test_energy_field_does_not_gain_physical_br_but_hardlight_still_works(self):
        d=scene(orders=False);d['interception']['projection']['barrier']['barriers'][0]['mode']='energy'
        s=ready(d);p=recipient(burst(s))
        self.assertIsNone(p['barrier_interception']);self.assertEqual(p['hardlight_shield']['overflow'],169)
        self.assertEqual(bank(s),F('6.75'))

    def test_unpayable_field_hit_passes_to_armor_and_shield_without_partial_debit(self):
        s=ready();s.network.amounts['barrier_power']['white']=F('.1')
        p=recipient(burst(s));self.assertFalse(p['barrier_interception']['paid'])
        self.assertEqual(bank(s),F('.1'));self.assertEqual(p['hardlight_shield']['overflow'],169)

    def test_native_exception_rolls_back_every_recipient_fuel_stock_and_shield(self):
        s=ready();before=deepcopy(dict(amounts=s.network.amounts,grenades=s.grenades,vitals=s.vitals,guards=s.guards,
            fields=s.barrier_states,shields=s.hardlight_states,budgets=s.budgets,metrics=s.metrics))
        with patch.object(HardlightSession,'damage',side_effect=ValueError('body pipeline failure')):
            with self.assertRaises(ValueError):burst(s)
        after=dict(amounts=s.network.amounts,grenades=s.grenades,vitals=s.vitals,guards=s.guards,
            fields=s.barrier_states,shields=s.hardlight_states,budgets=s.budgets,metrics=s.metrics)
        self.assertEqual(before,after)

    def test_one_application_per_actual_multi_cell_recipient(self):
        d=scene(orders=False);next(b for b in spatial(d)['bodies'] if b['body']=='foe2')['width']=2
        s=ready(d);r=burst(s)
        self.assertEqual(sum(t['body']=='foe2' for t in r['recipients']),1)
        self.assertEqual(s.metrics['foe2']['blast_exposures'],1)

    def test_native_stonewall_snapshot_stops_same_blast_even_when_destroyed(self):
        d=scene(orders=False);a=d['interception']['projection']['barrier']['launcher']['area']
        a['grenades'][0]['radius_cells']=4;a['walls']=[wall([[3,5,0]],hp=1)]
        s=ready(d);r=burst(s,center=(4,5,0))
        self.assertNotIn('pilot',[t['body'] for t in r['recipients']]);self.assertEqual(s.walls['stonewall']['remaining'],0)
        self.assertEqual(bank(s),F('6.75'));self.assertEqual(s.hardlight_states['hl_shield']['shield_hp'],100)

    def test_owner_defeat_in_same_blast_does_not_retroactively_unpay_ally_field(self):
        s=ready(target='foe2');s.vitals['pilot']['hp']=1;s.guards['pilot'].update(state='depleted',remaining=0)
        def owner_first(this,gid,center):
            out=AreaSession.preview(this,gid,center);out['entities'].sort(key=lambda r:r['body']!='pilot');return out
        with patch.object(PacketSession,'preview_area',owner_first):r=burst(s)
        self.assertFalse(s.alive('pilot'));self.assertTrue(recipient(r,'foe2')['barrier_interception']['paid'])
        self.assertEqual(recipient(r,'foe2')['barrier_interception']['raw_after'],250)
        self.assertFalse(s.barrier_states['ward']['active'])

    def test_direct_weapon_and_hybrid_use_same_hp_shield_without_double_br(self):
        s=ready(scene(kind='weapon',orders=False));r=strike(s)
        self.assertTrue(r['committed']);self.assertTrue(r['barrier_interception']['paid'])
        self.assertEqual(r['hardlight_shield']['overflow'],r['damage']-100)
        h=ready(scene(kind='hybrid',output='dual_field',orders=False));r=cast(h,'freeze',target='pilot',actions=1,confirmation=1)
        self.assertTrue(r['barrier_interception']['paid']);self.assertTrue(r['barrier_interception']['status_eligible'])
        self.assertGreater(r['hardlight_shield']['absorbed'],0)
        self.assertEqual(h.metrics['pilot']['barrier_intercepts'],1)
        self.assertEqual(bank(h),F('4.5'))

    def test_shield_reduces_hybrid_hp_without_erasing_buildup(self):
        with_shield=ready(scene(kind='hybrid',output='dual_field',orders=False))
        without=ready(scene(kind='hybrid',output='dual_field',orders=False))
        without.hardlight_states['hl_shield']['form']=None
        a=cast(with_shield,'freeze',target='pilot',actions=1,confirmation=1)
        b=cast(without,'freeze',target='pilot',actions=1,confirmation=1)
        self.assertEqual(buildup(with_shield),buildup(without))
        self.assertEqual(a['barrier_interception']['status_packets'],b['barrier_interception']['status_packets'])
        self.assertEqual(with_shield.metrics['pilot']['barrier_intercepts'],1)

    def test_energy_hybrid_has_no_standard_hardlight_shield_or_armor(self):
        s=ready(scene(kind='energy',output='dual_field',orders=False));hp=s.hardlight_states['hl_shield']['shield_hp']
        r=cast(s,'freeze',target='pilot',actions=1,confirmation=1)
        self.assertTrue(r['barrier_interception']['paid']);self.assertIsNone(r['hardlight_shield'])
        self.assertEqual(s.hardlight_states['hl_shield']['shield_hp'],hp)

    def test_physical_direct_miss_spends_no_interception_or_shield_hp(self):
        s=ready(scene(kind='weapon',orders=False));r=strike(s,roll=1)
        self.assertFalse(r['hit']);self.assertIsNone(r['barrier_interception'])
        self.assertEqual(s.hardlight_states['hl_shield']['shield_hp'],100);self.assertEqual(bank(s),F('6.75'))

    def test_continuing_status_damage_is_not_retroactively_intercepted(self):
        s=ready();before=bank(s);hp=s.hardlight_states['hl_shield']['shield_hp']
        s.damage('pilot',10,False,[20,20])
        self.assertEqual(bank(s),before);self.assertEqual(s.hardlight_states['hl_shield']['shield_hp'],hp)

    def test_projected_field_consumes_real_hand_during_loadout_change(self):
        s=Session(scene(orders=False));event(s,'turn_start');activate(s,target='pilot')
        with self.assertRaisesRegex(ValueError,'hands'):select(s,weapon='sword',shield='medium')
        self.assertEqual(bank(s,'hl_power'),45)
        self.assertTrue(select(s,shield='medium')['committed'])

    def test_loadout_hands_block_later_field_activation_without_spending(self):
        s=Session(scene(orders=False));event(s,'turn_start');select(s,weapon='sword',shield='medium')
        before=bank(s);r=activate(s,target='pilot')
        self.assertFalse(r['committed']);self.assertEqual(bank(s),before);self.assertEqual(s.budget('pilot')['actions_remaining'],1)

    def test_held_grenade_prevents_two_handed_equipment_configuration(self):
        d=scene(orders=False);d['interception']['projection']['barrier']['launcher']['area']['grenades'][0]['body']='pilot'
        s=Session(d);event(s,'turn_start')
        with self.assertRaisesRegex(ValueError,'hands'):select(s,weapon='greatsword')
        self.assertEqual(bank(s,'hl_power'),45)

    def test_owner_start_completes_both_controls_before_own_ordnance(self):
        from combat_lab.encounter_random import Rolls
        d=scene();a=d['interception']['projection']['barrier']['launcher']['area']
        a['grenades'][0].update(body='pilot',held=False)
        a['orders']=[dict(body='pilot',round=1,grenade='blast',center=[2,5,0],draw=True)]
        d['hardlight']['orders'][0]['controls'][0]['selections']=[dict(projector='hl_armor',form='medium')]
        s=Session(d);s.rolls=Rolls(42,0,spatial(d)['encounter']['teams'])
        r=event(s,'turn_start')
        self.assertTrue(s.barrier_states['ward']['active']);self.assertEqual(s.hardlight_states['hl_armor']['form'],'medium')
        self.assertEqual(s.budget('pilot')['actions_remaining'],0)
        self.assertEqual(s.grenades['blast']['quantity'],2);self.assertFalse(s.grenades['blast']['held'])
        self.assertTrue(all(not row['result']['committed'] for row in r['ordnance_actions']))

    def test_later_unpayable_hardlight_upkeep_removes_shield_but_preserves_field(self):
        s=ready();event(s,'turn_end','foe');s.network.amounts['hl_power']['white']=F('.1')
        event(s,'turn_start',rnd=2)
        self.assertTrue(s.barrier_states['ward']['active']);self.assertIsNone(s.hardlight_states['hl_shield']['form'])
        self.assertEqual(bank(s,'hl_power'),F('.1'));self.assertEqual(bank(s),6)

    def test_actual_projection_link_can_end_after_shared_mode_movement(self):
        s=ready(target='foe2');event(s,'turn_end','foe');event(s,'turn_start',rnd=2)
        r=event(s,'move',rnd=2,body='pilot',destination=[9,5,0],mode='dash')
        self.assertTrue(r['committed']);self.assertFalse(s.barrier_states['ward']['active'])
        self.assertEqual(s.hardlight_states['hl_shield']['form'],'medium')

    def test_grip_qualified_launcher_cannot_be_used_with_full_projected_hands(self):
        d=scene(kind='launcher',orders=False);k=kernel(d);l=d['interception']['projection']['barrier']['launcher']
        l['launchers'][0]['body']='pilot';l['area']['grenades'][0]['body']='pilot'
        next(a for a in k['engineering']['assemblies'] if a['id']=='burst_gear')['owner']='pilot'
        next(x for x in k['loadouts'] if x['equipment']=='burst_equipment')['actor']='pilot'
        foe=next(c['build'] for c in k['characters'] if c['build']['id']=='foe')
        pilot=next(c['build'] for c in k['characters'] if c['build']['id']=='pilot')
        gear=next(g for g in foe['equipment'] if g['id']=='burst_equipment');foe['equipment'].remove(gear);pilot['equipment'].append(gear)
        s=Session(d);event(s,'turn_start');activate(s,target='pilot');select(s,shield='medium')
        event(s,'turn_end');event(s,'turn_start',rnd=2)
        before=s.grenades['blast']['quantity'];r=event(s,'launcher_fire',rnd=2,launcher='launcher',slot=0,center=[2,5,0],roll=20,confirmation=1,target_rolls=[dict(body=b,rolls=[20,20]) for b in s.entities])
        self.assertFalse(r['committed']);self.assertIn('grips',r['reason']);self.assertEqual(s.grenades['blast']['quantity'],before)
        self.assertEqual(s.budget('pilot')['actions_remaining'],2)

    def test_missing_or_forged_enhancement_and_missing_launcher_grips_reject(self):
        d=scene(output='amplifier');d['enhancements'][0]['devices']=[]
        with self.assertRaises(ValueError):Session(d)
        d=scene(output='economizer');next(c for c in kernel(d)['engineering']['components'] if c['id']=='ward_economizer')['ratings'][0]['value']=99
        with self.assertRaises(ValueError):Session(d)
        d=scene(kind='launcher');d['launcher_grips']=[]
        with self.assertRaises(ValueError):Session(d)

    def test_free_field_switch_requires_real_shaper_and_dual_never_discounts(self):
        s=Session(scene(orders=False));event(s,'turn_start');activate(s,target='pilot');event(s,'turn_end');event(s,'turn_start',rnd=2)
        r=event(s,'projection_mode',rnd=2,barrier='ward',mode='energy',free=True)
        self.assertFalse(r['committed'])
        s=Session(scene(orders=False,shaper=True));event(s,'turn_start');activate(s,target='pilot');event(s,'turn_end');event(s,'turn_start',rnd=2)
        self.assertTrue(event(s,'projection_mode',rnd=2,barrier='ward',mode='energy',free=True)['committed'])

    def test_read_only_area_and_loadout_queries_leave_live_state_unchanged(self):
        s=Session(scene());before=deepcopy((s.hardlight_states,s.barrier_states,s.network.amounts,s.budgets,s.used))
        self.assertTrue(s.preview_area('blast',[2,5,0])['entities'])
        self.assertEqual(s.preview('loadout',[dict(projector='hl_shield',form='medium')])['mp_per_round'],.5)
        self.assertEqual((s.hardlight_states,s.barrier_states,s.network.amounts,s.budgets,s.used),before)

    def test_trial_freshness_resets_both_fields_and_finite_shields(self):
        s=ready(scene(output='amplifier',orders=False));burst(s);fresh=s.fresh()
        self.assertEqual(bank(fresh),F('7.5'));self.assertEqual(bank(fresh,'hl_power'),45)
        self.assertFalse(fresh.barrier_states['ward']['active']);self.assertTrue(all(st['form'] is None for st in fresh.hardlight_states.values()))
        self.assertIs(fresh.conditions['pilot'].session,fresh)

    def test_even_trials_work_bounds_and_unknown_spell_area_reject(self):
        for key,val in [('trials',3),('max_work',1)]:
            p=plan();p[key]=val
            with self.assertRaises(ValueError):prepare(p)
        d=scene();d['spell_area']={}
        with self.assertRaises(ValueError):Session(d)

if __name__=='__main__':unittest.main()
