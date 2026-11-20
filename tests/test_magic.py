from contextlib import closing
from copy import deepcopy
from hashlib import sha1
import json
from pathlib import Path
import tempfile
import time
import unittest
from uuid import uuid4

from combat_lab import mcp, store
from combat_lab.duel_engine import attack, pressure, control_zone
from combat_lab.duel_equipment import shield_stats
from combat_lab.duel_random import EventRolls
from combat_lab.duel_rules import succeeds, injury_stages
from combat_lab.elemental import Fire, Water, typed_sr
from combat_lab.experiments import simulate as dispatch, total_trials
from combat_lab.magic_batch import simulate, magnitude_bucket, BoundedMoments
from combat_lab.magic_engine import (MagicFighter, can_cast, cast, prepare_defense,
                                      spell_reach, choose_implement, take_turn)
from combat_lab.magic_equipment import armor_stats
from combat_lab.magic_schema import validate, implement as validate_implement, TYPES, CASTER_STRATEGIES
from combat_lab.spellcasting import (IMPLEMENT_RATING, CastingResources, channel_limit, channel_cap,
                                     implement_power, spell_power, mp_cost, implement_reserve, seize_category)
from magic_fixtures import spec, scenarios, coefficient_study, implement, policies, magic_fighter
from duel_fixtures import effect


class Fixed:
    def __init__(self, value=20): self.value = value
    def d20(self, *args): return self.value


def pair(s=None):
    _, s = validate(deepcopy(s or spec(2)))
    m = s["matchups"][0]
    actors = [MagicFighter(c, i, i) for i, c in enumerate(m["combatants"])]
    for a in actors:
        a.set_policy(m["magic"])
        a.start()
    return *actors, m


def arguments(s):
    return {"experiment_id": str(uuid4()), "seed": s["seed"], "trials": s["trials"], "experiment_type": s["experiment_type"],
            "configuration": {k:v for k,v in s.items() if k not in ("seed", "trials", "experiment_type")}}


