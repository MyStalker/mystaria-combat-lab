"""Six bounded verification groups. Only the last runs the script dispatcher.

No live queue, worker process, Monte Carlo, parameter sweep or balance metric.
"""
from copy import deepcopy
from pathlib import Path
import json
import unittest

from duel_fixtures import fighter
from magic_fixtures import magic_fighter, implement
from combat_lab import mcp
from combat_lab.experiments import simulate, total_trials
from combat_lab.spatial import Barrier, contact, ice_wall, route_attack, select_cover, spell_origin
from combat_lab.spatial_engine import Scene
from combat_lab.spatial_schema import validate

ROOT = Path(__file__).resolve().parent.parent


def entity(key, position, discipline=None, shield=False):
    sheet = magic_fighter(key, discipline) if discipline else fighter(key)
    casting = sheet.pop("caster", None)
    sheet.pop("magic_defense", None)
    sheet.pop("build_label", None)
    if shield:
        sheet["shield"] = {"class": "medium", "quality": 2, "material": "boughsteel"}
    result = dict(id=key, position=position, facing=[-1, 0], sheet=sheet,
                  attack_range=100, extra_mr=0, guard_available=True, net_pressure=0)
    if shield:
        result.update(shield_arc_degrees=90, may_turn_shield=True)
    if casting:
        result["caster"] = casting
    return result


def specification(entities, events, barriers=None, media=None):
    return dict(experiment_type="spatial_resolution_v1", schema_version=1, seed=42, trials=1,
                entities=entities, events=events, barriers=barriers or [], media=media or [],
                shield_damage_policy="piercing_blunt_test", ceramic_conflict_policy="preserve_material",
                energy_to_solid_policy="physical_thresholds_test")


def wall_event(actor="wake", kind="cast_wall"):
    return dict(kind=kind, actor=actor, implement_index=0, actions=1, mixed=False,
                mana_rounding="ceil_test", qualified=True,
                spell_policy={"spell_power": "int_squared_plus_implement_test", "attribute_power_multiplier": 1},
                wall=dict(id="ice", configuration="standard", center=[5, 0, 0], normal=[1, 0],
                          half_width=2, half_height=2, duration_turns=3, placement_legal=True))


def attack(actor="attacker", target="target"):
    return dict(kind="attack", actor=actor, target=target, delivery="ranged", power=1200,
                form="slashing", damage="delivery_only", origin="caster", attack_range=100,
                perceive_target=True, placement_legal=True, visible=True,
                targets=[dict(id=target, roll=8, ordinary_category=2)])


def area_example():
    wake = entity("wake", [15, 4, 0], "wakecraft")
    wake["sheet"]["attributes"]["int"] = 18
    wake["caster"]["implements"] = [implement(1, "wakecraft")]
    guard = entity("guard", [10, 8, 0], shield=True)
    # A visible blast may be legally faced with the held shield despite torso
    # orientation initially pointing away from the center.
    guard["facing"] = [0, 1]
    prepare = wall_event(kind="prepare_wall")
    prepare.update(trigger={"kind": "next_attack_against", "entity": "guarded"}, face_threat=True, offset=2)
    blast = attack()
    blast.update(actor="attacker", target="guarded", delivery="spell", implement_index=0,
                 actions=1, mixed=False, mana_rounding="ceil_test", origin="medium", medium="flame",
                 center=[10, 0, 0], radius=20, threat_speed=37.5,
                 targets=[dict(id="full", roll=1), dict(id="partial", roll=8), dict(id="escaped", roll=20),
                          dict(id="guarded", roll=1), dict(id="guard", roll=1)],
                 avoidance=dict(policy="speed_ratio_d20_test", partial_score=5, escape_score=15, partial_power_multiplier=.3),
                 blast={"policy": "stop"})
    return specification([entity("attacker", [0, 0, 0], "pyromancy"), wake, guard,
                          entity("full", [8, 0, 0]), entity("partial", [10, 4, 0]),
                          entity("escaped", [15, -2, 0]), entity("guarded", [15, 0, 0])],
                         [prepare, blast],
                         barriers=[dict(id="held", classification="physical", owner="guard", wounds=0,
                                        max_wounds=3, defense_multiplier=1, material_policy="equipment_table")],
                         media=[dict(id="flame", position=[40, 0, 0], perceived=True, eligible=True, remote_capable=True, units=2)])


