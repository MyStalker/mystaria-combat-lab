from copy import deepcopy
from math import ceil,floor
from types import MethodType
import unittest
from combat_lab.hp_interception import Session,prepare,trial,F
from combat_lab.hp_interception_fixtures import scene,area_scene_control,launcher_scene_control,sonic_scene,plan
from combat_lab.hp_launcher import Session as OldSession,trial as old_trial
from combat_lab.hp_spatial_fixtures import column
from tests.test_hp_projection import second_projector


def spatial(d):return d['projection']['barrier']['launcher']['area']['spatial']
def kernel(d):return spatial(d)['encounter']['scene']['shared']['body']['kernel']
def event(s,kind,actor='pilot',rnd=None,**kw):
    if kind=='turn_end':kw.setdefault('tick_stability',[dict(body=b,rolls=[20,20]) for b in s.tick_roll_bodies(actor)])
    return s.resolve(dict(kind=kind,id='i_'+str(len(s.used)),round=rnd or max(1,s.round),actor=actor,**kw))
def activate(s,target='foe2',mode=None,barrier='ward',actor='pilot'):
    return event(s,'projection_activate',actor,barrier=barrier,target=target,willing_confirmed=True,mode=mode or s.barriers[barrier]['mode'])
def mana(s):return float(s.network.amounts['barrier_power']['white'])
def ready(d=None,mode=None):
    s=Session(d or scene(orders=False));event(s,'turn_start');activate(s,mode=mode);event(s,'turn_end');event(s,'turn_start','foe');return s
def cast(s,source='fire',roll=20,confirmation=1,actor='foe',target='foe2',actions=2):
    return event(s,'condition_attack',actor,source=source,target=target,actions=actions,roll=roll,confirmation=confirmation,
        access_confirmed=True,binding_part='arm' if source=='binding' else None,stability_rolls=[20,20])
def throw(s,roll=20,confirmation=1,center=(4,5,0),launcher=False):
    kw=dict(roll=roll,confirmation=confirmation,center=list(center),target_rolls=[dict(body=b,rolls=[20,20]) for b in sorted(s.entities)])
    return event(s,'launcher_fire' if launcher else 'grenade_throw','foe',**(dict(launcher='launcher',slot=0) if launcher else dict(grenade='blast')),**kw)
def recipient(r,body='foe2'):return next(x for x in r['recipients'] if x['body']==body)
def status_amount(s,name):return s.conditions['foe2'].entries.get(name,{}).get('buildup',0)
def low_binding():
    d=scene(source='binding',delivery='pure',orders=False)
    b=next(c['build'] for c in kernel(d)['characters'] if c['build']['id']=='foe')
    next(p for p in b['profiles'] if p['id']=='binding_power')['inherent_damage']=20
    return d
def boundary_roll(s,source='fire'):
    p=s.packet(source);a=s.interface(p['body'],p['weapon']);pid=p['weapon']['id'] if p['mounted'] else p['source']['profile'];profile=next(x for x in a['profiles'] if x['id']==pid)
    return int(10+s.interface('foe2')['stats']['evasive_defense']-a['stats'][profile['accuracy_basis']]-profile['accuracy_bonus'])