class ImplementTests(unittest.TestCase):
    def test_ratings_and_independent_squared_power(self):
        self.assertEqual(IMPLEMENT_RATING, (26,30,35,40,48))
        for q, expected in enumerate((676,900,1225,1600,2304), 1):
            i = implement(q)
            self.assertEqual(implement_power(i), expected)
            self.assertEqual(spell_power({"int": 40}, i, policies()), 1600 + expected)

    def test_tuning_changes_only_equipment_portion(self):
        i = implement()
        i["tuning"].update(offense=1, utility=-1)
        validate_implement(i, "pyromancy")
        self.assertEqual(implement_power(i), 900*1.25)
        self.assertEqual(implement_power(i, "utility"), 900*.75)
        self.assertEqual(spell_power({"int": 40}, i, policies()), 1600 + 1125)

    def test_tuning_zero_budget_and_cumulative_costs(self):
        i = implement()
        i["tuning"]["offense"] = 2
        with self.assertRaisesRegex(ValueError, "earned"):
            validate_implement(i, "pyromancy")
        i["tuning"].update(defense=-2, utility=-1)
        validate_implement(i, "pyromancy")

    def test_no_control_or_numerical_reach(self):
        for key in ("reach", "control"):
            i = implement()
            i["tuning"][key] = -1
            with self.assertRaises(ValueError): validate_implement(i, "pyromancy")

    def test_reservoir_floor_ceiling_and_real_downgrade(self):
        for q, step in ((1,-2),(5,1)):
            i = implement(q)
            i["tuning"]["reservoir"] = step
            with self.assertRaises(ValueError): validate_implement(i, "pyromancy")
        i = implement()
        i["tuning"]["reservoir"] = -1
        with self.assertRaisesRegex(ValueError, "tuned"):
            validate_implement(i, "pyromancy")
        i.update(medium_units=6, fixture_medium_capacity=6)
        validate_implement(i, "pyromancy")
        i["fixture_capacity_by_level"][2] = 6
        with self.assertRaises(ValueError): validate_implement(i, "pyromancy")

    def test_level_zero_has_no_stock(self):
        i = implement()
        i["tuning"]["reservoir"] = -2
        i.update(medium_units=0, fixture_medium_capacity=0)
        validate_implement(i, "pyromancy")
        i["medium_units"] = 1
        with self.assertRaises(ValueError): validate_implement(i, "pyromancy")

    def test_efficiency_actual_cost_and_rounding(self):
        i = implement()
        i["tuning"].update(mana_efficiency=1, utility=-1)
        self.assertEqual(mp_cost(i, "fractional_test"), .8)
        self.assertEqual(mp_cost(i, "ceil_test"), 1)
        i["tuning"]["mana_efficiency"] = -1
        self.assertEqual(mp_cost(i, "fractional_test"), 1.2)
        self.assertEqual(mp_cost(i, "ceil_test"), 2)

    def test_soul_strain_and_bonus_capacity_not_channel(self):
        i = implement(5)
        i["tuning"]["soul_strain"] = -2
        self.assertEqual(implement_reserve([i]), (16,0))
        i["tuning"]["soul_strain"] = 3
        self.assertEqual(implement_reserve([i]), (0,24))

    def test_two_implements_pool_only_resources(self):
        a, _, _ = pair()
        a.caster["implements"] = [implement(1, units=2), implement(5, units=0)]
        a.caster["loose_medium_units"] = 0
        a.resources = CastingResources(a.caster)
        index = choose_implement(a, "offense")
        self.assertEqual(index, 1)
        self.assertEqual(spell_power(a.attributes(), a.resources.selected(index), a.policy), 1600+2304)
        self.assertTrue(a.resources.pay(index, "fractional_test"))
        self.assertEqual(a.resources.medium, [1,0,0])

    def test_no_implement_is_legal_but_needs_real_medium(self):
        a, b, _ = pair()
        a.caster["implements"] = []
        a.caster["loose_medium_units"] = 1
        a.resources = CastingResources(a.caster)
        trace = []
        self.assertEqual(cast(a,b,2,False,Fixed(),1,trace.append), 1)
        self.assertEqual(trace[-1]["raw_power"], 1600)
        a.start()
        self.assertFalse(cast(a,b,2,False,Fixed(),2,trace.append))


