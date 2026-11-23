"""Author regression cases and rejection boundaries for the isolated HP ruleset."""
from contextlib import closing
from copy import deepcopy
from pathlib import Path
import json
import tempfile
import time
import unittest
from uuid import uuid4

from combat_lab import mcp, store
from combat_lab.engine import canonical
from combat_lab.experiments import simulate, total_trials
from combat_lab.hp_d20_batch import analysis
from combat_lab.hp_d20_fixtures import armor_anchor, generalist
from combat_lab.hp_d20_rules import (
    baseline, capacity, fixed_ap, maximum_hp, mitigate, probabilities, raw_damage, resolve)
from combat_lab.hp_d20_schema import fighter, validate, SCHEMA
from combat_lab.spatial_schema import check

ROOT = Path(__file__).resolve().parent.parent


def mode(name="hammer", scaling="str", form="blunt", rating=77, requirements=None):
    return dict(name=name, scaling=scaling, form=form, weapon_rating=rating,
                requirements=requirements if requirements is not None else {"str": 11})


def combatant(name="A"):
    return dict(name=name, level=100, attributes=generalist(100),
        purchased_ranks=dict(attack=0, evasion=0),
        weapon=dict(name="test warhammer", construction_label="diagnostic only; provisional minimum",
                    weight=5, modes=[mode()]), attack_mode="hammer",
        armor=armor_anchor(100, "medium"))


def specification(trials=20, study=False):
    matchup = dict(name="reference", combatants=[combatant(), combatant("B")])
    if study:
        matchup["max_attempts"] = 50
    else:
        matchup.update(max_rounds=50, swap_sides=True, turn_order_policy="seeded_coin_fixed_test")
    return dict(experiment_type="hp_d20_attack_study_v1" if study else "hp_d20_duel_v1",
        schema_version=1, ruleset="hp-d20-1", seed=42, trials=trials,
        matchups=[matchup], trace_trials=0)


def arguments(spec):
    return dict(experiment_id=str(uuid4()), experiment_type=spec["experiment_type"],
        seed=spec["seed"], trials=spec["trials"],
        configuration={k:v for k,v in spec.items() if k not in ("experiment_type","seed","trials")})


