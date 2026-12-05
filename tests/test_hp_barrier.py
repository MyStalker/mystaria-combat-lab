from copy import deepcopy
from math import floor
import unittest
from combat_lab.hp_barrier import Session,prepare,trial,BR,COST,F
from combat_lab.hp_barrier_fixtures import scene,plan
from combat_lab.hp_launcher import Session as OldSession,trial as old_trial
from combat_lab.hp_spatial_fixtures import column


def event(s,kind,actor='pilot',rnd=1,**kw):
    if kind=='turn_end':kw.setdefault('tick_stability',[dict(body=b,rolls=[20,20]) for b in s.tick_roll_bodies(actor)])
    return s.resolve(dict(kind=kind,id='t_'+str(len(s.used)),round=rnd,actor=actor,**kw))


def activate(s,mode='kinetic',rnd=1):return event(s,'barrier_activate',barrier='ward',mode=mode,rnd=rnd)
def mana(s):return float(s.network.amounts['barrier_power']['white'])
def next_turn(s,actor='pilot',rnd=2):
    for current in list(s.open):event(s,'turn_end',current,rnd=s.round)
    return event(s,'turn_start',actor,rnd=rnd)


def ready(mode='kinetic',active=True):
    s=Session(scene(mode=mode,orders=False));event(s,'turn_start')
    if active:activate(s,mode)
    event(s,'turn_end');event(s,'turn_start','foe');return s


def attack(s,roll=20,confirmation=1,actor='foe',target='pilot',actions=2,**kw):
    return event(s,'attack',actor,rnd=s.round,body=actor,target=target,weapon='foe_attack' if actor=='foe' else 'pilot_attack',
        actions=actions,roll=roll,confirmation=confirmation,stability_rolls=[20,20],access_confirmed=True,anchor=None,**kw)


