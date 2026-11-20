"""Magic actions inside the existing physical encounter lifecycle.

Only immediate nominal-1-MP test spells are supported. Full numerical spell
profiles, wards, routing and typed SR remain explicitly conditional policies.
"""
from math import floor

from .duel_engine import (Fighter, encounter as physical_encounter, take_turn as physical_turn,
                          finish_turn, pressure, distance, move)
from .duel_equipment import WEAPONS, weapon_requirements, shield_stats, weapon_power, shortfall
from .duel_rules import category, succeeds, injury_stages, dash_tiles
from .elemental import Water, typed_sr
from .magic_equipment import armor_stats, CERAMIC
from .spellcasting import CastingResources, channel_limit, channel_cap, spell_power, mp_cost, seize_category
from .engine import CATEGORIES
from .duel_rules import shifted
from . import targeting

MAGIC_METRICS = ("spells_attempted", "spells_hit", "spell_wounds", "spell_power_delivered", "mp_spent", "medium_spent",
                 "defenses_prepared", "defenses_triggered", "defense_power_prevented", "defense_wounds_prevented",
                 "seizure_successes", "resource_exhausted_turns", "water_contacts", "fire_contacts", "water_active_turns",
                 "fire_burning_turns", "fire_engulfed_turns", "water_15_turns", "water_30_turns", "mr_erosion_turn_total",
                 "fire_status_activations", "water_status_activations", "equipment_switches", "channel_used", "channel_reserved")


