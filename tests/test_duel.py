from copy import deepcopy
from contextlib import closing
import json
from pathlib import Path
import tempfile
import time
import unittest
from uuid import uuid4

from combat_lab import mcp, store
from combat_lab.duel_batch import simulate, wilson
from combat_lab.duel_engine import Fighter, encounter, move, attack, take_turn, Unresolved
from combat_lab.duel_enchantments import Effect, Fire
from combat_lab.duel_equipment import WEAPONS, armor_rating, shield_stats, weapon_power, weapon_requirements
from combat_lab.duel_random import EventRolls
from combat_lab.duel_rules import category, dash_tiles, injury_stages, route, shield_contact, wound_factor
from combat_lab.duel_schema import validate
from combat_lab.duel_strategy import choose
from combat_lab.engine import simulate as legacy
from combat_lab.experiments import simulate as dispatch
from duel_fixtures import effect, fighter, spec, variants


class PrimitiveTests(unittest.TestCase):
    def test_all_cutoff_boundaries(self):
        for index, edge in enumerate((.2, .8, 1.25, 2.5, 5)):
            self.assertEqual(category(edge-1e-10, 1), index)
            self.assertEqual(category(edge, 1), index+1)

    def test_six_d20_probabilities(self):
        from combat_lab.duel_rules import succeeds
        self.assertEqual([sum(succeeds(r, c) for r in range(1, 21)) for c in range(6)], [20, 17, 13, 9, 4, 0])

    def test_candidate_a_exact_routes(self):
        from collections import Counter
        for shift, expected in ((1, {"miss": 7, "shield": 4, "body": 9}), (2, {"miss": 7, "shield": 9, "body": 4})):
            self.assertEqual(Counter(route(r, 2, shift) for r in range(1, 21)), expected)
        self.assertEqual(route(10, 2, 1, 1), "shield")
        self.assertEqual(route(14, 2, 1, 1), "parry")

    def test_strict_injury_boundaries(self):
        for p, expected in ((75, 0), (75.00001, 1), (175, 1), (175.00001, 2), (300, 2), (300.0001, 3)):
            self.assertEqual(injury_stages(p, 100), expected)

    def test_hero_progression(self):
        self.assertEqual([wound_factor(i, True) for i in range(6)], [1, .95, .95, .95, .90, .85])
        self.assertEqual([wound_factor(i, False) for i in range(4)], [1, .95, .90, .85])

    def test_shield_remaining_capacity_and_ceramics(self):
        self.assertEqual(shield_contact(45000, 19600, 0), (2, 0, 2))
        self.assertEqual(shield_contact(45000, 19600, 1), (3, 5800, 2))
        self.assertEqual(shield_contact(999, 1000, 0, True), (0, 0, 0))
        self.assertEqual(shield_contact(1000, 1000, 0, True), (3, 0, 3))
        self.assertEqual(shield_contact(4000, 1000, 0, True), (3, 1000, 3))

    def test_dash_rounding(self):
        self.assertEqual((dash_tiles(5), dash_tiles(7), dash_tiles(5, True)), (8, 11, 10))

    def test_primary_catalogue_and_quality(self):
        self.assertEqual(len(WEAPONS)-1, 31)
        a = {"str": 40, "dex": 30}
        w = {"id": "greatsword", "quality": 5, "material": "adamantite"}
        self.assertAlmostEqual(weapon_power(w, a), (.65*70*1.4*1.04*1.25)**2)
        self.assertEqual(weapon_requirements(w, a), (46, 12))

    def test_shield_profiles_and_armor_ladders(self):
        s = {"class": "heavy", "material": "adamantite", "quality": 5}
        self.assertEqual(shield_stats(s, {"class": "heavy"}), (207**2, (124, 13)))
        self.assertEqual(armor_rating({"class": "heavy", "material": "boughsteel", "quality": 5}), 115)
        self.assertEqual(armor_rating({"class": "heavy", "material": "adamantite", "quality": 5}), 170)

    def test_fire_strict_sr_and_refresh_cadence(self):
        f = Fire()
        f.apply(100)
        self.assertEqual(f.tick(100), 0)  # equality is not Burning
        f.apply(1)
        self.assertEqual(f.tick(100), 0)
        f.apply(1)
        self.assertEqual(f.tick(100), 1)  # refresh did not reset cadence
        f.apply(1000)
        self.assertEqual(f.tick(100), 2)
        f.tick(100)
        f.tick(100)
        self.assertEqual((f.magnitude, f.remaining, f.burning_rounds), (0, 0, 0))

    def test_effect_duration_finite_mp_and_full_scale(self):
        e = Effect.create(effect("dash_edge", slots=1))
        self.assertTrue(e.activate(1))
        self.assertEqual(e.remaining_mp, 17)
        self.assertFalse(e.activate(5))
        self.assertAlmostEqual(e.power_bonus(5, 0, True), .2)
        self.assertTrue(e.activate(6))
        self.assertEqual(e.remaining_mp, 14)
        f = Effect.create(effect("burning_edge", mode="mixed", slots=6))
        f.activate(1)
        self.assertEqual(f.fire_power(1), 15000)

    def test_event_rng_repeatability_and_addresses(self):
        a, b = EventRolls(42, 100), EventRolls(42, 100)
        rolls = [a.d20(i, 0, 1) for i in range(1000)]
        self.assertEqual(rolls, [b.d20(i, 0, 1) for i in range(1000)])
        self.assertTrue(all(1 <= x <= 20 for x in rolls))
        self.assertNotEqual(rolls, [b.d20(i, 1, 1) for i in range(1000)])

    def test_strategy_action_constraints(self):
        for style in ("aggressive", "defensive", "balanced", "mobile", "reach", "heavy", "dual"):
            self.assertEqual(choose(style, 1, 1, True, True, True, True).attack, "quick")
            self.assertEqual(choose(style, 0, 1, True, True, True, True).attack, "none")
        self.assertNotEqual(choose("dual", 2, 1, False, True, True, True).attack, "double")

    def test_parry_expiry_and_half_cooldown(self):
        _, normalized = validate(spec())
        c = Fighter(normalized["matchups"][0]["combatants"][0], 0, 0)
        c.parry = 1
        c.next_cooldown = True
        c.start()
        self.assertTrue(c.parry_cooldown)
        self.assertEqual(c.parry, 0)
        c.start()
        self.assertFalse(c.parry_cooldown)

    def test_armor_combined_combat_speed_and_shortfall(self):
        s = spec()
        f = s["matchups"][0]["combatants"][0]
        f["armor"] = {"class": "heavy", "quality": 1, "material": "boughsteel",
                      "fixture_speed_multiplier": .8, "fixture_str_requirement": 50}
        _, normalized = validate(s)
        actor = Fighter(normalized["matchups"][0]["combatants"][0], 0, 0)
        spd, combat = actor.speeds()
        self.assertAlmostEqual(spd, 30 * .6 * .8)
        self.assertAlmostEqual(combat, (30 * .6 + 30/4) * .8)

    def test_wound_recalculates_attributes_and_shield_eligibility(self):
        _, s = validate(spec())
        actor = Fighter(s["matchups"][0]["combatants"][0], 0, 0)
        actor.wounds = 4
        self.assertEqual(actor.attributes()["str"], 36)
        self.assertEqual(actor.receive(3), 1)
        self.assertFalse(actor.alive)

    def test_full_parry_only_one_double_strike_contact(self):
        _, s = validate(spec())
        m = s["matchups"][0]
        a, b = [Fighter(c, i, i) for i, c in enumerate(m["combatants"])]
        a.start()
        b.start()
        b.parry = 2
        class Fixed:
            def d20(self, *args): return 12
        trace = []
        attack(a, b, a.spec["weapon"], 0, "double", m["assumptions"], Fixed(), 1, trace.append)
        attack(a, b, a.spec["weapon"], 1, "double", m["assumptions"], Fixed(), 1, trace.append)
        self.assertEqual([e["route"] for e in trace], ["parry", "body"])
        self.assertEqual((b.parry_pp, b.next_cooldown), (2, False))
        expected = weapon_power(a.spec["weapon"], a.attributes()) * .6
        self.assertAlmostEqual(trace[0]["power"], expected)

    def test_natural_miss_does_not_earn_parry_pressure(self):
        _, s = validate(spec())
        m = s["matchups"][0]
        a, b = [Fighter(c, i, i) for i, c in enumerate(m["combatants"])]
        a.start()
        b.start()
        b.parry = 1
        class Fixed:
            def d20(self, *args): return 1
        attack(a, b, a.spec["weapon"], 0, "full", m["assumptions"], Fixed(), 1, lambda _: None)
        self.assertEqual((b.parry_pp, b.next_cooldown), (0, False))

    def test_mantis_arms_after_both_contacts(self):
        s = spec()
        a = s["matchups"][0]["combatants"][0]
        a["strategy"] = "dual"
        a["offhand"] = {"id": "dagger", "quality": 2, "material": "boughsteel"}
        a["weapon"]["enchantments"] = [effect("mantis_blade", slots=1)]
        s["matchups"][0]["assumptions"]["activation"] = "start_turn_when_expired_test"
        _, normalized = validate(s)
        m = normalized["matchups"][0]
        a, b = [Fighter(c, i, i) for i, c in enumerate(m["combatants"])]
        class Fixed:
            def d20(self, *args): return 20
        trace = []
        take_turn(a, b, m, Fixed(), 1, trace.append)
        first = next(e for e in trace if e["event"] == "attack")
        self.assertAlmostEqual(first["power"], weapon_power(a.spec["weapon"], a.attributes()) * .6)
        self.assertEqual(a.effects[0][0].mantis_until, 2)

    def test_fire_never_uses_physical_weapon_power(self):
        e = Effect.create(effect("burning_edge", slots=1))
        e.activate(1)
        self.assertEqual(e.fire_power(1), 860)
        self.assertEqual(e.power_bonus(1, 0, False), 0)

    def test_no_dash_edge_without_real_movement(self):
        e = Effect.create(effect("dash_edge"))
        e.activate(1)
        self.assertEqual(e.power_bonus(1, 0, False), 0)


