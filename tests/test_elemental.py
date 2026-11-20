from copy import deepcopy
from contextlib import closing
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
from uuid import uuid4

from combat_lab import mcp, store
from combat_lab.duel_engine import attack, Unresolved
from combat_lab.duel_random import EventRolls
from combat_lab.elemental_status import StatusBoard, Definition, ELEMENTS, ELEMENTAL_POWER
from combat_lab.elemental_engine import ElementalFighter, ElementalEffect, cast, cleanse, take_turn
from combat_lab.elemental_schema import validate, POLICIES
from combat_lab.experiments import simulate
from scripts.build_elemental_examples import base, policies, effect, smoke, arm


class Fixed:
    def __init__(self, value=20): self.value = value
    def d20(self, *args): return self.value


def board():
    events = []
    return StatusBoard(policies(), lambda e: 100, events.append), events


def pair(s=None):
    _, s = validate(s or base(2))
    m = s["matchups"][0]
    a, b = [ElementalFighter(c, i, i) for i, c in enumerate(m["combatants"])]
    events = []
    for actor in (a, b):
        actor.set_policy(m["magic"])
        actor.log = events.append
        actor.start()
    return a, b, m, events


class ThresholdTests(unittest.TestCase):
    def test_fire_strict_and_inclusive_boundaries(self):
        for n, expected in ((49.999,"trace"),(50,"pressured"),(100,"pressured"),(100.001,"burning"),(399.999,"burning"),(400,"engulfed")):
            with self.subTest(n=n):
                b, _ = board(); b.apply("fire", n, "test")
                self.assertEqual(b.severity("fire"), expected)

    def test_ice_boundaries(self):
        for n, expected in ((49.999,"trace"),(50,"pressured"),(99.999,"pressured"),(100,"slowed"),(399.999,"slowed"),(400,"frozen"),(1199.999,"frozen"),(1200,"entombed")):
            with self.subTest(n=n):
                b, _ = board(); b.apply("ice", n, "test")
                self.assertEqual(b.severity("ice"), expected)

    def test_water_no_half_pressure_and_total_thirty(self):
        for n, erosion in ((50,0),(99.999,0),(100,.15),(399.999,.15),(400,.30)):
            b, _ = board(); b.apply("water", n, "test")
            self.assertEqual(b.erosion(), erosion)
            self.assertEqual(b.pressure("water"), 0)

    def test_all_pools_three_turns_refresh_and_independence(self):
        for element in ELEMENTS:
            with self.subTest(element=element):
                b, events = board(); b.apply(element, 25, "first")
                b.expire_turn(); b.apply(element, 50, "second")
                self.assertEqual(b.pools[element].magnitude, 75)
                self.assertEqual(b.pools[element].remaining, 3)
                self.assertAlmostEqual(sum(b.pools[element].sources.values()), 75)
                self.assertEqual(sum(p.magnitude for e,p in b.pools.items() if e != element), 0)
                b.expire_turn(); b.expire_turn()
                self.assertEqual(b.pools[element].remaining, 1)
                b.expire_turn()
                self.assertEqual(b.pools[element].magnitude, 0)
                self.assertTrue(any(e.get("reason") == "three_turn_expiry" for e in events))

    def test_fire_refresh_does_not_reset_cadence(self):
        b, _ = board(); b.apply("fire", 101, "first")
        self.assertEqual(b.fire_tick(), 0)
        b.expire_turn(); b.apply("fire", 1, "second")
        self.assertEqual(b.fire_tick(), 1)
        self.assertEqual(b.pools["fire"].cadence, 2)
        self.assertEqual(b.pressure("fire"), 1)

    def test_engulfed_is_two_stages(self):
        b, _ = board(); b.apply("fire", 400, "test")
        self.assertEqual(b.fire_tick(), 2)

    def test_concurrent_sources_and_reduction_attribution(self):
        b, _ = board(); b.apply("ice", 100, "A"); b.apply("ice", 100, "B"); b.apply("water", 200, "C")
        b.reduce("ice", 50, "cleanse")
        self.assertEqual(b.pools["ice"].sources, {"A":75,"B":75})
        self.assertEqual(b.pools["water"].magnitude, 200)

    def test_invalid_magnitude_rejected(self):
        b, _ = board()
        for value in (-1, float("nan"), float("inf")):
            with self.assertRaises(ValueError): b.apply("fire", value, "bad")

    def test_new_definition_needs_no_board_rewrite(self):
        definitions = {**{e:Definition(e) for e in ELEMENTS}, "future":Definition("future")}
        b = StatusBoard(policies(), lambda e:100, definitions=definitions)
        b.apply("future", 99, "fixture"); b.expire_turn(); b.expire_turn(); b.expire_turn()
        self.assertEqual(b.pools["future"].magnitude, 0)


