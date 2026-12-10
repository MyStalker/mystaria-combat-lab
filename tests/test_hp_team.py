from copy import deepcopy
import unittest
from combat_lab.engine import canonical
from combat_lab.hp_team import Session,trial,prepare
from combat_lab.hp_team_fixtures import scene,plan,resume_plan
from combat_lab.hp_team_policy import decide
from combat_lab.hp_links import Session as LinkSession,trial as links_trial

SEED=20261227
def run(d,index=0):return trial(Session(d),d,SEED,index,1,True,lambda:True)
def pair(name='focus',d=None):
    s=Session(d or scene(name));a=s.decision('foe','offense',True);b=s.decision('foe2','offense',True);return s,a,b

class TeamTests(unittest.TestCase):
    def test_focus_switches_to_the_marked_target(self):
        s,a,b=pair();self.assertEqual(a['target'],'pilot');self.assertEqual(b['target'],'pilot')
        self.assertEqual(b['team']['chosen'],'coordinated');self.assertEqual(b['team']['bonus'],40)
        self.assertEqual(s.signal_log,[dict(round=0,sender='foe',phase='offense',delivered=['foe2'])])

    def test_spread_switches_away_from_the_marked_target(self):
        _,a,b=pair('spread');self.assertEqual(a['target'],'pilot');self.assertEqual(b['target'],'mech');self.assertEqual(b['team']['mode'],'spread')

    def test_without_signal_or_line_of_light_the_default_target_stays(self):
        for name in ('silent','blocked_signal'):
            with self.subTest(name=name):
                _,_,b=pair(name);self.assertEqual(b['target'],'mech');self.assertEqual(b['team']['intents'],0)

    def test_equal_weights_keep_the_default_without_an_alternative(self):
        d=scene();d['coordinators'][0].update(focus=25,spread=25);_,_,b=pair(d=d)
        self.assertEqual(b['target'],'mech');self.assertEqual(b['team']['mode'],'none');self.assertIsNone(b['team']['alternative'])

    def test_marks_are_current_round_identity_free_positions(self):
        s,_,_=pair();o=s.team_observe('foe2');self.assertEqual(o['intents'],[dict(position=[2,1,0],observed_round=0)])
        self.assertNotIn('pilot',canonical(o['intents']));s.round+=1;self.assertEqual(s.team_observe('foe2')['intents'],[])

    def test_marks_never_grant_attack_without_own_sight(self):
        s=Session(scene());s.marks={'foe2':{'foe':dict(position=[7,7,0],observed_round=0)}}
        r=s.decision('foe2','offense');self.assertIn(r['target'],('pilot','mech'))

    def test_unconscious_sender_signals_nothing(self):
        s=Session(scene());s.conscious=lambda b:b!='foe';s.decision('foe','offense',True);self.assertEqual(s.marks,{})

    def test_seeded_trial_coordinates_without_extra_attacks(self):
        for index in (0,1):
            m=run(scene(),index)['metrics']
            self.assertEqual(m['foe2']['team_coordinated'],2);self.assertEqual(m['foe2']['attempts'],1);self.assertEqual(m['foe']['attempts'],1)

    def test_no_coordinators_replays_link_trial_exactly(self):
        for name in ('focus','spread'):
            d=scene(name);d['coordinators']=[];d['signals']=[];self.assertFalse(Session(d).team_active)
            for index in (0,1):
                with self.subTest(name=name,index=index):
                    l=d['links'];self.assertEqual(canonical(run(d,index)),canonical(links_trial(LinkSession(l),l,SEED,index,1,True,lambda:True)))

    def test_receipts_snapshot_fresh_and_resume_budget(self):
        rows,work=prepare(plan());r=rows[0]['receipts']['team']
        self.assertLessEqual(max(r['geometry_ceiling'].values()),250000);self.assertLessEqual(work,50000000)
        s=rows[0]['template'];self.assertIn('team',s.snapshot());self.assertNotIn('team',rows[1]['template'].snapshot())
        f=s.fresh();self.assertIsInstance(f,Session);self.assertEqual(f.signal_log,[]);self.assertEqual(f.metrics['foe2']['team_coordinated'],0)
        self.assertLessEqual(prepare(resume_plan())[1],resume_plan()['max_work'])

class TeamValidationTests(unittest.TestCase):
    def bad(self,change,message):
        d=scene();change(d)
        with self.assertRaisesRegex(ValueError,message):Session(d)

    def test_invalid_coordinators_and_signals_reject(self):
        self.bad(lambda d:d['coordinators'].append(deepcopy(d['coordinators'][0])),'one entry per declared geometric planner')
        self.bad(lambda d:d['coordinators'][0].update(actor='pilot'),'one entry per declared geometric planner')
        self.bad(lambda d:d['signals'][0].update(sender='pilot'),'sending module')
        self.bad(lambda d:d['signals'][0].update(recipients=['foe']),'same-team coordinators')
        self.bad(lambda d:d['links']['devices'].pop(),'same-team coordinators')
        self.bad(lambda d:d['coordinators'][0].update(focus=1001),'bounded integer')

if __name__=='__main__':unittest.main()
