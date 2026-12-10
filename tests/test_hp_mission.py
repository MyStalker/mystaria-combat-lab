from copy import deepcopy
from fractions import Fraction
import unittest
from combat_lab.engine import canonical
from combat_lab.hp_mission import Mission,prepare,trial,plain
from combat_lab.hp_mission_fixtures import scene,plan,resume_plan,SPATIAL
from combat_lab.hp_team import Session as TeamSession,trial as team_trial

SEED=20261210
MISSIONS={}
def mission(name='patrol'):
    if name not in MISSIONS:MISSIONS[name]=Mission(scene(name))
    return MISSIONS[name]
def kernel_path(m,*rest):
    return SPATIAL+['encounter','scene','shared','body','kernel']+list(rest)
def pool_index(d,pool):
    k=d['base']
    for key in kernel_path(None):k=k[key]
    return next(i for i,p in enumerate(k['engineering']['pools']) if p['id']==pool)

class MissionScheduleTests(unittest.TestCase):
    def test_schedule_applies_approved_travel_pace(self):
        s=mission('patrol').schedule()
        self.assertEqual(s['totals'],dict(miles=48,travel_days=2,nights=1,encounters=2))
        self.assertEqual([r['kind'] for r in s['steps']],['encounter','travel','rest','encounter','travel'])
        self.assertEqual(s['steps'][1]['daytime_mp_fraction'],.5)
        hard=mission('hard_road').schedule()
        self.assertEqual([r.get('days') for r in hard['steps'] if r['kind']=='travel'],[4,2]);self.assertEqual(hard['totals']['travel_days'],6)
        self.assertEqual(s['party'],['mech','pilot','scout']);self.assertEqual(s['team'],'blue')
        self.assertEqual(s['steps'][0]['opponents'],['raider'])

    def test_service_schedule_reports_repair_power_and_fuel_tonnage(self):
        s=mission('service_stop').schedule();service=s['steps'][1]
        self.assertEqual(service['repairs'],[dict(repairer='pilot',machine='mech',power_per_application=60,applications=4)])
        self.assertEqual(s['fuel'],dict(medium='frozen_vital_essence',stored_mp=180,tonnes=.018))

