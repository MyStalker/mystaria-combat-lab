from copy import deepcopy
import unittest

from combat_lab.duel_engine import Fighter, encounter
from combat_lab.duel_random import EventRolls
from combat_lab.duel_schema import validate
from duel_fixtures import spec


class InitiativeTests(unittest.TestCase):
    def first(self, a, b, refresh="fixed_initial"):
        s = spec(2)
        s["matchups"][0]["combatants"] = [a, b]
        s["matchups"][0]["assumptions"]["initiative_refresh"] = refresh
        _, s = validate(s)
        return encounter(s["matchups"][0], EventRolls(42, 0), 0)["first_actor"]

    def test_equal_spd_higher_dex_first_both_sides(self):
        a, b = spec()["matchups"][0]["combatants"]
        b["attributes"]["dex"] = 70
        self.assertEqual(self.first(a, b), 1)
        self.assertEqual(self.first(b, a), 0)

    def test_lower_spd_can_win_combat_speed(self):
        a, b = spec()["matchups"][0]["combatants"]
        a["attributes"].update(spd=35, dex=10)
        b["attributes"].update(spd=30, dex=70)
        self.assertEqual(self.first(a, b), 1)

    def test_hero_then_player_ties(self):
        a, b = spec()["matchups"][0]["combatants"]
        a["hero"] = False
        self.assertEqual(self.first(a, b), 1)
        a["hero"] = True
        a["player_character"] = True
        self.assertEqual(self.first(a, b), 0)

    def test_dash_not_in_initiative_speed(self):
        _, s = validate(spec())
        a = Fighter(s["matchups"][0]["combatants"][0], 0, 0)
        initial = a.speeds(include_dash=False)
        a.dash = 1.5
        self.assertEqual(a.speeds(include_dash=False), initial)
        self.assertEqual(a.speeds()[0], initial[0])
        self.assertEqual(a.speeds()[1], initial[1] * 1.5)

    def test_armor_and_wounds_change_ordinary_combat_speed(self):
        _, s = validate(spec())
        a = Fighter(s["matchups"][0]["combatants"][0], 0, 0)
        a.spec["armor"] = {"fixture_speed_multiplier": .8, "fixture_str_requirement": 0}
        self.assertEqual(a.speeds(False)[1], (30 + 30/4)*.8)
        a.wounds = 1
        self.assertAlmostEqual(a.speeds(False)[1], (30 + 30/4)*.8*.95)
