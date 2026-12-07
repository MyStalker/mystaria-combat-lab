from copy import deepcopy
from fractions import Fraction
import unittest
from combat_lab.engine import canonical
from combat_lab.hp_environment import Session,fall_damage,collision,trial,prepare
from combat_lab.hp_environment_fixtures import scene,plan,SOURCE
from combat_lab.hp_defense_fixtures import spatial
from tests.test_hp_hardlight import event as native_event
from combat_lab.encounter_random import Rolls

def event(s,*args,**kw):
    if s.rolls is None:s.rolls=Rolls(20261207,0,['blue','red'])
    return native_event(s,*args,**kw)

def buried(s,amount):
    s.burial['pilot']['buildup']=Fraction(amount);s.threshold_burial('pilot',True)

def order(actor='pilot',target='pilot',actions=1):
    return dict(round=1,actor=actor,target=target,kind='struggle' if actor==target else 'rescue',actions=actions,material_access_confirmed=True,provenance=SOURCE)

class EnvironmentTests(unittest.TestCase):
    def test_fall_safe_distance_water_and_terminal_cap(self):
        for height,expected in [(0,0),(10,0),(11,3),(20,30),(510,1500),(10000,1500)]:
            with self.subTest(height=height):self.assertEqual(fall_damage(height),expected)
        self.assertEqual(fall_damage(510,True),1400);self.assertEqual(fall_damage(20,True),0)

    def test_collision_velocity_boundaries_and_no_attribute_bonus(self):
        for height,raw,penalty in [(9,0,0),(10,100,0),(249,100,0),(250,200,-2),(509,200,-2),(510,400,-4)]:
            self.assertEqual(collision(50,height),dict(raw=raw,attack_penalty=penalty))
        self.assertEqual(collision(0,10)['raw'],20)

    def test_fall_break_gap_forfeits_reserve_and_knocks_out(self):
        s=Session(scene(clearing=False));hp=s.vitals['pilot']['maximum']
        r=s.impact('pilot',hp,True)
        self.assertTrue(r['fall_break']);self.assertEqual(s.vitals['pilot']['hp'],0)
        self.assertEqual(s.guards['pilot']['remaining'],0);self.assertFalse(s.conscious('pilot'))
        self.assertEqual(s.knockouts['pilot'],1)

    def test_active_or_broken_guard_cannot_take_fall_break(self):
        for state in ['active','broken']:
            s=Session(scene(clearing=False));s.guards['pilot']['state']=state
            self.assertFalse(s.impact('pilot',1500,True)['fall_break'])

    def test_fall_bypasses_armor_and_does_not_expose_shield(self):
        s=Session(scene(clearing=False));before=s.vitals['pilot']['hp'];s.characters['pilot']['stats']['armor']=9999
        s.impact('pilot',30,True);self.assertEqual(s.vitals['pilot']['hp'],before-30)
        self.assertEqual(s.metrics['pilot']['hardlight_absorbed'],0)

    def test_incident_fresh_copies_do_not_share_state(self):
        s=Session(scene());a=s.fresh();a.impact('pilot',300,True);a.rubble['x']={}
        self.assertEqual(s.knockouts['pilot'],0);self.assertEqual(s.rubble,{})
        self.assertEqual(s.fresh().burial['pilot']['buildup'],0)

    def test_debris_ladder_density_and_one_application_per_body(self):
        for scale,base in [('minor',100),('substantial',300),('room',750),('building',1500),('monumental',3000)]:
            for density,factor in [('thin',.5),('medium',1),('dense',2)]:
                d=scene(clearing=False);d['hazards'][0].update(debris=scale,density=density)
                s=Session(d);r=s.apply_hazard('ceiling',{'pilot':1})
                self.assertEqual(len(r['recipients']),1);self.assertEqual(s.burial['pilot']['buildup'],base*factor)

    def test_no_burial_from_an_impact_without_trapping_material(self):
        d=scene(clearing=False);d['hazards'][0].update(debris='none',raw_impact=50)
        s=Session(d);s.apply_hazard('ceiling',{'pilot':1})
        self.assertEqual(s.burial['pilot']['buildup'],0);self.assertLess(s.vitals['pilot']['hp'],s.vitals['pilot']['maximum'])

    def test_impact_precedes_new_status_hp_and_has_no_fall_break(self):
        d=scene(clearing=False);d['hazards'][0].update(debris='minor',raw_impact=101)
        s=Session(d);s.apply_hazard('ceiling',{'pilot':1})
        self.assertEqual(s.vitals['pilot']['hp'],123);self.assertEqual(s.burial['pilot']['severity'],0)
        s=Session(d);s.impact('pilot',s.vitals['pilot']['maximum'])
        self.assertNotIn('pilot',s.knocked_out);self.assertEqual(s.guards['pilot']['state'],'active')

    def test_hp_loss_alone_never_escalates_existing_burial(self):
        s=Session(scene(clearing=False));buried(s,250);self.assertEqual(s.burial['pilot']['severity'],1)
        s.impact('pilot',150);self.assertEqual(s.burial['pilot']['severity'],1)

    def test_persistent_burial_has_pressure_cap_and_movement_restriction(self):
        s=Session(scene(clearing=False));buried(s,750)
        self.assertTrue(s.effects('pilot')['incapacitated']);self.assertFalse(s.preview_move('pilot',[2,5,0],'walk')['allowed'])
        self.assertFalse(s.persistent_incapacitation('pilot')) # legal struggles must remain schedulable
        s.conditions['pilot'].add('sonic',300,s.basis('pilot'),1)
        self.assertEqual(s.effects('pilot')['pressure'],3)

    def test_two_paid_struggles_are_nonoffensive_and_ignore_debris_armor(self):
        s=Session(scene(clearing=False));event(s,'turn_start');buried(s,750)
        r=s.clear_material(order(actions=2));self.assertTrue(r['committed']);self.assertEqual(r['removed'],100)
        self.assertEqual(s.budget('pilot')['actions_remaining'],0);self.assertFalse(s.budget('pilot')['offensive_used'])
        self.assertFalse(s.clear_material(order())['committed'])

    def test_weak_struggle_has_minimum_one_and_cannot_create_negative_buildup(self):
        s=Session(scene(clearing=False));event(s,'turn_start');s.characters['pilot']['attributes']['effective']['str']=0
        buried(s,1);self.assertEqual(s.clear_material(order())['removed'],1);self.assertEqual(s.burial['pilot']['buildup'],0)

    def test_unconscious_frozen_and_stunned_actors_cannot_struggle(self):
        for status in ['knockout','sleep','freeze']:
            s=Session(scene(clearing=False));event(s,'turn_start');buried(s,750)
            if status=='knockout':s.knocked_out.add('pilot')
            elif status=='sleep':s.sleep['pilot']['severity']=2
            else:s.conditions['pilot'].add('freeze',1000,s.basis('pilot'),1)
            self.assertFalse(s.clear_material(order())['committed'])

    def test_eligible_nearby_rescue_is_paid_and_uses_advanced_fraction(self):
        s=Session(scene(clearing=False));s.positions['foe2']=(2,5,0);event(s,'turn_start','foe2');buried(s,750)
        r=s.clear_material(order('foe2','pilot'));self.assertTrue(r['committed']);self.assertEqual(r['removed'],223*.25)
        self.assertEqual(s.budget('foe2')['actions_remaining'],1)

    def test_distant_rescue_and_missing_material_access_do_not_spend_actions(self):
        s=Session(scene(clearing=False));event(s,'turn_start','foe2');buried(s,750)
        self.assertFalse(s.clear_material(order('foe2','pilot'))['committed'])
        o=order('foe2','pilot');o['material_access_confirmed']=False
        self.assertFalse(s.clear_material(o)['committed']);self.assertEqual(s.budget('foe2')['actions_remaining'],2)

    def test_threshold_downgrade_does_not_remove_rubble_geometry(self):
        s=Session(scene(clearing=False));s.apply_hazard('ceiling',{'pilot':1});event(s,'turn_start')
        s.burial['pilot']['buildup']=Fraction(230);s.threshold_burial('pilot')
        s.clear_material(order());self.assertEqual(s.burial['pilot']['severity'],0)
        self.assertTrue(s.burial_receipt('pilot')['rubble_remains'])

    def test_dormant_status_break_declared_choice_has_no_double_use(self):
        for state,severity in [('dormant',1),('active',2),('broken',2)]:
            d=scene(clearing=False);d['policy']['break_choice']='use_dormant_status_break';s=Session(d)
            s.guards['pilot']['state']=state;buried(s,750);self.assertEqual(s.burial['pilot']['severity'],severity)
        d=scene(clearing=False);d['policy']['break_choice']='use_dormant_status_break';d['hazards'][0]['raw_impact']=224
        s=Session(d);s.apply_hazard('ceiling',{'pilot':1});self.assertEqual(s.burial['pilot']['severity'],2)

    def test_successful_reflex_requires_reachable_actual_safety(self):
        d=scene(clearing=False);h=d['hazards'][0];h.update(hazard_dc=1,responses=[dict(body='pilot',destination=[0,5,0],provenance=SOURCE)])
        s=Session(d);r=s.apply_hazard('ceiling',{'pilot':20})
        self.assertTrue(r['recipients'][0]['escaped']);self.assertEqual(s.burial['pilot']['buildup'],0)
        h['responses'][0]['destination']=[31,31,0];s=Session(d);r=s.apply_hazard('ceiling',{'pilot':20})
        self.assertFalse(r['recipients'][0]['escaped']);self.assertEqual(s.positions['pilot'],(1,5,0));self.assertEqual(s.burial['pilot']['buildup'],750)

    def test_successful_cover_halves_impact_and_burial_once(self):
        d=scene(clearing=False);h=d['hazards'][0];h.update(hazard_dc=1,raw_impact=41,cover_cells=[[1,5,0]],responses=[dict(body='pilot',destination=[1,5,0],provenance=SOURCE)])
        s=Session(d);r=s.apply_hazard('ceiling',{'pilot':20})['recipients'][0]
        self.assertTrue(r['cover']);self.assertEqual(r['impact']['damage'],20);self.assertEqual(s.burial['pilot']['buildup'],375)

    def test_incapacitation_prevents_reflex_escape(self):
        d=scene(clearing=False);d['hazards'][0].update(hazard_dc=1,responses=[dict(body='pilot',destination=[0,5,0],provenance=SOURCE)])
        s=Session(d);s.sleep['pilot']['severity']=2
        self.assertFalse(s.apply_hazard('ceiling',{'pilot':20})['recipients'][0]['success'])

    def test_invalid_map_cells_unknown_bodies_and_duplicate_incidents_reject(self):
        for mutate in [lambda d:d['hazards'].append(deepcopy(d['hazards'][0])),lambda d:d['hazards'][0]['cells'].append([31,31,7]),lambda d:d['hazards'][0]['cover_cells'].append([0,0,0])]:
            d=scene();mutate(d)
            with self.assertRaises(ValueError):Session(d)
        with self.assertRaises(ValueError):Session(scene()).apply_hazard('ceiling',{'pilot':21})

    def test_read_only_preview_has_no_hp_fuel_buildup_or_action_mutation(self):
        s=Session(scene());before=canonical(s.snapshot());s.hazard_preview('ceiling');s.burial_receipt('pilot')
        self.assertEqual(canonical(s.snapshot()),before)

    def test_real_seeded_encounter_processes_each_incident_once_and_keeps_clearing(self):
        d=scene();r=trial(Session(d),d,20261207,0,2,True,lambda:True)
        m=r['metrics']['pilot'];self.assertEqual(m['burial_added'],750);self.assertEqual(m['burial_removed'],200)
        self.assertEqual(m['clearing_actions'],4);self.assertEqual(r['state']['environment']['incidents_done'],['ceiling'])
        self.assertEqual(r['state']['environment']['burial']['pilot']['severity'],2)

    def test_invalid_cases_and_excessive_work_reject_before_execution(self):
        p=plan();p['max_work']=1
        with self.assertRaises(ValueError):prepare(p)

