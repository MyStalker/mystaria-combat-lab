from copy import deepcopy
import unittest
from combat_lab.engine import canonical
from combat_lab.hp_links import Session,trial,prepare
from combat_lab.hp_links_fixtures import scene,plan,install,resume_plan
from combat_lab.hp_links_schema import RANGES,SIZE_FACTORS
from combat_lab.hp_countersensors import Session as CounterSession,trial as counter_trial
from combat_lab.hp_defense import spatial

SEED=20261214
def sp(d):return spatial(d['countersensors']['sensors']['planning']['awareness']['tactics']['scenario']['environment']['defense'])
def comps(d):return {c['id']:c for c in sp(d)['encounter']['scene']['shared']['body']['kernel']['engineering']['components']}
def run(d,index=0):return trial(Session(d),d,SEED,index,1,True,lambda:True)
def relayed(name='linked_contact',d=None):
    s=Session(d or scene(name));s.sensor_observe('pilot',True);return s,[c['position'] for c in s.sense('foe2')]

class LinkTests(unittest.TestCase):
    def test_approved_range_table_and_size_factors(self):
        self.assertEqual(RANGES,{1:100,2:300,3:1000,4:3000,5:10000,6:30000})
        self.assertEqual(list(SIZE_FACTORS.values()),[0.25,1,3,10,30])
        for quality,size in [(1,'miniature'),(3,'handheld'),(6,'industrial')]:
            d=scene();d['devices'][0]=install(d['countersensors']['sensors'],'pilot','cipherlight_transmitter',quality,size,'alt')
            with self.subTest(quality=quality,size=size):self.assertEqual(Session(d).send_range['pilot'],RANGES[quality]*SIZE_FACTORS[size])

    def test_line_of_light_delivers_current_contacts_to_receive_only_ally(self):
        s,rows=relayed();self.assertIn([7,6,0],rows);self.assertNotIn([0,6,0],rows)
        d=s.decision('foe2','movement');self.assertEqual(d['contact_target']['position'],[7,6,0]);self.assertIsNone(d['planned_attack'])
        self.assertEqual(s.link_log,[dict(round=0,sender='pilot',contacts=3,delivered=['foe2'])])

    def test_wall_range_and_concealment_stop_or_empty_the_relay(self):
        self.assertEqual(relayed('blocked_link')[1],[]);self.assertEqual(relayed('out_of_range')[1],[])
        s,rows=relayed('concealed_source');self.assertNotIn([7,6,0],rows);self.assertEqual(s.link_log[0]['delivered'],['foe2'])
        self.assertEqual(s.decision('foe2','movement')['kind'],'hold')

    def test_relay_is_current_round_only_and_needs_a_recorded_sample(self):
        s=Session(scene());self.assertEqual([c['position'] for c in s.sense('foe2')],[])
        s.sense('pilot',False);self.assertEqual(s.sense('foe2'),[])
        s.sense('pilot',True);self.assertTrue(s.sense('foe2'));s.round+=1;self.assertEqual(s.sense('foe2'),[])

    def test_unconscious_or_absent_parties_do_not_link(self):
        s=Session(scene());s.conscious=lambda b:b!='pilot';s.sensor_observe('pilot',True);self.assertEqual(s.sense('foe2'),[])
        s=Session(scene());s.conscious=lambda b:b!='foe2';s.sensor_observe('pilot',True);self.assertEqual(s.relayed,{})

    def test_relayed_contacts_are_identity_free(self):
        s,_=relayed();text=canonical(s.sensor_observe('foe2')['contacts'])
        for word in ('"id"','team','foe','pilot','link'):self.assertNotIn(word,text)

    def test_seeded_trial_moves_toward_relayed_contact_without_attacking(self):
        for index in (0,1):
            m=run(scene(),index)['metrics'];self.assertEqual(m['foe2']['sensor_contact_moves'],1);self.assertEqual(m['foe2']['attempts'],0)
            self.assertEqual(m['pilot']['link_deliveries'],2);self.assertEqual(m['foe2']['link_contacts_received'],6)

    def test_no_shares_replays_countersensor_trial_exactly(self):
        for name in ('linked_contact','concealed_source'):
            d=scene(name);d['shares']=[];d['investigate']=[];self.assertFalse(Session(d).links_active)
            for index in (0,1):
                with self.subTest(name=name,index=index):
                    c=d['countersensors'];self.assertEqual(canonical(run(d,index)),canonical(counter_trial(CounterSession(c),c,SEED,index,1,True,lambda:True)))

    def test_receipts_snapshot_fresh_and_resume_budget(self):
        rows,work=prepare(plan());r=rows[0]['receipts']['links'];self.assertEqual(r['send_range_feet'],{'pilot':100})
        self.assertLessEqual(max(r['geometry_ceiling'].values()),250000);self.assertLessEqual(work,50000000)
        s=rows[0]['template'];self.assertIn('links',s.snapshot());self.assertNotIn('links',rows[1]['template'].snapshot())
        f=s.fresh();self.assertIsInstance(f,Session);self.assertEqual(f.metrics['foe2']['link_contacts_received'],0);self.assertEqual(f.link_log,[])
        self.assertLessEqual(prepare(resume_plan())[1],resume_plan()['max_work'])

class LinkValidationTests(unittest.TestCase):
    def bad(self,change,message):
        d=scene();change(d)
        with self.assertRaisesRegex(ValueError,message):Session(d)

    def test_invalid_hardware_and_shares_reject(self):
        self.bad(lambda d:d['devices'][0].update(qualification_confirmed=False),'explicitly qualified')
        self.bad(lambda d:comps(d)['pilot_link_module'].update(classification='orb'),'Transmitter/Receiver/Transceiver')
        self.bad(lambda d:comps(d)['pilot_link_module'].update(quality=0),'Transmitter/Receiver/Transceiver')
        self.bad(lambda d:comps(d)['pilot_link_module'].update(ratings=[dict(name='range_feet',value=500)]),'exact approved broadcast Range')
        self.bad(lambda d:d['devices'][1].update(equipment='missing'),'equipped loadout')
        self.bad(lambda d:d['devices'].append(dict(deepcopy(d['devices'][1]),id='copy')),'Transmitter/Receiver/Transceiver')
        self.bad(lambda d:d['devices'].pop(),'receiving modules')
        self.bad(lambda d:d['shares'][0].update(recipients=['foe']),'receiving modules')
        self.bad(lambda d:d['shares'][0].update(sender='foe2'),'sending module and operating')
        self.bad(lambda d:d.update(investigate=['pilot']),'approach recipients')

if __name__=='__main__':unittest.main()