class MagicFighter(Fighter):
    def __post_init__(self):
        Fighter.__post_init__(self)
        self.caster = self.spec.get("caster")
        self.resources = CastingResources(self.caster) if self.caster else None
        self.water = Water()
        self.conditions = {"fire": self.fire, "water": self.water}
        self.policy = None
        self.prepared = None
        self.defense_prepared_this_turn = False
        self.weapon_drawn = not self.caster or self.caster["strategy"] == "spellblade"
        self.implements_active = bool(self.caster)
        self.armor_condition = 0  # 0 Intact, 1 Cracked, 2 Shattered
        self.stats.update(dict.fromkeys(MAGIC_METRICS, 0))
        self.status_observed = {"fire": False, "water": False}

    def set_policy(self, policy):
        self.policy = policy

    @property
    def element(self):
        return "fire" if self.caster["discipline"] == "pyromancy" else "water"

    @property
    def weapon_ready(self):
        return self.weapon_drawn

    def requirements(self, attributes):
        items = [weapon_requirements(w, attributes) for w in (self.spec["weapon"], self.spec["offhand"]) if w and self.weapon_drawn]
        shield = shield_stats(self.spec["shield"], self.spec["armor"])
        if shield and self.shield_losses < 3:
            items.append(shield[1])
        if self.spec["armor"]:
            items.append((self.spec["armor"]["fixture_str_requirement"], 0))
        return items

    def armor_value(self):
        if self.armor_condition == 2:
            return 0
        return armor_stats(self.spec["armor"])[0]

    def base_mr(self):
        mr = armor_stats(self.spec["armor"])[1] if self.armor_condition < 2 else 0
        return mr + self.spec["magic_defense"]["fixture_extra_mr"]

    def effective_mr(self):
        return self.base_mr() * (1 - self.water.erosion())

    def status_resistance(self, element, uneroded=False):
        defense = self.spec["magic_defense"]
        mr = self.base_mr() if uneroded else self.effective_mr()
        return typed_sr(self.attributes()["end"], mr, defense["fixture_element_resistance"][element], self.policy["typed_sr"])

    def receive_physical(self, stages):
        actual = self.receive(stages)
        if self.spec["armor"] and self.spec["armor"]["material"] in CERAMIC:
            # Solid advances once; Devastating or Overwhelming shatters. Based
            # on resolved physical severity, not truncated remaining Hero stages.
            self.armor_condition = min(2, self.armor_condition + (2 if stages >= 2 else int(stages == 1)))
        return actual

    def incoming_route(self, roll, baseline, shield_shift, parry_shift):
        # November 15 Candidate A supersedes the older automatic physical Guard
        # rule for the approved pilot. Magical interception is separate below.
        return Fighter.incoming_route(self, roll, baseline, shield_shift, parry_shift)

    def start(self):
        Fighter.start(self)
        self.prepared = None  # expires at the BEGINNING of next own turn
        self.defense_prepared_this_turn = False
        if self.resources:
            self.resources.start()

    def elemental_contact(self, element):
        condition = self.conditions[element]
        active = condition.remaining > 0
        if active and not self.status_observed[element]:
            self.stats[element + "_status_activations"] += 1
        self.status_observed[element] = active

    def before_status_tick(self):
        # Observe each actual Fire tick, including its last active turn, before
        # shared expiration can clear the pool.
        severity = self.fire.severity(self.status_resistance("fire"))
        self.stats["fire_burning_turns"] += int(severity in ("burning", "engulfed"))
        self.stats["fire_engulfed_turns"] += int(severity == "engulfed")

    def end(self):
        erosion = self.water.erosion()
        self.stats["water_active_turns"] += int(self.water.remaining > 0)
        self.stats["water_15_turns"] += int(erosion == .15)
        self.stats["water_30_turns"] += int(erosion == .30)
        self.stats["mr_erosion_turn_total"] += self.base_mr() * erosion
        self.water.tick()
        for element, condition in self.conditions.items():
            if not condition.remaining:
                self.status_observed[element] = False
        Fighter.end(self)

    def extra_result(self):
        leywell = sum(e.remaining_mp for es in self.effects for e in es)
        return {"remaining_mp": leywell + (self.resources.mp if self.resources else 0),
                "personal_mp": self.resources.mp if self.resources else 0, "remaining_leywell_mp": leywell,
                "remaining_medium_units": self.resources.available_medium() if self.resources else 0,
                "mp_consumed": self.resources.spent_mp if self.resources else 0,
                "medium_consumed": self.resources.spent_medium if self.resources else 0,
                "conditions": {key: {"magnitude": c.magnitude, "remaining": c.remaining, "peak": c.peak,
                                      "source_contributions": dict(c.sources)} for key, c in self.conditions.items()},
                "base_mr": self.base_mr(), "effective_mr": self.effective_mr(), "water_erosion": self.water.erosion(),
                "water_threshold_sr": self.water.threshold_sr,
                "armor_condition": ("intact", "cracked", "shattered")[self.armor_condition],
                "channel_used": self.resources.channel_used if self.resources else 0,
                "channel_reserved": self.resources.channel_reserved if self.resources else 0,
                "weapon_drawn": self.weapon_drawn}

    def mitigate(self, power, attacker, element, rng, round_number, log):
        prepared, self.prepared = self.prepared, None
        if not prepared:
            return power
        # The trigger is the next ATTEMPT by this sole enemy. This function is
        # intentionally not given the attack roll or its outcome.
        if prepared["response"] == "seize_compatible" and element != self.element:
            return power  # narrow incompatible trigger does not get a free ward
        index = prepared["implement"]
        if not self.resources.pay(index, self.policy["mana_rounding"]):
            return power
        self.resources.channel_reserved -= 1
        self.resources.channel_used += 1
        self.stats["channel_used"] += 1
        self.stats["mp_spent"] = self.resources.spent_mp
        self.stats["medium_spent"] = self.resources.spent_medium
        self.stats["defenses_triggered"] += 1
        if prepared["response"] == "seize_compatible":
            cat = seize_category(prepared["power"], power)
            roll = rng.d20(round_number, self.index, 12)
            success = succeeds(roll, cat)
            self.stats["seizure_successes"] += int(success)
            remaining = 0 if success else power
            log({"round": round_number, "actor": self.index, "event": "seizure", "roll": roll, "category": cat,
                 "success": success, "response_policy": "prepared_deny_only_test"})
        else:
            remaining = max(0, power - prepared["power"])
        prevented = power - remaining
        self.stats["defense_power_prevented"] += prevented
        defense = self.attributes()["end"] ** 2 + (self.effective_mr() ** 2 if element else self.armor_value() ** 2)
        # Counterfactual raw body-stage diagnostic, before shields/penetration;
        # not presented as actual additional wounds or exact wound avoidance.
        self.stats["defense_wounds_prevented"] += injury_stages(power, defense) - injury_stages(remaining, defense)
        log({"round": round_number, "actor": self.index, "event": "defense", "power_prevented": prevented,
             "remaining_power": remaining, "mp": self.resources.mp, "medium": self.resources.available_medium()})
        return remaining


