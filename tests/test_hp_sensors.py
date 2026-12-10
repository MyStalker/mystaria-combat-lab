from copy import deepcopy
import unittest
from combat_lab.engine import canonical
from combat_lab.hp_sensors import Session,trial,prepare
from combat_lab.hp_sensors_policy import decide
from combat_lab.hp_sensors_fixtures import scene,plan,install,resume_plan
from combat_lab.hp_sensors_schema import RANGES,LIMITS
from combat_lab.hp_planning import Session as PlanningSession,trial as planning_trial
from combat_lab.hp_defense import spatial
from combat_lab.encounter_random import Rolls

SEED=20261210
def sp(d):return spatial(d['planning']['awareness']['tactics']['scenario']['environment']['defense'])
def body(d,name):return next(b for b in sp(d)['bodies'] if b['body']==name)
def run(d,rounds=1,index=0):return trial(Session(d),d,SEED,index,rounds,True,lambda:True)
def attacks(r,actor='foe2'):return [e for e in r['trace'] if e['event']['kind']=='attack' and e['event']['actor']==actor and e['result']['committed']]
def hostile_contacts(o):return [c for c in o['contacts'] if c['position']==[7,6,0]]
def disabled(d):d=deepcopy(d);d.update(sensors=[],investigate=[]);return d
def scramble(s,actor='foe2',fraction=1):
    basis=s.basis(actor);s.conditions[actor].add('sonic',basis/2*fraction,basis,s.round)