class ResourceAndActionTests(unittest.TestCase):
    def test_channel_migrated_int_formula(self):
        self.assertEqual([channel_limit(x) for x in (1,10,11,15,16,40)], [1,1,1,1,2,6])

    def test_per_action_and_mixed_ceiling(self):
        self.assertEqual([channel_cap(5,a,m) for m in (False,True) for a in (1,2)], [2,5,1,2])
        self.assertEqual(channel_cap(3,1,True), 0)

    def test_one_channel_requires_two_action_cast(self):
        a,b,_ = pair()
        a.spec["attributes"]["int"] = 11
        trace = []
        self.assertFalse(can_cast(a,0,1))
        self.assertEqual(cast(a,b,1,False,Fixed(),1,trace.append), 0)
        self.assertEqual(cast(a,b,2,False,Fixed(),1,trace.append), 2)

    def test_one_offensive_action_guard(self):
        a,b,_ = pair()
        self.assertTrue(cast(a,b,2,False,Fixed(),1,lambda _:None))
        before = a.resources.mp
        self.assertEqual(cast(a,b,1,False,Fixed(),1,lambda _:None), 0)
        self.assertEqual(a.resources.mp, before)

    def test_mana_efficiency_keeps_nominal_throughput(self):
        s = spec(2)
        s["matchups"][0]["combatants"][0]["caster"]["implements"][0]["tuning"].update(mana_efficiency=1, utility=-1)
        a,b,_ = pair(s)
        cast(a,b,2,False,Fixed(),1,lambda _:None)
        self.assertEqual(a.resources.channel_used, 1)
        self.assertEqual(a.resources.mp, 27.2)

    def test_mp_exhaustion_never_goes_negative(self):
        a,b,_ = pair()
        a.resources.mp = 0
        self.assertFalse(cast(a,b,2,False,Fixed(),1,lambda _:None))
        self.assertFalse(a.offensive_used)
        self.assertEqual(a.resources.spent_mp,0)

    def test_medium_exhaustion_never_free_replenishes(self):
        a,b,_ = pair()
        a.resources.medium = [0,0]
        self.assertFalse(cast(a,b,2,False,Fixed(),1,lambda _:None))
        a.start()
        self.assertEqual(a.resources.available_medium(),0)

    def test_unused_defense_expires_without_spending(self):
        a,b,_ = pair()
        self.assertEqual(prepare_defense(a,b,2,False,lambda _:None,1),1)
        self.assertEqual(a.resources.channel_reserved,1)
        a.start()
        self.assertIsNone(a.prepared)
        self.assertEqual((a.resources.channel_reserved,a.resources.mp),(0,28))

    def test_shared_channel_cannot_borrow_next_turn(self):
        a,b,_ = pair()
        a.spec["attributes"]["int"] = 16  # full CL2
        prepare_defense(a,b,2,False,lambda _:None,1)
        self.assertEqual(cast(a,b,1,False,Fixed(),1,lambda _:None),1)
        self.assertEqual(a.resources.channel_used+a.resources.channel_reserved,2)
        self.assertFalse(can_cast(a,0,2))

    def test_reserved_resources_not_double_promised(self):
        a,b,_ = pair()
        a.resources.mp = 1
        prepare_defense(a,b,2,False,lambda _:None,1)
        self.assertEqual(cast(a,b,1,False,Fixed(),1,lambda _:None),0)
        self.assertEqual(a.resources.mp,1)

    def test_only_one_defense_may_be_prepared_per_turn(self):
        a,b,_ = pair(spec(2,symmetric=True))
        prepare_defense(a,b,2,False,lambda _:None,1)
        a.mitigate(100,b,"fire",Fixed(),1,lambda _:None)
        self.assertEqual(prepare_defense(a,b,1,False,lambda _:None,1),0)

    def test_initial_mp_and_soul_strain_affordability(self):
        s = spec(2)
        c = s["matchups"][0]["combatants"][0]["caster"]
        c["equipment_soul_strain"] = 10
        with self.assertRaisesRegex(ValueError,"Initial MP"):
            validate(s)
        c["initial_mp"] = 22
        validate(s)

    def test_sheathed_backup_does_not_control_reach(self):
        a,b,m = pair()
        self.assertFalse(a.weapon_ready)
        self.assertEqual(control_zone(a,b,m["assumptions"]),0)

    def test_weapon_fallback_pays_switch_action(self):
        a,b,m = pair()
        a.resources.mp = 0
        trace=[]
        take_turn(a,b,m,Fixed(),1,trace.append)
        self.assertTrue(a.weapon_drawn)
        self.assertFalse(a.implements_active)
        self.assertEqual(a.stats["equipment_switches"],1)
        self.assertEqual([e["maneuver"] for e in trace if e["event"]=="attack"],["quick"])

    def test_sheathed_backup_does_not_spend_enchantment_mp(self):
        s=spec(2)
        c=s["matchups"][0]["combatants"][0]
        c["weapon"]["enchantments"]=[effect("berserker")]
        s["matchups"][0]["assumptions"]["activation"]="start_turn_when_expired_test"
        a,_,_=pair(s)
        self.assertEqual(a.effects[0][0].remaining_mp,20)
        a.weapon_drawn=True
        a.start()
        self.assertEqual(a.effects[0][0].remaining_mp,17)


