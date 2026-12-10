from copy import deepcopy
import unittest
from combat_lab.engine import canonical
from combat_lab.hp_countersensors import Session,trial,prepare
from combat_lab.hp_countersensors_fixtures import scene,plan,install,resume_plan
from combat_lab.hp_sensors import Session as SensorSession,trial as sensors_trial
from combat_lab.hp_defense import spatial

SEED=20261211
def sp(d):return spatial(d['sensors']['planning']['awareness']['tactics']['scenario']['environment']['defense'])
def comps(d):return {c['id']:c for c in sp(d)['encounter']['scene']['shared']['body']['kernel']['engineering']['components']}
def run(d,index=0):return trial(Session(d),d,SEED,index,1,True,lambda:True)
def hostile(s):return [c for c in s.sensor_observe('foe2')['contacts'] if c['position']==[7,6,0]]
EQUAL_CONCEALED='equal_tier_even_contest_unresolved_treated_as_concealed_test'

class CountersensorTests(unittest.TestCase):
    def test_approved_tier_formula_uses_quality_and_both_size_categories(self):
        for quality,size,target,expected in [(5,'handheld','personal',4),(3,'handheld','personal',2),(1,'miniature','vehicle',0),(2,'vehicle','personal',3),(0,'handheld','handheld',0)]:
            d=scene();d['countersensors']=[];d['target_sizes'][0]['size']=target
            d['countersensors']=[install(d['sensors'],'foe','mana',quality,'probe',size)]
            with self.subTest(quality=quality,size=size,target=target):
                self.assertEqual(Session(d).tiers(),[dict(body='foe',family='mana',tier=expected)])

    def test_higher_tier_defeats_matching_sensor_and_stops_investigation(self):
        s=Session(scene());self.assertEqual(hostile(s),[]);self.assertEqual(s.decision('foe2','movement')['kind'],'hold')
        r=run(scene());m=r['metrics']['foe2'];self.assertEqual(m['sensor_concealed'],2);self.assertEqual(m['moves'],0)
        e=Session(scene('echo_concealed'));self.assertEqual(hostile(e),[])

    def test_lower_tier_is_detected(self):
        s=Session(scene('mana_outmatched'));self.assertEqual(len(hostile(s)),1)
        self.assertEqual(s.decision('foe2','movement')['contact_target']['position'],[7,6,0])

    def test_equal_tier_follows_declared_unresolved_policy(self):
        self.assertEqual(len(hostile(Session(scene('equal_tier')))),1)
        d=scene('equal_tier');d['policy']['equal']=EQUAL_CONCEALED;self.assertEqual(hostile(Session(d)),[])

    def test_modality_must_match_and_natural_vision_is_unaffected(self):
        self.assertEqual(len(hostile(Session(scene('wrong_modality')))),1)
        d=scene();sp(d)['world']['columns']=[]
        a=Session(d).sensor_observe('foe2')['planning'];d2=deepcopy(d);d2['countersensors']=[]
        self.assertEqual(a,Session(d2).sensor_observe('foe2')['planning'])
        self.assertTrue(any(v['id']=='foe' for v in a['awareness']['local']['visible']))

    def test_multiple_modules_do_not_stack(self):
        d=scene('mana_outmatched');d['countersensors'].append(install(d['sensors'],'foe','mana',3,'second'))
        self.assertEqual(Session(d).tiers(),[dict(body='foe',family='mana',tier=2)])
        self.assertEqual(len(hostile(Session(d))),1)

    def test_coverage_is_owner_only(self):
        d=scene();s=Session(d);rows=[c['position'] for c in s.sensor_observe('foe2')['contacts']]
        self.assertIn([0,1,0],rows);self.assertIn([1,1,0],rows)

    def test_no_countersensors_replays_sensor_trial_exactly(self):
        for name in ['mana_concealed','echo_concealed']:
            d=scene(name);d['countersensors']=[];self.assertFalse(Session(d).countersensors_active)
            for index in [0,1]:
                with self.subTest(name=name,index=index):
                    self.assertEqual(canonical(run(d,index)),canonical(sensors_trial(SensorSession(d['sensors']),d['sensors'],SEED,index,1,True,lambda:True)))

    def test_observation_carries_no_concealment_identity(self):
        o=Session(scene()).sensor_observe('foe2');text=canonical(o['contacts'])
        self.assertNotIn('tier',text);self.assertNotIn('countersensor',text)

    def test_receipts_snapshot_fresh_and_resume_budget(self):
        rows,work=prepare(plan());r=rows[0]['receipts']['countersensors']
        self.assertEqual(r['tiers'],[dict(body='foe',family='mana',tier=4)]);self.assertEqual(rows[1]['receipts']['countersensors']['tiers'],[])
        s=rows[0]['template'];self.assertIn('countersensors',s.snapshot());self.assertNotIn('countersensors',rows[1]['template'].snapshot())
        f=s.fresh();self.assertIsInstance(f,Session);self.assertEqual(f.metrics['foe2']['sensor_concealed'],0)
        self.assertLessEqual(prepare(resume_plan())[1],resume_plan()['max_work'])

class CountersensorValidationTests(unittest.TestCase):
    def bad(self,change,message):
        d=scene();change(d)
        with self.assertRaisesRegex(ValueError,message):Session(d)

    def test_invalid_hardware_and_declarations_reject(self):
        self.bad(lambda d:d['countersensors'][0].update(qualification_confirmed=False),'explicitly qualified')
        self.bad(lambda d:d.update(target_sizes=[]),'declared size category')
        self.bad(lambda d:d['target_sizes'].append(deepcopy(d['target_sizes'][0])),'one declared size')
        self.bad(lambda d:comps(d)['foe_cloak_module'].update(classification='orb'),'countersensor module')
        self.bad(lambda d:comps(d)['foe_cloak_module'].update(size='enormous'),'countersensor module')
        self.bad(lambda d:comps(d)['foe_cloak_module'].update(quality=7),'countersensor module|bounded integer')
        self.bad(lambda d:d['countersensors'][0].update(equipment='missing'),'equipped loadout')
        self.bad(lambda d:d['countersensors'].append(dict(deepcopy(d['countersensors'][0]),id='copy')),'countersensor module')
        self.bad(lambda d:d['countersensors'][0].update(owner='foe2'),'owned assembly|declared size')

if __name__=='__main__':unittest.main()
