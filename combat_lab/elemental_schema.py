"""Opt-in schema 2, projected through the frozen schema-1 sheet validator."""
from copy import deepcopy

from .duel_schema import obj, choice, number
from .elemental_status import ELEMENTS

POLICIES = {
    "event_order": ("physical_injury_then_delivery_then_conversion_then_reactions_test",),
    "shield_status_delivery": ("residual_body_contact_test", "unresolved_breakthrough"),
    "wake_physical_forms": ("water_blunt_ice_piercing_test",),
    "water_conversion_erosion": ("clear_water_restore_mr_immediately_test",),
    "hex_disruption": ("on_intense_transition_and_hex_reapplication_test",),
    "activation_choice": ("scheduled_test", "conserve_visible_state_test"),
    "resistance_feedback": ("water_snapshot_air_uneroded_other_current_mr_test",),
    "erosion_rounding": ("fractional_test", "floor_remaining_mr_test"),
    "ice_movement_rounding": ("floor_test", "ceil_test"),
    "frozen_magic": ("held_implement_casts_test", "unresolved"),
    "struggle": ("one_action_once_per_turn_test", "full_turn_test", "unresolved"),
    "entombed_expiry": ("ordinary_three_turn_test", "unresolved"),
    "shatter_entombed": ("frozen_only_test", "include_entombed_test"),
    "cleanse_scope": ("selected_pool_test", "all_pools_test"),
    "cleanse_active": ("recompute_test", "refuse_active_test", "recompute_and_clear_discharge_test"),
    "cleanse_magnitude": ("ordinary_offense_pre_defense_test",),
    "cleanse_medium": ("one_level_one_aliquot_test",),
    "lightning_delivery": ("add_contact_then_discharge_test",),
    "subthreshold_discharge": ("retain_test", "consume_test"),
    "shock_duration": ("stun_counts_in_three_test", "three_after_stun_test"),
    "lightning_stacking": ("no_refresh_test", "refresh_shock_no_stun_chain_test"),
    "lightning_interruption": ("next_available_action_test", "unresolved_in_progress_test"),
    "trapped_defense": ("certain_baseline_keep_shield_and_parry_test",),
    "air_order": ("add_then_double_test", "double_then_add_test"),
    "air_timing": ("after_delivery_test", "end_target_turn_test"),
    "air_explosion": ("raw_sum_times_four_test", "effective_sum_times_four_test", "unresolved"),
    "air_defense": ("end_squared_plus_mr_squared_snapshot_before_clear_test",),
    "water_fire": ("no_automatic_extinguish_test", "water_delivery_reduces_fire_test"),
    "hearthiron_factors": ("typed_sr_multiplier_test",),
    "toxic": ("tracking_only",),
}
TACTICS = ("water_only", "ice_only", "freeze_only", "water_to_freeze", "shatter", "mixed")
MEDIA = {"fire": "flame", "water": "liquid_water", "ice": "ice", "lightning": "conductive_metal",
         "air": "air", "hex": "hex_carrier", "acid": "acid", "toxic": "biological_toxin"}