class ArithmeticTests(unittest.TestCase):
    def test_hp_and_reference_progression(self):
        for level, strength, hp, weight in [(1,17,118,34),(10,28,162,56),(25,46,234,92),
                (50,76,354,152),(75,106,474,212),(100,136,594,272)]:
            attrs = generalist(level)
            self.assertEqual((attrs["str"], attrs["end"]), (strength,strength))
            self.assertEqual(maximum_hp(attrs["end"]), hp)
            self.assertEqual(capacity(attrs["str"],attrs["end"]), weight)
        self.assertEqual(generalist(100)["dex"], 36)
        with self.assertRaises(ValueError):
            armor_anchor(25,"medium")

    def test_author_mitigation_regressions(self):
        for raw, ap, armor, critical, expected in [
                (100,25,60,False,65), (100,25,60,True,130),
                (100,25,10,False,100), (100,25,200,False,0),
                (100,50,60,False,90), (100,0,60,False,40),
                (100,25,25,False,100), (100,25,125,False,0),
                (100,25,125,True,0)]:
            self.assertEqual(mitigate(raw,ap,armor,critical),expected)

    def test_warhammer_fixed_ap_and_five_landed_hits(self):
        f = fighter(combatant())
        a = analysis(f,f)
        self.assertEqual((a["raw_damage"],a["fixed_ap"],a["normal_landed_hp_damage"],
                          a["normal_landed_hits_to_hp_exhaustion"]),(213,22,120,5))
        for strength in (11,17,76,136,500):
            c = combatant()
            c["attributes"]["str"] = strength
            self.assertEqual(fighter(c)["fixed_ap"],22)
        self.assertEqual(raw_damage(mode(),{"str":136,"dex":16},100),313)
        self.assertEqual(fixed_ap(mode()),22)

    def test_independent_alternate_modes(self):
        c = combatant()
        c["weapon"]["modes"].append(mode("beak",form="piercing",rating=69))
        f = fighter(c)
        self.assertEqual(f["mode_ap"],{"hammer":22,"beak":40})

    def test_both_either_and_dex_support_baselines(self):
        both = mode(scaling="both",requirements=dict(str=22,dex=15))
        self.assertEqual(fixed_ap(both),25)  # floor(.65*37+77)=101, then floor quarter.
        either = mode(scaling="either",requirements=dict(str=20,dex=10,support_str=8))
        self.assertEqual(baseline(either),10)
        either["requirements"]["support_str"] = 25
        self.assertEqual(baseline(either),20)
        dex = mode(scaling="dex",requirements=dict(dex=10,support_str=8))
        self.assertEqual(baseline(dex),10)

    def test_fractional_no_premature_rounding(self):
        self.assertEqual(maximum_hp(17.9),121)
        self.assertEqual(capacity(17.4,16.6),34)
        both = mode(scaling="both",rating=.87,requirements=dict(str=1,dex=1))
        self.assertEqual(raw_damage(both,dict(str=20.1,dex=20.1)),27)
        self.assertEqual(maximum_hp(-10),54)
        self.assertEqual(maximum_hp(.2),54)
        self.assertEqual(capacity(-10,.2),2)

    def test_scaling_categories_and_fractional_fixed_ap(self):
        attrs = dict(str=136,dex=36)
        for scaling,requirements,expected in [
                ("str",dict(str=11),213),
                ("dex",dict(dex=11,support_str=5),113),
                ("either",dict(str=11,dex=11,support_str=5),213),
                ("both",dict(str=11,dex=11),188)]:
            self.assertEqual(raw_damage(mode(scaling=scaling,requirements=requirements),attrs),expected)
        # AP floors the complete baseline damage before applying its rate.
        self.assertEqual(fixed_ap(mode(rating=76.9)),21)

    def test_equal_accuracy_and_non_natural_criticals(self):
        p = probabilities(7,7)
        self.assertEqual(p["hit_including_critical"],.55)
        self.assertEqual(p["normal_hit"],.50)
        self.assertEqual(p["critical_success"],.05)
        self.assertEqual(p["critical_failure"],0)
        self.assertTrue(resolve(1,30,0)["critical"])
        self.assertFalse(resolve(20,0,30)["hit"])
        self.assertFalse(resolve(20,0,1)["critical"])
        self.assertTrue(resolve(10,0,10)["critical_failure"])


