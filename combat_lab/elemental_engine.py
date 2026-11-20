"""Schema-2 encounters on the existing physical and casting engines.

Unresolved quantities are supplied by elemental_schema; old engines never enter
this module. The same attack, shield, injury, resource and seeded-roll code runs.
"""
from math import floor, ceil

from .duel_engine import (Fighter, Unresolved, encounter as physical_encounter,
                          take_turn as physical_turn, finish_turn, pressure, distance, move)
from .duel_enchantments import Effect
from .duel_equipment import shield_stats, weapon_power
from .duel_rules import injury_stages, shield_contact, PENETRATION, category, succeeds, route
from .elemental import typed_sr
from .elemental_status import StatusBoard, ELEMENTAL_POWER
from .magic_engine import (MagicFighter, choose_implement, can_cast, prepare_defense, spell_reach)
from .magic_equipment import CERAMIC, armor_stats
from .spellcasting import spell_power, channel_limit, channel_cap
from .engine import CATEGORIES
from .duel_rules import shifted
from . import targeting


class ElementalEffect(Effect):
    def __init__(self, spec):
        super().__init__(spec, spec["leywell_mp"])
        self.medium = spec["medium_units"]

    def activate(self, turn):
        return super().activate(turn) if self.medium and getattr(self, "allow_activation", True) else False

    def power_bonus(self, *args):
        return 0

    def fire_power(self, turn):
        return 0  # all schema-2 elemental riders go through one shared pathway

    def magnitude(self, turn):
        return ELEMENTAL_POWER[self.spec["slots"]-1] * (2 if self.spec["mode"] == "full" else 1) if self.active(turn) and self.medium else 0


class FireView:
    """Compatibility view for shared physical pressure/result code."""
    def __init__(self, board):
        self.board = board

    @property
    def magnitude(self):
        return self.board.pools["fire"].magnitude

    def pressure(self, sr):
        return self.board.pressure("fire")