class LightningTests(unittest.TestCase):
    def test_static_never_passively_penalizes(self):
        b, _ = board(); b.apply("lightning", 10000, "test")
        self.assertEqual(b.severity("lightning"), "static")
        self.assertEqual((b.pressure("lightning"), b.shocked, b.stunned), (0,0,0))

    def test_discharge_boundaries(self):
        for n, shocked, stunned in ((99.999,0,0),(100,3,0),(399.999,3,0),(400,3,1)):
            b, _ = board(); b.apply("lightning", n, "test")
            self.assertEqual(b.discharge(), bool(shocked))
            self.assertEqual((b.shocked,b.stunned,b.trapped),(shocked,stunned,stunned))
            self.assertEqual(b.pools["lightning"].magnitude, 0 if shocked else n)

    def test_failed_discharge_consumption_policy(self):
        b, _ = board(); b.policy["subthreshold_discharge"] = "consume_test"
        b.apply("lightning", 99, "test"); b.discharge()
        self.assertEqual(b.pools["lightning"].magnitude, 0)

    def test_shock_and_stun_clocks_both_policies(self):
        for policy, after in (("stun_counts_in_three_test",2),("three_after_stun_test",3)):
            b, _ = board(); b.policy["shock_duration"] = policy
            b.apply("lightning", 400, "test"); b.discharge(); b.expire_turn()
            self.assertEqual((b.stunned,b.trapped,b.shocked),(0,0,after))

    def test_no_stun_extension_on_reapplication(self):
        b, _ = board(); b.apply("lightning",400,"test"); b.discharge()
        b.apply("lightning",400,"test"); b.discharge()
        self.assertEqual(b.stunned, 1)

    def test_shocked_reduces_action_budget_and_stun_prohibits_actions(self):
        a,b,m,events = pair(); a.board.shocked=3
        take_turn(a,b,m,Fixed(),1,events.append)
        self.assertLessEqual(sum(e.get("action_cost",0) for e in events if e.get("actor")==0),1)
        self.assertEqual(a.board.shocked,2)
        a.board.stunned=a.board.trapped=1; before=a.resources.mp
        take_turn(a,b,m,Fixed(),2,events.append)
        self.assertEqual(a.resources.mp,before)
        self.assertEqual(a.actions_remaining,0)


class AirTests(unittest.TestCase):
    def test_half_and_strict_one_threshold(self):
        for air, expected in ((49.999,100),(50,125),(100,150),(100.001,300.001)):
            b,_=board(); b.apply("fire",100,"fire"); b.apply("air",air,"air")
            self.assertAlmostEqual(b.effective("fire"),expected)
            self.assertEqual(b.effective("air"),air)
            self.assertEqual(b.effective("ice"),0)

    def test_nonrecursive_and_alternate_order(self):
        b,_=board(); b.policy["air_order"]="double_then_add_test"
        b.apply("fire",100,"fire"); b.apply("water",100,"water"); b.apply("air",200,"air")
        for _ in range(10): self.assertEqual(b.effective("fire"),300)
        self.assertEqual(b.pools["fire"].magnitude,100)

    def test_explosion_consumes_once_and_is_power(self):
        b,events=board(); b.apply("fire",100,"fire"); b.apply("air",400,"air")
        self.assertEqual(b.explosion(),2000)
        self.assertEqual(b.explosion(),0)
        self.assertTrue(all(p.magnitude==0 for p in b.pools.values()))
        self.assertEqual(sum(e["event"]=="air_explosion" for e in events),1)

    def test_unresolved_explosion_explicit(self):
        b,_=board(); b.policy["air_explosion"]="unresolved"; b.apply("air",400,"test")
        with self.assertRaises(Unresolved): b.explosion()


