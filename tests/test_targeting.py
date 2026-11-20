from copy import deepcopy
from contextlib import closing
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
from uuid import uuid4

from combat_lab import targeting, store
from combat_lab.duel_engine import attack, take_turn as physical_turn, encounter as physical_encounter, Fighter
from combat_lab.duel_equipment import weapon_power, WEAPONS
from combat_lab.duel_rules import shifted
from combat_lab.duel_random import EventRolls
from combat_lab.elemental_engine import ElementalFighter, cast
from combat_lab.magic_schema import validate
from combat_lab.experiments import simulate
from scripts.build_precision_examples import base, primary, location, policy


class Fixed:
    def __init__(self,value=20): self.value=value
    def d20(self,*args): return self.value


def pair(s=None):
    _, normalized = validate(s or base())
    m = normalized["matchups"][0]
    actors = [ElementalFighter(c,i,i) for i,c in enumerate(m["combatants"])]
    events = []
    for a in actors:
        a.targeting_policy=m["targeting"]
        a.set_policy(m["magic"])
        a.log=events.append
        a.start()
    return *actors,m,events


class TargetingTests(unittest.TestCase):
    def test_category_shifts(self):
        self.assertEqual(targeting.SHIFTS,{"ordinary":0,"exposed":1,"armor_gap":2,"head_gap":2})
        self.assertEqual(shifted(-1,2),1)

    def test_reject_partial_or_unknown_schema(self):
        for mutate in (lambda s:s["matchups"][0].pop("targeting"),
                       lambda s:s["matchups"][0]["targeting"].update(mr="guess"),
                       lambda s:s["matchups"][0]["combatants"][0]["targeting"].update(unknown=True),
                       lambda s:s["matchups"][0]["combatants"][1]["targeting"]["locations"][0].update(fixture_ar=26)):
            s=base(); mutate(s)
            with self.assertRaises(ValueError): validate(s)

    def test_legal_opening_visibility_range_trajectory(self):
        a,b,m,_=pair()
        self.assertTrue(targeting.locations(a,b,"fire"))
        for changes in ({"visible":False},{"accessible":False},{"max_distance":1,"min_distance":1},
                        {"trajectories":["physical"]}):
            b.spec["targeting"]["locations"]=[location(**changes)]
            a.x=0;b.x=5
            self.assertEqual(targeting.locations(a,b,"fire"),[])

    def test_broad_spells_cannot_use_openings(self):
        a,b,_,_=pair(); a.spec["targeting"]["spell_delivery"]="broad"
        self.assertEqual(targeting.locations(a,b,"fire"),[])
        self.assertTrue(targeting.locations(a,b,"physical"))

    def test_no_profile_means_no_invented_openings(self):
        a,b,_,_=pair(); b.spec["targeting"]["locations"]=[]
        a.spec["targeting"]["strategy"]="precision"
        target,_,available=targeting.select(a,b,2,3301,delivery="fire")
        self.assertEqual(target["kind"],"ordinary");self.assertFalse(available)

    def test_local_ar_and_shattered_armor(self):
        a,b,_,_=pair(base(material="boughsteel"))
        self.assertEqual(targeting.local_ar(b,location("exposed")),0)
        self.assertEqual(targeting.local_ar(b,location()),25)
        self.assertEqual(targeting.local_ar(b,targeting.ORDINARY),85)

    def test_policies_and_independent_mr(self):
        a,b,_,_=pair();b.spec["magic_defense"]["fixture_extra_mr"]=30
        self.assertEqual(targeting.local_mr(b,location()),30)
        b.targeting_policy["mr"]="whole_body_test"
        self.assertEqual(targeting.local_mr(b,location()),135)

    def test_ar_is_never_used_as_mr(self):
        a,b,_,_=pair(); p=location(fixture_armor_mr=9)
        self.assertEqual(p["fixture_ar"],25)
        self.assertEqual(targeting.local_mr(b,p),9)

    def test_precision_exploits_direct_mr_gap(self):
        a,b,_,_=pair();a.spec["targeting"]["strategy"]="precision"
        target,value,_=targeting.select(a,b,2,3301,delivery="fire",element="fire",direct=True,status_factor=.7)
        self.assertEqual(target["kind"],"armor_gap");self.assertGreater(value,0)

    def test_whole_body_policy_prefers_ordinary(self):
        a,b,_,_=pair();a.spec["targeting"]["strategy"]="precision";a.targeting_policy["mr"]="whole_body_test"
        target,_,_=targeting.select(a,b,2,3301,delivery="fire",element="fire",direct=True,status_factor=.7)
        self.assertEqual(target["kind"],"ordinary")

    def test_accuracy_penalty_applied_and_one_mp_spent(self):
        a,b,m,events=pair();a.spec["targeting"]["strategy"]="precision"
        prior=a.resources.mp
        self.assertEqual(cast(a,b,2,False,Fixed(16),1,events.append),1)
        e=next(e for e in events if e["event"]=="cast")
        self.assertEqual(e["category"],4);self.assertEqual(e["route"],"miss")
        self.assertEqual(a.resources.mp,prior-1);self.assertTrue(a.offensive_used)
        self.assertEqual(cast(a,b,1,False,Fixed(),1,events.append),0)
        self.assertEqual(a.stats["power_attack"],0)

    def test_spell_headgap_has_no_physical_bonus(self):
        a,b,_,events=pair();a.spec["targeting"]["strategy"]="precision"
        b.spec["targeting"]["locations"]=[location("head_gap")]
        cast(a,b,2,False,Fixed(),1,events.append)
        e=next(e for e in events if e["event"]=="cast")
        self.assertEqual(e["raw_power"],3301)
        self.assertEqual(targeting.head_multiplier(location("head_gap"),False),1)

    def test_physical_headgap_and_power_multiply_once(self):
        a,b,m,events=pair(base(material="boughsteel"))
        a.weapon_drawn=True;a.spec["targeting"]["strategy"]="precision"
        a.spec["attributes"].update(str=50)
        b.spec["attributes"].update(end=30)
        b.spec["targeting"]["locations"]=[location("head_gap")]
        p=weapon_power(a.spec["weapon"],a.attributes())
        attack(a,b,a.spec["weapon"],0,"power",m["assumptions"],Fixed(),1,events.append)
        t=next(e for e in events if e["event"]=="targeting")
        e=next(e for e in events if e["event"]=="attack")
        self.assertEqual(t["kind"],"head_gap")
        self.assertAlmostEqual(e["power"],p*1.25*1.25)
        self.assertEqual(b.armor_condition,0)

    def test_water_and_ice_use_local_ar_without_head_bonus(self):
        for tactic in ("water_only","ice_only"):
            s=base(material="boughsteel",discipline="wakecraft",tactic=tactic)
            a,b,_,events=pair(s);a.spec["targeting"]["strategy"]="precision"
            b.spec["targeting"]["locations"]=[location("head_gap")]
            cast(a,b,2,False,Fixed(),1,events.append)
            e=next(e for e in events if e["event"]=="cast")
            self.assertEqual(e["raw_power"],3301)
            self.assertEqual(e["incoming_power"],3301)

    def test_ceramic_shield_is_not_bypassed(self):
        s=base();s["matchups"][0]["combatants"][1]["shield"]={"class":"medium","quality":2,"material":"nullporcelain"}
        a,b,_,events=pair(s);a.spec["targeting"]["strategy"]="precision"
        cast(a,b,2,False,Fixed(),1,events.append)
        self.assertEqual(b.wounds,0);self.assertEqual(b.stats["shield_contacts"],1)

    def test_gap_injury_does_not_crack_ceramic_panel(self):
        a,b,_,_=pair(base(material="glassweave"))
        self.assertEqual(targeting.receive_physical(b,1,location()),1)
        self.assertEqual(b.armor_condition,0)
        targeting.receive_physical(b,1,targeting.ORDINARY)
        self.assertEqual(b.armor_condition,1)

    def test_power_self_pressure_and_single_offense_retained(self):
        a,b,m,events=pair();a.weapon_drawn=True
        physical_turn(a,b,m,Fixed(),1,events.append,begin=False,finish=False)
        self.assertEqual(a.self_pressure,1)
        self.assertEqual(a.stats["power_attack"],1)
        self.assertEqual(a.stats["attacks"],1)
        a.start();self.assertEqual(a.self_pressure,0)

    def test_status_sr_and_magnitude_not_rebalanced(self):
        a,b,_,events=pair();a.spec["targeting"]["strategy"]="precision"
        sr=b.status_resistance("fire")
        cast(a,b,2,False,Fixed(),1,events.append)
        self.assertEqual(b.board.pools["fire"].magnitude,3301*.7)
        # END may change due to real injury; armor MR remains in the existing
        # whole-body typed-SR formula after a local direct hit.
        self.assertGreater(b.status_resistance("fire"),b.attributes()["end"]**2)

    def test_ordinary_extension_preserves_encounter_outcome(self):
        s=base();s["trials"]=2
        plain=deepcopy(s)
        for m in plain["matchups"]:
            m.pop("targeting")
            for c in m["combatants"]:c.pop("targeting")
        x=simulate(s,lambda _:True);y=simulate(plain,lambda _:True)
        self.assertEqual(x["matchups"][0]["outcomes"],y["matchups"][0]["outcomes"])
        for a,b in zip(x["matchups"][0]["combatants"],y["matchups"][0]["combatants"]):
            self.assertEqual(a["wins"],b["wins"])
            self.assertEqual(a["metric_totals"]["wounds"],b["metric_totals"]["wounds"])

    def test_configuration_not_mutated_and_digest_reproduces(self):
        s=primary();s["trials"]=2
        old=deepcopy(s)
        x=simulate(s,lambda _:True);y=simulate(s,lambda _:True)
        self.assertEqual(s,old);self.assertEqual(x["simulation_sha256"],y["simulation_sha256"])
        self.assertIn("targeting-1",x["ruleset"])
        self.assertEqual(x["matchups"][3]["combatants"][0]["targeting"]["totals"].get("armor_gap_attempts",0),0)

    def test_older_worker_refuses_new_targeting_without_reinterpreting(self):
        with tempfile.TemporaryDirectory() as temporary,closing(store.connect(Path(temporary))) as db:
            with db:
                db.execute("INSERT INTO worker VALUES(1,?)",(time.time(),))
                db.execute("INSERT INTO worker_capabilities VALUES(1,'elemental-2')")
            with self.assertRaisesRegex(ValueError,"precision-1"):
                store.submit(db,str(uuid4()),primary())

    def test_pure_evaluation_does_not_spend_or_mutate(self):
        a,b,_,_=pair();a.spec["targeting"]["strategy"]="precision"
        before=deepcopy((a.stats,b.stats,a.resources.mp,a.resources.medium,b.board.snapshot()))
        targeting.select(a,b,2,3301,delivery="fire",element="fire",status_factor=.7)
        self.assertEqual(before,(a.stats,b.stats,a.resources.mp,a.resources.medium,b.board.snapshot()))

    def test_trapped_does_not_erase_precision_difficulty(self):
        a,b,_,events=pair(base(material="boughsteel",discipline="wakecraft"))
        a.spec["targeting"]["strategy"]="precision";b.board.trapped=1
        b.spec["targeting"]["locations"]=[location()]
        cast(a,b,2,False,Fixed(),1,events.append)
        e=next(e for e in events if e["event"]=="cast")
        self.assertEqual(e["category"],2)

    def test_shatter_qualification_uses_the_actual_gap(self):
        a,b,m,events=pair(base(material="boughsteel"))
        a.spec["attributes"]["str"]=50;a.weapon_drawn=True
        a.spec["targeting"]["strategy"]="precision"
        b.spec["targeting"]["locations"]=[location()]
        b.board.apply("ice",4*b.board.sr("ice"),"setup")
        attack(a,b,a.spec["weapon"],0,"full",m["assumptions"],Fixed(),1,events.append)
        self.assertTrue(any(e["event"]=="shatter" for e in events))

    def test_interception_uses_ordinary_overflow_and_no_head_multiplier(self):
        s=base(material="boughsteel")
        s["matchups"][0]["combatants"][1]["shield"]={"class":"light","quality":1,"material":"boughsteel"}
        a,b,m,events=pair(s);a.weapon_drawn=True
        p=weapon_power(a.spec["weapon"],a.attributes())
        with patch.object(targeting,"select",return_value=(location("head_gap"),1,True)):
            attack(a,b,a.spec["weapon"],0,"power",m["assumptions"],Fixed(),1,events.append)
        e=next(e for e in events if e["event"]=="attack")
        t=next(e for e in events if e["event"]=="targeting")
        self.assertEqual(e["route"],"shield")
        self.assertEqual(t["resolved"],"ordinary")
        self.assertAlmostEqual(e["power"],p*1.25)

    def test_status_only_freeze_does_not_claim_mr_prevented_injuries(self):
        a,b,_,events=pair(base(discipline="wakecraft",tactic="freeze_only"))
        a.spec["targeting"]["strategy"]="precision"
        b.spec["targeting"]["locations"]=[location(trajectories=["freeze"])]
        cast(a,b,2,False,Fixed(),1,events.append)
        self.assertEqual(a.stats.get("targeting_mr_prevented_stages",0),0)
        self.assertEqual(b.wounds,0)

    def test_schema_one_physical_and_magic_remain_supported(self):
        from duel_fixtures import spec as warrior_spec
        from magic_fixtures import spec as magic_spec
        for build in (warrior_spec,magic_spec):
            s=build(2);m=s["matchups"][0];m["targeting"]=policy()
            for c in m["combatants"]:
                c["targeting"]={"strategy":"precision","spell_delivery":"focused","locations":[location("exposed")]}
            result=simulate(s,lambda _:True)
            self.assertEqual(result["matchups"][0]["encounters"],2)
            self.assertEqual(result["matchups"][0]["outcomes"]["unresolved"],0)

    def test_schema_one_selection_precedes_defensive_random_outcome(self):
        from magic_fixtures import spec as magic_spec
        from combat_lab.magic_engine import MagicFighter,cast as legacy_cast
        s=magic_spec(2,symmetric=True);m=s["matchups"][0];m["targeting"]=policy()
        for c in m["combatants"]:
            c["targeting"]={"strategy":"precision","spell_delivery":"focused","locations":[location("exposed")]}
        _,s=validate(s);m=s["matchups"][0]
        a,b=[MagicFighter(c,i,i) for i,c in enumerate(m["combatants"])]
        for c in (a,b):c.targeting_policy=m["targeting"];c.set_policy(m["magic"]);c.start()
        b.prepared={"response":"seize_compatible","implement":0,"power":3000}
        class NoFuture:
            def d20(self,*args):raise AssertionError("future roll read before selection")
        with patch.object(targeting,"select",side_effect=RuntimeError("selected_first")):
            with self.assertRaisesRegex(RuntimeError,"selected_first"):
                legacy_cast(a,b,2,False,NoFuture(),1,lambda _:None)


if __name__=="__main__":unittest.main()