class SchemaTests(unittest.TestCase):
    def test_progression(self):
        s = spec()
        c = s["matchups"][0]["combatants"][0]
        del c["attributes"]
        c["level"] = 5
        c["progression"] = {"starting_base": dict.fromkeys(("str", "dex", "end", "int", "spd"), 15),
            "allocated": {"str": 8, "dex": 0, "end": 0, "int": 0, "spd": 0},
            "racial_multipliers": dict.fromkeys(("str", "dex", "end", "int", "spd"), 1),
            "equipment_bonus": dict.fromkeys(("str", "dex", "end", "int", "spd"), 0)}
        _, resolved = validate(s)
        self.assertEqual(resolved["matchups"][0]["combatants"][0]["attributes"]["str"], 24)

    def test_reject_bad_inputs_and_unknown_mechanics(self):
        mutations = [lambda s: s.update(seed=True), lambda s: s.update(trials=3),
                     lambda s: s.update(trials=2_000_001), lambda s: s.update(schema_version=True),
                     lambda s: s["matchups"][0]["assumptions"].update(form_injury="canon"),
                     lambda s: s["matchups"][0]["combatants"][0]["attributes"].update(str=float("nan")),
                     lambda s: s["matchups"][0]["combatants"][0]["weapon"].update(id="imaginary"),
                     lambda s: s["matchups"][0]["combatants"][0].update(unknown=True)]
        for mutation in mutations:
            s = spec()
            mutation(s)
            with self.assertRaises(ValueError):
                validate(s)

    def test_no_hidden_fire_timing_or_mr_formula(self):
        s = spec()
        s["matchups"][0]["combatants"][0]["weapon"]["enchantments"] = [effect("burning_edge")]
        with self.assertRaises(ValueError):
            validate(s)

    def test_blank_metadata_never_double_adds_attributes(self):
        s = spec()
        c = s["matchups"][0]["combatants"][0]
        c["weapon"]["stat_enchantment"] = {"mode": "blank", "fixture_bonuses": {"str": 6, "dex": 0, "end": 0, "int": 0, "spd": 0},
            "fixture_soul_strain": 1, "included_in_sheet": True}
        _, n = validate(s)
        self.assertEqual(n["matchups"][0]["combatants"][0]["attributes"]["str"], 40)
        c["weapon"]["enchantments"] = [effect()]
        with self.assertRaises(ValueError): validate(s)

    def test_reject_illegal_dual_heavy_and_shield(self):
        for main, shield in (("maul", {"class": "medium", "material": "boughsteel", "quality": 1}),
                             ("greatsword", None)):
            s = spec()
            c = s["matchups"][0]["combatants"][0]
            c["weapon"]["id"] = main
            if shield:
                c["shield"] = shield
            else:
                c["offhand"] = {"id": "dagger", "quality": 1, "material": "boughsteel"}
            with self.assertRaises(ValueError): validate(s)

    def test_reject_mixed_sampling_modes(self):
        s = spec()
        s["matchups"].append(deepcopy(s["matchups"][0]))
        s["matchups"][1]["swap_sides"] = False
        with self.assertRaises(ValueError): validate(s)