class ActionTests(unittest.TestCase):
    def test_freeze_attack_zero_direct_injury_double_and_conversion(self):
        s=base(2); s["matchups"][0]["combatants"][0]["elemental"]["wake_tactic"]="freeze_only"
        a,b,m,events=pair(s)
        b.board.apply("water",100,"prior_water")
        before=b.wounds
        cost=cast(a,b,2,False,Fixed(),1,events.append)
        self.assertEqual(cost,1)
        self.assertEqual(b.wounds,before)
        self.assertEqual(b.board.pools["water"].magnitude,0)
        self.assertAlmostEqual(b.board.pools["ice"].magnitude,2500*.7*2+100)
        self.assertEqual(a.resources.mp,27)
        self.assertFalse(cast(a,b,2,False,Fixed(),1,events.append))

    def test_physical_wake_attacks_use_ar_not_mr(self):
        for mode in ("water_only","ice_only"):
            s=base(2); s["matchups"][0]["combatants"][0]["elemental"]["wake_tactic"]=mode
            a,b,m,events=pair(s); b.spec["magic_defense"]["fixture_extra_mr"]=10000
            cast(a,b,2,False,Fixed(),1,events.append)
            self.assertGreater(b.wounds,0)

    def test_magic_energy_cannot_shatter(self):
        a,b,m,events=pair(); b.board.apply("ice",4*b.board.sr("ice"),"frozen")
        a.ep["wake_tactic"]="freeze_only"; cast(a,b,2,False,Fixed(),1,events.append)
        self.assertEqual(a.stats.get("shatters",0),0)

    def test_shatter_doubles_incoming_before_defenses_and_clears(self):
        a,b,m,events=pair(); b.spec["armor"]=None; b.spec["attributes"]["end"]=10
        b.board.apply("ice",400,"frozen")
        with patch("combat_lab.duel_engine.weapon_power",return_value=100):
            attack(a,b,a.spec["weapon"],0,"full",m["assumptions"],Fixed(),1,events.append)
        event=next(e for e in events if e["event"]=="shatter")
        self.assertEqual((event["ordinary_incoming_power"],event["shattered_incoming_power"]),(100,200))
        self.assertEqual(b.wounds,2)
        self.assertEqual(b.board.pools["ice"].magnitude,0)

    def test_shatter_noninjuring_strict_threshold_and_miss(self):
        for power, roll in ((75,20),(1000,1)):
            a,b,m,events=pair(); b.spec["armor"]=None; b.spec["attributes"]["end"]=10
            b.board.apply("ice",400,"frozen")
            with patch("combat_lab.duel_engine.weapon_power",return_value=power):
                attack(a,b,a.spec["weapon"],0,"full",m["assumptions"],Fixed(roll),1,events.append)
            self.assertEqual(a.stats.get("shatters",0),0)
            self.assertEqual(b.board.pools["ice"].magnitude,400)

    def test_shatter_ward_preview_is_pure(self):
        a,b,m,events=pair(); b.spec["armor"]=None; b.spec["attributes"]["end"]=10
        b.board.apply("ice",400,"frozen"); b.prepared={"response":"ward","power":90}
        result=b.incoming_physical_power(100,a,"body","blunt",Fixed(),1,events.append)
        self.assertEqual(result,100); self.assertIsNotNone(b.prepared)
        self.assertEqual(b.board.pools["ice"].magnitude,400)

    def test_frozen_struggle_and_entombed_no_self_escape(self):
        a,b,m,events=pair(); sr=b.board.sr("ice")
        b.board.apply("ice",4*sr,"frozen")
        take_turn(b,a,m,Fixed(),1,events.append)
        self.assertTrue(any(e["event"]=="struggle" for e in events))
        self.assertLess(b.board.pools["ice"].magnitude,4*sr)
        b.board.clear("ice","fixture"); b.board.apply("ice",12*b.board.sr("ice"),"entombed")
        count=sum(e["event"]=="struggle" for e in events)
        take_turn(b,a,m,Fixed(),2,events.append)
        self.assertEqual(sum(e["event"]=="struggle" for e in events),count)
        self.assertEqual(b.actions_remaining,0)

    def test_ice_movement_spd_and_rounding(self):
        a,b,m,events=pair(); before=b.attributes()["spd"]
        b.board.apply("ice",b.board.sr("ice"),"slow")
        self.assertEqual(b.attributes()["spd"],before*.85)
        self.assertEqual(b.movement_allowance(),2)
        b.epolicy["ice_movement_rounding"]="ceil_test"
        self.assertEqual(b.movement_allowance(),3)

    def test_cleanse_cost_magnitude_and_scope(self):
        s=base(2); s["matchups"][0]["combatants"][0]["elemental"]["cleanse"]=True
        a,b,m,events=pair(s); a.board.apply("fire",2000,"enemy"); a.board.apply("acid",100,"enemy")
        mp=a.resources.mp
        self.assertEqual(cleanse(a,1),1)
        self.assertEqual(a.resources.mp,mp-1)
        self.assertEqual(a.board.pools["fire"].magnitude,250)
        self.assertEqual(a.board.pools["acid"].magnitude,100)
        self.assertFalse(a.offensive_used)

    def test_cleanse_unavailable_action_no_mp_no_stock(self):
        s=base(2); s["matchups"][0]["combatants"][0]["elemental"]["cleanse"]=True
        for failure in ("action","mp","medium","stunned","entombed"):
            a,b,m,events=pair(s); a.board.apply("fire",2000,"enemy")
            actions=0 if failure=="action" else 1
            if failure=="mp": a.resources.mp=0
            if failure=="medium": a.resources.medium=[0]*len(a.resources.medium)
            if failure=="stunned": a.board.stunned=1
            if failure=="entombed": a.board.apply("ice",12*a.board.sr("ice"),"enemy")
            before=a.resources.mp
            self.assertEqual(cleanse(a,actions),0)
            self.assertEqual(a.resources.mp,before)

    def test_cleanse_all_pools_and_active_policy(self):
        b,_=board(); b.policy["cleanse_scope"]="all_pools_test"
        b.apply("fire",400,"f"); b.apply("ice",400,"i"); b.cleanse(1000,"fire")
        self.assertEqual(b.severity("ice"),"none")
        b.policy["cleanse_active"]="refuse_active_test"; b.apply("ice",400,"i")
        b.cleanse(1000,"ice"); self.assertEqual(b.severity("ice"),"frozen")

    def test_water_mr_snapshot_no_ar_feedback(self):
        a,b,m,events=pair(); b.spec["magic_defense"]["fixture_extra_mr"]=100
        sr=b.board.sr("water"); ar=b.armor_value()
        b.board.apply("water",sr,"water"); self.assertEqual(b.effective_mr(),85)
        self.assertEqual(b.board.sr("water"),sr)
        self.assertEqual(b.armor_value(),ar)
        b.board.apply("water",3*sr,"water"); self.assertEqual(b.effective_mr(),70)
        b.board.expire_turn(); b.board.expire_turn(); b.board.expire_turn()
        self.assertEqual(b.effective_mr(),100)

    def test_acid_zero_floor_and_no_end_loss(self):
        a,b,m,events=pair(); end=b.attributes()["end"]
        b.epolicy["acid"]["ar_fraction_at_four"]=1
        b.board.apply("acid",4*b.board.sr("acid"),"acid")
        self.assertEqual(b.armor_value(),0)
        self.assertEqual(b.attributes()["end"],end)
        b.board.clear("acid","cleanse"); self.assertGreater(b.armor_value(),0)

    def test_hex_personal_leywell_drain_and_effect_not_destroyed(self):
        s=base(2); arm(s["matchups"][0],"fire")
        a,b,m,events=pair(s); b.personal_mp=2
        before=b.effects[0][0].remaining_mp
        b.board.apply("hex",4*b.board.sr("hex"),"hex"); b.tick_hex(a)
        self.assertEqual(b.personal_mp,0)
        self.assertEqual(b.effects[0][0].remaining_mp,before-2)
        self.assertFalse(b.effects[0][0].active(b.turn))
        self.assertEqual(b.effects[0][0].spec["id"],"elemental_edge")

    def test_unresolved_acid_and_hex_stop_explicitly(self):
        a,b,m,events=pair(); b.epolicy["acid"]["policy"]="unresolved"
        b.board.apply("acid",2*b.board.sr("acid"),"acid")
        with self.assertRaises(Unresolved): b.armor_value()
        b.board.clear("acid","fixture"); b.epolicy["hex"]["policy"]="unresolved"
        b.board.apply("hex",2*b.board.sr("hex"),"hex")
        with self.assertRaises(Unresolved): b.tick_hex(a)

    def test_elemental_power_slots_full_and_finite_media(self):
        for slot, power in enumerate(ELEMENTAL_POWER,1):
            for mode,mult in (("mixed",1),("full",2)):
                e=ElementalEffect(effect("ice",slot,mode)); e.activate(1)
                self.assertEqual(e.magnitude(1),power*mult)
                e.medium=0; self.assertEqual(e.magnitude(1),0)
                self.assertEqual(e.power_bonus(1,0,False),0)

    def test_sharpness_completed_power_once_all_slots(self):
        a,b,m,events=pair()
        for slots in range(1,7):
            a.ep["sharpness_slots"]=slots
            self.assertAlmostEqual(a.completed_physical_power(100,0),100+slots*5)

    def test_hearthiron_resistance_and_vulnerability(self):
        s=base(2); s["matchups"][0]["combatants"][1]["armor"]={"class":"light","quality":5,"material":"hearthiron","fixture_str_requirement":20,"fixture_speed_multiplier":.8,"fixture_mr":0}
        a,b,m,events=pair(s); end=b.attributes()["end"]
        self.assertEqual(b.status_resistance("fire"),end**2*3)
        self.assertAlmostEqual(b.status_resistance("ice"),end**2/1.5)
        self.assertEqual(b.armor_value(),30)


