from copy import deepcopy
from contextlib import closing
from pathlib import Path
import tempfile
import time
import unittest
from uuid import uuid4
from unittest.mock import patch

from combat_lab import pyromancy, targeting, store
from combat_lab.magic_schema import validate
from combat_lab.elemental_schema import validate as validate_elemental
from combat_lab.elemental_engine import cast
from combat_lab.experiments import simulate
from combat_lab.elemental import typed_sr
from scripts.build_flame_examples import matchup, spec, policy
from test_targeting import pair, Fixed


class FlameTests(unittest.TestCase):
    def actors(self, mode="adaptive_flame", **kwargs):
        return pair(spec([matchup(strategy=mode,**kwargs)],2))

    def test_zero_sr_and_positive_backcompat(self):
        for w in (0,.001,.025,.05,.1,.65):
            s=spec([matchup(weight=w)],2)
            validate(s);validate_elemental(s)
            self.assertEqual(typed_sr(20,100,3,{"policy":"end_plus_mr_squared_test","mr_weight":w}),(20+w*100)**2*3)

    def test_invalid_modes_sources_and_values(self):
        for changes in ({"strategy":"guess"},{"white_burning_multiplier":.1},{"blue_mr_bypass":1.1},
                        {"mr_scope":"all_mr"},{"blue_mr_bypass":-.1},{"unknown":True}):
            s=spec([matchup()],2);s["matchups"][0]["combatants"][0]["pyromancy"].update(changes)
            with self.assertRaises(ValueError):validate(s)
        s=spec([matchup()],2);s["schema_version"]=1
        with self.assertRaisesRegex(ValueError,"schema_version 2"):validate(s)
        s=spec([matchup()],2);s["matchups"][0]["combatants"][1]["pyromancy"]=policy()
        with self.assertRaisesRegex(ValueError,"only to a Pyromancy"):validate(s)

    def test_split_mr_before_square_not_defense_fraction(self):
        a,b,_,_=self.actors(extra_mr=30)
        self.assertEqual(b.effective_mr(),115)
        mr=pyromancy.effective_mr(b,targeting.ORDINARY,.5)
        self.assertEqual(mr,72.5)
        self.assertNotEqual(b.attributes()["end"]**2+mr**2,.5*(b.attributes()["end"]**2+115**2))
        self.assertEqual(b.effective_mr(),115)

    def test_gap_then_bypass_once_independent_mr_retained(self):
        a,b,_,_=self.actors(extra_mr=30)
        t=b.spec["targeting"]["locations"][0];t["fixture_armor_mr"]=20
        self.assertEqual(pyromancy.effective_mr(b,t,.5),40)
        t["fixture_armor_mr"]=0
        self.assertEqual(pyromancy.effective_mr(b,t,.5),30)
        b.targeting_policy["mr"]="whole_body_test"
        self.assertEqual(pyromancy.effective_mr(b,t,.5),72.5)

    def test_shattered_armor_and_no_mr_are_not_penetrated(self):
        a,b,_,_=self.actors(extra_mr=30);b.armor_condition=2
        self.assertEqual(pyromancy.effective_mr(b,None,1),30)
        a,b,_,_=self.actors(material="boughsteel")
        self.assertEqual(pyromancy.effective_mr(b,None,.5),0)

    def test_blue_exact_half_white_zero_with_expiry_and_cadence(self):
        magnitudes=[]
        for mode in ("ordinary_fire","blue_flame","white_flame"):
            a,b,m,events=self.actors(mode)
            b.board.apply("fire",100,"prior");p=b.board.pools["fire"];p.remaining=1;p.cadence=3
            old_sr=b.status_resistance("fire");old_mp=a.resources.mp;old_medium=a.resources.available_medium()
            cast(a,b,2,False,Fixed(),1,events.append)
            p=b.board.pools["fire"]
            magnitudes.append(p.magnitude-100)
            self.assertEqual(p.remaining,1 if mode=="white_flame" else 3)
            self.assertEqual(p.cadence,3)
            self.assertEqual(a.resources.mp,old_mp-1)
            self.assertEqual(a.resources.available_medium(),old_medium-1)
            self.assertEqual(a.stats["power_attack"],0)
            self.assertEqual(b.status_resistance("fire"),(b.attributes()["end"]+.65*b.effective_mr())**2)
            self.assertEqual(cast(a,b,1,False,Fixed(),1,events.append),0)
        self.assertEqual(magnitudes[1],magnitudes[0]/2)
        self.assertEqual(magnitudes[2],0)

    def test_white_does_not_start_fire(self):
        a,b,_,events=self.actors("white_flame")
        cast(a,b,2,False,Fixed(),1,events.append)
        self.assertEqual(b.board.pools["fire"].remaining,0)
        self.assertFalse(any(e.get("event") in ("status_application","status_refresh") for e in events))

    def test_zero_coefficient_preserves_legacy_contact_metrics(self):
        s=spec([matchup()],2);m=s["matchups"][0]
        m["combatants"][0].pop("pyromancy");m["magic"]["elemental_coefficient"]=0
        a,b,_,events=pair(s)
        cast(a,b,2,False,Fixed(),1,events.append)
        self.assertEqual(a.stats["fire_contacts"],1)
        self.assertEqual(a.stats["elemental_contacts"],1)
        self.assertEqual(b.board.pools["fire"].magnitude,0)

    def test_erosion_precedes_penetration_and_preserves_independent_share(self):
        a,b,_,_=self.actors(extra_mr=30)
        b.board.apply("water",5*b.board.sr("water"),"prior")
        self.assertAlmostEqual(b.effective_mr(),115*.7)
        self.assertAlmostEqual(pyromancy.effective_mr(b,None,.5),(30+85*.5)*.7)
        self.assertEqual(b.spec["magic_defense"]["fixture_extra_mr"],30)

    def test_prepared_ward_is_not_penetrated(self):
        from combat_lab.spellcasting import CastingResources
        a,b,_,events=self.actors("white_flame")
        b.caster=deepcopy(a.caster);b.resources=CastingResources(b.caster)
        b.prepared={"response":"ward","power":5000,"implement":0,"mp_reserved":1}
        cast(a,b,2,False,Fixed(),1,events.append)
        self.assertEqual(b.wounds,0)
        self.assertEqual(b.board.pools["fire"].remaining,0)
        self.assertEqual(b.stats["defenses_triggered"],1)

    def test_zero_delivery_through_shield_all_modes(self):
        for mode in ("ordinary_fire","blue_flame","white_flame"):
            s=spec([matchup(strategy=mode)],2)
            s["matchups"][0]["combatants"][1]["shield"]={"class":"medium","quality":2,"material":"nullporcelain"}
            a,b,_,events=pair(s)
            cast(a,b,2,False,Fixed(),1,events.append)
            self.assertEqual(b.wounds,0);self.assertEqual(b.board.pools["fire"].magnitude,0)

    def test_preview_pure_and_never_draws(self):
        a,b,_,_=self.actors(precision=True)
        before=deepcopy((a.stats,b.stats,a.resources.mp,a.resources.medium,b.board.snapshot()))
        with patch("combat_lab.duel_random.EventRolls.d20",side_effect=AssertionError("future RNG")):
            one=pyromancy.select(a,b,2,3301);two=pyromancy.select(a,b,2,3301)
        self.assertEqual(one,two)
        self.assertEqual(before,(a.stats,b.stats,a.resources.mp,a.resources.medium,b.board.snapshot()))

    def test_no_opening_or_broad_spell_cannot_precision(self):
        for change in ("inaccessible","broad"):
            a,b,_,_=self.actors(precision=True)
            if change=="broad":a.spec["targeting"]["spell_delivery"]="broad"
            else:
                for t in b.spec["targeting"]["locations"]:t["accessible"]=False
            self.assertEqual(pyromancy.select(a,b,2,3301)[1]["kind"],"ordinary")

    def test_flame_precision_keeps_penalty_and_no_head_bonus(self):
        a,b,_,events=self.actors("white_flame",precision=True,material="nullporcelain")
        b.spec["targeting"]["locations"]=b.spec["targeting"]["locations"][-1:]
        cast(a,b,2,False,Fixed(16),1,events.append)
        e=next(e for e in events if e["event"]=="cast")
        self.assertEqual(e["raw_power"],3301)
        self.assertEqual(e["category"],4)
        self.assertEqual(e["route"],"miss")

    def test_ordinary_mode_reproduces_legacy_outcomes_and_metrics(self):
        s=spec([matchup(strategy="ordinary_fire",precision=True)],20)
        old=deepcopy(s);old["matchups"][0]["combatants"][0].pop("pyromancy")
        a=simulate(s,lambda _:True)["matchups"][0];b=simulate(old,lambda _:True)["matchups"][0]
        self.assertEqual(a["outcomes"],b["outcomes"]);self.assertEqual(a["rounds"],b["rounds"])
        for x,y in zip(a["combatants"],b["combatants"]):
            self.assertEqual({k:v for k,v in x["metric_totals"].items() if not k.startswith("flame_") and k!="burning_wounds"},y["metric_totals"])

    def test_selection_is_state_sensitive_and_all_modes_can_win(self):
        selected=set()
        for mr in (0,28,52,85,105):
            for amount in (0,2000,9000,30000):
                for power in (2200,3301,5000,10000):
                    a,b,_,_=self.actors(weight=0)
                    b.spec["magic_defense"]["fixture_extra_mr"]=0
                    # Explicit MR fixtures independent of material names.
                    with patch.object(b,"base_mr",return_value=mr),patch.object(b,"effective_mr",return_value=mr):
                        if amount:b.board.apply("fire",amount,"existing")
                        selected.add(pyromancy.select(a,b,2,power)[0])
        self.assertEqual(selected,set(pyromancy.MODES))

    def test_stale_worker_rejects_flames_and_exact_zero(self):
        for flame in (True,False):
            s=spec([matchup(weight=0)],2)
            if not flame:s["matchups"][0]["combatants"][0].pop("pyromancy")
            with tempfile.TemporaryDirectory() as t,closing(store.connect(Path(t))) as db:
                with db:
                    db.execute("INSERT INTO worker VALUES(1,?)",(time.time(),))
                    db.execute("INSERT INTO worker_capabilities VALUES(1,'precision-1')")
                with self.assertRaisesRegex(ValueError,"flame-1"):store.submit(db,str(uuid4()),s)

    def test_reproduction_and_diagnostics(self):
        s=spec([matchup()],6);old=deepcopy(s)
        a=simulate(s,lambda _:True);b=simulate(s,lambda _:True)
        self.assertEqual(s,old);self.assertEqual(a["simulation_sha256"],b["simulation_sha256"])
        self.assertIn("flame-1",a["ruleset"])
        c=a["matchups"][0]["combatants"][0]
        self.assertEqual(sum(v["attempts"] for v in c["flames"].values()),c["metric_totals"]["spells_attempted"])