class SpatialTests(unittest.TestCase):
    def test_01_ice_wall_construction_and_existing_casting(self):
        for configuration, defense, cover in (("standard", 1000, 1), ("protective", 500, 2)):
            b = ice_wall("wall", 1000, configuration, [5, 0, 0], [1, 0], 2, 2)
            self.assertEqual((b.defense, b.max_wounds, b.cover), (defense, 3, cover))
        wake = entity("wake", [0, 0, 0], "wakecraft")
        wake["sheet"]["attributes"]["int"] = 18
        wake["caster"]["implements"] = [implement(1, "wakecraft")]
        _, spec = validate(specification([wake], [wall_event()]))
        scene = Scene(spec)
        scene.event(spec["events"][0])
        self.assertEqual(scene.barriers["ice"].defense, 1000)
        self.assertEqual(scene.resources["wake"].mp, 27)
        self.assertEqual(scene.resources["wake"].channel_used, 1)
        self.assertEqual(scene.fighters["wake"].actions_remaining, 1)
        with self.assertRaisesRegex(ValueError, "obstructs movement"):
            scene.event(dict(kind="move", actor="wake", position=[10, 0, 0], legal=True))
        # Neither configuration invents an additional MP cost.
        self.assertNotIn("configuration_cost", spec["events"][0])

    def test_02_one_die_routing_melee_geometry_and_no_stacking(self):
        b = ice_wall("wall", 1000, "standard", [5, 0, 0], [1, 0], 2, 2)
        self.assertTrue(b.intersects([0, 0, 0], [10, 0, 0]))
        self.assertTrue(b.intersects([0, 0, 0], [5, 0, 0], endpoints=True))
        self.assertFalse(b.intersects([0, 0, 0], [5, 0, 0]))
        self.assertFalse(b.intersects([8, 0, 0], [10, 0, 0]))
        self.assertFalse(b.intersects([0, 10, 0], [10, 10, 0]))
        self.assertEqual([route_attack(r, 2, b) for r in (7, 8, 12)], ["miss", "shield", "body"])
        # The same routing function applies to an obstructed melee segment.
        self.assertTrue(b.intersects([4, 0, 0], [6, 0, 0]))
        held = Barrier("held", "physical", 1000, [10, 0, 0], [-1, 0], 0, 0, cover=2)
        chosen = select_cover([b], [0, 0, 0], [10, 0, 0], [held])
        self.assertIs(chosen, held)
        self.assertEqual(route_attack(12, 2, chosen), "shield")
        self.assertEqual(route_attack(17, 2, chosen), "body")
        self.assertIsNone(select_cover([b], [8, 0, 0], [10, 0, 0]))

    def test_03_damage_forms_condition_tracks_and_ceramic_conflict(self):
        def wall(material="ice", capacity=3):
            return Barrier("b", "magical" if material == "ice" else "physical", 1000, [5, 0, 0], [1, 0], 2, 2,
                           material=material, max_wounds=capacity)
        b = wall()
        result = contact(b, 4000, "piercing", "piercing_blunt_test")
        self.assertEqual((result["wounds_inflicted"], result["overflow"], b.wounds), (1, 3000, 1))
        self.assertFalse(b.broken)
        self.assertEqual(contact(wall(), 1000, "piercing", "piercing_blunt_test")["wounds_inflicted"], 1)
        self.assertEqual(contact(wall(), 999, "piercing", "piercing_blunt_test")["overflow"], 0)
        blunt = contact(wall(), 1500, "blunt", "piercing_blunt_test")
        self.assertEqual((blunt["defense"], blunt["wounds_inflicted"]), (750, 2))
        slash = contact(wall(), 1500, "slashing", "piercing_blunt_test")
        self.assertEqual((slash["defense"], slash["wounds_inflicted"]), (1000, 1))
        self.assertEqual(contact(wall(), 3500, "slashing", "legacy")["overflow"], 500)
        junk = wall("boughsteel", 2)
        junk.defense = 900
        self.assertEqual(contact(junk, 2000, "slashing", "legacy")["overflow"], 200)
        ceramic = wall("glassweave")
        self.assertEqual(contact(ceramic, 1500, "piercing", "piercing_blunt_test")["overflow"], 0)
        self.assertTrue(ceramic.broken)
        alternative = contact(wall("glassweave"), 1500, "piercing", "piercing_blunt_test", "piercing_overflow_test")
        self.assertEqual(alternative["overflow"], 500)

    def test_04_energy_shields_keep_power_and_have_no_physical_wounds(self):
        event = attack()
        energy = dict(id="white", classification="magical_energy", owner="target", defense_power=1000,
                      arc_degrees=90, expires_after_owner_turns=3, defense_policy="power_subtraction_test")
        _, spec = validate(specification([entity("attacker", [0, 0, 0]), entity("target", [10, 0, 0])], [event], [energy]))
        scene = Scene(spec)
        result = scene.event(event)
        self.assertEqual(result["targets"][0]["delivered_power"], 200)
        self.assertEqual(result["targets"][0]["energy_absorbed"], 1000)
        b = scene.barriers["white"]
        self.assertEqual((b.defense, b.wounds), (1000, 0))
        for form in ("piercing", "blunt", "slashing"):
            with self.assertRaisesRegex(ValueError, "Energy shields"):
                contact(b, 9000, form, "piercing_blunt_test")
        # Energy follows torso orientation; the physical wall's position does not.
        scene.event(dict(kind="face", actor="target", normal=[1, 0], legal=True))
        self.assertEqual(scene.entities["target"]["facing"], [1, 0])

    def test_05_remote_origin_perception_half_range_and_direction(self):
        medium = dict(position=[40, 0, 0], perceived=True, eligible=True, remote_capable=True, units=1)
        self.assertEqual(spell_origin([0, 0, 0], [140, 0, 0], 100, "medium", medium), [40, 0, 0])
        for flag in ("perceived", "eligible", "remote_capable"):
            with self.assertRaises(ValueError):
                spell_origin([0, 0, 0], [140, 0, 0], 100, "medium", dict(medium, **{flag: False}))
        with self.assertRaises(ValueError):
            spell_origin([0, 0, 0], [140, 0, 0], 100, "medium", medium, perceive_target=False)
        with self.assertRaisesRegex(ValueError, "Absorption"):
            spell_origin([0, 0, 0], [140, 0, 0], 100, "medium", dict(medium, position=[50.01, 0, 0]))
        self.assertEqual(spell_origin([0, 0, 0], [150, 0, 0], 100, "medium", dict(medium, position=[50, 0, 0])), [50, 0, 0])
        with self.assertRaisesRegex(ValueError, "selected origin"):
            spell_origin([0, 0, 0], [140.01, 0, 0], 100, "medium", medium)
        wall = ice_wall("b", 1000, "standard", [25, 0, 0], [1, 0], 2, 2)
        self.assertTrue(wall.intersects([0, 0, 0], [45, 0, 0]))
        self.assertFalse(wall.intersects([40, 0, 0], [45, 0, 0]))

    def test_06_area_dispatch_separate_exposure_prepared_wall_and_held_shield(self):
        spec = area_example()
        args = dict(experiment_id="00000000-0000-4000-8000-000000000001", experiment_type=spec["experiment_type"],
                    seed=42, trials=1, configuration={k: v for k, v in spec.items() if k not in ("seed", "trials", "experiment_type")})
        self.assertEqual(mcp.validate("submit_experiment", args), args["experiment_id"])
        bad = deepcopy(args)
        bad["trials"] = 2
        with self.assertRaises(ValueError):
            mcp.validate("submit_experiment", bad)
        bad = deepcopy(args)
        bad["configuration"]["events"][-1]["avoidance"].pop("partial_power_multiplier")
        with self.assertRaises(ValueError):
            mcp.validate("submit_experiment", bad)
        progress = []
        result = simulate(spec, lambda n: progress.append(n) or True)
        rows = {t["target"]: t for t in result["events"][-1]["targets"]}
        self.assertEqual((rows["full"]["exposure"], rows["full"]["delivered_power"]), ("full", 1200))
        self.assertEqual((rows["partial"]["exposure"], rows["partial"]["delivered_power"]), ("partial", 360))
        self.assertEqual((rows["escaped"]["exposure"], rows["escaped"]["delivered_power"]), ("escaped", 0))
        self.assertEqual(rows["guarded"]["cover"], "ice")
        self.assertEqual(rows["guarded"]["delivered_power"], 0)
        self.assertEqual(rows["guard"]["cover"], "held")
        self.assertEqual(rows["guard"]["delivered_power"], 0)
        self.assertEqual(result["barriers"]["ice"]["wounds"], 1)
        self.assertEqual(result["barriers"]["ice"]["center"], [13, 0, 0])
        self.assertEqual(result["entities"]["wake"]["mp"], 27)
        self.assertEqual(result["entities"]["wake"]["channel_used"], 1)
        self.assertEqual(result["entities"]["attacker"]["mp"], 27)
        self.assertEqual(result["entities"]["attacker"]["medium_units"], 28)
        self.assertEqual((total_trials(spec), progress[-1]), (1, 1))
        self.assertTrue(result["ruleset"].startswith("spatial-1"))
        exported = json.loads((ROOT/"schemas/spatial-v1.schema.json").read_text())
        from combat_lab.spatial_schema import SCHEMA
        self.assertEqual(exported, SCHEMA)


if __name__ == "__main__":
    unittest.main()