class ElementalTests(unittest.TestCase):
    def test_fire_boundaries_strict_and_inclusive(self):
        for magnitude, pp, severity in ((49,0,"smoldering"),(50,1,"pressured_smoldering"),(100,1,"pressured_smoldering"),
                                         (101,1,"burning"),(400,1,"engulfed")):
            f=Fire(); f.apply(magnitude)
            self.assertEqual((f.pressure(100),f.severity(100)),(pp,severity))

    def test_fire_three_turn_duration_and_refresh_preserves_cadence(self):
        f=Fire(); f.apply(150,"spell")
        self.assertEqual(f.tick(100),0)
        f.apply(20,"weapon")
        self.assertEqual((f.magnitude,f.remaining),(170,3))
        self.assertEqual(f.tick(100),1)
        self.assertEqual(f.sources,{"spell":150,"weapon":20})
        f.tick(100); f.tick(100)
        self.assertEqual((f.magnitude,f.remaining,f.burning_rounds),(0,0,0))

    def test_fire_engulfed_two_stages_per_tick(self):
        f=Fire(); f.apply(400)
        self.assertEqual([f.tick(100) for _ in range(4)],[2,2,2,0])

    def test_water_thresholds_not_additive_45_percent(self):
        for magnitude, expected in ((99,0),(100,.15),(399,.15),(400,.30)):
            w=Water(); w.apply(magnitude,threshold_sr=100)
            self.assertEqual(w.erosion(),expected)
            self.assertEqual(w.pressure(100),0)

    def test_water_snapshot_no_feedback_or_refresh_reset(self):
        w=Water(); w.apply(100,threshold_sr=100)
        w.apply(50,threshold_sr=50)
        self.assertEqual(w.threshold_sr,100)
        self.assertEqual(w.erosion(),.15)
        for _ in range(3): w.tick()
        self.assertEqual(w.erosion(),0)
        w.apply(50,threshold_sr=50)
        self.assertEqual(w.threshold_sr,50)

    def test_cleansing_independent_elements(self):
        f,w=Fire(),Water()
        f.apply(200); w.apply(200,threshold_sr=100)
        w.cleanse()
        self.assertEqual(f.magnitude,200)
        self.assertEqual(w.erosion(),0)

    def test_typed_sr_increases_with_mr_and_specific_resistance(self):
        for name in ("end_plus_mr_squared_test","sum_of_squares_test"):
            p={"policy":name,"mr_weight":.65}
            self.assertEqual(typed_sr(20,0,1,p),400)
            self.assertGreater(typed_sr(20,20,1,p),400)
            self.assertEqual(typed_sr(20,20,2,p),2*typed_sr(20,20,1,p))

    def test_zero_contact_does_not_refresh(self):
        f=Fire(); f.apply(100); f.tick(100)
        f.apply(0)
        self.assertEqual(f.remaining,2)

    def test_spell_coefficient_uses_only_delivered_power(self):
        a,b,_=pair(); trace=[]
        cast(a,b,2,False,Fixed(),1,trace.append)
        self.assertEqual(b.fire.magnitude,2500*.7)
        self.assertEqual(b.fire.remaining,3)
        self.assertEqual(sum(b.fire.sources.values()),b.fire.magnitude)

    def test_water_erodes_mr_not_ar_and_has_no_pressure(self):
        s=spec(2,"wakecraft")
        s["matchups"][0]["combatants"][1]["armor"]={"class":"light","quality":1,"material":"glassweave"}
        a,b,_=pair(s)
        ar=b.armor_value(); mr=b.base_mr()
        b.water.apply(b.status_resistance("water",uneroded=True),threshold_sr=b.status_resistance("water",uneroded=True))
        self.assertEqual(b.armor_value(),ar)
        self.assertEqual(b.effective_mr(),mr*.85)
        self.assertEqual(pressure(b,a),0)
        for _ in range(3): b.water.tick()
        self.assertEqual(b.effective_mr(),mr)

    def test_water_spell_has_no_fire_injury(self):
        s=spec(2,"wakecraft")
        s["matchups"][0]["magic"]["direct_damage"]="status_only_test"
        a,b,_=pair(s)
        cast(a,b,2,False,Fixed(),1,lambda _:None)
        self.assertEqual(b.wounds,0)
        self.assertGreater(b.water.magnitude,0)
        self.assertEqual(b.fire.magnitude,0)

    def test_burning_edge_and_spell_share_one_pool(self):
        s=spec(2)
        c=s["matchups"][0]["combatants"][0]
        c["caster"]["strategy"]="spellblade"
        c["weapon"]["enchantments"]=[effect("burning_edge",mode="mixed",slots=1)]
        s["matchups"][0]["assumptions"].update(activation="start_turn_when_expired_test",fire_tick="end_target_turn_test")
        a,b,m=pair(s)
        b.spec["attributes"]["end"]=1000
        cast(a,b,2,False,Fixed(),1,lambda _:None)
        prior=b.fire.magnitude
        attack(a,b,a.spec["weapon"],0,"full",m["assumptions"],Fixed(),2,lambda _:None)
        self.assertEqual(b.fire.magnitude,prior+430)
        self.assertEqual(len(b.fire.sources),2)


