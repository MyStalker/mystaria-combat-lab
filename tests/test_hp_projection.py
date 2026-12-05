from copy import deepcopy
import unittest
from combat_lab.hp_projection import Session,prepare,trial,F
from combat_lab.hp_projection_fixtures import scene,plan
from combat_lab.hp_barrier import Session as OldSession,trial as old_trial
from combat_lab.hp_spatial_fixtures import column


def spatial(d):return d['barrier']['launcher']['area']['spatial']
def kernel(d):return spatial(d)['encounter']['scene']['shared']['body']['kernel']
def event(s,kind,actor='pilot',rnd=None,**kw):
    if kind=='turn_end':kw.setdefault('tick_stability',[dict(body=b,rolls=[20,20]) for b in s.tick_roll_bodies(actor)])
    return s.resolve(dict(kind=kind,id='p_'+str(len(s.used)),round=rnd or max(1,s.round),actor=actor,**kw))
def activate(s,target='foe2',actor='pilot',barrier='ward',mode='kinetic'):
    return event(s,'projection_activate',actor,barrier=barrier,target=target,willing_confirmed=True,mode=mode)
def mana(s):return float(s.network.amounts['barrier_power']['white'])
def ready(d=None):
    s=Session(d or scene(orders=False));event(s,'turn_start');activate(s);event(s,'turn_end');event(s,'turn_start','foe');return s
def attack(s,roll=20,confirmation=1,target='foe2',actor='foe',weapon='foe_attack'):
    return event(s,'attack',actor,body=actor,target=target,weapon=weapon,actions=2,roll=roll,confirmation=confirmation,stability_rolls=[20,20],access_confirmed=True,anchor=None)
def boundary_roll(s,target='foe2'):
    a=s.interface('foe',s.weapons['foe_attack']);p=next(p for p in a['profiles'] if p['id']==s.weapons['foe_attack']['profile'])
    return int(10+s.interface(target)['stats']['evasive_defense']-a['stats'][p['accuracy_basis']]-p['accuracy_bonus'])
def set_position(d,body,position):next(p for p in spatial(d)['bodies'] if p['body']==body)['position']=position

def second_projector(d):
    k=kernel(d);field=deepcopy(d['barrier']['barriers'][0]);original=[field[n] for n in ('component','mount','codex','hex_cell','filter')]
    mapping={x:x+'_second' for x in original};mapping.update({x+'_module':x+'_module_second' for x in original});mapping.update(barrier_gear='barrier_gear_second',barrier_equipment='barrier_equipment_second')
    def mapped(value):
        if isinstance(value,str):return mapping.get(value,value)
        if isinstance(value,list):return [mapped(v) for v in value]
        if isinstance(value,dict):return {n:mapped(v) for n,v in value.items()}
        return value
    k['engineering']['components']+=[mapped(deepcopy(c)) for c in k['engineering']['components'] if c['id'] in original]
    rig=mapped(deepcopy(next(a for a in k['engineering']['assemblies'] if a['id']=='barrier_gear')));rig['owner']='foe2';k['engineering']['assemblies'].append(rig)
    pools=[mapped(deepcopy(p)) for p in k['engineering']['pools'] if p['id'] in original]
    for p in pools:p['owner']='foe2'
    k['engineering']['pools']+=pools;k['pool_roles']+=[dict(pool=p['id'],role='hardware') for p in pools]
    next(e for e in k['engineering']['entities'] if e['id']=='foe2')['pool_ids']+=[p['id'] for p in pools]
    source=next(c for c in k['characters'] if c['build']['id']=='pilot')['build']['equipment'][-1]
    next(c for c in k['characters'] if c['build']['id']=='foe2')['build']['equipment'].append(mapped(deepcopy(source)))
    k['loadouts'].append(dict(actor='foe2',equipment='barrier_equipment_second',assemblies=['barrier_gear_second']))
    field=mapped(field);field.update(id='ward_second',body='foe2');d['barrier']['barriers'].append(field)