class ElementalFighter(MagicFighter):
    def __post_init__(self):
        super().__post_init__()
        self.ep = self.spec["elemental"]
        self.board = None
        self.personal_mp = self.ep["personal_mp"]
        self.acid_peak_loss = 0
        self.hex_turns = 0
        self.log = lambda event: None
        self.round_number = 0
        self.effects = [[ElementalEffect(e.spec) if e.spec["id"] == "elemental_edge" else e for e in effects] for effects in self.effects]

    def metric(self, key, amount=1):
        self.stats[key] = self.stats.get(key, 0) + amount

    def emit(self, event):
        event = dict(event, actor=self.index, round=self.round_number)
        kind, element = event["event"], event.get("element")
        self.metric(kind + "_events")
        if kind in ("status_application", "status_refresh"):
            self.metric(element + "_applications")
            self.metric(element + "_magnitude_received", event["added"])
        if kind == "status_transition":
            self.metric(element + "_transition_to_" + event["to"])
            if element == "hex" and event["to"] == "intense":
                self.disrupt_magic()
        self.log(event)

    def set_policy(self, policy):
        super().set_policy(policy)
        self.epolicy = policy["elemental_policies"]
        self.board = StatusBoard(self.epolicy, self.status_resistance, self.emit)
        self.fire = FireView(self.board)

    def start(self):
        enemy = getattr(self, "opponent", None)
        if enemy and self.ep["strategy"] == "conserving" and self.epolicy["activation_choice"] == "conserve_visible_state_test":
            for effects in self.effects:
                for effect in effects:
                    if isinstance(effect, ElementalEffect):
                        element = effect.spec["element"]
                        redundant = enemy.board.severity(element) in ("engulfed", "intense", "erosion_30", "entombed") and enemy.board.pools[element].remaining > 1
                        effect.allow_activation = not redundant and distance(self, enemy) <= self.movement_allowance()+2
        super().start()

    def raw_attributes(self):
        return Fighter.attributes(self)

    def attributes(self):
        attributes = self.raw_attributes()
        if self.board and self.board.severity("ice") in ("slowed", "frozen", "entombed"):
            attributes["spd"] *= .85
        return attributes

    def base_mr(self):
        armor = self.spec["armor"]
        if armor and armor["material"] == "hearthiron":
            return armor["fixture_mr"] + self.spec["magic_defense"]["fixture_extra_mr"]
        return super().base_mr()

    def effective_mr(self):
        mr = max(0, self.base_mr() * (1 - self.board.erosion())) if self.board else self.base_mr()
        return floor(mr) if self.board and self.epolicy["erosion_rounding"] == "floor_remaining_mr_test" else mr

    def status_resistance(self, element, uneroded=False):
        # Air's amplification trigger uses un-eroded MR, preventing an Air ->
        # Water -> MR -> Air recursive feedback loop. All choices are declared.
        mr = self.base_mr() if uneroded or element in ("water", "air") or not self.board else self.effective_mr()
        resistance = self.spec["magic_defense"]["fixture_element_resistance"][element]
        if (self.spec["armor"] or {}).get("material") == "hearthiron":
            resistance *= 3 if element == "fire" else 1/1.5 if element == "ice" else 1
        return typed_sr(self.raw_attributes()["end"], mr, resistance, self.policy["typed_sr"])

    def intact_ar(self):
        armor = self.spec["armor"]
        if armor and armor["material"] == "hearthiron":
            return {"light": 30, "medium": 60, "heavy": 100}[armor["class"]]
        return super().armor_value()

    def acid_loss(self):
        if not self.board:
            return 0
        p = self.epolicy["acid"]
        n, sr = self.board.effective("acid"), self.board.sr("acid")
        if n > sr and p["policy"] == "unresolved":
            raise Unresolved("acid_magnitude_to_ar_curve_unresolved")
        fraction = p["ar_fraction_at_four"] if n >= 4*sr else p["ar_fraction_at_one"] if n > sr else 0
        loss = self.intact_ar() * fraction
        self.acid_peak_loss = max(self.acid_peak_loss, loss)
        return self.acid_peak_loss if p["recovery"] == "retain_peak_loss_test" else loss

    def armor_value(self):
        return max(0, self.intact_ar() - self.acid_loss())

    def extra_pressure(self):
        return sum(self.board.pressure(e) for e in self.board.pools if e != "fire")

    def movement_allowance(self):
        if self.board.trapped or self.board.severity("ice") in ("frozen", "entombed"):
            return 0
        normal = self.spec["movement_tiles"]
        if self.board.severity("ice") == "slowed":
            rounding = floor if self.epolicy["ice_movement_rounding"] == "floor_test" else ceil
            return rounding(normal/2)
        return normal

    def controls_movement(self):
        return not self.board.stunned and self.board.severity("ice") not in ("frozen", "entombed")

    def incoming_route(self, roll, baseline, shield_shift, parry_shift):
        if self.board.trapped and not targeting.enabled(self):
            baseline = 0
        return route(roll, baseline, shield_shift, parry_shift)

    def completed_physical_power(self, power, hand):
        bonus = power * .05 * self.ep["sharpness_slots"]
        self.metric("sharpness_power_gain", bonus)
        return power + bonus

    def preview_ward(self, power):
        if self.prepared and self.prepared["response"] == "ward":
            return max(0, power-self.prepared["power"])
        return power

    def incoming_physical_power(self, power, attacker, outcome, form, rng, round_number, log):
        frozen = self.board.severity("ice") == "frozen" or self.board.severity("ice") == "entombed" and self.epolicy["shatter_entombed"] == "include_entombed_test"
        if not frozen or outcome not in ("body", "shield"):
            return power
        # Preview is pure: do not wear shields, spend wards, crack armor or wound.
        ordinary = self.preview_ward(power)
        if outcome == "shield":
            ordinary = shield_contact(ordinary, shield_stats(self.spec["shield"], self.spec["armor"])[0],
                                      self.shield_losses, self.spec["shield"]["material"] in CERAMIC)[1]
        defense = self.attributes()["end"]**2 + (targeting.local_ar(self,self.impact_target)*(1-PENETRATION[form]))**2
        stages = injury_stages(ordinary, defense)
        if not stages:
            attacker.metric("shatter_failed_qualification")
            log({"event": "shatter_ineligible", "actor": attacker.index, "round": round_number,
                 "incoming_power": power, "ordinary_body_power": ordinary, "defense": defense})
            return power
        doubled = self.preview_ward(power*2)
        if outcome == "shield":
            doubled = shield_contact(doubled, shield_stats(self.spec["shield"], self.spec["armor"])[0],
                                     self.shield_losses, self.spec["shield"]["material"] in CERAMIC)[1]
        attacker.metric("shatters")
        attacker.metric("shatter_power_gain", power)
        attacker.metric("shatter_raw_injury_gain", injury_stages(doubled, defense)-stages)
        capacity = self.limit-self.wounds
        attacker.metric("shatter_actual_injury_gain", min(capacity, injury_stages(doubled, defense))-min(capacity, stages))
        self.board.clear("ice", "shatter")
        log({"event": "shatter", "actor": attacker.index, "round": round_number, "ordinary_incoming_power": power,
             "shattered_incoming_power": power*2, "ordinary_body_power": ordinary,
             "shattered_body_power_preview": doubled, "defense": defense})
        return power*2

    def deliver(self, enemy, element, magnitude, source):
        already_intense_hex = element == "hex" and enemy.board.severity("hex") == "intense"
        enemy.board.apply(element, magnitude, source)
        if already_intense_hex:
            enemy.disrupt_magic()
        self.metric("elemental_magnitude_delivered", magnitude)
        self.metric(element + "_magnitude_delivered", magnitude)
        self.metric(element + "_contacts")
        self.metric("elemental_contacts")
        if element == "water" and self.epolicy["water_fire"] == "water_delivery_reduces_fire_test":
            enemy.board.reduce("fire", magnitude, "water_extinguish_test")

    def discharge_choice(self, enemy, magnitude):
        mode = self.ep["lightning_mode"]
        if mode in ("build", "discharge"):
            return mode == "discharge"
        return enemy.board.effective("lightning") + magnitude >= enemy.board.sr("lightning") * (4 if mode == "at_four" else 1)

    def reactions(self, enemy):
        if self.epolicy["air_timing"] == "after_delivery_test":
            enemy.resolve_explosion(self)
        enemy.acid_loss()  # validate an unresolved active curve immediately

    def physical_elemental_contact(self, enemy, effects, outcome, round_number, log):
        for effect in effects:
            if isinstance(effect, ElementalEffect):
                magnitude = effect.magnitude(self.turn)
                element = effect.spec["element"]
            else:
                magnitude, element = effect.fire_power(self.turn), "fire"
            if not magnitude:
                continue
            if outcome != "body" and self.epolicy["shield_status_delivery"] == "unresolved_breakthrough":
                raise Unresolved("elemental_shield_breakthrough_pathway_missing")
            discharge = element == "lightning" and self.discharge_choice(enemy, magnitude)
            if isinstance(effect, ElementalEffect):
                effect.medium -= 1
                self.metric("weapon_medium_consumed")
            self.deliver(enemy, element, magnitude, f"combatant_{self.index}:weapon:{element}")
            if discharge:
                success = enemy.board.discharge()
                self.metric("lightning_successful_discharges" if success else "lightning_failed_discharges")
            self.reactions(enemy)
        return True

    def resolve_explosion(self, enemy):
        defense = self.attributes()["end"]**2 + self.effective_mr()**2
        power = self.board.explosion()
        if power:
            wounds = self.receive(injury_stages(power, defense))
            enemy.metric("air_explosions")
            enemy.metric("air_explosion_power", power)
            enemy.metric("elemental_wounds", wounds)
            enemy.metric("wounds", wounds)
            self.emit({"event": "air_explosion_injury", "power": power, "defense": defense, "injuries": wounds})

    def disrupt_magic(self):
        ended = 0
        for effects in self.effects:
            for effect in effects:
                ended += int(effect.expires > 0 and effect.active(self.turn))
                effect.expires, effect.mantis_until = -1, 0
        ended += int(self.prepared is not None)
        self.prepared = None
        if self.resources:
            self.resources.channel_reserved = 0
        self.metric("ongoing_effects_disrupted", ended)

    def tick_hex(self, enemy):
        p, board = self.epolicy["hex"], self.board
        n, sr = board.effective("hex"), board.sr("hex")
        active = n >= .5*sr if p["onset"] == "half_sr_test" else n > sr
        if not active:
            return
        if p["policy"] == "unresolved":
            raise Unresolved("hex_drain_quantities_and_injury_cadence_unresolved")
        intense = n >= 4*sr
        drain = p["intense_personal_drain"] if intense else p["personal_drain"]
        stock = self.resources.mp if self.resources else self.personal_mp
        taken = min(stock, drain)
        if self.resources:
            self.resources.mp -= taken
        else:
            self.personal_mp -= taken
        per_item = p["intense_leywell_drain_each"] if intense else p["leywell_drain_each"]
        leywell = 0
        for effects in self.effects:
            for effect in effects:
                amount = min(effect.remaining_mp, per_item)
                effect.remaining_mp -= amount
                leywell += amount
        board.pools["hex"].cadence += 1
        wounds = self.receive(p["dry_injury_stages"]) if stock-taken <= 0 and board.pools["hex"].cadence % p["dry_every_turns"] == 0 else 0
        enemy.metric("hex_personal_mp_drained", taken)
        enemy.metric("hex_leywell_mp_drained", leywell)
        enemy.metric("hex_wounds", wounds)
        enemy.metric("elemental_wounds", wounds)
        enemy.metric("wounds", wounds)
        self.emit({"event": "hex_drain", "personal_mp": taken, "leywell_mp": leywell,
                   "injuries": wounds, "ongoing_effects_ended": intense})

    def tick_statuses(self, enemy, round_number, log):
        board = self.board
        for e in board.pools:
            if board.pools[e].remaining:
                self.metric(e + "_active_turns")
                self.metric(e + "_" + board.severity(e) + "_turns")
                self.metric(e + "_air_amplification_total", board.effective(e)-board.pools[e].magnitude)
        self.metric("shocked_turns", int(board.shocked > 0))
        self.metric("stunned_turns", int(board.stunned > 0))
        self.metric("trapped_turns", int(board.trapped > 0))
        self.metric("mr_reduction_turn_total", self.base_mr()-self.effective_mr())
        self.metric("ar_reduction_turn_total", self.acid_loss())
        self.metric("ar_peak_reduction", max(0, self.acid_peak_loss-self.stats.get("ar_peak_reduction", 0)))
        stages = board.fire_tick()
        wounds = self.receive(stages)
        if enemy.spec.get("pyromancy"):
            enemy.metric("burning_wounds", wounds)
        if board.pools["fire"].remaining:
            self.emit({"event": "fire_tick", "cadence": board.pools["fire"].cadence,
                       "injury_stages_requested": stages, "injuries": wounds})
        enemy.metric("elemental_wounds", wounds)
        enemy.metric("wounds", wounds)
        if self.alive:
            self.tick_hex(enemy)
        if self.alive and self.epolicy["air_timing"] == "end_target_turn_test":
            self.resolve_explosion(enemy)
        if board.severity("ice") == "entombed" and board.pools["ice"].remaining == 1 and self.epolicy["entombed_expiry"] == "unresolved":
            raise Unresolved("entombed_three_turn_expiry_unresolved")
        board.expire_turn()
        return 0  # wounds already attributed above, never counted twice

    def end(self):
        Fighter.end(self)  # schema-1 Water is not part of schema-2 lifecycle

    def extra_result(self):
        leywell = sum(e.remaining_mp for effects in self.effects for e in effects)
        personal = self.resources.mp if self.resources else self.personal_mp
        initial_leywell = sum(e.spec["leywell_mp"] for effects in self.effects for e in effects)
        return {"remaining_mp": personal+leywell, "personal_mp": personal, "remaining_leywell_mp": leywell,
                "leywell_mp_consumed": initial_leywell-leywell,
                "remaining_medium_units": self.resources.available_medium() if self.resources else 0,
                "mp_consumed": self.resources.spent_mp if self.resources else 0,
                "medium_consumed": self.resources.spent_medium if self.resources else 0,
                "conditions": self.board.snapshot(), "shocked": self.board.shocked, "stunned": self.board.stunned,
                "trapped": self.board.trapped, "base_mr": self.base_mr(), "effective_mr": self.effective_mr(),
                "effective_ar": self.armor_value(), "ar_peak_reduction": self.acid_peak_loss,
                "armor_condition": ("intact", "cracked", "shattered")[self.armor_condition],
                "weapon_drawn": self.weapon_drawn}