def validate_policies(p):
    obj(p, (*POLICIES, "hex", "acid"), (*POLICIES, "hex", "acid"))
    for key, options in POLICIES.items():
        choice(p[key], options, key)
    h = p["hex"]
    fields = ("policy", "onset", "personal_drain", "intense_personal_drain", "leywell_drain_each",
              "intense_leywell_drain_each", "dry_injury_stages", "dry_every_turns", "drain_order")
    obj(h, fields, fields)
    choice(h["policy"], ("declared_drain_test", "unresolved"), "Hex quantities")
    choice(h["onset"], ("half_sr_test", "above_sr_test"), "Hex onset")
    choice(h["drain_order"], ("personal_then_all_leywells_then_dry_injury_test",), "Hex ordering")
    for k in ("personal_drain", "intense_personal_drain", "leywell_drain_each", "intense_leywell_drain_each"):
        number(h[k], 0, 10000, "experimental Hex " + k)
    if h["intense_personal_drain"] <= h["personal_drain"] or h["intense_leywell_drain_each"] < h["leywell_drain_each"]:
        raise ValueError("Hex intense personal drain must increase; Leywell drain cannot decrease")
    number(h["dry_injury_stages"], 0, 3, "experimental Hex dry injury", True)
    number(h["dry_every_turns"], 1, 100, "experimental Hex cadence", True)
    a = p["acid"]
    fields = ("policy", "ar_fraction_at_one", "ar_fraction_at_four", "recovery")
    obj(a, fields, fields)
    choice(a["policy"], ("fraction_of_intact_ar_test", "unresolved"), "Acid curve")
    number(a["ar_fraction_at_one"], 0, 1, "experimental Acid AR reduction")
    number(a["ar_fraction_at_four"], a["ar_fraction_at_one"], 1, "experimental intense Acid AR reduction")
    choice(a["recovery"], ("restore_on_expiry_test", "retain_peak_loss_test"), "Acid recovery")