class MissionCarryTests(unittest.TestCase):
    def test_first_encounter_replays_the_team_trial_exactly(self):
        m=mission('patrol');leg=m.legs[0]
        for index in (0,1):
            with self.subTest(index=index):
                r,_=m.encounter(0,m.start(),SEED,index,2,True,lambda:True)
                self.assertEqual(canonical(plain(r)),canonical(plain(team_trial(TeamSession(leg['data']),leg['data'],SEED,index,2,True,lambda:True))))

    def test_encounter_starts_from_carried_party_state(self):
        m=mission('patrol');state=m.start()
        state['vitals']['scout']['hp']=1;state['guards']['scout'].update(remaining=Fraction(0),state='broken')
        state['pools']['mech_codex']={'red':Fraction(3)}
        r,s=m.encounter(1,state,SEED,0,1,True,lambda:True)
        self.assertLessEqual(r['state']['bodies']['scout']['hp'],1);self.assertLessEqual(s.network.amounts['mech_codex']['red'],3)
        self.assertEqual(s.guards['scout']['state'],'broken')

    def test_hero_knockout_counts_waits_and_wakes_at_ten_percent(self):
        m=mission('patrol');state=m.start();s=m.legs[0]['template'].fresh()
        s.vitals['scout']['hp']=0;s.guards['scout'].update(remaining=Fraction(0),state='broken')
        first=m.after_encounter(s,state);self.assertEqual(first,[dict(body='scout',hero=True,count=1,unconscious_hours=1,awake_hp=23)])
        s.vitals['scout']['hp']=0;second=m.after_encounter(s,state)
        self.assertEqual(second[0]['unconscious_hours'],8);self.assertEqual(state['clock']['waiting_hours'],9);self.assertEqual(state['vitals']['scout']['hp'],23)

    def test_defeated_nonhero_stays_incapacitated_without_recovery(self):
        m=Mission(scene('patrol'));m.heroes.discard('scout');state=m.start();s=m.legs[0]['template'].fresh()
        s.vitals['scout']['hp']=0;s.guards['scout'].update(remaining=Fraction(0),state='broken')
        self.assertEqual(m.after_encounter(s,state),[dict(body='scout',hero=False,recovered=False)])
        m.rest(dict(medical_attention=True),state);self.assertEqual(state['vitals']['scout']['hp'],0);self.assertEqual(state['defeated'],['scout'])

    def test_travel_recovers_half_reservoir_per_day_prorated_and_capped(self):
        m=mission('patrol');state=m.start();state['pools']['personal']={'red':Fraction(0)}
        out=m.travel(dict(miles=12,condition='default_road',direction='outbound'),state)
        self.assertEqual(out['days'],.5);self.assertEqual(state['pools']['personal']['red'],Fraction(37,4))
        out=m.travel(dict(miles=24,condition='very_difficult',direction='return'),state)
        self.assertEqual(out['days'],4);self.assertEqual(state['pools']['personal']['red'],37);self.assertTrue(state['clock']['returned'])
        m.feeding_only.add('scout');state['pools']['scout_raider_mana']={'blue':Fraction(0),'red':Fraction(0)}
        self.assertNotIn('scout',m.travel(dict(miles=24,condition='difficult',direction='outbound'),state)['mp_recovered']);m.feeding_only.discard('scout')

    def test_rest_is_a_qualifying_night_of_sleep(self):
        m=mission('patrol')
        for medical,hp in ((False,Fraction(223,2)+1),(True,223)):
            state=m.start();state['vitals']['scout']['hp']=1;state['guards']['scout'].update(remaining=Fraction(0),state='broken')
            state['knockouts']['scout']=2;state['pools']['personal']={'red':Fraction(5)}
            m.rest(dict(medical_attention=medical),state)
            self.assertEqual(state['vitals']['scout']['hp'],hp);self.assertEqual(state['guards']['scout']['state'],'dormant')
            self.assertEqual(state['guards']['scout']['remaining'],state['guards']['scout']['maximum']);self.assertEqual(state['knockouts']['scout'],0)
            self.assertEqual(state['pools']['personal']['red'],37);self.assertEqual(state['clock']['nights'],1)

    def test_service_refuels_from_store_collects_hex_and_field_repairs(self):
        m=mission('service_stop');state=m.start();step=m.data['steps'][1]
        state['pools']['mech_codex']={'red':Fraction(10)};state['pools']['mech_hex']={'neutral':Fraction(7)};state['vitals']['mech']['hp']=200
        state['fuel']['red']=Fraction(50)
        out=m.service(step,state)
        self.assertEqual(out['fuel_used'],dict(red=50));self.assertEqual(state['pools']['mech_codex']['red'],60);self.assertEqual(state['fuel']['red'],0)
        self.assertEqual(out['hex_collected']['mech_hex'],7);self.assertEqual(state['pools']['mech_hex']['neutral'],0)
        self.assertEqual(out['repairs'],[dict(repairer='pilot',machine='mech',power=60,applications=3,hp_restored=170,mp_spent=3,stop='machine_at_maximum')])
        self.assertEqual(state['vitals']['mech']['hp'],370);self.assertEqual(state['pools']['personal']['red'],34)

    def test_repair_stops_without_mp_and_never_repairs_destroyed_hardware(self):
        m=mission('service_stop');step=m.data['steps'][1]
        state=m.start();state['vitals']['mech']['hp']=10;state['pools']['personal']={'red':Fraction(2)}
        self.assertEqual(m.service(step,state)['repairs'][0]['stop'],'insufficient_mp');self.assertEqual(state['vitals']['mech']['hp'],130)
        state=m.start();state['vitals']['mech']['hp']=0;state['destroyed']['mech']=True
        r=m.service(step,state)['repairs'][0];self.assertEqual((r['applications'],r['stop']),(0,'destroyed_not_repairable'))