def wake_mode(actor, enemy):
    tactic = actor.ep["wake_tactic"]
    if tactic == "water_only":
        return "water"
    if tactic == "ice_only":
        return "ice_stab"
    if tactic == "freeze_only":
        return "freeze"
    if enemy.board.pools["water"].magnitude >= enemy.board.sr("ice") or enemy.board.severity("ice") == "slowed":
        return "freeze"
    if tactic == "mixed" and enemy.board.severity("water") in ("erosion_15", "erosion_30"):
        return "ice_stab"
    return "water"


def cleanse(actor, actions, mixed=False):
    if not actor.ep["cleanse"] or actions < 1 or not actor.caster or not actor.implements_active:
        return 0
    if actor.board.stunned or actor.board.severity("ice") == "entombed":
        return 0
    if actor.board.severity("ice") == "frozen" and actor.epolicy["frozen_magic"] == "unresolved":
        raise Unresolved("magic_actions_while_frozen_unresolved")
    if actor.board.severity("ice") == "frozen" and not actor.caster["implements"]:
        return 0
    # Cleanse is exactly 1 MP, one action, nominal channel 1. Implement efficiency
    # does not silently alter this explicit author-specified price.
    full = channel_limit(actor.attributes()["int"])
    if actor.resources.mp < 1 or channel_cap(full, 1, mixed) < 1 or actor.resources.channel_used+actor.resources.channel_reserved+1 > channel_cap(full, 2, mixed):
        return 0
    if actor.resources.available_medium() < 1:
        return 0
    active = [e for e, p in actor.board.pools.items() if p.remaining]
    if actor.epolicy["cleanse_active"] == "recompute_and_clear_discharge_test" and actor.board.shocked and "lightning" not in active:
        active.append("lightning")
    if not active:
        return 0
    def danger(e):
        level = actor.board.severity(e)
        if e == "lightning" and actor.board.shocked:
            return 2 if actor.epolicy["cleanse_active"] == "recompute_and_clear_discharge_test" else 0
        if level in ("engulfed", "frozen", "intense"):
            return 2
        if level == "burning":
            return 1 if actor.board.pools[e].cadence % 2 else .6
        if level in ("slowed", "erosion_30", "substantial"):
            return .6
        return .2 if level in ("pressured", "erosion_15") else .1 if level == "static" else 0
    selected = max(active, key=(lambda e: actor.board.effective(e)/actor.board.sr(e)) if actor.ep["strategy"] == "baseline" else danger)
    if actor.ep["strategy"] != "baseline" and (danger(selected) < .5 or actor.resources.mp <= actor.caster["mp_reserve"] and danger(selected) < 1):
        return 0
    if actor.epolicy["cleanse_active"] == "refuse_active_test" and actor.board.severity(selected) not in ("trace", "static", "tracked", "pressured"):
        return 0
    candidates = list(range(len(actor.caster["implements"])))+[None]
    index = max(candidates, key=lambda i: spell_power(actor.attributes(), actor.resources.selected(i), actor.policy))
    amount = spell_power(actor.attributes(), actor.resources.selected(index), actor.policy) * actor.policy["elemental_coefficient"]
    # Pay exactly one compatible aliquot through the established resource code.
    if not actor.resources.pay_cleanse(index):
        return 0
    actor.resources.channel_used += 1
    actor.stats["mp_spent"], actor.stats["medium_spent"] = actor.resources.spent_mp, actor.resources.spent_medium
    actor.metric("channel_used")
    removed = actor.board.cleanse(amount, selected)
    actor.metric("cleanse_uses")
    actor.metric("cleanse_magnitude_removed", removed)
    actor.emit({"event": "cleanse", "selected": selected, "ordinary_attack_magnitude": amount,
                "removed": removed, "mp_cost": 1, "action_cost": 1})
    return 1