class BarrierTests(unittest.TestCase):
    def test_activation_one_action_pays_exact_first_upkeep_no_extra_fee(self):
        s=Session(scene(orders=False));event(s,'turn_start');r=activate(s)
        self.assertTrue(r['committed']);self.assertEqual(mana(s),6.75);self.assertEqual(s.budget('pilot')['actions_remaining'],1)
        self.assertEqual(s.metrics['pilot']['barrier_upkeeps'],1);self.assertIsNone(s.preview_barrier('ward')['shield_hp'])

    def test_all_quality_br_and_handheld_native_costs_are_hardware_only(self):
        for q in range(7):
            with self.subTest(quality=q):
                s=Session(scene(quality=q,orders=False));p=s.preview_barrier('ward')
                self.assertEqual(p['br'],BR[q]);self.assertEqual(p['mp_per_upkeep_and_hit'],COST[q])
                s.characters['pilot']['attributes']['effective']['int']=0
                event(s,'turn_start');self.assertTrue(activate(s)['committed']);self.assertEqual(mana(s),7.5-COST[q])

    def test_matching_hit_reduces_raw_before_armor_and_ap(self):
        s=ready();s.characters['pilot']['stats']['armor']=80;r=attack(s)
        ward=r['barrier_interception'];self.assertTrue(ward['paid']);self.assertEqual(mana(s),6)
        raw=ward['raw_before'];expected=max(0,floor(raw-50-max(0,80-s.weapons['foe_attack']['ap'])))
        self.assertEqual(r['damage'],expected);self.assertEqual(r['raw_damage'],max(0,raw-50))
        self.assertEqual(s.metrics['pilot']['barrier_intercepts'],1)

    def test_ap_cannot_penetrate_separate_br_and_critical_multiplies_after(self):
        s=ready();s.weapons['foe_attack']['ap']=100000;r=attack(s,confirmation=20)
        self.assertTrue(r['critical']);self.assertEqual(r['damage'],2*floor(max(0,r['barrier_interception']['raw_before']-50)))
        self.assertEqual(r['barrier_interception']['raw_before']-r['raw_damage'],50)

    def test_matching_energy_uses_energy_mode_and_er(self):
        s=ready('energy');s.weapons['foe_attack']['damage_type']='energy';s.characters['pilot']['stats']['energy_resistance']=20
        r=attack(s);self.assertTrue(r['barrier_interception']['paid'])
        self.assertEqual(r['damage'],max(0,floor(r['barrier_interception']['raw_before']-50-20)))

    def test_miss_and_wrong_type_spend_no_interception(self):
        s=ready();self.assertTrue(attack(s,roll=1)['committed']);self.assertEqual(mana(s),6.75)
        self.assertEqual(s.metrics['pilot']['barrier_intercepts'],0)
        s=ready('energy');r=attack(s);self.assertIsNone(r['barrier_interception']);self.assertEqual(mana(s),6.75)

    def test_zero_prevented_damage_still_pays_fixed_interception_cost(self):
        s=ready();s.characters['foe']['profiles'][0]['raw_damage']=0
        r=attack(s);self.assertEqual(r['damage'],0);self.assertTrue(r['barrier_interception']['paid'])
        self.assertEqual(mana(s),6);self.assertEqual(s.metrics['pilot']['barrier_raw_prevented'],0)

    def test_insufficient_mana_passes_full_attack_without_partial_debit(self):
        s=ready();s.network.amounts['barrier_power']['white']=F('.5');r=attack(s)
        self.assertFalse(r['barrier_interception']['paid']);self.assertEqual(mana(s),.5)
        self.assertEqual(r['raw_damage'],r['barrier_interception']['raw_before']);self.assertTrue(s.barrier_states['ward']['active'])

    def test_discharge_is_shared_between_upkeep_and_hits_in_same_round(self):
        d=scene(orders=False);k=d['launcher']['area']['spatial']['encounter']['scene']['shared']['body']['kernel']
        next(p for p in k['engineering']['pools'] if p['id']=='barrier_power')['discharge']=.75
        next(r for c in k['engineering']['components'] if c['id']=='barrier_power' for r in c['ratings'] if r['name']=='discharge')['value']=.75
        s=Session(d);event(s,'turn_start');activate(s);event(s,'turn_end');event(s,'turn_start','foe')
        r=attack(s);self.assertFalse(r['barrier_interception']['paid']);self.assertEqual(mana(s),6.75)

    def test_upkeep_once_each_owner_turn_and_failure_ends_field(self):
        s=ready();r=next_turn(s);self.assertEqual(mana(s),6)
        self.assertTrue(r['barrier_upkeep'][0]['transaction']['committed'])
        s.network.amounts['barrier_power']['white']=F('.5');next_turn(s,rnd=3)
        self.assertFalse(s.barrier_states['ward']['active']);self.assertEqual(mana(s),.5)

    def test_failed_initial_upkeep_preserves_action_and_stays_off(self):
        s=Session(scene(orders=False));s.network.amounts['barrier_power']['white']=F('.5');event(s,'turn_start')
        self.assertFalse(activate(s)['committed']);self.assertEqual(s.budget('pilot')['actions_remaining'],2)
        self.assertEqual(mana(s),.5);self.assertFalse(s.barrier_states['ward']['active'])

    def test_deactivation_costs_one_action_without_another_payment(self):
        s=Session(scene(orders=False));event(s,'turn_start');activate(s)
        r=event(s,'barrier_deactivate',barrier='ward');self.assertTrue(r['committed'])
        self.assertEqual(mana(s),6.75);self.assertEqual(s.budget('pilot')['actions_remaining'],0)
        self.assertFalse(s.barrier_states['ward']['active'])

    def test_one_free_start_switch_then_paid_later_switch(self):
        s=ready();next_turn(s)
        self.assertTrue(event(s,'barrier_mode',rnd=2,barrier='ward',mode='energy',free=True)['committed'])
        self.assertEqual(s.budget('pilot')['actions_remaining'],2)
        self.assertFalse(event(s,'barrier_mode',rnd=2,barrier='ward',mode='kinetic',free=True)['committed'])
        self.assertTrue(event(s,'barrier_mode',rnd=2,barrier='ward',mode='kinetic',free=False)['committed'])
        self.assertEqual(s.budget('pilot')['actions_remaining'],1);self.assertEqual(mana(s),6)

    def test_friendly_protected_outgoing_attacks_pass_without_own_field_reduction(self):
        s=ready();next_turn(s);raw=s.interface('pilot',s.weapons['pilot_attack'])['profiles'][0]['raw_damage'];before=mana(s)
        r=attack(s,actor='pilot',target='foe',actions=1)
        self.assertEqual(r['raw_damage'],raw);self.assertIsNone(r['barrier_interception']);self.assertEqual(mana(s),before)
        self.assertFalse(event(s,'barrier_mode',rnd=2,barrier='ward',mode='energy',free=True)['committed'])
        self.assertTrue(event(s,'barrier_mode',rnd=2,barrier='ward',mode='energy',free=False)['committed'])

    def test_activated_field_protects_unconscious_and_trapped_body(self):
        for status in ('sleep','pressure'):
            s=ready()
            if status=='sleep':s.sleep['pilot']['severity']=2
            else:
                h=s.basis('pilot');s.conditions['pilot'].add('freeze',h,h,0);s.conditions['pilot'].add('binding',h,h,0,'leg')
            self.assertTrue(attack(s)['barrier_interception']['paid'])

    def test_incapacitated_operator_cannot_toggle_but_automatic_upkeep_remains(self):
        s=ready();s.sleep['pilot']['severity']=2;next_turn(s)
        self.assertEqual(mana(s),6);self.assertTrue(s.barrier_states['ward']['active'])
        self.assertFalse(event(s,'barrier_deactivate',rnd=2,barrier='ward')['committed'])

    def test_bound_arm_prevents_controls_without_ending_active_field(self):
        s=ready();next_turn(s);h=s.basis('pilot');s.conditions['pilot'].add('binding',h,h,0,'arm')
        self.assertFalse(event(s,'barrier_deactivate',rnd=2,barrier='ward')['committed']);self.assertTrue(s.barrier_states['ward']['active'])

    def test_blocked_geometry_no_shot_or_interception_cost(self):
        d=scene(orders=False);d['launcher']['area']['spatial']['world']['columns']=[column(4,y,wall=3,opaque=True) for y in range(8)]
        s=Session(d);event(s,'turn_start');activate(s);event(s,'turn_end');event(s,'turn_start','foe');r=attack(s)
        self.assertFalse(r['committed']);self.assertEqual(mana(s),6.75)

    def test_actual_hex_filter_and_storage_are_paid_without_new_medical_model(self):
        s=ready();attack(s);self.assertEqual(float(s.network.amounts['barrier_waste']['neutral']),1.5)
        self.assertEqual(s.metrics['pilot']['barrier_mp_spent'],1.5)
        s=ready();s.network.amounts['barrier_waste']['neutral']=F(15);r=attack(s)
        self.assertTrue(r['barrier_interception']['paid']);self.assertEqual(r['barrier_interception']['transaction']['escaped_hex'],.75)

    def test_damage_exception_rolls_back_all_interception_and_attack_resources(self):
        s=ready();before=s.network.snapshot();vitals=deepcopy(s.vitals);metric=deepcopy(s.metrics);budget=deepcopy(s.budget('foe'))
        def broken(*a,**kw):raise ValueError('forced actual damage failure')
        s.damage=broken
        with self.assertRaisesRegex(ValueError,'forced actual damage failure'):attack(s)
        self.assertEqual(s.network.snapshot(),before);self.assertEqual(s.vitals,vitals);self.assertEqual(s.metrics,metric)
        self.assertEqual(s.budget('foe'),budget);self.assertIsNone(s.barrier_raw_context)

    def test_uncommitted_attack_does_not_charge_candidate_interception(self):
        s=ready();s.budgets[(1,'foe')]=dict(s.budget('foe'),actions_remaining=0);before=mana(s)
        self.assertFalse(attack(s)['committed']);self.assertEqual(mana(s),before)

    def test_duplicate_target_fake_stats_missing_mount_and_free_hardware_reject(self):
        def kernel(d):return d['launcher']['area']['spatial']['encounter']['scene']['shared']['body']['kernel']
        for change in (lambda d:d['barriers'].append(dict(d['barriers'][0],id='second')),
            lambda d:d['barriers'][0].update(mount='missing'),
            lambda d:next(c for c in kernel(d)['engineering']['components'] if c['id']=='barrier_emitter')['ratings'][0].update(value=9999),
            lambda d:next(c for c in kernel(d)['characters'] if c['build']['id']=='pilot')['build']['equipment'][-1].update(burden=0),
            lambda d:d['barriers'][0].update(codex='personal')):
            d=scene(orders=False);change(d)
            with self.assertRaises(ValueError):Session(d)

    def test_unsupported_area_status_and_other_sizes_reject_before_work(self):
        d=scene();d['launcher']['area']['grenades']=[dict(id='x')]
        with self.assertRaises(ValueError):Session(d)
        d=scene();next(p for p in d['launcher']['area']['spatial']['bodies'] if p['body']=='pilot')['width']=2
        with self.assertRaisesRegex(ValueError,'one-voxel'):Session(d)
        s=ready()
        with self.assertRaisesRegex(ValueError,'not implemented'):event(s,'condition_attack',source='anything')

    def test_missing_actual_manifest_routes_and_unsupported_modifiers_reject(self):
        d=scene();k=d['launcher']['area']['spatial']['encounter']['scene']['shared']['body']['kernel']
        next(a for a in k['engineering']['assemblies'] if a['id']=='barrier_gear')['connections']=[]
        with self.assertRaisesRegex(ValueError,'actual mount'):Session(d)
        d=scene();d['barriers'][0]['amplifier']=True
        with self.assertRaises(ValueError):Session(d)

    def test_incoming_friendly_fire_still_meets_the_same_field(self):
        s=ready();s.entities['foe']['team']='blue'
        r=attack(s);self.assertTrue(r['barrier_interception']['paid'])

    def test_body_defeat_ends_field_under_declared_test_policy(self):
        s=ready();s.vitals['pilot']['hp']=1;s.guards['pilot'].update(state='broken',remaining=0)
        attack(s);self.assertEqual(s.vitals['pilot']['hp'],0);self.assertFalse(s.barrier_states['ward']['active'])

    def test_untouched_field_off_preserves_old_resolver_state_and_metrics(self):
        d=scene(orders=False);a=trial(Session(d),d,42,0,2,True,lambda:True)
        b=old_trial(OldSession(d['launcher']),d['launcher'],42,0,2,True,lambda:True)
        for key in ('bodies','machines','guards','resources','turns','budgets','spatial','area','launchers'):self.assertEqual(a['state'][key],b['state'][key],key)
        for body,m in b['metrics'].items():
            for name,value in m.items():self.assertEqual(a['metrics'][body][name],value)

    def test_fresh_state_has_no_free_active_field_or_shared_reserves(self):
        s=ready();a=s.fresh();b=s.fresh();a.barrier_states['ward']['active']=True;a.network.amounts['barrier_power']['white']=F(0)
        self.assertFalse(b.barrier_states['ward']['active']);self.assertEqual(mana(b),7.5)

    def test_seeded_paid_and_inactive_controls_repeat_with_real_upkeep(self):
        p=plan();rows,_=prepare(p)
        for row in rows:
            a=trial(row['template'],row['data'],42,0,2,True,lambda:True);b=trial(row['template'],row['data'],42,0,2,True,lambda:True)
            self.assertEqual(a,b)
            self.assertEqual(a['metrics']['pilot']['barrier_upkeeps'],2 if row['label']=='paid_kinetic' else 0)

    def test_work_admission_and_ignored_control_turns_reject(self):
        p=plan();p['max_work']=1
        with self.assertRaises(ValueError):prepare(p)
        p=plan();p['base']['orders'][0]['round']=3
        with self.assertRaises(ValueError):prepare(p)


if __name__=='__main__':unittest.main()
