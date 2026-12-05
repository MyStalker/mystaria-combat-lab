from copy import deepcopy
import unittest
from combat_lab.hp_launcher import Session,prepare,trial,MODELS
from combat_lab.hp_launcher_fixtures import scene,plan
from combat_lab.hp_area import Session as AreaSession,trial as area_trial
from combat_lab.hp_spatial_fixtures import column


def event(s,kind,actor='pilot',rnd=1,**kw):
    if kind=='turn_end':kw.setdefault('tick_stability',[dict(body=b,rolls=[20,20]) for b in s.tick_roll_bodies(actor)])
    return s.resolve(dict(kind=kind,id='t_'+str(len(s.used)),round=rnd,actor=actor,**kw))


def fire(s,slot=0,center=(6,4,0),roll=10,**kw):
    return event(s,'launcher_fire',launcher='launcher',slot=slot,center=list(center),roll=roll,confirmation=20,
        target_rolls=[dict(body=b,rolls=[20,20]) for b in s.entities],**kw)


def reload(s,slot=0,gid='blast'):
    return event(s,'launcher_reload',launcher='launcher',slot=slot,grenade=gid)


def ready(model='dedicated',loaded=True):
    s=Session(scene(model,loaded,orders=False));event(s,'turn_start');return s


class LauncherTests(unittest.TestCase):
    def test_loaded_fire_one_action_one_offense_one_stock_without_draw(self):
        s=ready();before=s.network.snapshot();r=fire(s)
        self.assertTrue(r['committed']);self.assertEqual(s.budget('pilot')['actions_remaining'],1)
        self.assertTrue(s.budget('pilot')['offensive_used']);self.assertEqual(s.grenades['blast']['quantity'],5)
        self.assertEqual(s.launchers['launcher']['slots'],[None]);self.assertFalse(s.grenades['blast']['held'])
        self.assertEqual(before,s.network.snapshot());self.assertEqual(s.metrics['pilot']['launcher_shots'],1)
        self.assertEqual(s.metrics['pilot']['grenades_thrown'],0);self.assertEqual(s.metrics['pilot']['attempts'],1)

    def test_reload_then_fire_uses_two_actions_and_never_creates_stock(self):
        s=ready(loaded=False);r=reload(s);self.assertTrue(r['committed'])
        self.assertEqual(s.grenades['blast']['quantity'],6);self.assertEqual(s.available('blast'),5)
        self.assertTrue(fire(s)['committed']);self.assertEqual(s.budget('pilot')['actions_remaining'],0)
        self.assertEqual(s.grenades['blast']['quantity'],5)

    def test_empty_fire_and_overwriting_live_slot_cannot_spend_or_replace(self):
        s=ready(loaded=False);self.assertFalse(fire(s)['committed'])
        self.assertEqual(s.budget('pilot')['actions_remaining'],2)
        s=ready();self.assertFalse(reload(s)['committed']);self.assertEqual(s.launchers['launcher']['slots'],['blast'])

    def test_repeating_selects_real_position_but_never_grants_second_attack(self):
        d=scene('repeating',orders=False);d['launchers'][0]['slots']=['blast']*4
        s=Session(d);event(s,'turn_start');self.assertTrue(fire(s,slot=2)['committed'])
        self.assertEqual(s.launchers['launcher']['slots'],['blast','blast',None,'blast'])
        self.assertFalse(fire(s,slot=0)['committed']);self.assertEqual(s.grenades['blast']['quantity'],5)
        self.assertTrue(reload(s,slot=2)['committed']);self.assertEqual(s.budget('pilot')['actions_remaining'],0)

    def test_one_reload_action_fills_exactly_one_repeating_position(self):
        s=ready('repeating',loaded=False);self.assertTrue(reload(s,slot=3)['committed'])
        self.assertEqual(s.launchers['launcher']['slots'],[None,None,None,'blast'])
        self.assertEqual(s.metrics['pilot']['launcher_reloads'],1)

    def test_ready_stock_cannot_be_loaded_twice_or_drawn_into_hand(self):
        d=scene('repeating',orders=False);d['area']['grenades'][0]['quantity']=1
        s=Session(d);event(s,'turn_start')
        self.assertFalse(reload(s,slot=1)['committed'])
        self.assertFalse(event(s,'grenade_draw',grenade='blast')['committed'])
        self.assertEqual(s.grenades['blast']['quantity'],1)

    def test_overreserved_initial_stock_and_held_reservation_reject(self):
        for held in (False,True):
            d=scene('repeating',orders=False);d['area']['grenades'][0].update(quantity=1,held=held)
            if not held:d['launchers'][0]['slots'][1]='blast'
            with self.assertRaisesRegex(ValueError,'finite existing stock'):Session(d)

    def test_hand_draw_from_unreserved_stock_retains_launcher_round(self):
        s=ready();self.assertTrue(event(s,'grenade_draw',grenade='blast')['committed'])
        self.assertEqual(s.available('blast'),4);self.assertFalse(fire(s)['committed'])
        self.assertEqual(s.launchers['launcher']['slots'],['blast'])

    def test_hand_throw_and_later_launcher_fire_conserve_shared_physical_stock(self):
        d=scene(orders=False);d['area']['grenades'][0]['quantity']=2
        s=Session(d);event(s,'turn_start');self.assertTrue(event(s,'grenade_draw',grenade='blast')['committed'])
        r=event(s,'grenade_throw',grenade='blast',center=[6,4,0],roll=10,confirmation=20,
            target_rolls=[dict(body=b,rolls=[20,20]) for b in s.entities])
        self.assertTrue(r['committed']);self.assertEqual(s.grenades['blast']['quantity'],1)
        self.assertEqual(s.launchers['launcher']['slots'],['blast']);self.assertFalse(fire(s)['committed'])
        event(s,'turn_end');event(s,'turn_start',rnd=2)
        self.assertTrue(fire(s,rnd=2)['committed']);self.assertEqual(s.grenades['blast']['quantity'],0)
        self.assertEqual(s.launchers['launcher']['slots'],[None])

    def test_all_models_enforce_own_range_without_stat_scaling(self):
        for model,(_,reach,capacity) in MODELS.items():
            with self.subTest(model=model):
                d=scene(model,orders=False);d['area']['spatial']['world']['width']=32
                # Other bodies are kept off the delivery row to measure the exact range.
                next(b for b in d['area']['spatial']['bodies'] if b['body']=='foe2')['position']=[6,6,0]
                s=Session(d)
                center=[1+reach//5,5,0]
                self.assertTrue(s.preview_launcher('launcher',0,center)['delivery']['allowed'])
                self.assertFalse(s.preview_launcher('launcher',0,[center[0]+1,5,0])['delivery']['allowed'])
                self.assertEqual(s.grenades['blast']['range_feet'],30)
                self.assertEqual(len(s.launchers['launcher']['slots']),capacity)

    def test_blocked_shot_keeps_loaded_round_stock_and_shared_budget(self):
        d=scene(orders=False);d['area']['spatial']['world']['columns']=[column(4,y,wall=3,opaque=True) for y in range(8)]
        s=Session(d);event(s,'turn_start');r=fire(s)
        self.assertFalse(r['committed']);self.assertEqual(s.launchers['launcher']['slots'],['blast'])
        self.assertEqual(s.grenades['blast']['quantity'],6);self.assertEqual(s.budget('pilot')['actions_remaining'],2)
        self.assertFalse(s.grenades['blast']['held']);self.assertEqual(s.grenades['blast']['range_feet'],30)

    def test_drowsy_smoke_and_quick_use_same_fixed_item_and_confirmation(self):
        d=scene(orders=False);d['area']['spatial']['world']['columns']=[column(1,5,smoke=True),column(6,4,smoke=True)]
        s=Session(d);event(s,'turn_start');s.sleep['pilot'].update(buildup=s.basis('pilot'),severity=1,refreshed=1,until=None)
        s.characters['pilot']['stats']['physical_accuracy']+=10000
        r=fire(s,roll=20);self.assertEqual(len(r['recipients']),2)
        self.assertTrue(all(x['check']['attack_bonus']==0 and x['check']['critical_confirmed'] for x in r['recipients']))

    def test_miss_and_empty_blast_still_consume_one_ready_round(self):
        for center in ((6,4,0),(3,7,0)):
            s=ready();r=fire(s,center=center,roll=1)
            self.assertTrue(r['committed']);self.assertEqual(s.grenades['blast']['quantity'],5)
            self.assertEqual(s.launchers['launcher']['slots'],[None]);self.assertTrue(s.budget('pilot')['offensive_used'])

    def test_friendly_fire_remains_in_common_blast_and_body_is_deduplicated(self):
        s=ready();r=fire(s,center=(2,5,0),roll=20)
        self.assertIn('pilot',[x['body'] for x in r['recipients']]);self.assertLess(s.vitals['pilot']['hp'],s.vitals['pilot']['maximum'])
        d=scene(orders=False);next(b for b in d['area']['spatial']['bodies'] if b['body']=='foe2').update(width=2,depth=2)
        s=Session(d);event(s,'turn_start');r=fire(s)
        self.assertEqual([x['body'] for x in r['recipients']].count('foe2'),1)

    def test_bound_arm_sleep_and_stun_reject_fire_and_reload(self):
        for status in ('binding','freeze','sonic','sleep'):
            s=ready('repeating');h=s.basis('pilot')
            if status=='sleep':s.sleep['pilot']['severity']=2
            else:s.conditions['pilot'].add(status,2*h,h,0,'arm' if status=='binding' else None)
            self.assertFalse(fire(s)['committed']);self.assertFalse(reload(s,slot=1)['committed'])
            self.assertEqual(s.grenades['blast']['quantity'],6)

    def test_move_and_launcher_share_actual_action_budget(self):
        s=ready();event(s,'move',body='pilot',destination=[2,5,0],mode='double_dash')
        self.assertFalse(fire(s)['committed']);self.assertEqual(s.grenades['blast']['quantity'],6)

    def test_damage_exception_rolls_back_slot_stock_hp_and_actions(self):
        s=ready();before=deepcopy(s.snapshot());budget=deepcopy(s.budget('pilot'))
        def broken(*a,**kw):raise ValueError('forced damage failure')
        s.damage=broken
        with self.assertRaisesRegex(ValueError,'forced damage failure'):fire(s)
        self.assertEqual(s.snapshot()['launchers'],before['launchers']);self.assertEqual(s.vitals,dict(before['bodies']))
        self.assertEqual(s.grenades['blast']['quantity'],6);self.assertFalse(s.grenades['blast']['held'])
        self.assertEqual(s.grenades['blast']['range_feet'],30);self.assertEqual(s.budget('pilot'),budget)

    def test_real_equipment_burden_missing_mount_and_bad_model_reject(self):
        def equipment_missing(d):d['launchers'][0]['equipment']='missing'
        def fake_weight(d):next(c for c in d['area']['spatial']['encounter']['scene']['shared']['body']['kernel']['engineering']['components'] if c['id']=='launcher_body')['finished_weight']=0
        def wrong_slots(d):d['launchers'][0]['slots'].append(None)
        def wrong_owner(d):d['launchers'][0]['body']='foe'
        for change in (equipment_missing,fake_weight,wrong_slots,wrong_owner):
            d=scene(orders=False);change(d)
            with self.assertRaises(ValueError):Session(d)
        d=scene('auxiliary',orders=False);d['launchers'][0]['mount']=None
        with self.assertRaises(ValueError):Session(d)

    def test_auxiliary_requires_real_host_module_connections_and_burden(self):
        d=scene('auxiliary',orders=False);s=Session(d)
        self.assertEqual(next(e for e in s.characters['pilot']['configuration']['build']['equipment'] if e['id']=='weapon')['burden'],3.7)
        k=d['area']['spatial']['encounter']['scene']['shared']['body']['kernel']
        next(a for a in k['engineering']['assemblies'] if a['id']=='pilot_gear')['connections']=[]
        with self.assertRaisesRegex(ValueError,'structural connections'):Session(d)

    def test_auxiliary_cannot_bypass_actual_host_handling_requirement(self):
        d=scene('auxiliary',orders=False);k=d['area']['spatial']['encounter']['scene']['shared']['body']['kernel']
        w=next(w for w in k['weapons'] if w['id']=='pilot_attack');w['required_dex']=100000
        component=next(c for c in k['engineering']['components'] if c['id']==w['component'])
        next(r for r in component['ratings'] if r['name']=='required_dex')['value']=100000
        with self.assertRaisesRegex(ValueError,'handling qualification'):Session(d)

    def test_unqualified_higher_quality_and_powered_launcher_ratings_reject(self):
        for field,value in (('quality',2),('material','Adamantite')):
            d=scene(orders=False);k=d['area']['spatial']['encounter']['scene']['shared']['body']['kernel']
            next(c for c in k['engineering']['components'] if c['id']=='launcher_body')[field]=value
            with self.assertRaises(ValueError):Session(d)
        d=scene(orders=False);k=d['area']['spatial']['encounter']['scene']['shared']['body']['kernel']
        next(c for c in k['engineering']['components'] if c['id']=='launcher_body')['ratings'].append(dict(name='mp',value=1))
        with self.assertRaisesRegex(ValueError,'fuel overrides'):Session(d)

    def test_foreign_stock_duplicate_hardware_unknown_fields_and_unpaid_equipment_reject(self):
        for change in (lambda d:d['launchers'][0]['slots'].__setitem__(0,'missing'),
            lambda d:d['launchers'].append(dict(d['launchers'][0],id='duplicate')),
            lambda d:d['launchers'][0].update(damage_bonus=10),
            lambda d:d['area']['spatial']['encounter']['scene']['shared']['body']['kernel']['characters'][0]['build']['equipment'][-1].update(burden=0)):
            d=scene(orders=False);change(d)
            with self.assertRaises(ValueError):Session(d)

    def test_fresh_trials_own_ready_slots_and_stock(self):
        s=ready();a=s.fresh();b=s.fresh();a.launchers['launcher']['slots'][0]=None;a.grenades['blast']['quantity']=0
        self.assertEqual(b.launchers['launcher']['slots'],['blast']);self.assertEqual(b.grenades['blast']['quantity'],6)

    def test_launcher_changes_delivery_only_not_payload_damage_or_accuracy(self):
        outcomes=[]
        for model in MODELS:
            r=fire(ready(model))
            outcomes.append([(t['body'],t['damage'],t['check']['attack_bonus'],t['damage_applied']) for t in r['recipients']])
        self.assertEqual(outcomes[0],outcomes[1]);self.assertEqual(outcomes[1],outcomes[2])

    def test_seeded_reload_and_ready_orders_execute_on_actual_scheduler(self):
        for loaded in (False,True):
            d=scene(loaded=loaded);s=Session(d);a=trial(s,d,42,0,2,True,lambda:True);b=trial(s,d,42,0,2,True,lambda:True)
            self.assertEqual(a,b);self.assertEqual(a['metrics']['pilot']['launcher_shots'],1)
            self.assertEqual(a['metrics']['pilot']['launcher_reloads'],0 if loaded else 1)
            self.assertEqual(a['state']['launchers']['launcher'],[None])

    def test_no_launcher_actions_preserve_area_state_and_metrics(self):
        d=scene(orders=False);s=Session(d);a=trial(s,d,42,0,2,True,lambda:True)
        b=area_trial(AreaSession(d['area']),d['area'],42,0,2,True,lambda:True)
        for key in ('bodies','machines','guards','resources','turns','budgets','spatial','area'):
            self.assertEqual(a['state'][key],b['state'][key],key)
        for body,m in b['metrics'].items():
            for name,value in m.items():self.assertEqual(a['metrics'][body][name],value)

    def test_admission_combines_geometry_work_and_rejects_ignored_turns(self):
        p=plan();p['max_work']=1
        with self.assertRaises(ValueError):prepare(p)
        p=plan();p['base']['orders'][0]['round']=3
        with self.assertRaisesRegex(ValueError,'declared study'):prepare(p)
        p=plan();p['trials']=3
        with self.assertRaises(ValueError):prepare(p)


if __name__=='__main__':unittest.main()