class SensorContactTests(unittest.TestCase):
    def test_mana_sensor_contact_moves_one_step_without_attacking(self):
        s=Session(scene());o=s.sensor_observe('foe2')
        self.assertEqual(len(hostile_contacts(o)),1);self.assertFalse(any(v['id']=='foe' for v in o['planning']['awareness']['local']['visible']))
        d=s.decision('foe2','movement')
        self.assertEqual(d['kind'],'move');self.assertEqual(d['destination'],[1,6,0]);self.assertEqual(d['contact_target']['position'],[7,6,0])
        self.assertIn('no identity',d['reason']);self.assertIsNone(d['memory_target'])
        r=run(scene());m=r['metrics']['foe2']
        self.assertEqual(m['sensor_contact_moves'],1);self.assertEqual(m['moves'],1);self.assertEqual(m['attempts'],0)
        self.assertEqual(attacks(r),[]);self.assertEqual(r['state']['spatial']['positions']['foe2'],[1,6,0])

    def test_mana_sensor_does_not_penetrate_walls(self):
        s=Session(scene('mana_wall'));self.assertEqual(hostile_contacts(s.sensor_observe('foe2')),[])
        self.assertEqual(s.decision('foe2','movement')['kind'],'hold')
        self.assertEqual(run(scene('mana_wall'))['metrics']['foe2']['moves'],0)

    def test_echosounder_quality_iii_reports_hidden_body_and_lower_quality_does_not(self):
        s=Session(scene('echo_contact'));c=hostile_contacts(s.sensor_observe('foe2'))
        self.assertEqual([x['family'] for x in c],['echo']);self.assertEqual(s.decision('foe2','movement')['contact_target']['family'],'echo')
        low=Session(scene('echo_low_quality'));self.assertEqual(low.sensor_observe('foe2')['contacts'],[])
        self.assertEqual(low.decision('foe2','movement')['kind'],'hold')
        r=run(scene('echo_low_quality'));m=r['metrics']['foe2'];self.assertEqual(m['sensor_samples'],2);self.assertEqual(m['sensor_contacts'],0)

    def test_working_range_follows_approved_quality_ladder(self):
        self.assertEqual(RANGES['mana'],{1:10,2:20,3:40,4:80,5:160,6:320})
        self.assertEqual(RANGES['echo'],{1:30,2:60,3:120,4:240,5:480,6:960})
        for quality,expected in [(1,0),(2,0),(3,1),(6,1)]:
            d2=scene();d2['sensors']=[];d2['investigate']=[]
            device=install(d2['planning'],'foe2','mana',quality,'probe');d2['sensors']=[device];d2['investigate']=['foe2']
            with self.subTest(quality=quality):self.assertEqual(len(hostile_contacts(Session(d2).sensor_observe('foe2'))),expected)

    def test_sonic_buildup_at_half_status_hp_scrambles_only_acoustic_sensors(self):
        s=Session(scene('echo_contact'));scramble(s,fraction=.98)
        self.assertEqual(len(hostile_contacts(s.sensor_observe('foe2'))),1)
        s=Session(scene('echo_contact'));scramble(s);self.assertTrue(s.effects('foe2')['acoustic_scrambled'])
        self.assertEqual(s.sensor_observe('foe2',True)['contacts'],[]);self.assertEqual(s.metrics['foe2']['sensor_disrupted'],1)
        self.assertEqual(s.metrics['foe2']['sensor_samples'],0);self.assertEqual(s.decision('foe2','movement')['kind'],'hold')
        m=Session(scene());scramble(m);self.assertEqual(len(hostile_contacts(m.sensor_observe('foe2'))),1)

    def test_mana_sensor_needs_actual_mana_while_echo_does_not(self):
        for name,expected in [('mana_contact',0),('echo_contact',1)]:
            s=Session(scene(name));s.entities['foe']['pool_ids']=[p for p in s.entities['foe']['pool_ids'] if s.pools[p]['unit']!='MP']
            with self.subTest(name=name):self.assertEqual(len(hostile_contacts(s.sensor_observe('foe2'))),expected)

    def test_contacts_are_identity_free_positions_and_footprints(self):
        o=Session(scene()).sensor_observe('foe2')
        for c in o['contacts']:self.assertEqual(set(c),{'position','profile','family','sensor','observed_round'})
        self.assertNotIn('red',canonical(o['contacts']));self.assertNotIn('foe',canonical([c for c in o['contacts']]).replace('foe2',''))

    def test_contacts_never_grant_offense(self):
        a=Session(scene());b=PlanningSession(disabled(scene())['planning'])
        off=a.decision('foe2','offense');base=b.decision('foe2','offense')
        self.assertIsNone(off['contact_target']);self.assertEqual(off['kind'],base['kind'])
        for k,v in base.items():self.assertEqual(off[k],v,k)
        d=scene();sp(d)['world']['columns']=[];r=run(d)
        self.assertEqual(r['metrics']['foe2'].get('sensor_contact_moves'),0)

    def test_visible_hostile_keeps_prior_decision(self):
        d=scene();sp(d)['world']['columns']=[]
        a=Session(d).decision('foe2','movement');b=PlanningSession(disabled(d)['planning']).decision('foe2','movement')
        self.assertIsNone(a['contact_target']);self.assertEqual({k:a[k] for k in b},b)

    def test_non_investigator_samples_without_moving(self):
        d=scene();d['investigate']=[];s=Session(d)
        self.assertEqual(len(hostile_contacts(s.sensor_observe('foe2'))),1);self.assertEqual(s.decision('foe2','movement')['kind'],'hold')
        r=run(d);self.assertEqual(r['metrics']['foe2']['sensor_samples'],2);self.assertEqual(r['metrics']['foe2']['moves'],0)

    def test_unconscious_operator_takes_no_sample(self):
        s=Session(scene());s.conscious=lambda b:b!='foe2'
        self.assertEqual(s.sense('foe2',True),[]);self.assertEqual(s.metrics['foe2']['sensor_samples'],0)

    def test_disabled_sensors_replay_planning_trial_exactly(self):
        for name in ['mana_contact','echo_contact']:
            d=disabled(scene(name));self.assertFalse(Session(d).sensors_active)
            for index in [0,1]:
                with self.subTest(name=name,index=index):
                    self.assertEqual(canonical(run(d,1,index)),canonical(planning_trial(PlanningSession(d['planning']),d['planning'],SEED,index,1,True,lambda:True)))

    def test_hidden_sheets_rolls_and_intent_do_not_affect_contacts_or_choice(self):
        a=Session(scene());b=Session(scene())
        b.vitals['foe']['hp']=1;b.characters['foe']['stats']['armor']=99999;b.characters['foe']['stats']['str_damage']=99999
        b.rolls=Rolls(1,1,['blue','red']);b.spatial_scene['encounter']['strategies'].reverse()
        self.assertEqual(a.sensor_observe('foe2'),b.sensor_observe('foe2'))
        for phase in ['movement','offense']:self.assertEqual(a.decision('foe2',phase),b.decision('foe2',phase))

    def test_pure_policy_does_not_mutate_inputs_and_is_order_stable(self):
        s=Session(scene());o=s.sensor_observe('foe2');base=PlanningSession.decision(s,'foe2','movement')
        before=canonical([o,base]);r=decide(o,s.reactive['foe2'],s.sensor_policy,True,'movement',base)
        self.assertEqual(before,canonical([o,base]));o2=deepcopy(o);o2['contacts'].reverse()
        self.assertEqual(decide(o2,s.reactive['foe2'],s.sensor_policy,True,'movement',base)['destination'],r['destination'])
        stale=deepcopy(o);stale['contacts'][0]['observed_round']+=1
        with self.assertRaises(ValueError):decide(stale,s.reactive['foe2'],s.sensor_policy,True,'movement',base)

    def test_geometry_ceiling_bounds_actual_work_and_contact_records(self):
        s=Session(scene());steps=s.board.steps;s.decision('foe2','movement',True)
        self.assertLessEqual(s.board.steps-steps,s.sensor_ceiling('foe2')+LIMITS['policy_geometry_steps'])
        self.assertLessEqual(s.sensor_ceiling('foe2'),LIMITS['policy_geometry_steps'])
        self.assertEqual(len(s.contact_log),1);self.assertEqual(s.contact_log[0]['contact_target']['position'],[7,6,0])
        f=s.fresh();self.assertEqual(f.contact_log,[]);self.assertEqual(f.metrics['foe2']['sensor_samples'],0)

    def test_snapshot_and_receipts_disclose_devices_policy_and_ranges(self):
        rows,work=prepare(plan());r=rows[0]['receipts']['sensors']
        self.assertEqual(r['ranges_feet'],{'sensor':40});self.assertIn('foe2',r['geometry_ceiling'])
        self.assertNotIn('sensors',rows[1]['template'].snapshot());self.assertIn('sensors',rows[0]['template'].snapshot())
        self.assertGreater(work,0);self.assertLessEqual(prepare(resume_plan())[1],resume_plan()['max_work'])