class DefenseAndEquipmentTests(unittest.TestCase):
    def test_wake_range_uses_corrected_int_and_meters(self):
        a,_,_=pair(spec(2,"wakecraft"))
        a.caster["spell_reach_tiles"]=100
        self.assertEqual(spell_reach(a),int(32/1.524))
        a.spec["attributes"]["int"]=11
        self.assertEqual(spell_reach(a),1)

    def test_out_of_range_never_pays(self):
        a,b,_=pair(); b.x=20
        self.assertEqual(cast(a,b,2,False,Fixed(),1,lambda _:None),0)
        self.assertEqual(a.resources.mp,28)

    def test_magic_does_not_copy_physical_parry(self):
        a,b,_=pair(); b.parry=2
        cast(a,b,2,False,Fixed(8),1,lambda _:None)
        self.assertEqual(a.stats["spells_hit"],1)
        self.assertEqual(b.parry,2)
        self.assertEqual(b.stats["parry_prevented"],0)

    def test_magic_accuracy_policy_is_explicit(self):
        a,b,_=pair(); a.spec["attributes"].update(spd=1,dex=1)
        a.policy["spell_accuracy"]="fixed_category_test"
        cast(a,b,2,False,Fixed(8),1,lambda _:None)
        self.assertEqual(a.stats["spells_hit"],1)
        a.start(); a.policy["spell_accuracy"]="combat_speed_test"
        cast(a,b,2,False,Fixed(20),2,lambda _:None)
        self.assertEqual(a.stats["spells_hit"],1)  # Impossible by explicit test policy

    def test_ordinary_shield_has_no_spell_absorption(self):
        s=spec(2)
        s["matchups"][0]["combatants"][1]["shield"]={"class":"medium","quality":1,"material":"boughsteel"}
        a,b,_=pair(s); trace=[]
        cast(a,b,2,False,Fixed(),1,trace.append)
        self.assertEqual(trace[-1]["shield_absorbed"],0)

    def test_ceramic_magic_rating_multiplier_is_before_square(self):
        for material,multiplier in (("glassweave",1.75),("nullporcelain",3)):
            s=spec(2)
            s["matchups"][0]["combatants"][1]["shield"]={"class":"medium","quality":1,"material":material}
            a,b,_=pair(s); a.spec["attributes"]["int"]=80; trace=[]
            cast(a,b,2,False,Fixed(),1,trace.append)
            defense=shield_stats(b.spec["shield"],None)[0]*multiplier**2
            self.assertEqual(trace[-1]["shield_absorbed"],defense)
            self.assertEqual(trace[-1]["delivered_power"],7300-defense)
            self.assertEqual(b.shield_losses,0)  # explicit no-magic-wear fixture

    def test_extreme_pressure_disables_magic_shield(self):
        s=spec(2)
        s["matchups"][0]["combatants"][1]["shield"]={"class":"medium","quality":1,"material":"nullporcelain"}
        a,b,_=pair(s); b.self_pressure=3; trace=[]
        cast(a,b,2,False,Fixed(),1,trace.append)
        self.assertEqual(trace[-1]["shield_absorbed"],0)

    def test_ward_triggers_on_miss_and_spends_real_resources(self):
        a,b,_=pair(spec(2,symmetric=True))
        prepare_defense(b,a,2,False,lambda _:None,1)
        trace=[]
        cast(a,b,2,False,Fixed(1),1,trace.append)
        self.assertEqual(b.resources.mp,27)
        self.assertEqual(b.resources.available_medium(),27)
        self.assertIsNone(b.prepared)
        self.assertEqual(b.fire.magnitude,0)

    def test_equal_ward_absorbs_full_spell_without_elemental_contact(self):
        a,b,_=pair(spec(2,symmetric=True))
        prepare_defense(b,a,2,False,lambda _:None,1)
        cast(a,b,2,False,Fixed(),1,lambda _:None)
        self.assertEqual((b.wounds,b.fire.magnitude),(0,0))
        self.assertEqual(b.stats["defense_power_prevented"],2500)

    def test_full_ward_prevents_false_parry_reward(self):
        a,b,m=pair(spec(2,symmetric=True))
        prepare_defense(b,a,2,False,lambda _:None,1)
        b.parry=2
        trace=[]
        attack(a,b,a.spec["weapon"],0,"full",m["assumptions"],Fixed(12),1,trace.append)
        self.assertEqual(trace[-1]["route"],"magic_defense")
        self.assertEqual(b.parry_pp,0)

    def test_approved_seizure_probability_bands(self):
        ratios=(1/12,1/4,1/2,1,2,4,12)
        counts=[sum(succeeds(r,seize_category(q,1)) for r in range(1,21)) for q in ratios]
        self.assertEqual(counts,[0,4,9,13,17,20,20])

    def test_compatible_seizure_does_not_grant_medium_or_free_spell(self):
        a,b,_=pair(spec(2,symmetric=True))
        b.caster["defensive_response"]="seize_compatible"
        prepare_defense(b,a,2,False,lambda _:None,1)
        cast(a,b,2,False,Fixed(),1,lambda _:None)
        self.assertEqual(b.stats["seizure_successes"],1)
        self.assertEqual(b.resources.available_medium(),27)
        self.assertEqual(b.stats["spells_attempted"],0)

    def test_ceramic_physical_shatter_and_burden(self):
        s=spec(2)
        s["matchups"][0]["combatants"][1]["armor"]={"class":"heavy","quality":2,"material":"glassweave"}
        _,b,_=pair(s); burden=b.spec["armor"]["fixture_str_requirement"]
        b.receive_physical(1)
        self.assertEqual((b.armor_condition,b.armor_value()),(1,85))
        b.receive_physical(1)
        self.assertEqual((b.armor_value(),b.base_mr()),(0,0))
        self.assertEqual(b.spec["armor"]["fixture_str_requirement"],burden)

    def test_energy_spell_does_not_shatter_ceramic(self):
        s=spec(2)
        s["matchups"][0]["combatants"][1]["armor"]={"class":"light","quality":1,"material":"glassweave"}
        a,b,_=pair(s)
        cast(a,b,2,False,Fixed(),1,lambda _:None)
        self.assertEqual(b.armor_condition,0)

    def test_magic_encounters_preserve_latest_candidate_a_physical_guard(self):
        _,b,_=pair()
        self.assertEqual(b.incoming_route(20,2,1,0),"body")
        self.assertEqual(b.incoming_route(10,2,1,0),"shield")

    def test_approved_armor_tables(self):
        for q,ar,mr in ((1,75,75),(5,115,115)):
            self.assertEqual(armor_stats({"class":"heavy","quality":q,"material":"glassweave"}),(ar,mr))
        self.assertEqual(armor_stats({"class":"light","quality":5,"material":"nullporcelain"}),(0,85))