def validate(spec):
    from .pyromancy_schema import present as flame_present, validate as flame_validate
    if flame_present(spec):
        return flame_validate(spec, validate)
    from .targeting_schema import present, validate as targeting_validate
    if present(spec):
        return targeting_validate(spec, validate)
    raw, projected = deepcopy(spec), deepcopy(spec)
    if type(spec.get("schema_version")) is not int or spec["schema_version"] != 2:
        raise ValueError("Elemental schema_version must be 2")
    projected["schema_version"] = 1
    if not isinstance(spec.get("matchups"), list) or not 1 <= len(spec["matchups"]) <= 16:
        raise ValueError("matchups must contain 1-16 configurations")
    for m, pm in zip(spec["matchups"], projected["matchups"]):
        fields = ("name", "combatants", "starting_distance", "max_rounds", "swap_sides", "assumptions", "magic", "elemental_policies")
        obj(m, (*fields, "control"), fields)
        pm.pop("control", None)
        # Leave all other unknown fields for the existing strict validator.
        validate_policies(pm.pop("elemental_policies", None))
        if not isinstance(m.get("combatants"), list) or len(m["combatants"]) != 2:
            raise ValueError("Each matchup needs two combatants")
        for c, pc in zip(m["combatants"], pm["combatants"]):
            obj(c, ("name", "level", "attributes", "progression", "hero", "player_character", "weapon", "offhand", "shield", "armor", "strategy", "movement_tiles", "caster", "magic_defense", "build_label", "elemental"), ("elemental", "magic_defense", "weapon"))
            e = pc.pop("elemental", None)
            fields = ("personal_mp", "wake_tactic", "cleanse", "strategy", "lightning_mode", "sharpness_slots")
            obj(e, fields, fields)
            number(e["personal_mp"], 0, 10000, "actual noncaster personal MP")
            if c.get("caster") and e["personal_mp"] != 0:
                raise ValueError("Caster MP belongs only in caster.initial_mp, never duplicate it")
            choice(e["wake_tactic"], TACTICS, "Wakecraft tactic")
            choice(e["strategy"], ("baseline", "adaptive", "conserving"), "elemental tactical AI")
            choice(e["lightning_mode"], ("build", "discharge", "at_one", "at_four"), "Lightning choice")
            if type(e["cleanse"]) is not bool:
                raise ValueError("Cleanse must be boolean")
            if e["cleanse"] and (not c.get("caster") or c["caster"]["discipline"] != "wakecraft"):
                raise ValueError("Only Wakecrafters can Cleanse")
            number(e["sharpness_slots"], 0, 6, "simulation-only Sharpness slots", True)
            defense = pc.get("magic_defense", {})
            obj(defense, ("fixture_extra_mr", "fixture_element_resistance"), ("fixture_extra_mr", "fixture_element_resistance"))
            resistance = defense.get("fixture_element_resistance")
            obj(resistance, ELEMENTS, ELEMENTS)
            for value in resistance.values():
                number(value, .001, 1000, "declared typed resistance multiplier")
            defense["fixture_element_resistance"] = {e: resistance[e] for e in ("fire", "water")}
            for w in (pc.get("weapon"), pc.get("offhand")):
                if not w:
                    continue
                obj(w, ("id", "material", "quality", "enchantments", "fixture_slot_capacity", "stat_enchantment"), ("id", "material", "quality"))
                effects = w.get("enchantments", [])
                if not isinstance(effects, list) or len(effects) > 1:
                    raise ValueError("One powered effect per actual weapon remains the supported limit")
                if e["sharpness_slots"] and effects:
                    raise ValueError("Sharpness comparator must replace the deliberately varied powered effect")
                if e["sharpness_slots"] > w.get("fixture_slot_capacity", 0):
                    raise ValueError("Declare sufficient benchmark slot capacity for Sharpness")
                for effect in effects:
                    if not isinstance(effect, dict):
                        raise ValueError("Elemental effect must be an object")
                    if effect.get("id") != "elemental_edge":
                        continue
                    extra = ("element", "medium_kind", "medium_units")
                    obj(effect, ("id", "slots", "mode", "fixture_mp_cost", "leywell_mp", "leywell_tier", *extra),
                        ("id", "slots", "mode", "fixture_mp_cost", "leywell_mp", "leywell_tier", *extra))
                    choice(effect["element"], ELEMENTS, "elemental weapon family")
                    choice(effect["medium_kind"], (MEDIA[effect["element"]],), "real compatible delivery medium fixture")
                    number(effect["medium_units"], 0, 100000, "finite elemental contact stock", True)
                    # Existing slot, mode, cost, Leywell and handling validation.
                    effect["id"] = "berserker"
                    for k in extra:
                        effect.pop(k)
            armor = pc.get("armor")
            if armor and armor.get("material") == "hearthiron":
                fields = ("class", "quality", "material", "fixture_str_requirement", "fixture_speed_multiplier", "fixture_mr")
                obj(armor, fields, fields)
                if armor["quality"] != 5:
                    raise ValueError("Hearthiron Quality I-IV AR is unresolved")
                number(armor["fixture_str_requirement"], 0, 10000, "experimental Hearthiron handling")
                number(armor["fixture_speed_multiplier"], .05, 2, "experimental Hearthiron mobility")
                number(armor["fixture_mr"], 0, 10000, "experimental Hearthiron MR")
                pc["armor"] = {"class": armor["class"], "quality": 5, "material": "boughsteel"}
    from .magic_schema import validate as validate_old
    _, normalized = validate_old(projected)
    names = [m["name"] for m in spec["matchups"]]
    if len(names) != len(set(names)):
        raise ValueError("Schema-2 matchup names must be unique for paired controls")
    normalized["schema_version"] = 2
    for m, n in zip(spec["matchups"], normalized["matchups"]):
        if "control" in m:
            choice(m["control"], names, "paired control matchup")
            n["control"] = m["control"]
        n["elemental_policies"] = deepcopy(m["elemental_policies"])
        # In schema 2 the policies travel together without a global mutable context.
        n["magic"]["elemental_policies"] = deepcopy(m["elemental_policies"])
        for c, nc in zip(m["combatants"], n["combatants"]):
            nc["elemental"] = deepcopy(c["elemental"])
            nc["magic_defense"] = deepcopy(c["magic_defense"])
            for hand in ("weapon", "offhand"):
                if c.get(hand):
                    nc[hand]["enchantments"] = deepcopy(c[hand].get("enchantments", []))
            if (c.get("armor") or {}).get("material") == "hearthiron":
                nc["armor"] = deepcopy(c["armor"])
    return raw, normalized