class DuelTests(unittest.TestCase):
    def test_duel_golden_digest(self):
        result = simulate(spec(100), lambda _: True)
        # duel-2 records the intentional initiative/provenance revision. The old
        # duel-1 digest remains in historical results and commit 6649cd9.
        self.assertEqual(result["simulation_sha256"], "6d624037d66ef30bd92747550a10198fa494e26c6bcff42480f08d1cef9dc281")

    def test_canon_snapshot_hashes(self):
        from hashlib import sha1
        root = Path(__file__).resolve().parent.parent / "docs/canon"
        manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
        for path, expected in manifest["blobs"].items():
            data = (root / path).read_bytes()
            self.assertEqual(sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest(), expected, path)

    def test_symmetric_paired_warriors_neutral(self):
        s = spec(1000)
        result = simulate(s, lambda _: True)
        m = result["matchups"][0]
        self.assertEqual(m["outcomes"]["victory"], 1000)
        self.assertLess(abs(m["combatants"][0]["wins"] / 1000 - .5), .05)
        ci = m["combatants"][0]["uncertainty"]["ci95"]
        self.assertLess(ci[0], .5)
        self.assertGreater(ci[1], .5)
        self.assertEqual([c["uncertainty"]["clusters"] for c in m["combatants"]], [500, 500])

    def test_digest_and_checkpoint_independence(self):
        s = variants()
        a, b = simulate(s, lambda _: True), simulate(s, lambda _: True)
        self.assertEqual(a["simulation_sha256"], b["simulation_sha256"])
        self.assertEqual(a["matchups"], b["matchups"])
        self.assertTrue(all(m["encounters"] == 200 for m in a["matchups"]))
        self.assertIsNone(simulate(s, lambda _: False))

    def test_timeouts_are_not_draws(self):
        s = spec(10)
        for c in s["matchups"][0]["combatants"]:
            c["attributes"]["end"] = 1000
        s["matchups"][0]["max_rounds"] = 3
        m = simulate(s, lambda _: True)["matchups"][0]
        self.assertEqual(m["outcomes"], {"victory": 0, "draw": 0, "timeout": 10, "unresolved": 0})
        self.assertIsNone(m["combatants"][0]["win_rate_decisive_only"])

    def test_missing_form_rules_are_unresolved(self):
        s = spec(10)
        s["matchups"][0]["assumptions"]["form_injury"] = "unresolved"
        self.assertEqual(simulate(s, lambda _: True)["matchups"][0]["outcomes"]["unresolved"], 10)

    def test_missing_technique_mapping_is_unresolved(self):
        s = spec(10)
        s["matchups"][0]["combatants"][1]["weapon"]["id"] = "greatsword"
        s["matchups"][0]["combatants"][1]["strategy"] = "reach"
        result = simulate(s, lambda _: True)["matchups"][0]
        self.assertEqual(result["outcomes"]["unresolved"], 10)
        self.assertIn("movement_control_technique_mapping_missing", result["termination_reasons"])

    def test_trace_is_bounded_and_attack_limit(self):
        s = spec(2)
        s["trace_trials"] = 2
        m = simulate(s, lambda _: True)["matchups"][0]
        self.assertEqual(len(m["traces"]), 2)
        for t in m["traces"]:
            counts = {}
            for e in t["trace"]:
                if e["event"] == "attack":
                    key = e["round"], e["actor"]
                    counts[key] = counts.get(key, 0) + 1
            self.assertTrue(all(count <= 1 for count in counts.values()))
            ends = [e for e in t["trace"] if e["event"] == "turn_end"]
            self.assertTrue(all(0 <= e["actions_remaining"] <= 2 for e in ends))

    def test_original_golden_fixture_exact(self):
        old = {"seed": 42, "trials": 20000, "difficulty": "average", "attack_power": 100, "power_threshold": 120}
        r = dispatch(old, lambda _: True)
        self.assertEqual(r["simulation_sha256"], "be0f843ab4ea04fa116eafecc2d99c2442156e9fb2e1ee9bbfa47b8002442a0c")
        self.assertEqual([a["hits"] for a in r["attacks"].values()], [12948, 8979, 12948])