class SchemaTests(unittest.TestCase):
    def test_missing_policy_rejected(self):
        s=spec(2); del s["matchups"][0]["magic"]["typed_sr"]
        with self.assertRaises(ValueError): validate(s)

    def test_malformed_nested_objects_raise_validation_errors(self):
        for malformed in ([], "bad", True, 4):
            s=spec(2); s["matchups"][0]["combatants"][0]=malformed
            with self.assertRaises(ValueError): validate(s)
        for slot in ("weapon", "armor", "shield", "offhand"):
            s=spec(2); s["matchups"][0]["combatants"][0][slot]={}
            with self.assertRaises(ValueError): validate(s)

    def test_unknown_or_unimplemented_rules_rejected(self):
        mutations=[lambda s:s["matchups"][0]["magic"].update(environmental_fire=True),
                   lambda s:s["matchups"][0]["combatants"][0]["caster"].update(cantrip=True),
                   lambda s:s["matchups"][0]["combatants"][0]["caster"].update(sustained=True),
                   lambda s:s["matchups"][0]["combatants"][0]["caster"].update(source_profile="moontouched"),
                   lambda s:s["matchups"][0]["combatants"][0]["caster"].update(discipline="lightning"),
                   lambda s:s["matchups"][0]["combatants"][0].update(armor={"class":"heavy","quality":5,"material":"trufula"}),
                   lambda s:s["matchups"][0]["magic"]["typed_sr"].update(mr_weight=-.001),
                   lambda s:s["matchups"][0]["magic"].update(elemental_coefficient=float("nan"))]
        for mutation in mutations:
            s=spec(2); mutation(s)
            with self.subTest(mutation=mutation), self.assertRaises(ValueError): validate(s)

    def test_incompatible_media_and_extra_hands_rejected(self):
        s=spec(2); c=s["matchups"][0]["combatants"][0]
        c["caster"]["implements"][0]["medium"]="liquid_water"
        with self.assertRaises(ValueError): validate(s)
        c["caster"]["implements"][0]["medium"]="flame"
        c["caster"]["implements"].append(implement())
        c["shield"]={"class":"medium","quality":1,"material":"boughsteel"}
        with self.assertRaises(ValueError): validate(s)

    def test_no_free_trained_wakecraft_effects(self):
        s=spec(2,"wakecraft")
        s["matchups"][0]["combatants"][0]["caster"]["training"]["wakecraft_ranks"]={"longwake":1}
        with self.assertRaisesRegex(ValueError,"innate"):
            validate(s)

    def test_schema_does_not_mutate_original(self):
        s=scenarios(2); before=deepcopy(s)
        validate(s)
        self.assertEqual(s,before)

    def test_all_experiment_types_validate(self):
        for mode in TYPES:
            s=spec(2,symmetric=mode=="caster_duel_v1"); s["experiment_type"]=mode
            validate(s)
            self.assertEqual(total_trials(s),2)

    def test_shipped_configurations_validate_including_progression(self):
        root=Path(__file__).resolve().parent.parent/"examples"
        self.assertEqual(len(list(root.glob("mage-*.json"))),6)
        for path in root.glob("mage-*.json"):
            with self.subTest(path=path.name):validate(json.loads(path.read_text()))

    def test_wrong_encounter_composition_rejected(self):
        s=spec(2); s["experiment_type"]="caster_duel_v1"
        with self.assertRaises(ValueError): validate(s)

    def test_work_budget_and_side_pairing_retained(self):
        for n in (3,2_000_001):
            s=spec(n)
            with self.assertRaises(ValueError): validate(s)

    def test_snapshot_git_blobs(self):
        root=Path(__file__).resolve().parent.parent/"docs/canon-magic"
        manifest=json.loads((root/"manifest.json").read_text())
        for path,expected in manifest["blobs"].items():
            data=(root/path).read_bytes()
            self.assertEqual(sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest(),expected,path)