def cast(actor, enemy, actions, mixed, rng, round_number, log):
    if actor.board.stunned or actor.board.severity("ice") == "entombed":
        return 0
    if actor.board.severity("ice") == "frozen":
        if actor.epolicy["frozen_magic"] == "unresolved":
            raise Unresolved("magic_actions_while_frozen_unresolved")
        if not actor.caster["implements"]:
            return 0
    if actor.offensive_used or distance(actor, enemy) > spell_reach(actor):
        return 0
    index = choose_implement(actor, "offense")
    cost = 1 if can_cast(actor, index, 1, mixed) else 2
    if actions < cost or not can_cast(actor, index, cost, mixed):
        return 0
    if actor.prepared and (actor.resources.mp < actor.prepared["mp_reserved"]+1 or actor.resources.available_medium() < 2):
        return 0
    mode = wake_mode(actor, enemy) if actor.caster["discipline"] == "wakecraft" else "fire"
    element = {"ice_stab": "ice", "freeze": "ice"}.get(mode, mode)
    energy = mode in ("fire", "freeze")
    # Physical Wakecraft attacks use the SAME shield/armor/form pipeline as a
    # physical attack. Their accuracy/form are declared spell-test procedures.
    power = spell_power(actor.attributes(), actor.resources.selected(index), actor.policy)
    actor.offensive_used = True
    actor.resources.pay(index, actor.policy["mana_rounding"])
    actor.resources.channel_used += 1
    actor.stats["mp_spent"], actor.stats["medium_spent"] = actor.resources.spent_mp, actor.resources.spent_medium
    actor.metric("spells_attempted")
    actor.metric("channel_used")
    cat = CATEGORIES.index(actor.policy["base_accuracy"]) if actor.policy["spell_accuracy"] == "fixed_category_test" else category(enemy.speeds()[1], actor.speeds()[1])
    if enemy.board.trapped:
        cat = 0
    selection, available = None, False
    flame = actor.spec.get("pyromancy")
    flame_mode, bypass, burning_multiplier = None, 0, 1
    if flame:
        from . import pyromancy
        flame_mode, selection, available = pyromancy.select(actor,enemy,cat,power)
        bypass, burning_multiplier = pyromancy.profile(flame,flame_mode)
        actor.metric("flame_"+flame_mode+"_attempts")
        if selection:
            cat = shifted(cat,targeting.SHIFTS[selection["kind"]])
    elif targeting.enabled(actor):
        physical = not energy
        ss = (2 if enemy.spec["shield"]["class"] == "heavy" else 1) if physical and enemy.shield_ready(pressure(enemy,actor)) else 0
        selection, _, available = targeting.select(actor,enemy,cat,power,delivery=mode,
            form=("piercing" if mode == "ice_stab" else "blunt") if physical else None,
            shield_shift=ss,parry_shift=enemy.parry if physical else 0,element=element,
            status_factor=actor.policy["elemental_coefficient"]*(2 if mode=="freeze" else 1),
            direct=mode!="freeze" and (physical or actor.policy["direct_damage"]!="status_only_test"))
        cat = shifted(cat,targeting.SHIFTS[selection["kind"]])
    roll = rng.d20(round_number, actor.index, 10)
    physical = not energy
    shield_shift = (2 if enemy.spec["shield"]["class"] == "heavy" else 1) if physical and enemy.shield_ready(pressure(enemy, actor)) else 0
    parry, enemy.parry = (enemy.parry, 0) if physical else (0, enemy.parry)
    outcome = enemy.incoming_route(roll, cat, shield_shift, parry) if physical else "body" if succeeds(roll, cat) else "miss"
    actual_target = selection if outcome == "body" else targeting.ORDINARY
    enemy.impact_target = actual_target if selection else None
    if outcome == "parry":
        enemy.metric("parry_prevented")
        enemy.parry_pp = max(enemy.parry_pp, parry)
        enemy.parry_pp_until = enemy.turn+1
        enemy.next_cooldown = parry == 1
    form = "piercing" if mode == "ice_stab" else "blunt"
    original = power
    if physical:
        power = enemy.incoming_physical_power(power, actor, outcome, form, rng, round_number, log)
    power = enemy.mitigate(power, actor, element if energy else None, rng, round_number, log)
    if outcome == "shield":
        enemy.metric("shield_contacts")
        enemy.shield_losses, power, lost = shield_contact(power, shield_stats(enemy.spec["shield"], enemy.spec["armor"])[0], enemy.shield_losses, enemy.spec["shield"]["material"] in CERAMIC)
        enemy.metric("shield_losses", lost)
    elif outcome == "body" and energy and enemy.spec["shield"] and enemy.spec["shield"]["material"] in CERAMIC and enemy.shield_ready(pressure(enemy, actor)):
        factor = 3 if enemy.spec["shield"]["material"] == "nullporcelain" else 1.75
        absorbed = min(power, shield_stats(enemy.spec["shield"], enemy.spec["armor"])[0]*factor**2)
        power -= absorbed
        enemy.metric("shield_contacts")
        enemy.metric("defense_power_prevented", absorbed)
    wounds = magnitude = converted = 0
    naked_defense = enemy.attributes()["end"]**2
    remaining_before = enemy.limit-enemy.wounds
    hit = outcome in ("body", "shield") and power > 0
    if hit:
        actor.metric("spells_hit")
        actor.metric("spell_power_delivered", power)
        if mode != "freeze" and (physical or actor.policy["direct_damage"] != "status_only_test"):
            defense = targeting.defense(enemy,actual_target,form if physical else None) if selection else (enemy.attributes()["end"]**2 + (enemy.armor_value()*(1-PENETRATION[form]))**2 if physical else enemy.attributes()["end"]**2+enemy.effective_mr()**2)
            if flame:
                defense = enemy.attributes()["end"]**2 + pyromancy.effective_mr(enemy,actual_target,bypass)**2
            stages = injury_stages(power,defense)
            wounds = (targeting.receive_physical(enemy,stages,actual_target) if selection else enemy.receive_physical(stages)) if physical else enemy.receive(stages)
            actor.metric("wounds", wounds)
            actor.metric("spell_wounds", wounds)
        if outcome != "body" and actor.epolicy["shield_status_delivery"] == "unresolved_breakthrough":
            raise Unresolved("elemental_shield_breakthrough_pathway_missing")
        magnitude = power * actor.policy["elemental_coefficient"] * (2 if mode == "freeze" else 1) * burning_multiplier
        if not flame or magnitude > 0 or flame_mode == "ordinary_fire":
            actor.deliver(enemy, element, magnitude, f"combatant_{actor.index}:spell:{flame_mode or mode}")
        if mode == "freeze":
            converted = enemy.board.convert_water()
            actor.metric("water_to_freeze_magnitude", converted)
            actor.metric("freeze_attacks")
        actor.reactions(enemy)
    if selection:
        targeting.record(actor,enemy,selection,actual_target,available,outcome,wounds,power,form if physical else None,
            naked_defense=naked_defense,remaining_before=remaining_before,
            direct=mode!="freeze" and (physical or actor.policy["direct_damage"]!="status_only_test"))
        log({"event":"targeting","actor":actor.index,"round":round_number,"delivery":mode,
             "selected":selection["id"],"kind":selection["kind"],"resolved":actual_target["kind"],
             "local_ar":targeting.local_ar(enemy,actual_target),"local_mr":targeting.local_mr(enemy,actual_target),
             "category_shift":targeting.SHIFTS[selection["kind"]],"status_mr":actor.targeting_policy["status_mr"]})
    enemy.impact_target = None
    if flame:
        prefix = "flame_"+flame_mode+"_"
        actor.metric(prefix+"hits", int(hit))
        actor.metric(prefix+"direct_wounds", wounds)
        actor.metric(prefix+"magnitude", magnitude)
        actor.metric(prefix+"armor_mr_bypassed", targeting.local_mr(enemy,actual_target)-pyromancy.effective_mr(enemy,actual_target,bypass))
        log({"event":"flame_choice","actor":actor.index,"round":round_number,"mode":flame_mode,
             "mr_scope":flame["mr_scope"],"bypass":bypass,"burning_multiplier":burning_multiplier,
             "effective_impact_mr":pyromancy.effective_mr(enemy,actual_target,bypass),
             "whole_body_fire_sr":enemy.status_resistance("fire")})
    log({"event": "cast", "actor": actor.index, "round": round_number, "mode": mode,
         "classification": "magical_energy_status" if mode == "freeze" else "physical" if physical else "magical_energy",
         "raw_power": original, "incoming_power": power, "roll": roll, "category": cat, "route": outcome,
         "direct_injuries": wounds, "magnitude_added": magnitude, "converted": converted,
         "mp_remaining": actor.resources.mp, "action_cost": cost, "nominal_mp": 1})
    return cost


