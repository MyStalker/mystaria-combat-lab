"""4.3 release review: hidden-data noninterference across the reasoning engines.

hp-sensors-1 already proves its contacts and choices ignore hidden sheets, rolls and
strategies. These checks extend the same perturbation to the later engines built on
it (countersensors, Cipherlight links and linked team coordination), whose own suites
test identity-free output but not invariance to hidden state. They are read-only
previews: no trial runs, nothing is paid and no engine behaviour changes.
"""
from copy import deepcopy
import unittest
from combat_lab.engine import canonical
from combat_lab.encounter_random import Rolls
from combat_lab.hp_countersensors import Session as CounterSession
from combat_lab.hp_countersensors_fixtures import scene as counter_scene,install
from combat_lab.hp_links import Session as LinkSession
from combat_lab.hp_links_fixtures import scene as link_scene
from combat_lab.hp_team import Session as TeamSession
from combat_lab.hp_team_fixtures import scene as team_scene


def hide(session,observer):
    """Change only state the observer may not read: hostile sheets/HP, rolls and strategy order."""
    team=session.entities[observer]['team']
    for body,entity in session.entities.items():
        if entity['team']==team:continue
        if body in session.vitals:session.vitals[body]['hp']=1
        stats=session.characters.get(body,{}).get('stats')
        if stats is not None:stats.update(armor=99999,str_damage=99999)
    session.rolls=Rolls(1,1,['blue','red'])
    session.spatial_scene['encounter']['strategies'].reverse()
    return session


class CountersensorLeakageTests(unittest.TestCase):
    def test_hidden_sheets_rolls_and_strategy_do_not_change_filtered_contacts_or_choice(self):
        for name in ('mana_concealed','mana_outmatched','echo_concealed'):
            with self.subTest(name=name):
                a=CounterSession(counter_scene(name));b=hide(CounterSession(counter_scene(name)),'foe2')
                self.assertEqual(canonical(a.sensor_observe('foe2')),canonical(b.sensor_observe('foe2')))
                for phase in ('movement','offense'):self.assertEqual(canonical(a.decision('foe2',phase)),canonical(b.decision('foe2',phase)))

    def test_concealment_tier_above_the_sensor_is_not_observable(self):
        base=counter_scene()
        hidden=[]
        for quality in (5,6):
            d=deepcopy(base);d['countersensors']=[install(d['sensors'],'foe','mana',quality,'probe')]
            s=CounterSession(d);self.assertEqual([c for c in s.sensor_observe('foe2')['contacts'] if c['position']==[7,6,0]],[])
            hidden.append((canonical(s.sensor_observe('foe2')),canonical(s.decision('foe2','movement'))))
        self.assertNotEqual(CounterSession(deepcopy(base)).tiers(),[])
        self.assertEqual(hidden[0],hidden[1])


class LinkLeakageTests(unittest.TestCase):
    def relay(self,session):
        session.sensor_observe('pilot',True)
        return canonical(dict(observation=session.sensor_observe('foe2'),decision=session.decision('foe2','movement'),log=session.link_log))

    def test_hidden_sheets_rolls_and_strategy_do_not_change_relayed_contacts_or_choice(self):
        for name in ('linked_contact','concealed_source','blocked_link','out_of_range'):
            with self.subTest(name=name):
                a=LinkSession(link_scene(name));b=hide(LinkSession(link_scene(name)),'foe2')
                self.assertEqual(self.relay(a),self.relay(b))

    def test_sender_hidden_state_is_not_relayed(self):
        a=LinkSession(link_scene());b=hide(LinkSession(link_scene()),'pilot')
        self.assertEqual(self.relay(a),self.relay(b))


class TeamLeakageTests(unittest.TestCase):
    def coordinate(self,session):
        first=session.decision('foe','offense',True);second=session.decision('foe2','offense',True)
        return canonical(dict(first=first,second=second,marks=session.marks,log=session.signal_log,observation=session.team_observe('foe2')))

    def test_hidden_target_sheets_rolls_and_strategy_do_not_change_marks_or_choice(self):
        for name in ('focus','spread','silent','blocked_signal'):
            with self.subTest(name=name):
                a=TeamSession(team_scene(name));b=hide(TeamSession(team_scene(name)),'foe2')
                self.assertEqual(self.coordinate(a),self.coordinate(b))

    def test_marks_carry_positions_only(self):
        s=TeamSession(team_scene());s.decision('foe','offense',True)
        for marks in s.marks.values():
            for mark in marks.values():self.assertEqual(set(mark),{'position','observed_round'})


if __name__=='__main__':
    unittest.main()