class EncounterTests(unittest.TestCase):
    def test_symmetric_casters_side_swapped(self):
        r=simulate(spec(1000,symmetric=True),lambda _:True)["matchups"][0]
        self.assertEqual(r["outcomes"]["unresolved"],0)
        self.assertLess(abs(r["combatants"][0]["wins"]/1000-.5),.06)
        self.assertEqual(r["combatants"][0]["initiative"]["starts_first"],500)
        self.assertEqual(r["combatants"][0]["uncertainty"]["clusters"],500)

    def test_reproducible_all_strategies_and_mixed_encounters(self):
        s=scenarios(20)
        a,b=simulate(s,lambda _:True),simulate(s,lambda _:True)
        self.assertEqual(a["simulation_sha256"],b["simulation_sha256"])
        self.assertTrue(all(m["outcomes"]["unresolved"]==0 for m in a["matchups"]))
        self.assertEqual(len(a["matchups"]),12)

    def test_all_strategies_obey_action_and_offense_limits(self):
        s=scenarios(2); s["trace_trials"]=2
        r=simulate(s,lambda _:True)
        for matchup in r["matchups"]:
            for trace in matchup["traces"]:
                offense={}
                for e in trace["trace"]:
                    if e["event"] in ("attack","cast"):
                        key=e["round"],e["actor"]
                        offense[key]=offense.get(key,0)+1
                    if e["event"]=="turn_end": self.assertTrue(0<=e["actions_remaining"]<=2)
                    if e["event"]=="cast": self.assertEqual(e["nominal_mp"],1)
                self.assertTrue(all(n<=1 for n in offense.values()))

    def test_coefficient_sweep_does_not_select_winner(self):
        r=simulate(coefficient_study(20),lambda _:True)
        self.assertEqual(len(r["matchups"]),6)
        self.assertEqual(len(r["comparisons_to_first_matchup"]),5)
        self.assertIn("CONDITIONAL",r["provenance"]["rules_status"])

    def test_bounded_magnitude_histograms(self):
        r=simulate(spec(20),lambda _:True)["matchups"][0]
        for c in r["combatants"]:
            for state in c["elemental_magnitude"].values():
                self.assertEqual(sum(state["peak_log2_histogram"].values()),20)
        self.assertEqual(magnitude_bucket(0),"zero")
        self.assertEqual(magnitude_bucket(.7),"2^-1")

    def test_cluster_intervals_have_uncertainty_at_zero_and_one(self):
        for value in (0,1):
            m=BoundedMoments()
            for _ in range(100):m.add(value)
            ci=m.result()["ci95"]
            self.assertGreater(ci[1]-ci[0],0)
            self.assertTrue(ci[0]<=value<=ci[1])

    def test_exact_wilson_reference_boundary(self):
        from combat_lab.duel_batch import wilson
        self.assertAlmostEqual(wilson(0,100)[1],.03699349820698568)
        self.assertAlmostEqual(wilson(50,100)[0],.4038315303659956)

    def test_cancellation_has_no_partial_result(self):
        self.assertIsNone(simulate(spec(100),lambda _:False))

    def test_magic_dispatch_coexists_with_old_types(self):
        r=dispatch(spec(2),lambda _:True)
        self.assertEqual(r["provenance"]["model"],"caster_vs_warrior_v1")

    def test_timeouts_not_forced_draws_or_wins(self):
        s=spec(2)
        s["matchups"][0]["max_rounds"]=1
        for c in s["matchups"][0]["combatants"]: c["attributes"]["end"]=1000
        r=simulate(s,lambda _:True)["matchups"][0]
        self.assertEqual(r["outcomes"],dict(victory=0,draw=0,timeout=2,unresolved=0))