class ValidationTests(unittest.TestCase):
    def test_requirements_and_weight_rejected(self):
        for scaling, requirements, attrs in [
                ("str",dict(str=200),dict(str=136,dex=36,end=136)),
                ("both",dict(str=20,dex=40),dict(str=136,dex=36,end=136)),
                ("dex",dict(dex=10,support_str=8),dict(str=7,dex=100,end=136)),
                ("either",dict(str=20,dex=10,support_str=8),dict(str=7,dex=100,end=136))]:
            s = specification()
            c = s["matchups"][0]["combatants"][0]
            c["attributes"] = attrs
            c["weapon"]["modes"] = [mode(scaling=scaling,requirements=requirements)]
            with self.assertRaisesRegex(ValueError,"inadequate"):
                validate(s)
        s = specification()
        s["matchups"][0]["combatants"][0]["weapon"]["weight"] = 300
        with self.assertRaisesRegex(ValueError,"Weight"):
            validate(s)

    def test_weight_summed_before_floor_and_minimum_stat_disclosed(self):
        s = specification()
        c = s["matchups"][0]["combatants"][0]
        c["attributes"] = dict(str=-5,dex=.5,end=0)
        c["weapon"]["modes"] = [mode(rating=0,requirements={"str":1})]
        c["weapon"]["weight"] = .6
        c["armor"] = dict(rating=0,weight=.6)
        c["other_equipped_items"] = [dict(name="belt",weight=1.7)]
        _, r = validate(s)
        f = r["matchups"][0]["resolved"][0]
        self.assertEqual((f["weight"], f["weight_capacity"], f["max_hp"]),(2,2,54))
        self.assertEqual(f["attributes"],dict(str=1,dex=1,end=1))
        c["other_equipped_items"][0]["weight"] = 1.8
        with self.assertRaises(ValueError):
            validate(s)

    def test_permanent_caps_and_separate_temporary_modifiers(self):
        s = specification()
        c = s["matchups"][0]["combatants"][0]
        c["level"] = 1
        c["attributes"] = dict(str=1000,dex=1000,end=1000)
        c["purchased_ranks"]["attack"] = 1
        with self.assertRaisesRegex(ValueError,"ceiling"):
            validate(s)
        c["level"] = 100
        c["purchased_ranks"] = dict(attack=10,evasion=10)
        c["temporary_modifiers"] = dict(attack=5,evasion=-3,raw_damage_bonus=100)
        _, r = validate(s)
        f = r["matchups"][0]["resolved"][0]
        self.assertEqual(f["attack"]["permanent"],20)
        self.assertEqual(f["attack"]["total"],25)
        self.assertEqual(f["evasion"]["total"],17)
        self.assertEqual(f["fixed_ap"],22)
        c["purchased_ranks"]["attack"] = 11
        with self.assertRaises(ValueError):
            validate(s)

    def test_strict_unknowns_and_numerics(self):
        for key,value in [("shield",{}),("power_attack",True),("mana",10),("rear_bonus",10)]:
            s = specification()
            s["matchups"][0]["combatants"][0][key] = value
            with self.assertRaises(ValueError):
                validate(s)
        for value in (True,float("nan"),float("inf"),"17"):
            s = specification()
            s["matchups"][0]["combatants"][0]["attributes"]["str"] = value
            with self.assertRaises(ValueError):
                validate(s)
        args = arguments(specification())
        args["configuration"]["seed"] = 1
        with self.assertRaises(ValueError):
            mcp.validate("submit_experiment",args)

    def test_bounds_and_pairing(self):
        s = specification(3)
        with self.assertRaises(ValueError):
            validate(s)
        s = specification(2_000_000)
        s["matchups"][0]["max_rounds"] = 101
        with self.assertRaises(ValueError):
            validate(s)
        s = specification()
        other = deepcopy(s["matchups"][0]); other["name"] = "other"
        other["swap_sides"] = False
        s["matchups"].append(other)
        with self.assertRaises(ValueError):
            validate(s)

    def test_schema_exports_and_four_tools(self):
        self.assertEqual(set(mcp.TOOLS),{"submit_experiment","experiment_status","experiment_results","cancel_experiment"})
        self.assertEqual(json.loads((ROOT/"schemas/hp-d20-v1.schema.json").read_text()), SCHEMA)
        for study in (False,True):
            s = specification(study=study)
            check(s,SCHEMA)
            mcp.validate("submit_experiment",arguments(s))
        submission = json.loads((ROOT/"examples/hp-d20-submit.json").read_text())
        mcp.validate("submit_experiment",submission)