def take_turn(actor, enemy, m, rng, round_number, log):
    for a in (actor, enemy):
        a.log, a.round_number = log, round_number
    actor.opponent = enemy
    actor.start()
    actions = max(0, 2-int(actor.board.shocked > 0))
    mixed = False
    ice = actor.board.severity("ice")
    if actor.board.stunned or ice == "entombed":
        actor.actions_remaining = 0
        finish_turn(actor, enemy, round_number, log)
        return
    if ice == "frozen" and (not actor.caster or not actor.caster["implements"] or not actor.implements_active or not can_cast(actor, choose_implement(actor, "offense"), actions)):
        if actor.epolicy["struggle"] == "unresolved":
            raise Unresolved("frozen_struggle_action_requirements_unresolved")
        cost = 1 if actor.epolicy["struggle"] == "one_action_once_per_turn_test" else 2
        if actions >= cost:
            actor.board.reduce("ice", actor.attributes()["str"]**2, "struggle")
            actor.metric("struggle_actions", cost)
            actions -= cost
            mixed = True
        if actor.board.severity("ice") == "frozen":
            actions = 0
    if actor.caster and ice == "frozen" and actor.epolicy["frozen_magic"] == "unresolved":
        raise Unresolved("magic_actions_while_frozen_unresolved")
    if not actor.caster:
        physical_turn(actor, enemy, m, rng, round_number, log, begin=False, action_budget=actions)
        return
    mixed = mixed or bool(actor.ep["wake_tactic"] == "shatter" and enemy.board.severity("ice") in ("frozen", "entombed"))
    actions -= cleanse(actor, actions, mixed)
    tactic = actor.ep["wake_tactic"]
    shatter = tactic == "shatter" and enemy.board.severity("ice") in ("frozen", "entombed")
    index = choose_implement(actor, "offense")
    available = can_cast(actor, index, actions)
    physical = shatter or not available or actor.caster["strategy"] == "conserving" and actor.resources.mp <= actor.caster["mp_reserve"]
    if actor.caster["strategy"] == "spellblade" and actor.weapon_ready:
        pd = enemy.attributes()["end"]**2+enemy.armor_value()**2
        md = enemy.attributes()["end"]**2+enemy.effective_mr()**2
        physical = physical or weapon_power(actor.spec["weapon"], actor.attributes())/pd > spell_power(actor.attributes(), actor.resources.selected(index), actor.policy)/md
    if actor.ep["strategy"] != "baseline" and available and not shatter:
        element = "fire" if actor.caster["discipline"] == "pyromancy" else "ice" if actor.ep["wake_tactic"] in ("ice_only", "freeze_only") else "water"
        anticipated = spell_power(actor.attributes(), actor.resources.selected(index), actor.policy)*actor.policy["elemental_coefficient"]
        # A visible resistance that defeats all three accumulating contacts is
        # a reason to use an actually available, injuring physical fallback.
        if anticipated*3 < .5*enemy.board.sr(element):
            pd = enemy.attributes()["end"]**2+enemy.armor_value()**2
            physical = physical or weapon_power(actor.spec["weapon"], actor.attributes()) > .75*pd
    if physical and actor.board.severity("ice") == "frozen":
        physical = False  # no ordinary stow/draw or weapon attack while Frozen
    if physical:
        if actor.caster["fallback"] == "wait" and not shatter:
            actions -= prepare_defense(actor, enemy, actions, False, log, round_number)
        else:
            if not actor.weapon_ready and actions:
                actor.weapon_drawn, actor.implements_active = True, False
                actions -= 1
                actor.metric("equipment_switches")
                log({"event": "stow_implements_draw_weapon", "actor": actor.index, "round": round_number, "action_cost": 1})
            if actor.weapon_ready:
                physical_turn(actor, enemy, m, rng, round_number, log, begin=False, finish=False, action_budget=actions)
                actions = actor.actions_remaining
    else:
        if distance(actor, enemy) > spell_reach(actor) and actor.movement_allowance():
            cost = m["assumptions"]["movement_action_cost"]
            if cost <= actions:
                move(actor, enemy, spell_reach(actor), actor.movement_allowance(), m["assumptions"], rng, round_number, 11)
                actions -= cost
                mixed = mixed or cost > 0
        defensive = actor.caster["strategy"] in ("defensive", "counter_caster")
        status_wait = actor.caster["strategy"] == "status" and actor.caster["discipline"] == "pyromancy" and enemy.board.severity("fire") == "engulfed" and enemy.board.pools["fire"].remaining > 1
        if status_wait:
            actor.metric("status_conserving_turns")
        if defensive:
            actions -= prepare_defense(actor, enemy, actions, mixed, log, round_number)
        if not status_wait:
            actions -= cast(actor, enemy, actions, mixed, rng, round_number, log)
    actor.actions_remaining = actions
    finish_turn(actor, enemy, round_number, log)


def encounter(m, rng, trial, trace=False, pulse=lambda: True):
    return physical_encounter(m, rng, trial, trace, pulse, fighter_class=ElementalFighter, turn_function=take_turn)