class MCPTests(unittest.TestCase):
    def test_launcher_waits_for_new_sqlite_schema(self):
        import sqlite3
        from unittest.mock import patch
        from combat_lab import launcher
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            sqlite3.connect(root / "experiments.sqlite3").close()
            with patch.object(launcher, "root", return_value=root):
                self.assertEqual(launcher.database_status(), dict(online=False, running=0, queued=0, records=0))

    def test_new_schema_and_old_worker_guard(self):
        s = spec(10)
        args = {"experiment_id": str(uuid4()), "seed": s.pop("seed"), "trials": s.pop("trials"),
                "experiment_type": s.pop("experiment_type"), "configuration": s}
        mcp.validate("submit_experiment", args)
        with tempfile.TemporaryDirectory() as t, closing(store.connect(Path(t))) as db:
            db.execute("INSERT INTO worker VALUES (1, ?)", (time.time(),))
            db.commit()
            with self.assertRaisesRegex(ValueError, "predates"):
                mcp.call(db, "submit_experiment", args)
            db.execute("INSERT INTO worker_capabilities VALUES (1, 'magic-1')")
            db.commit()
            self.assertEqual(mcp.call(db, "submit_experiment", args)["state"], "queued")
            self.assertEqual(mcp.call(db, "cancel_experiment", {"experiment_id": args["experiment_id"]})["state"], "cancelled")
            self.assertNotIn("result", mcp.call(db, "experiment_results", {"experiment_id": args["experiment_id"]}))


if __name__ == "__main__":
    unittest.main()