class SimulationTests(unittest.TestCase):
    def test_reproduction_progress_and_side_swap_symmetry(self):
        s = specification(20)
        progress = []
        a = simulate(s,lambda n: progress.append(n) or True)
        b = simulate(s,lambda _: True)
        self.assertEqual(a["simulation_sha256"],b["simulation_sha256"])
        m = a["matchups"][0]
        self.assertEqual(m["outcomes"]["unsupported"],0)
        self.assertEqual(m["combatants"][0]["wins"],m["combatants"][1]["wins"])
        self.assertEqual(m["combatants"][0]["uncertainty"]["clusters"],10)
        self.assertEqual(progress[-1],total_trials(s))
        self.assertIsNone(simulate(s,lambda _: False))

    def test_attempts_hits_and_rounds_are_distinct(self):
        s = specification(20,study=True)
        a = simulate(s,lambda _: True)
        m = a["matchups"][0]
        c = m["combatants"][0]
        endpoint = c["to_opponent_hp_exhaustion"]
        self.assertEqual(m["outcomes"]["hp_exhaustion"],20)
        self.assertEqual(endpoint["attempts"],endpoint["rounds"])
        self.assertGreater(endpoint["attempts"]["mean"],endpoint["landed_hits"]["mean"])
        self.assertGreater(c["metrics"]["attempts"],c["metrics"]["landed_hits"])
        self.assertEqual(m["analytic"][0]["probabilities"]["hit_including_critical"],.55)
        self.assertEqual(a["canon_commit"],"b6a192a23d81562d1379d78c739b66f6beee4f15")

    def test_timeouts_and_stalemates_never_invent_a_winner(self):
        s = specification(4)
        s["matchups"][0]["max_rounds"] = 1
        a = simulate(s,lambda _: True)["matchups"][0]
        self.assertEqual(a["outcomes"]["timeout"],4)
        self.assertEqual(a["outcomes"]["hp_exhaustion"],0)
        for c in s["matchups"][0]["combatants"]:
            c["armor"]["rating"] = 1000
        a = simulate(s,lambda _: True)["matchups"][0]
        self.assertEqual(a["outcomes"]["draw"],4)
        self.assertEqual(a["combatants"][0]["sampled_damage"]["hp_damage_per_attempt"]["count"],0)
        s = specification(4,study=True)
        s["matchups"][0]["max_attempts"] = 1
        a = simulate(s,lambda _: True)["matchups"][0]
        self.assertEqual(a["outcomes"]["timeout"],4)
        self.assertEqual(a["combatants"][0]["to_opponent_hp_exhaustion"]["rounds"]["count"],0)

    def test_sweeps_paired_comparisons_and_traces(self):
        for study in (False,True):
            s = specification(4,study)
            s["trace_trials"] = 2
            second = deepcopy(s["matchups"][0]); second["name"] = "WR sweep"
            second["combatants"][0]["weapon"]["modes"][0]["weapon_rating"] = 80
            s["matchups"].append(second)
            a = simulate(s,lambda _:True)
            self.assertEqual(len(a["matchups"]),2)
            self.assertEqual(a["comparisons_to_first_matchup"][0]["clusters"],4 if study else 2)
            self.assertEqual(a["comparisons_to_first_matchup"][0]["normal_landed_damage_delta"],3)
            self.assertEqual(len(a["matchups"][0]["traces"]),2)


class StoreCompatibilityTests(unittest.TestCase):
    def test_stale_worker_rejection_and_history_idempotency(self):
        with tempfile.TemporaryDirectory() as tmp, closing(store.connect(Path(tmp))) as db:
            args = arguments(specification(2))
            with db:
                db.execute("INSERT INTO worker VALUES (1,?)",(time.time(),))
            for capability in (None,"magic-1","flame-1","spatial-1"):
                with db:
                    db.execute("DELETE FROM worker_capabilities")
                    if capability:
                        db.execute("INSERT INTO worker_capabilities VALUES (1,?)",(capability,))
                with self.assertRaisesRegex(ValueError,"hp-d20-1"):
                    mcp.call(db,"submit_experiment",args)
                self.assertEqual(db.execute("SELECT count(*) FROM jobs").fetchone()[0],0)
            with db:
                db.execute("INSERT OR REPLACE INTO worker_capabilities VALUES (1,'hp-d20-1')")
            mcp.call(db,"submit_experiment",args)
            mcp.call(db,"submit_experiment",args)
            self.assertEqual(db.execute("SELECT count(*) FROM jobs").fetchone()[0],1)
            legacy = dict(experiment_id=str(uuid4()),seed=42,trials=2,difficulty="average",attack_power=100,power_threshold=120)
            mcp.call(db,"submit_experiment",legacy)
            stored = db.execute("SELECT spec FROM jobs WHERE id=?",(legacy["experiment_id"],)).fetchone()[0]
            self.assertEqual(stored,canonical({k:v for k,v in legacy.items() if k!="experiment_id"}))
            mcp.call(db,"cancel_experiment",{"experiment_id":args["experiment_id"]})
            self.assertEqual(mcp.call(db,"experiment_status",{"experiment_id":args["experiment_id"]})["state"],"cancelled")


if __name__ == "__main__":
    unittest.main()