class InterceptionTests(unittest.TestCase):
    def test_hybrid_hit_charges_once_and_reduces_damage_and_buildup_independently(self):
        s=ready();hp=s.vitals['foe2']['hp'];r=cast(s);receipt=r['barrier_interception']
        self.assertTrue(receipt['paid']);self.assertEqual(mana(s),6);self.assertEqual(s.metrics['pilot']['barrier_intercepts'],1)
        self.assertEqual(receipt['damage_raw_before']-receipt['damage_raw_after'],50);self.assertEqual(status_amount(s,'burning'),30)
        self.assertEqual(hp-s.vitals['foe2']['hp'],floor(30-s.characters['foe2']['stats']['energy_resistance']));self.assertEqual(s.metrics['pilot']['barrier_buildup_reduced'],50)

    def test_pure_burning_reduces_native_threefold_buildup_without_damage(self):
        s=ready(scene(delivery='pure',orders=False));hp=s.vitals['foe2']['hp'];r=cast(s)
        self.assertEqual(s.vitals['foe2']['hp'],hp);self.assertEqual(r['native_buildup'],240);self.assertEqual(r['buildup'],190)
        self.assertEqual(status_amount(s,'burning'),190);self.assertEqual(mana(s),6)

    def test_pure_freeze_reduces_native_buildup_and_preserves_threshold_basis(self):
        s=ready(scene(source='freeze',delivery='pure',orders=False));basis=s.basis('foe2');r=cast(s,'freeze')
        self.assertEqual(status_amount(s,'freeze'),70);self.assertEqual(r['status_basis'],float(basis));self.assertEqual(mana(s),6)

    def test_zero_hybrid_freeze_does_not_create_or_refresh_condition(self):
        s=ready(scene(source='freeze',orders=False));r=cast(s,'freeze')
        self.assertEqual(r['status']['applied'],0);self.assertNotIn('freeze',s.conditions['foe2'].entries);self.assertEqual(r['affected'],[])
        self.assertEqual(mana(s),6)

    def test_physical_ice_damage_and_energy_freeze_are_matched_separately(self):
        for mode,damage,buildup in (('kinetic',10,40),('energy',60,0)):
            d=scene(source='freeze',orders=False);next(x for x in spatial(d)['encounter']['scene']['shared']['sources'] if x['id']=='freeze')['damage_type']='physical'
            s=ready(d,mode=mode);s.characters['foe2']['stats']['armor']=20;hp=s.vitals['foe2']['hp'];r=cast(s,'freeze')
            self.assertEqual(hp-s.vitals['foe2']['hp'],damage);self.assertEqual(status_amount(s,'freeze'),buildup);self.assertEqual(mana(s),6)
            self.assertEqual(r['barrier_interception']['damage_eligible'],mode=='kinetic')

    def test_critical_damage_br_precedes_multiplier_status_br_follows_native_buildup(self):
        s=ready();hp=s.vitals['foe2']['hp'];r=cast(s,confirmation=20)
        self.assertTrue(r['critical']);self.assertEqual(hp-s.vitals['foe2']['hp'],2*floor(30-s.characters['foe2']['stats']['energy_resistance']));self.assertEqual(status_amount(s,'burning'),110)
        self.assertEqual(mana(s),6);self.assertEqual(s.metrics['pilot']['barrier_intercepts'],1)

    def test_binding_uses_real_frayed_fuel_and_actual_fixed_part(self):
        s=ready(scene(source='binding',delivery='pure',orders=False));before=float(s.network.amounts['frayed']['neutral']);r=cast(s,'binding')
        self.assertEqual(float(s.network.amounts['frayed']['neutral']),before-1);self.assertEqual(status_amount(s,'binding'),70)
        self.assertEqual(s.conditions['foe2'].entries['binding']['source_key'],['foe','binding_power','draped']);self.assertEqual(r['frayed_spent'],1)

    def test_fully_blocked_binding_leaves_no_phantom_source_window(self):
        s=ready(low_binding());r=cast(s,'binding')
        self.assertEqual(r['affected'],[]);self.assertNotIn('binding',s.conditions['foe2'].entries);self.assertEqual(mana(s),6)

    def test_fully_blocked_binding_does_not_refresh_existing_accumulation(self):
        s=ready(low_binding());st=s.conditions['foe2'];st.add('binding',1,s.basis('foe2'),0,'arm');st.entries['binding']['source_key']=['foe','binding_power','draped'];old=deepcopy(st.entries)
        cast(s,'binding');self.assertEqual(s.conditions['foe2'].entries,old)

    def test_real_mounted_sonic_uses_kinetic_field_and_native_fuel(self):
        s=Session(sonic_scene());event(s,'turn_start');activate(s);event(s,'operate',machine='mech',burst=False,override=False,sustained_roll=20,burst_roll=20,stability_rolls=[20,20])
        r=cast(s,'sonic',actor='pilot',actions=1);self.assertTrue(r['committed']);self.assertTrue(r['barrier_interception']['paid'])
        self.assertEqual(status_amount(s,'sonic'),0);self.assertEqual(mana(s),6);self.assertGreater(s.metrics['mech']['mp_spent'],0)

    def test_native_mounted_sonic_stays_physical_despite_generic_weapon_label(self):
        d=sonic_scene();next(w for w in kernel(d)['weapons'] if w['id']=='mounted')['damage_type']='energy'
        s=Session(d);s.characters['foe2']['stats'].update(armor=20,energy_resistance=100)
        event(s,'turn_start');activate(s);event(s,'operate',machine='mech',burst=False,override=False,sustained_roll=20,burst_roll=20,stability_rolls=[20,20])
        r=cast(s,'sonic',actor='pilot',actions=1);ward=r['barrier_interception'];self.assertTrue(ward['damage_eligible'])
        expected=max(0,floor(ward['damage_raw_before']-50-max(0,20-s.weapons['mounted']['ap'])))
        self.assertEqual(r['damage_applied'],expected);self.assertEqual(mana(s),6)

    def test_miss_and_wrong_mode_spend_no_interception_fuel(self):
        for mode,roll in (('energy',1),('kinetic',20)):
            s=ready(mode=mode);r=cast(s,roll=roll);self.assertIsNone(r['barrier_interception']);self.assertEqual(mana(s),6.75)

    def test_insufficient_field_fuel_passes_both_hybrid_components(self):
        s=ready();s.network.amounts['barrier_power']['white']=F('.5');hp=s.vitals['foe2']['hp'];r=cast(s)
        self.assertFalse(r['barrier_interception']['paid']);self.assertEqual(hp-s.vitals['foe2']['hp'],floor(80-s.characters['foe2']['stats']['energy_resistance']));self.assertEqual(status_amount(s,'burning'),80);self.assertEqual(mana(s),.5)

    def test_exhausted_discharge_passes_both_components_without_partial_debit(self):
        d=scene(orders=False);k=kernel(d);next(p for p in k['engineering']['pools'] if p['id']=='barrier_power')['discharge']=.75
        next(r for c in k['engineering']['components'] if c['id']=='barrier_power' for r in c['ratings'] if r['name']=='discharge')['value']=.75
        s=ready(d);r=cast(s);self.assertFalse(r['barrier_interception']['paid']);self.assertEqual(status_amount(s,'burning'),80);self.assertEqual(mana(s),6.75)

    def test_failed_caster_payment_rolls_back_candidate_field_payment(self):
        s=ready();s.network.amounts['foe_mana']['red']=F(0);before=s.network.snapshot();metrics=deepcopy(s.metrics);budget=deepcopy(s.budget('foe'));r=cast(s)
        self.assertFalse(r['committed']);self.assertEqual(s.network.snapshot(),before);self.assertEqual(s.metrics,metrics);self.assertEqual(s.budget('foe'),budget)

    def test_failed_frayed_channel_limit_rolls_back_field_payment(self):
        s=ready(scene(source='binding',delivery='pure',orders=False));s.policy['channel_per_int']=0;before=s.network.snapshot();r=cast(s,'binding')
        self.assertFalse(r['committed']);self.assertEqual(s.network.snapshot(),before)

    def test_damage_exception_is_atomic_for_source_field_and_target(self):
        s=ready();before=s.network.snapshot();vitals=deepcopy(s.vitals);metrics=deepcopy(s.metrics)
        def broken(*a,**kw):raise ValueError('forced hybrid damage failure')
        s.damage=broken
        with self.assertRaisesRegex(ValueError,'forced hybrid'):cast(s)
        self.assertEqual(s.network.snapshot(),before);self.assertEqual(s.vitals,vitals);self.assertEqual(s.metrics,metrics)

    def test_status_exception_rolls_back_already_applied_hybrid_damage(self):
        s=ready();before=s.network.snapshot();vitals=deepcopy(s.vitals);metrics=deepcopy(s.metrics)
        def broken(*a,**kw):raise ValueError('forced status receiver failure')
        s.conditions['foe2'].add=broken
        with self.assertRaisesRegex(ValueError,'forced status'):cast(s)
        self.assertEqual(s.network.snapshot(),before);self.assertEqual(s.vitals,vitals);self.assertEqual(s.metrics,metrics)

    def test_receiver_rebinds_after_nested_control_and_repeated_turn_commits(self):
        s=Session(scene());event(s,'turn_start');event(s,'turn_end');event(s,'turn_start','foe');cast(s)
        event(s,'turn_end','foe');event(s,'turn_start',rnd=2);event(s,'turn_end');event(s,'turn_start','foe',rnd=2);cast(s)
        self.assertEqual(status_amount(s,'burning'),60);self.assertEqual(s.metrics['pilot']['barrier_buildup_reduced'],100)

    def test_programmable_cover_can_make_status_miss_without_field_charge(self):
        s=ready();roll=boundary_roll(s);self.assertTrue(2<=roll<=19);r=cast(s,roll=roll)
        self.assertFalse(r['hit']);self.assertEqual(r['cover']['bonus'],2);self.assertEqual(mana(s),6.75);self.assertEqual(status_amount(s,'burning'),0)
        a=ready(scene(orders=False,cover=False));self.assertTrue(cast(a,roll=roll)['hit'])

    def test_unqualified_status_cover_and_general_agility_do_not_gain_bonus(self):
        d=scene(orders=False);d['packets'][0]['cover_eligible']=False;s=ready(d);stats=deepcopy(s.characters['foe2']['stats']);r=cast(s,roll=boundary_roll(s))
        self.assertTrue(r['hit']);self.assertEqual(r['cover']['bonus'],0);self.assertEqual(s.characters['foe2']['stats'],stats)

    def test_opaque_wall_blocks_condition_before_source_and_field_payment(self):
        d=scene(orders=False,cover=False);spatial(d)['world']['columns']=[column(5,5,wall=1,opaque=True)];s=ready(d);before=s.network.snapshot();r=cast(s)
        self.assertFalse(r['committed']);self.assertEqual(s.network.snapshot(),before)

    def test_ongoing_burning_tick_is_not_reintercepted(self):
        s=ready();event(s,'turn_end','foe');s.conditions['foe2'].add('burning',s.basis('foe2'),s.basis('foe2'),1)
        event(s,'turn_start','foe2');r=event(s,'turn_end','foe2');self.assertEqual(r['burning_ticks'][0]['packet'],ceil(s.vitals['foe2']['maximum']/3))
        self.assertEqual(mana(s),6.75);self.assertEqual(s.metrics['pilot']['barrier_intercepts'],0)

    def test_qualified_counter_remains_unintercepted(self):
        d=scene(orders=False);sp=spatial(d);q=deepcopy(next(x for x in sp['deliveries'] if x['body']=='pilot'));q.update(kind='counter',source='fire_rescue');sp['deliveries'].append(q)
        s=Session(d);event(s,'turn_start');activate(s);basis=s.basis('foe2');s.conditions['foe2'].add('burning',basis,basis,1)
        r=event(s,'condition_counter',counter='fire_rescue',target='foe2',access_confirmed=True,success_confirmed=True)
        self.assertTrue(r['committed']);self.assertEqual(mana(s),6.75);self.assertLess(status_amount(s,'burning'),basis)

    def test_area_hit_reduces_raw_before_armor_and_consumes_one_item(self):
        s=ready(area_scene_control(orders=False),mode='kinetic');s.characters['foe2']['stats']['armor']=20;r=throw(s);t=recipient(r)
        self.assertEqual(t['damage'],20);self.assertEqual(mana(s),6);self.assertEqual(s.grenades['blast']['quantity'],1)
        self.assertEqual(s.metrics['pilot']['barrier_area_intercepts'],1);self.assertEqual(s.metrics['foe']['attempts'],1)

    def test_area_critical_applies_br_before_critical(self):
        s=ready(area_scene_control(orders=False),mode='kinetic');r=throw(s,confirmation=20);self.assertEqual(recipient(r)['damage'],60);self.assertEqual(mana(s),6)

    def test_legacy_half_damage_miss_passes_and_pays_no_interception(self):
        s=ready(area_scene_control(orders=False),mode='kinetic');r=throw(s,roll=1);t=recipient(r)
        self.assertFalse(t['check']['hit']);self.assertEqual(t['damage'],40);self.assertIsNone(t['barrier_interception']);self.assertEqual(mana(s),6.75)

    def test_anti_infantry_miss_has_no_damage_or_interception(self):
        s=ready(area_scene_control(orders=False,variant='anti_infantry'),mode='kinetic');r=throw(s,roll=1)
        self.assertEqual(recipient(r)['damage'],0);self.assertEqual(mana(s),6.75)

    def test_blast_origin_inside_target_field_does_not_cross_or_charge(self):
        s=ready(area_scene_control(orders=False),mode='kinetic');r=throw(s,center=(3,5,0));t=recipient(r)
        self.assertIsNone(t['barrier_interception']);self.assertEqual(t['damage'],80);self.assertEqual(mana(s),6.75)

    def test_energy_field_does_not_intercept_physical_burst(self):
        s=ready(area_scene_control(orders=False),mode='energy');r=throw(s);self.assertIsNone(recipient(r)['barrier_interception']);self.assertEqual(mana(s),6.75)

    def test_partial_cover_bonus_is_not_inferred_for_area_checks(self):
        d=area_scene_control(orders=False);d['projection']['cover']['tiers'][0]['bonus']=20;s=ready(d,mode='kinetic');r=throw(s)
        self.assertEqual(recipient(r)['check']['defense_target'],10+s.interface('foe2')['stats']['evasive_defense'])
        self.assertEqual(s.metrics['foe2']['cover_attacks'],0)

    def test_blast_damage_failure_rolls_back_item_field_and_all_victims(self):
        s=ready(area_scene_control(orders=False),mode='kinetic');before=s.network.snapshot();vitals=deepcopy(s.vitals);grenades=deepcopy(s.grenades);metrics=deepcopy(s.metrics)
        def broken(*a,**kw):raise ValueError('forced blast failure')
        s.damage=broken
        with self.assertRaisesRegex(ValueError,'forced blast'):throw(s)
        self.assertEqual(s.network.snapshot(),before);self.assertEqual(s.vitals,vitals);self.assertEqual(s.grenades,grenades);self.assertEqual(s.metrics,metrics)

    def test_real_launcher_uses_new_interception_and_preserves_ready_stock(self):
        s=ready(launcher_scene_control(orders=False),mode='kinetic');r=throw(s,launcher=True)
        self.assertTrue(recipient(r)['barrier_interception']['paid']);self.assertEqual(s.launchers['launcher']['slots'],[None]);self.assertEqual(s.grenades['blast']['quantity'],1)
        self.assertEqual(s.metrics['foe']['launcher_shots'],1);self.assertEqual(s.metrics['foe']['grenades_thrown'],0)

    def test_launcher_reload_preserves_stock_and_does_not_grant_second_attack(self):
        s=ready(launcher_scene_control(orders=False),mode='kinetic');throw(s,launcher=True)
        self.assertTrue(event(s,'launcher_reload','foe',launcher='launcher',slot=0,grenade='blast')['committed'])
        self.assertEqual(s.grenades['blast']['quantity'],1);self.assertEqual(s.launchers['launcher']['slots'],['blast'])
        self.assertFalse(throw(s,launcher=True)['committed']);self.assertEqual(s.grenades['blast']['quantity'],1);self.assertEqual(mana(s),6)

    def test_ordinary_direct_weapon_still_uses_frozen_projection_interception(self):
        s=ready(mode='kinetic');r=event(s,'attack','foe',body='foe',target='foe2',weapon='foe_attack',actions=2,roll=20,confirmation=1,
            stability_rolls=[20,20],access_confirmed=True,anchor=None)
        self.assertTrue(r['barrier_interception']['paid']);self.assertEqual(r['barrier_interception']['raw_before']-r['raw_damage'],50)
        self.assertEqual(mana(s),6);self.assertEqual(s.metrics['pilot']['barrier_condition_intercepts'],0)

    def test_automatic_field_controls_precede_same_owner_ordnance(self):
        d=area_scene_control();a=d['projection']['barrier']['launcher']['area'];a['grenades'][0]['body']='pilot';a['orders'][0].update(body='pilot',center=[2,4,0])
        class FixedRolls:
            def d20(self,*args):return 20
        s=Session(d);s.rolls=FixedRolls();r=event(s,'turn_start');shot=r['ordnance_actions'][0]['result']
        self.assertTrue(recipient(shot)['barrier_interception']['paid']);self.assertEqual(s.budget('pilot')['actions_remaining'],0);self.assertEqual(mana(s),6)

    def test_snapshot_field_payment_survives_owner_defeat_during_same_blast(self):
        s=ready(area_scene_control(orders=False),mode='kinetic');s.vitals['pilot']['hp']=1;s.guards['pilot'].update(state='broken',remaining=0)
        def owner_first(instance,*args):
            out=Session.preview(instance,*args);out['entities'].sort(key=lambda x:x['body']!='pilot');return out
        s.preview=MethodType(owner_first,s);r=throw(s,center=(2,4,0));self.assertFalse(s.alive('pilot'));self.assertTrue(recipient(r)['barrier_interception']['paid'])
        self.assertEqual(recipient(r)['damage'],30);self.assertFalse(s.barrier_states['ward']['active'])

    def test_two_fields_in_one_blast_each_pay_once_for_their_actual_target(self):
        d=area_scene_control(orders=False);second_projector(d['projection']);s=Session(d);event(s,'turn_start');activate(s)
        event(s,'turn_end');event(s,'turn_start','foe2');activate(s,'pilot',mode='kinetic',barrier='ward_second',actor='foe2');event(s,'turn_end','foe2');event(s,'turn_start','foe')
        r=throw(s,center=(2,4,0));self.assertTrue(recipient(r,'pilot')['barrier_interception']['paid']);self.assertTrue(recipient(r)['barrier_interception']['paid'])
        self.assertEqual(s.metrics['pilot']['barrier_intercepts'],1);self.assertEqual(s.metrics['foe2']['barrier_intercepts'],1)

    def test_missing_wrong_or_unqualified_packet_bindings_reject(self):
        for change in (lambda d:d.update(packets=[]),lambda d:d['packets'][0].update(status_type='physical'),
            lambda d:d['packets'].append(deepcopy(d['packets'][0])),lambda d:d['packets'][0].update(crossing_qualified=False)):
            d=scene();change(d)
            with self.assertRaises(ValueError):Session(d)

    def test_sleep_and_internal_status_are_not_silently_mapped(self):
        s=ready()
        with self.assertRaisesRegex(ValueError,'Sleep/internal'):event(s,'status_cast')
        with self.assertRaisesRegex(ValueError,'explicit qualified crossing'):cast(s,'unknown')

    def test_inactive_fields_and_no_cover_match_frozen_status_and_area_resolvers(self):
        for d in (scene(orders=False,cover=False),area_scene_control(orders=False)):
            d['projection']['cover']['features']=[];p=d['projection']['barrier']['launcher']
            a=trial(Session(d),d,42,0,2,True,lambda:True);b=old_trial(OldSession(p),p,42,0,2,True,lambda:True)
            for key in ('bodies','machines','guards','resources','turns','budgets','conditions','spatial','area','launchers'):self.assertEqual(a['state'][key],b['state'][key],key)
            for body,m in b['metrics'].items():
                for key,value in m.items():self.assertEqual(a['metrics'][body][key],value)

    def test_fresh_status_receivers_targets_fuel_and_inventory_are_independent(self):
        s=ready();a=s.fresh();b=s.fresh();a.conditions['foe2'].add('burning',1,a.basis('foe2'),1);a.network.amounts['barrier_power']['white']=F(0)
        self.assertEqual(b.conditions['foe2'].entries,{});self.assertEqual(mana(b),7.5);self.assertIsNone(b.barrier_states['ward']['target'])

    def test_combined_work_and_outside_study_orders_reject(self):
        p=plan();p['max_work']=1
        with self.assertRaises(ValueError):prepare(p)
        p=plan();p['base']['projection']['orders'][0]['round']=3
        with self.assertRaises(ValueError):prepare(p)


if __name__=='__main__':unittest.main()