class MissionRunTests(unittest.TestCase):
    def test_seeded_missions_repeat_and_stop_at_the_first_lost_encounter(self):
        m=mission('patrol');a=m.run(SEED,1,4,False,lambda:True);b=m.run(SEED,1,4,False,lambda:True)
        self.assertEqual(canonical(a),canonical(b));self.assertTrue(a['success']);self.assertEqual(a['completed_steps'],5)
        self.assertEqual(a['clock'],dict(miles=48,travel_days=2,nights=1,waiting_hours=0,returned=True))
        lost=m.run(SEED,0,4,False,lambda:True)
        self.assertFalse(lost['success']);self.assertEqual(lost['reason'],'encounter_round_limit');self.assertEqual(lost['completed_steps'],3)
        self.assertFalse(lost['clock']['returned']);self.assertEqual(len(lost['steps']),4)

    def test_service_stop_reports_fuel_tonnes_and_repairs(self):
        r=trial(mission('service_stop'),None,SEED,1,4,True,lambda:True)
        self.assertEqual(r['repair_hp'],240);self.assertAlmostEqual(r['fuel_tonnes_used'],r['fuel_used']['red']/10000)
        self.assertEqual(len(r['traces']),r['actual_encounters']);self.assertEqual(r['steps'][1]['party']['pilot']['mp'],33)

    def test_cancellation_returns_none(self):
        calls=[0]
        def pulse():calls[0]+=1;return calls[0]<3
        self.assertIsNone(mission('forced_march').run(SEED,0,4,False,pulse))

    def test_prepare_bounds_receipts_and_resume_plan(self):
        rows,work=prepare(plan());self.assertEqual([r['label'] for r in rows],['mission','no_recovery'])
        self.assertLessEqual(work,200000000);self.assertEqual(len(rows[0]['receipts']['encounters']),2)
        self.assertEqual([s['kind'] for s in rows[1]['receipts']['mission']['steps']],['encounter','travel','encounter','travel'])
        self.assertLessEqual(prepare(resume_plan())[1],resume_plan()['max_work'])
        p=plan();p['trials']=3
        with self.assertRaisesRegex(ValueError,'even paired'):prepare(p)

class MissionValidationTests(unittest.TestCase):
    def bad(self,change,message,name='service_stop'):
        d=scene(name);change(d)
        with self.assertRaisesRegex(ValueError,message):Mission(d)

    def test_invalid_party_steps_and_services_reject(self):
        self.bad(lambda d:d.update(party=['pilot','mech']),'every party-team body')
        self.bad(lambda d:d.update(party=['pilot','pilot','mech']),'unique actual party')
        self.bad(lambda d:d.update(steps=[s for s in d['steps'] if s['kind']!='encounter']),'one to four encounter steps')
        self.bad(lambda d:d['steps'].append(deepcopy(d['steps'][0])),'unique step labels')
        self.bad(lambda d:d['steps'][1]['refuel'].append('personal'),'party hardware MP pools')
        self.bad(lambda d:d['steps'][1]['hex_collection'].append('mech_codex'),'party Hex Cells')
        self.bad(lambda d:d['steps'][1]['repairs'][0].update(profile='main'),'utility spell permission')
        self.bad(lambda d:d['steps'][1]['repairs'][0].update(machine='scout'),'party machine')
        self.bad(lambda d:d['steps'][1]['repairs'][0].update(color='white'),'reservoir colour')
        self.bad(lambda d:d['fuel']['stores'].append(dict(color='red',amount=1)),'one store per colour')

    def test_party_identity_must_match_in_every_encounter(self):
        def change(d):
            i=pool_index(d,'personal');d['steps'][2]['changes'].append(dict(op='set',path=kernel_path(None,'engineering','pools',i,'contents',0,'amount'),value=30))
        self.bad(change,'identical party construction')
        def empty(d):
            i=pool_index(d,'personal');node=d['base']
            for key in kernel_path(None,'engineering','pools',i,'contents',0):node=node[key]
            node['amount']=30
        self.bad(empty,'start full')

if __name__=='__main__':unittest.main()