class IntegrationTests(unittest.TestCase):
    def test_water_conversion_conserves_magnitude_and_restores_erosion(self):
        a,b,m,events=pair(); b.spec["magic_defense"]["fixture_extra_mr"]=100
        n=4*b.board.sr("water"); b.board.apply("water",n,"original"); b.board.apply("ice",10,"original_ice")
        self.assertEqual(b.effective_mr(),70)
        self.assertEqual(b.board.convert_water(),n)
        self.assertAlmostEqual(sum(p.magnitude for p in b.board.pools.values()),n+10)
        self.assertEqual(b.effective_mr(),100)

    def test_non_elemental_contact_cannot_generate_magnitude(self):
        a,b,m,events=pair()
        attack(a,b,a.spec["weapon"],0,"full",m["assumptions"],Fixed(),1,events.append)
        self.assertEqual(sum(p.magnitude for p in b.board.pools.values()),0)

    def test_eligible_elemental_contact_independent_of_weapon_power(self):
        s=base(2); arm(s["matchups"][0],"fire",1)
        a,b,m,events=pair(s)
        with patch("combat_lab.duel_engine.weapon_power",return_value=1):
            attack(b,a,b.spec["weapon"],0,"full",m["assumptions"],Fixed(),1,events.append)
        self.assertEqual(a.wounds,0)
        self.assertEqual(a.board.pools["fire"].magnitude,430)

    def test_missed_elemental_contact_does_not_consume_medium(self):
        s=base(2); arm(s["matchups"][0],"fire")
        a,b,m,events=pair(s); medium=b.effects[0][0].medium
        attack(b,a,b.spec["weapon"],0,"full",m["assumptions"],Fixed(1),1,events.append)
        self.assertEqual(b.effects[0][0].medium,medium)
        self.assertEqual(a.board.pools["fire"].magnitude,0)

    def test_sharpness_uses_same_armor_and_injury_pipeline(self):
        a,b,m,events=pair(); b.spec["armor"]=None; b.spec["attributes"]["end"]=10
        a.ep["sharpness_slots"]=6
        with patch("combat_lab.duel_engine.weapon_power",return_value=60):
            attack(a,b,a.spec["weapon"],0,"full",m["assumptions"],Fixed(),1,events.append)
        event=next(e for e in events if e["event"]=="attack")
        self.assertEqual(event["power"],78)
        self.assertEqual(b.wounds,1)

    def test_shatter_qualification_includes_armor_and_shields_without_mutation(self):
        a,b,m,events=pair(); b.spec["shield"]={"class":"medium","quality":2,"material":"boughsteel"}
        b.board.apply("ice",4*b.board.sr("ice"),"freeze")
        before=b.shield_losses
        self.assertEqual(b.incoming_physical_power(100,a,"shield","blunt",Fixed(),1,events.append),100)
        self.assertEqual(b.shield_losses,before)
        self.assertEqual(b.board.severity("ice"),"frozen")

    def test_entombed_shatter_is_explicit_policy(self):
        a,b,m,events=pair(); b.spec["armor"]=None; b.spec["attributes"]["end"]=10
        b.board.apply("ice",1200,"ice")
        self.assertEqual(b.incoming_physical_power(100,a,"body","blunt",Fixed(),1,events.append),100)
        b.epolicy["shatter_entombed"]="include_entombed_test"
        self.assertEqual(b.incoming_physical_power(100,a,"body","blunt",Fixed(),1,events.append),200)

    def test_cleanse_exact_one_mp_even_with_efficiency_tuning(self):
        s=base(2); c=s["matchups"][0]["combatants"][0]; c["elemental"]["cleanse"]=True
        c["caster"]["implements"][0]["tuning"].update(mana_efficiency=1,utility=-1)
        a,b,m,events=pair(s); a.board.apply("fire",2000,"enemy"); before=a.resources.mp
        self.assertEqual(cleanse(a,1),1)
        self.assertEqual(a.resources.mp,before-1)
        self.assertEqual(a.resources.spent_mp,1)
        self.assertEqual(a.resources.spent_medium,1)

    def test_cleanse_activated_discharge_requires_named_policy(self):
        s=base(2); s["matchups"][0]["combatants"][0]["elemental"]["cleanse"]=True
        a,b,m,events=pair(s); a.board.shocked=3
        self.assertEqual(cleanse(a,1),0)
        a.epolicy["cleanse_active"]="recompute_and_clear_discharge_test"
        self.assertEqual(cleanse(a,1),1)
        self.assertEqual(a.board.shocked,0)

    def test_cleanse_mixed_channel_limit_cannot_bypass_cap(self):
        s=base(2); c=s["matchups"][0]["combatants"][0]; c["elemental"]["cleanse"]=True; c["attributes"]["int"]=20
        a,b,m,events=pair(s); a.board.apply("fire",2000,"enemy")
        self.assertEqual(cleanse(a,1,True),0)

    def test_entombed_cannot_cast_even_with_resources(self):
        a,b,m,events=pair(); a.board.apply("ice",12*a.board.sr("ice"),"enemy"); before=a.resources.mp
        self.assertEqual(cast(a,b,2,False,Fixed(),1,events.append),0)
        self.assertEqual(a.resources.mp,before)

    def test_low_mp_frozen_caster_can_struggle(self):
        a,b,m,events=pair(); a.resources.mp=0; a.board.apply("ice",4*a.board.sr("ice"),"enemy")
        take_turn(a,b,m,Fixed(),1,events.append)
        self.assertTrue(any(e["event"]=="struggle" for e in events))

    def test_ordinary_held_magic_possible_while_frozen(self):
        a,b,m,events=pair(); a.board.apply("ice",4*a.board.sr("ice"),"enemy")
        take_turn(a,b,m,Fixed(),1,events.append)
        self.assertTrue(any(e["event"]=="cast" for e in events))

    def test_trapped_retains_shield_and_parry_routing(self):
        a,b,m,events=pair(); b.board.trapped=1
        self.assertEqual(b.incoming_route(20,5,1,1),"body")
        self.assertEqual(b.incoming_route(2,5,1,1),"shield")

    def test_hex_disruption_not_permanent_and_not_continuous_silence(self):
        s=base(2); arm(s["matchups"][0],"fire")
        a,b,m,events=pair(s); e=b.effects[0][0]
        b.board.apply("hex",4*b.board.sr("hex"),"enemy")
        self.assertFalse(e.active(b.turn))
        b.start(); self.assertTrue(e.active(b.turn))
        b.tick_hex(a); self.assertTrue(e.active(b.turn))

    def test_hex_dry_injury_cadence_and_reset(self):
        a,b,m,events=pair(); b.personal_mp=0; n=2*b.board.sr("hex")
        b.board.apply("hex",n,"enemy"); b.tick_hex(a)
        self.assertEqual(b.wounds,0)
        b.tick_hex(a); self.assertEqual(b.wounds,1)
        b.board.clear("hex","fixture"); b.board.apply("hex",n,"enemy"); b.tick_hex(a)
        self.assertEqual(b.wounds,1)

    def test_acid_retained_loss_policy_and_water_air_no_recursion(self):
        a,b,m,events=pair(); b.epolicy["acid"]["recovery"]="retain_peak_loss_test"
        b.board.apply("acid",4*b.board.sr("acid"),"enemy"); ar=b.armor_value()
        b.board.clear("acid","fixture"); self.assertEqual(b.armor_value(),ar)
        b.spec["magic_defense"]["fixture_extra_mr"]=50
        b.board.apply("water",b.board.sr("water"),"water"); b.board.apply("air",2*b.board.sr("air"),"air")
        for _ in range(10): self.assertGreaterEqual(b.status_resistance("ice"),1)

    def test_toxic_tracking_does_not_drain_mp_or_damage(self):
        a,b,m,events=pair(); b.board.apply("toxic",1e8,"biological")
        mp=b.personal_mp; b.tick_statuses(a,1,events.append)
        self.assertEqual((b.personal_mp,b.wounds),(mp,0))

    def test_unresolved_shield_delivery_policy_reports_missing_path(self):
        s=base(2); arm(s["matchups"][0],"fire")
        a,b,m,events=pair(s); b.epolicy["shield_status_delivery"]="unresolved_breakthrough"
        with self.assertRaises(Unresolved): b.physical_elemental_contact(a,b.effects[0],"shield",1,events.append)

    def test_named_controls_use_requested_matchup(self):
        s=smoke(); s["trials"]=2; s["matchups"][2]["control"]=s["matchups"][1]["name"]
        r=simulate(s,lambda _:True)
        self.assertEqual(r["paired_comparisons"][1]["control"],s["matchups"][1]["name"])

    def test_conserving_enchantment_strategy_uses_visible_distance(self):
        s=base(2); arm(s["matchups"][0],"fire")
        a,b,m,events=pair(s); e=b.effects[0][0]; e.expires=-1; before=e.remaining_mp
        b.ep["strategy"]="conserving"; b.epolicy["activation_choice"]="conserve_visible_state_test"
        b.opponent=a; a.x=100; b.start()
        self.assertEqual(e.remaining_mp,before)

    def test_missing_or_unknown_policies_rejected(self):
        for key in POLICIES:
            s=base(2); s["matchups"][0]["elemental_policies"].pop(key)
            with self.assertRaises(ValueError): validate(s)
        s=base(2); s["matchups"][0]["elemental_policies"]["typo"]=True
        with self.assertRaises(ValueError): validate(s)

    def test_noncanonical_sharpness_is_not_a_purchasable_effect(self):
        s=base(2); s["matchups"][0]["combatants"][1]["weapon"]["enchantments"]=[effect("fire")]
        s["matchups"][0]["combatants"][1]["weapon"]["enchantments"][0]["id"]="sharpness"
        with self.assertRaises(ValueError): validate(s)

    def test_old_schema_rejects_new_fields(self):
        s=base(2); s["schema_version"]=1
        from combat_lab.magic_schema import validate as old
        with self.assertRaises(ValueError): old(s)

    def test_small_complete_encounters_repeat_digest_and_sides(self):
        s=smoke(); s["trials"]=10; s["trace_trials"]=2
        a,b=simulate(s,lambda _:True),simulate(s,lambda _:True)
        self.assertEqual(a["simulation_sha256"],b["simulation_sha256"])
        for m in a["matchups"]:
            self.assertEqual(m["outcomes"]["unresolved"],0,m["name"])
            self.assertEqual(m["combatants"][0]["uncertainty"]["clusters"],5)
            self.assertEqual([t["sides_swapped"] for t in m["traces"]],[False,True])
            for t in m["traces"]:
                for c in t["combatants"]:
                    self.assertGreaterEqual(c["personal_mp"],0)
                    self.assertGreaterEqual(c["actions_remaining"],0)

    def test_cancellation_checkpoints_return_no_partial_result(self):
        s=smoke(); s["trials"]=200
        self.assertIsNone(simulate(s,lambda _:False))

    def test_old_worker_rejects_new_job_without_inserting(self):
        with tempfile.TemporaryDirectory() as root, closing(store.connect(Path(root))) as db:
            with db:
                db.execute("INSERT INTO worker VALUES(1,?)",(time.time(),))
                db.execute("INSERT INTO worker_capabilities VALUES(1,'magic-1')")
            with self.assertRaisesRegex(ValueError,"elemental-2"):
                store.submit(db,str(uuid4()),base(2))
            self.assertEqual(db.execute("SELECT count(*) FROM jobs").fetchone()[0],0)

    def test_original_schema_one_digest_unchanged(self):
        from magic_fixtures import spec
        from combat_lab.magic_batch import simulate as old
        self.assertEqual(old(spec(20),lambda _:True)["simulation_sha256"],"8e713453fdcd91370f2f0c16cbfc6c6b0f71c6172a96880f5ec586944df2d209")


if __name__ == "__main__": unittest.main()