class EnvironmentBoundaryTests(unittest.TestCase):
    def test_multivoxel_body_receives_one_incident_and_one_reflex_check(self):
        d=scene(clearing=False);sp=spatial(d['defense']);next(b for b in sp['bodies'] if b['body']=='foe2')['width']=2
        d['hazards'][0]['cells']=[[2,6,0],[3,6,0]]
        s=Session(d);r=s.apply_hazard('ceiling',{'foe2':1})
        self.assertEqual(len(r['recipients']),1);self.assertEqual(s.metrics['foe2']['burial_added'],750)

    def test_failed_incident_roll_validation_keeps_hp_and_material_state(self):
        s=Session(scene(clearing=False));before=canonical(s.snapshot())
        with self.assertRaises(ValueError):s.apply_hazard('ceiling',{})
        self.assertEqual(canonical(s.snapshot()),before)

    def test_repeated_clock_turns_do_not_expire_persistent_burial(self):
        d=scene(clearing=False);d['hazards']=[];s=Session(d);buried(s,750)
        for rnd in range(1,6):event(s,'turn_start',rnd=rnd);event(s,'turn_end',rnd=rnd)
        self.assertEqual(s.burial['pilot']['buildup'],750);self.assertEqual(s.burial['pilot']['severity'],2)

    def test_initial_occupied_machine_incident_is_explicitly_unsupported(self):
        d=scene(clearing=False);d['hazards'][0]['cells']=[[1,1,0]]
        with self.assertRaisesRegex(ValueError,'biological'):Session(d).hazard_preview('ceiling')

    def test_actual_allied_rescue_and_self_action_roles_are_not_aliases(self):
        s=Session(scene(clearing=False));event(s,'turn_start');buried(s,750)
        o=order();o['kind']='rescue'
        with self.assertRaises(ValueError):s.clear_material(o)
        o=order('foe','pilot')
        with self.assertRaises(ValueError):s.clear_material(o)

    def test_clearing_failure_keeps_actions_and_buildup_unchanged(self):
        d=scene(clearing=False);d['hazards']=[];s=Session(d);event(s,'turn_start');buried(s,750)
        o=order();o['material_access_confirmed']=False;before=canonical(s.snapshot())
        self.assertFalse(s.clear_material(o)['committed']);self.assertEqual(canonical(s.snapshot()),before)

    def test_half_movement_has_no_extra_attack_or_automatic_full_restraint(self):
        d=scene(clearing=False);d['hazards']=[];s=Session(d);buried(s,250)
        self.assertTrue(s.effects('pilot')['half_movement']);self.assertFalse(s.effects('pilot')['incapacitated'])
        self.assertEqual(s.interface('pilot')['stats']['reflex'],0)

if __name__=='__main__':unittest.main()