def spell_reach(actor):
    requested = actor.caster["spell_reach_tiles"]
    if actor.caster["discipline"] == "wakecraft":
        # An approved meter range is not rounded UP into free grid reach.
        canonical_tiles = floor((2 + max(1, actor.attributes()["int"] - 10)) / 1.524)
        return min(requested, canonical_tiles)
    return requested


def choose_implement(actor, purpose):
    if not actor.implements_active:
        return None
    candidates = list(range(len(actor.caster["implements"]))) + [None]
    affordable = [i for i in candidates if actor.resources.can_pay(i, actor.policy["mana_rounding"])]
    if not affordable:
        return None
    # Deterministic available information only; tie picks first carried item.
    def score(index):
        item = actor.resources.selected(index)
        power = spell_power(actor.attributes(), item, actor.policy, purpose)
        return power / mp_cost(item, actor.policy["mana_rounding"]) if actor.caster["strategy"] == "conserving" else power
    return max(affordable, key=score)


def can_cast(actor, index, actions, mixed=False):
    r = actor.resources
    if not actor.implements_active or actions < 1 or not r.can_pay(index, actor.policy["mana_rounding"]):
        return False
    full = channel_limit(actor.attributes()["int"])
    return (channel_cap(full, actions, mixed) >= 1 and
            r.channel_used + r.channel_reserved + 1 <= channel_cap(full, 2, mixed))


def prepare_defense(actor, enemy, actions, mixed, log, round_number):
    response = actor.caster["defensive_response"]
    if response == "none" or actor.defense_prepared_this_turn or actions < 1:
        return 0
    if response == "seize_compatible" and (not enemy.caster or enemy.element != actor.element):
        return 0
    index = choose_implement(actor, "defense")
    if not can_cast(actor, index, 1, mixed):
        return 0
    # Resources are not spent until response, but reserved stock cannot be
    # promised twice or spent by offense before the reaction can happen.
    item = actor.resources.selected(index)
    actor.prepared = {"response": response, "implement": index,
                      "power": spell_power(actor.attributes(), item, actor.policy, "defense"),
                      "mp_reserved": mp_cost(item, actor.policy["mana_rounding"])}
    actor.defense_prepared_this_turn = True
    actor.resources.channel_reserved = 1
    actor.stats["channel_reserved"] += 1
    actor.stats["defenses_prepared"] += 1
    log({"round": round_number, "actor": actor.index, "event": "prepare_magic", "response": response,
         "trigger": "next_attack_by_this_enemy", "implement": index, "channel_reserved": 1})
    return 1