class SensorValidationTests(unittest.TestCase):
    def bad(self,change,message):
        d=scene('echo_contact');change(d)
        with self.assertRaisesRegex(ValueError,message):Session(d)

    def test_unqualified_or_shared_or_unowned_hardware_rejects(self):
        self.bad(lambda d:d['sensors'][0].update(qualification_confirmed=False),'explicitly qualified')
        self.bad(lambda d:d['sensors'].append(dict(deepcopy(d['sensors'][0]),id='copy')),'unused sensor hardware')
        self.bad(lambda d:d['sensors'][0].update(actor='foe',),'independent observer')
        self.bad(lambda d:d['sensors'][0].update(projector=None),'Echosounder needs')
        self.bad(lambda d:d['sensors'][0].update(family='mana'),'Echosounder needs|classifications')
        self.bad(lambda d:d['sensors'][0].update(equipment='missing'),'equipped loadout')

    def test_mismatched_quality_junk_and_range_override_reject(self):
        def comps(d):return {c['id']:c for c in sp(d)['encounter']['scene']['shared']['body']['kernel']['engineering']['components']}
        self.bad(lambda d:comps(d)['foe2_sensor_orb'].update(quality=2),'matched handheld')
        self.bad(lambda d:[c.update(quality=0) for k,c in comps(d).items() if k.startswith('foe2_sensor')],'Junk range unsourced')
        self.bad(lambda d:comps(d)['foe2_sensor_sensor'].update(ratings=[dict(name='range_feet',value=500)]),'exact approved working sensor range')
        self.bad(lambda d:comps(d)['foe2_sensor_projector'].update(classification='speaker'),'classifications')

    def test_investigators_must_be_approach_actors_with_sensors(self):
        self.bad(lambda d:d.update(investigate=['foe2','foe2']),'unique approach actors')
        self.bad(lambda d:d.update(sensors=[]),'unique approach actors')
        def hold(d):d['planning']['planners']=[];d['planning']['awareness']['tactics']['actors'][0].update(movement='hold')
        self.bad(hold,'unique approach actors')

if __name__=='__main__':unittest.main()