class ProjectionTests(unittest.TestCase):
    def test_willing_ally_activation_uses_owner_action_and_first_upkeep(self):
        s=Session(scene(orders=False));event(s,'turn_start');r=activate(s)
        self.assertTrue(r['committed']);self.assertEqual(r['state']['target'],'foe2');self.assertEqual(mana(s),6.75)
        self.assertEqual(s.budget('pilot')['actions_remaining'],1);self.assertEqual(s.metrics['foe2']['barrier_mp_spent'],0)

    def test_ally_incoming_hit_reduces_raw_and_charges_projector_owner(self):
        s=ready();r=attack(s);self.assertTrue(r['barrier_interception']['paid'])
        self.assertEqual(r['barrier_interception']['raw_before']-r['raw_damage'],50);self.assertEqual(mana(s),6)
        self.assertEqual(s.metrics['pilot']['barrier_intercepts'],1);self.assertEqual(s.metrics['foe2']['barrier_intercepts'],0)

    def test_self_anchor_still_works(self):
        s=Session(scene(orders=False));event(s,'turn_start');self.assertTrue(activate(s,'pilot')['committed'])
        self.assertEqual(s.barrier_states['ward']['target'],'pilot')

    def test_unoccupied_allied_object_uses_existing_machine_damage_path(self):
        s=Session(scene(orders=False,target='mech'));event(s,'turn_start');self.assertTrue(activate(s,'mech')['committed'])
        event(s,'turn_end');event(s,'turn_start','foe');r=attack(s,target='mech')
        self.assertTrue(r['barrier_interception']['paid']);self.assertEqual(mana(s),6)

    def test_hostile_occupied_and_missing_anchors_reject(self):
        for target in ('foe','missing'):
            d=scene();d['orders'][0]['actions'][0]['target']=target
            with self.assertRaises(ValueError):Session(d)
        s=Session(scene(orders=False));s.machine_states['mech']['occupant']='foe2'
        with self.assertRaisesRegex(ValueError,'independent'):s.projection(s.barriers['ward'],'foe2')

    def test_other_target_size_and_implicit_old_controls_reject(self):
        d=scene();next(p for p in spatial(d)['bodies'] if p['body']=='foe2')['height']=2
        with self.assertRaisesRegex(ValueError,'one-voxel'):Session(d)
        s=Session(scene(orders=False));event(s,'turn_start')
        with self.assertRaisesRegex(ValueError,'explicit projection'):event(s,'barrier_activate',barrier='ward',mode='kinetic')

    def test_exact_handheld_range_and_out_of_range_activation(self):
        for target_x,allowed in ((6,True),(7,False)):
            d=scene(orders=False);set_position(d,'pilot',[0,5,0]);set_position(d,'foe2',[target_x,5,0]);set_position(d,'foe',[9,7,0])
            s=Session(d);event(s,'turn_start');r=activate(s)
            self.assertEqual(r['committed'],allowed);self.assertEqual(mana(s),6.75 if allowed else 7.5)
            self.assertEqual(s.budget('pilot')['actions_remaining'],1 if allowed else 2)

    def test_opaque_wall_prevents_activation_without_resource_or_action_loss(self):
        d=scene(orders=False);spatial(d)['world']['columns']=[column(2,5,wall=1,opaque=True)]
        s=Session(d);event(s,'turn_start');self.assertFalse(activate(s)['committed'])
        self.assertEqual(mana(s),7.5);self.assertEqual(s.budget('pilot')['actions_remaining'],2)

    def test_transparent_solid_transmits_projection_light_under_named_policy(self):
        d=scene(orders=False);spatial(d)['world']['columns']=[column(2,5,wall=1,opaque=False)]
        s=Session(d);event(s,'turn_start');self.assertTrue(activate(s)['committed'])

    def test_five_smoke_cells_break_actual_light_path(self):
        d=scene(orders=False);set_position(d,'pilot',[0,5,0]);set_position(d,'foe2',[6,5,0])
        spatial(d)['world']['columns']=[column(x,5,smoke=True) for x in range(1,6)]
        s=Session(d);event(s,'turn_start');self.assertFalse(activate(s)['committed']);self.assertEqual(mana(s),7.5)

    def test_owner_movement_beyond_range_ends_field_and_return_does_not_reattach(self):
        d=scene(orders=False);set_position(d,'foe2',[6,5,0]);s=Session(d);event(s,'turn_start');activate(s)
        r=event(s,'move',body='pilot',destination=[0,0,0],mode='walk')
        self.assertTrue(r['committed']);self.assertTrue(r['projection_ends']);self.assertFalse(s.barrier_states['ward']['active'])
        event(s,'turn_end');event(s,'turn_start',rnd=2)
        event(s,'move',body='pilot',destination=[1,5,0],mode='walk')
        self.assertTrue(s.projection(s.barriers['ward'],'foe2')['allowed']);self.assertFalse(s.barrier_states['ward']['active']);self.assertEqual(mana(s),6.75)

    def test_intermediate_body_occlusion_ends_field_even_with_clear_endpoint(self):
        d=scene(orders=False);set_position(d,'foe',[2,4,0]);s=ready(d)
        r=event(s,'move','foe',body='foe',destination=[2,6,0],mode='walk')
        self.assertTrue(r['committed']);self.assertIn([2,5,0],r['movement']['path'])
        self.assertTrue(s.projection(s.barriers['ward'],'foe2')['allowed']);self.assertFalse(s.barrier_states['ward']['active'])
        self.assertEqual(s.metrics['pilot']['projection_link_ends'],1)

    def test_target_change_requires_deactivation_and_new_activation(self):
        s=Session(scene(orders=False));event(s,'turn_start');activate(s)
        self.assertFalse(activate(s,'pilot')['committed']);self.assertEqual(mana(s),6.75)
        self.assertTrue(event(s,'projection_deactivate',barrier='ward')['committed'])
        event(s,'turn_end');event(s,'turn_start',rnd=2)
        self.assertTrue(activate(s,'pilot')['committed']);self.assertEqual(mana(s),6)

    def test_automatic_upkeep_remains_on_owner_turn_not_ally_turn(self):
        s=ready();event(s,'turn_end','foe');event(s,'turn_start','foe2');self.assertEqual(mana(s),6.75)
        event(s,'turn_end','foe2');event(s,'turn_start',rnd=2);self.assertEqual(mana(s),6)
        self.assertEqual(s.metrics['pilot']['barrier_upkeeps'],2)

    def test_mode_switch_uses_owner_budget_and_wrong_type_still_passes(self):
        s=Session(scene(orders=False));event(s,'turn_start');activate(s);event(s,'turn_end');event(s,'turn_start',rnd=2)
        self.assertTrue(event(s,'projection_mode',barrier='ward',mode='energy',free=True)['committed'])
        event(s,'turn_end');event(s,'turn_start','foe');r=attack(s)
        self.assertIsNone(r['barrier_interception']);self.assertEqual(mana(s),6)

    def test_full_upkeep_failure_ends_projection(self):
        s=ready();event(s,'turn_end','foe');s.network.amounts['barrier_power']['white']=F('.5');event(s,'turn_start',rnd=2)
        self.assertFalse(s.barrier_states['ward']['active']);self.assertEqual(mana(s),.5)

    def test_two_real_projectors_cannot_overlap_on_one_target(self):
        d=scene(orders=False);second_projector(d);s=Session(d);event(s,'turn_start');activate(s)
        event(s,'turn_end');event(s,'turn_start','foe2');before=s.network.snapshot()
        self.assertFalse(activate(s,actor='foe2',barrier='ward_second')['committed'])
        self.assertEqual(s.network.snapshot(),before);self.assertEqual(s.budget('foe2')['actions_remaining'],2)

    def test_ally_defeat_ends_field_without_affecting_owner(self):
        s=ready();s.vitals['foe2']['hp']=1;s.guards['foe2'].update(state='broken',remaining=0)
        r=attack(s);self.assertTrue(r['barrier_interception']['paid']);self.assertFalse(s.barrier_states['ward']['active'])
        self.assertTrue(s.alive('pilot'));self.assertEqual(s.metrics['pilot']['projection_link_ends'],1)

    def test_unconscious_ally_remains_protected(self):
        s=ready();s.sleep['foe2']['severity']=2;self.assertTrue(attack(s)['barrier_interception']['paid'])

    def test_insufficient_owner_fuel_passes_full_attack_without_partial_payment(self):
        s=ready();s.network.amounts['barrier_power']['white']=F('.5');r=attack(s)
        self.assertFalse(r['barrier_interception']['paid']);self.assertEqual(r['raw_damage'],r['barrier_interception']['raw_before']);self.assertEqual(mana(s),.5)

    def test_incoming_friendly_fire_is_still_intercepted(self):
        s=ready();s.entities['foe']['team']='blue';self.assertTrue(attack(s)['barrier_interception']['paid'])

    def test_cover_only_changes_this_ranged_hit_and_confirmation_defense(self):
        s=ready();before=deepcopy(s.characters['foe2']);roll=boundary_roll(s)
        self.assertTrue(2<=roll<=19);r=attack(s,roll=roll)
        self.assertFalse(r['hit']);self.assertEqual(r['cover']['bonus'],2);self.assertEqual(mana(s),6.75)
        self.assertEqual(s.characters['foe2'],before);self.assertEqual(s.interface('foe2')['stats']['initiative'],before['stats']['initiative'])
        d=scene(orders=False,cover=False);a=ready(d);self.assertTrue(attack(a,roll=roll)['hit']);self.assertEqual(mana(a),6)

    def test_cover_confirmation_and_natural_twenty_keep_common_rules(self):
        s=ready();roll=boundary_roll(s);r=attack(s,roll=20,confirmation=roll)
        self.assertTrue(r['hit']);self.assertFalse(r['critical']);self.assertTrue(r['barrier_interception']['paid'])
        a=ready(scene(orders=False,cover=False));self.assertTrue(attack(a,roll=20,confirmation=roll)['critical'])

    def test_full_solid_block_rejects_attack_instead_of_large_bonus(self):
        d=scene(orders=False,cover=False);spatial(d)['world']['columns']=[column(5,5,wall=1,opaque=True)]
        s=ready(d);r=attack(s);self.assertFalse(r['committed']);self.assertEqual(mana(s),6.75)
        self.assertFalse(s.budget('foe')['offensive_used'])

    def test_best_cover_does_not_stack_repeated_features(self):
        d=scene(orders=False);f=d['cover']['features'][0]
        d['cover']['features']+=[dict(f,id='heavy',tier='substantial'),dict(f,id='repeated')]
        s=Session(d);r=s.cover('foe','foe_attack','foe2');self.assertEqual(r['bonus'],4);self.assertEqual(len(r['candidates']),3)

    def test_cover_is_directional_and_requires_actual_ray_crossing(self):
        for change in (lambda d:d['cover']['features'][0].update(incoming_sign=1),lambda d:d['cover']['features'][0].update(cells=[[5,0,0]])):
            d=scene(orders=False);change(d);self.assertEqual(Session(d).cover('foe','foe_attack','foe2')['bonus'],0)

    def test_melee_or_unqualified_weapon_gains_no_cover_modifier(self):
        d=scene(orders=False);d['cover']['ranged']=[];s=ready(d)
        self.assertEqual(attack(s)['cover']['bonus'],0)

    def test_programmable_tier_expression_uses_actual_distance_and_is_bounded(self):
        d=scene(orders=False);d['cover']['features'][0]['tier']='narrow';s=Session(d)
        self.assertEqual(s.cover('foe','foe_attack','foe2')['bonus'],6)
        s.positions['foe']=(6,5,0);self.assertEqual(s.cover('foe','foe_attack','foe2')['bonus'],4)

    def test_invalid_expression_random_reference_and_result_reject(self):
        for expression in (-1,21,True,1.5,dict(ref='secret'),dict(op='random',args=[0,2])):
            d=scene(orders=False);d['cover']['tiers'][0]['bonus']=expression
            with self.assertRaises(ValueError):Session(d)
        d=scene(orders=False);d['cover']['tiers'][0]['bonus']=dict(op='add',args=[dict(ref='distance_feet'),100])
        with self.assertRaisesRegex(ValueError,'0 through 20'):Session(d).cover('foe','foe_attack','foe2')

    def test_bad_partial_feature_duplicate_and_unsupported_policy_reject(self):
        for change in (lambda d:d['cover']['features'].append(deepcopy(d['cover']['features'][0])),
            lambda d:d['cover']['features'][0].update(tier='unknown'),lambda d:d['cover']['features'][0].update(cells=[[30,30,0]]),
            lambda d:d['cover']['features'][0].update(partial_obstacle_confirmed=False),lambda d:d['policy'].update(cover='automatic_canonical_bonus')):
            d=scene(orders=False);change(d)
            with self.assertRaises(ValueError):Session(d)

    def test_smoke_remains_separate_and_cover_does_not_add_armor(self):
        d=scene(orders=False);spatial(d)['world']['columns']=[column(6,5,smoke=True)];s=ready(d);r=attack(s)
        self.assertEqual(r['geometry']['accuracy_modifier'],-2);self.assertEqual(r['cover']['bonus'],2)
        a=ready(scene(orders=False,cover=False));plain=attack(a);self.assertEqual(r['damage'],plain['damage'])

    def test_damage_failure_rolls_back_cover_metrics_and_interception_fuel(self):
        s=ready();resources=s.network.snapshot();metrics=deepcopy(s.metrics);budgets=deepcopy(s.budgets)
        def broken(*a,**kw):raise ValueError('forced projection damage failure')
        s.damage=broken
        with self.assertRaisesRegex(ValueError,'forced projection'):attack(s)
        self.assertEqual(s.network.snapshot(),resources);self.assertEqual(s.metrics,metrics);self.assertEqual(s.budgets,budgets)
        self.assertIsNone(s.projection_context);self.assertIsNone(s.barrier_raw_context)

    def test_cover_expression_error_is_atomic_before_weapon_commit(self):
        d=scene(orders=False);d['cover']['tiers'][0]['bonus']=dict(op='div',args=[2,dict(ref='round')]);s=ready(d)
        s.round=3;before=s.network.snapshot();metrics=deepcopy(s.metrics)
        with self.assertRaises(ValueError):attack(s)
        self.assertEqual(s.network.snapshot(),before);self.assertEqual(s.metrics,metrics)

    def test_no_cover_or_active_projection_preserves_frozen_resolver(self):
        d=scene(orders=False,cover=False);a=trial(Session(d),d,42,0,2,True,lambda:True)
        b=old_trial(OldSession(d['barrier']),d['barrier'],42,0,2,True,lambda:True)
        for key in ('bodies','machines','guards','resources','turns','budgets','spatial','area','launchers'):self.assertEqual(a['state'][key],b['state'][key],key)
        for body,m in b['metrics'].items():
            for key,value in m.items():self.assertEqual(a['metrics'][body][key],value)

    def test_fresh_field_target_and_fuel_do_not_leak_across_trials(self):
        s=ready();a=s.fresh();b=s.fresh();a.barrier_states['ward'].update(active=True,target='pilot');a.network.amounts['barrier_power']['white']=F(0)
        self.assertFalse(b.barrier_states['ward']['active']);self.assertIsNone(b.barrier_states['ward']['target']);self.assertEqual(mana(b),7.5)

    def test_bounded_work_and_outside_study_control_round_reject(self):
        p=plan();p['max_work']=1
        with self.assertRaises(ValueError):prepare(p)
        p=plan();p['base']['orders'][0]['round']=3
        with self.assertRaises(ValueError):prepare(p)


if __name__=='__main__':unittest.main()