def cast(actor, enemy, actions, mixed, rng, round_number, log):
    if actor.offensive_used or distance(actor, enemy) > spell_reach(actor):
        return 0
    index = choose_implement(actor, "offense")
    cost_actions = 1 if can_cast(actor, index, 1, mixed) else 2
    if actions < cost_actions or not can_cast(actor, index, cost_actions, mixed):
        return 0
    r, policy = actor.resources, actor.policy
    item = r.selected(index)
    actual_mp = mp_cost(item, policy["mana_rounding"])
    if actor.prepared and (r.mp + 1e-9 < actual_mp + actor.prepared["mp_reserved"] or r.available_medium() < 2):
        return 0
    actor.offensive_used = True
    assert r.pay(index, policy["mana_rounding"])
    r.channel_used += 1  # nominal throughput is ONE regardless of efficiency
    actor.stats["channel_used"] += 1
    actor.stats["spells_attempted"] += 1
    actor.stats["mp_spent"], actor.stats["medium_spent"] = r.spent_mp, r.spent_medium
    power = spell_power(actor.attributes(), item, policy)
    original_power = power
    if not targeting.enabled(actor):
        power = enemy.mitigate(power, actor, actor.element, rng, round_number, log)
    if policy["spell_accuracy"] == "fixed_category_test":
        cat = CATEGORIES.index(policy["base_accuracy"])
    else:
        cat = category(enemy.speeds()[1], actor.speeds()[1])
    selection, available = None, False
    if targeting.enabled(actor):
        selection, _, available = targeting.select(actor,enemy,cat,original_power,delivery=actor.element,
            element=actor.element,status_factor=policy["elemental_coefficient"],
            direct=policy["direct_damage"]!="status_only_test")
        cat = shifted(cat,targeting.SHIFTS[selection["kind"]])
        power = enemy.mitigate(power,actor,actor.element,rng,round_number,log)
    # No physical Parry or ordinary shield category is silently copied to spells.
    roll = rng.d20(round_number, actor.index, 10)
    hit = succeeds(roll, cat)
    shield_absorbed = 0
    shield = enemy.spec["shield"]
    if hit and power > 0 and shield and shield["material"] in CERAMIC and enemy.shield_ready(pressure(enemy, actor)):
        rating_squared = shield_stats(shield, enemy.spec["armor"])[0]
        multiplier = 3 if shield["material"] == "nullporcelain" else 1.75
        shield_absorbed = min(power, rating_squared * multiplier ** 2)
        power -= shield_absorbed
        enemy.stats["defense_power_prevented"] += shield_absorbed
        enemy.stats["shield_contacts"] += 1
    wounds, magnitude = 0, 0
    naked_defense = enemy.attributes()["end"]**2
    remaining_before = enemy.limit-enemy.wounds
    if hit and power > 0:
        actor.stats["spells_hit"] += 1
        actor.stats["spell_power_delivered"] += power
        if policy["direct_damage"] == "end_squared_plus_mr_squared_test":
            defense = enemy.attributes()["end"] ** 2 + (targeting.local_mr(enemy,selection) if selection else enemy.effective_mr()) ** 2
            wounds = enemy.receive(injury_stages(power, defense))
            actor.stats["wounds"] += wounds
            actor.stats["spell_wounds"] += wounds
        magnitude = power * policy["elemental_coefficient"]
        if actor.element == "water":
            enemy.water.apply(magnitude, f"combatant_{actor.index}:spell", enemy.status_resistance("water", uneroded=True))
            actor.stats["water_contacts"] += 1
        else:
            prior = enemy.fire.pressure(enemy.status_resistance("fire"))
            enemy.fire.apply(magnitude, f"combatant_{actor.index}:spell")
            actor.stats["pressure_generated"] += int(not prior and bool(enemy.fire.pressure(enemy.status_resistance("fire"))))
            actor.stats["fire_contacts"] += 1
        enemy.elemental_contact(actor.element)
        actor.stats["elemental_contacts"] += 1
    if selection:
        targeting.record(actor,enemy,selection,selection,available,"body" if hit else "miss",wounds,power,
            naked_defense=naked_defense,remaining_before=remaining_before,direct=policy["direct_damage"]!="status_only_test")
        log({"event":"targeting","round":round_number,"actor":actor.index,"delivery":actor.element,
             "selected":selection["id"],"kind":selection["kind"],"local_mr":targeting.local_mr(enemy,selection),
             "category_shift":targeting.SHIFTS[selection["kind"]],"status_mr":actor.targeting_policy["status_mr"]})
    log({"round": round_number, "actor": actor.index, "event": "cast", "element": actor.element,
         "nominal_mp": 1, "actual_mp": actual_mp, "action_cost": cost_actions, "mixed_turn": mixed,
         "implement": index, "raw_power": original_power, "delivered_power": power if hit else 0,
         "roll": roll, "category": cat, "hit": hit, "shield_absorbed": shield_absorbed,
         "magnitude_added": magnitude, "wounds": wounds, "mp_remaining": r.mp,
         "channel_used": r.channel_used, "channel_reserved": r.channel_reserved,
         "medium_remaining": r.available_medium()})
    return cost_actions