class MCPTests(unittest.TestCase):
    def test_schema_exposes_four_existing_tools_and_new_types(self):
        self.assertEqual(set(mcp.TOOLS),{"submit_experiment","experiment_status","experiment_results","cancel_experiment"})
        modes=mcp.TOOLS["submit_experiment"]["inputSchema"]["properties"]["experiment_type"]["enum"]
        self.assertTrue(set(TYPES).issubset(modes))

    def test_queue_old_worker_guard_and_cancel(self):
        args=arguments(spec(2)); mcp.validate("submit_experiment",args)
        with tempfile.TemporaryDirectory() as t, closing(store.connect(Path(t))) as db:
            db.execute("INSERT INTO worker VALUES (1,?)",(time.time(),))
            db.execute("INSERT INTO worker_capabilities VALUES (1,'duel-1')")
            db.commit()
            with self.assertRaisesRegex(ValueError,"predates"): mcp.call(db,"submit_experiment",args)
            db.execute("UPDATE worker_capabilities SET version='magic-1'"); db.commit()
            self.assertEqual(mcp.call(db,"submit_experiment",args)["state"],"queued")
            self.assertEqual(mcp.call(db,"cancel_experiment",{"experiment_id":args["experiment_id"]})["state"],"cancelled")
            self.assertNotIn("result",mcp.call(db,"experiment_results",{"experiment_id":args["experiment_id"]}))

    def test_invalid_magic_has_mcp_error_not_queued_fallback(self):
        args=arguments(spec(2)); del args["configuration"]["matchups"][0]["magic"]
        with self.assertRaises(ValueError): mcp.validate("submit_experiment",args)