def take_turn(actor, enemy, m, rng, round_number, log):
    if not actor.caster:
        physical_turn(actor, enemy, m, rng, round_number, log)
        return
    actor.start()
    actions, mixed = 2, False
    style, c = actor.caster["strategy"], actor.caster
    index = choose_implement(actor, "offense")
    available = can_cast(actor, index, 2)
    conserving = style == "conserving" and actor.resources.mp <= c["mp_reserve"]
    physical = conserving or not available
    if style == "spellblade" and actor.weapon_ready:
        physical_power = weapon_power(actor.spec["weapon"], actor.attributes())
        magic_power = spell_power(actor.attributes(), actor.resources.selected(index), actor.policy)
        # Compare known defenses, not next roll; either path still uses one offense.
        pd = enemy.attributes()["end"] ** 2 + enemy.armor_value() ** 2
        md = enemy.attributes()["end"] ** 2 + enemy.effective_mr() ** 2
        physical = physical or physical_power/pd > magic_power/md
    if physical:
        actor.stats["resource_exhausted_turns"] += int(not available)
        if c["fallback"] == "wait" and style != "spellblade":
            actions -= prepare_defense(actor, enemy, actions, False, log, round_number)
        else:
            if not actor.weapon_ready:
                actor.weapon_drawn, actor.implements_active = True, False
                actions -= 1
                actor.stats["equipment_switches"] += 1
                log({"round": round_number, "actor": actor.index, "event": "stow_implements_draw_weapon", "action_cost": 1})
            if style == "spellblade" and actor.implements_active:
                actions -= prepare_defense(actor, enemy, actions, True, log, round_number)
            physical_turn(actor, enemy, m, rng, round_number, log, begin=False, finish=False, action_budget=actions)
            actions = actor.actions_remaining
    else:
        reach = spell_reach(actor)
        desired = reach if style in ("mobile", "anti_warrior") else min(distance(actor, enemy), reach)
        if distance(actor, enemy) != desired:
            allowance, cost = actor.spec["movement_tiles"], m["assumptions"]["movement_action_cost"]
            gap = abs(distance(actor, enemy)-desired)
            if gap > allowance:
                # Half Dash costs a physical action; one shared movement allowance.
                allowance, cost, actor.dash = dash_tiles(allowance), 1, 1.25
                actor.stats["half_dash"] += 1
            if cost <= actions:
                old = actor.x
                move(actor, enemy, desired, allowance, m["assumptions"], rng, round_number, 11)
                actor.dash_moved = actor.dash > 1 and actor.x != old
                actions -= cost
                mixed = cost > 0
                log({"round": round_number, "actor": actor.index, "event": "move", "from": old, "to": actor.x, "cost": cost})
        defensive = style in ("defensive", "counter_caster") or style == "anti_warrior" and distance(actor, enemy) <= 2
        # A Fire specialist may conserve a needless extra application while an
        # already-Engulfed foe burns; Water specialists still need direct output.
        status_wait = style == "status" and actor.element == "fire" and enemy.fire.severity(enemy.status_resistance("fire")) == "engulfed"
        if defensive or status_wait:
            actions -= prepare_defense(actor, enemy, actions, mixed, log, round_number)
        if not status_wait:
            actions -= cast(actor, enemy, actions, mixed, rng, round_number, log)
    actor.actions_remaining = actions
    finish_turn(actor, enemy, round_number, log)


def encounter(m, rng, trial, trace=False, pulse=lambda: True):
    return physical_encounter(m, rng, trial, trace, pulse, fighter_class=MagicFighter, turn_function=take_turn)
