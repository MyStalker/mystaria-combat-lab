"""Open-arena full encounters with explicit unresolved and timeout outcomes.

Positions are integer (x, 0) grid coordinates. A collinear open duel needs no
pathfinding. Reach-control crossings remain genuine Technique events.
"""
from dataclasses import dataclass, field

from .duel_equipment import (WEAPONS, armor_rating, shield_stats, shortfall,
                             weapon_power, weapon_requirements)
from .duel_enchantments import Effect, Fire
from .duel_rules import (category, dash_tiles, injury_stages, pressure_shift,
                         route, shield_contact, shifted, succeeds, wound_factor, PENETRATION)
from .duel_strategy import choose
from . import targeting

METRICS = ("attacks", "hits", "wounds", "pressure_generated", "parry_prepared", "parry_prevented",
           "shield_contacts", "shield_losses", "elemental_contacts", "elemental_wounds", "activations",
           "move_tiles", "half_dash", "full_dash", "double_strike", "power_attack", "quick_attack")


@dataclass(slots=True)
class Fighter:
    spec: dict
    index: int
    x: int
    wounds: int = 0
    turn: int = 0
    shield_losses: int = 0
    self_pressure: int = 0
    parry: int = 0
    parry_cooldown: bool = False
    next_cooldown: bool = False
    parry_pp: int = 0
    parry_pp_until: int = 0
    dash: float = 1
    dash_moved: bool = False
    double_committed: bool = False
    actions_remaining: int = 2
    offensive_used: bool = False
    targeting_policy: dict | None = None
    impact_target: dict | None = None
    stats: dict = field(default_factory=lambda: dict.fromkeys(METRICS, 0))
    effects: list = field(default_factory=list)
    fire: Fire = field(default_factory=Fire)

    def __post_init__(self):
        self.effects = [[Effect.create(e) for e in (w or {}).get("enchantments", [])]
                        for w in (self.spec["weapon"], self.spec["offhand"])]

    @property
    def limit(self):
        return 5 if self.spec["hero"] else 3

    @property
    def alive(self):
        return self.wounds < self.limit

    def attributes(self):
        factor = wound_factor(self.wounds, self.spec["hero"])
        return {key: max(1, val * factor) for key, val in self.spec["attributes"].items()}

    def requirements(self, attributes):
        items = [weapon_requirements(w, attributes) for w in (self.spec["weapon"], self.spec["offhand"]) if w]
        shield = shield_stats(self.spec["shield"], self.spec["armor"])
        if shield and self.shield_losses < 3:
            items.append(shield[1])
        if self.spec["armor"]:
            items.append((self.spec["armor"]["fixture_str_requirement"], 0))
        return items

    def speeds(self, include_dash=True):
        a = self.attributes()
        penalty = max(0, 1 - 2 * shortfall(a, self.requirements(a)))
        mobility = (self.spec["armor"] or {}).get("fixture_speed_multiplier", 1)
        spd = max(1, a["spd"] * penalty * mobility)
        combat = max(1, (a["spd"] * penalty + a["dex"] / 4) * mobility)
        if include_dash:
            combat *= self.dash
        return spd, combat

    def shield_ready(self, points):
        s = self.spec["shield"]
        if not s or self.shield_losses == 3 or self.double_committed or points >= 3:
            return False
        return shortfall(self.attributes(), [shield_stats(s, self.spec["armor"])[1]]) <= .25

    def armor_value(self):
        return armor_rating(self.spec["armor"])

    def status_resistance(self, element):
        return self.attributes()["end"] ** 2

    @property
    def weapon_ready(self):
        return True

    def incoming_route(self, roll, baseline, shield_shift, parry_shift):
        return route(roll, baseline, shield_shift, parry_shift)

    def mitigate(self, power, attacker, element, rng, round_number, log):
        return power

    def receive_physical(self, stages):
        return self.receive(stages)

    def elemental_contact(self, element):
        pass

    def extra_result(self):
        return {}

    def before_status_tick(self):
        pass

    def extra_pressure(self):
        return 0

    def movement_allowance(self):
        return self.spec["movement_tiles"]

    def controls_movement(self):
        return True

    def completed_physical_power(self, power, hand):
        return power

    def incoming_physical_power(self, power, attacker, outcome, form, rng, round_number, log):
        return power

    def physical_elemental_contact(self, enemy, effects, outcome, round_number, log):
        return False

    def tick_statuses(self, enemy, round_number, log):
        self.before_status_tick()
        return self.receive(self.fire.tick(self.status_resistance("fire")))

    def start(self):
        self.turn += 1
        self.self_pressure = 0
        self.parry = 0  # all unused preparations expire
        self.parry_cooldown, self.next_cooldown = self.next_cooldown, False
        self.dash = 1
        self.dash_moved = False
        self.double_committed = False
        self.actions_remaining = 2
        self.offensive_used = False
        for effects in self.effects if self.weapon_ready else ():
            for e in effects:
                self.stats["activations"] += e.activate(self.turn)

    def end(self):
        if self.parry_pp_until <= self.turn:
            self.parry_pp = 0

    def receive(self, stages):
        actual = min(stages, self.limit - self.wounds)
        self.wounds += actual
        return actual


class Unresolved(Exception):
    pass


def distance(a, b):
    return abs(a.x - b.x)


def pressure(target, enemy):
    # Only explicit single-duel sources, no automatic adjacency/offhand/reach PP.
    return target.self_pressure + enemy.parry_pp + target.fire.pressure(target.status_resistance("fire")) + target.extra_pressure()


def range_penalty(profile, separation):
    if separation == 1:
        return 0
    if separation == 2 and profile.reach != "short":
        return int(profile.reach == "medium")
    return None


def control_zone(controller, mover, assumptions):
    p = WEAPONS[controller.spec["weapon"]["id"]]
    if not controller.alive or not controller.weapon_ready or not controller.controls_movement() or pressure(controller, mover) > 0:
        return 0
    legal_weapon(controller, controller.spec["weapon"], assumptions)
    return 2 if p.reach == "long" else 1


def move(actor, enemy, target_distance, allowance, assumptions, rng, round_number, event):
    travelled = 0
    for _ in range(allowance):
        old = distance(actor, enemy)
        if old == target_distance:
            break
        step = (1 if enemy.x > actor.x else -1) * (1 if old > target_distance else -1)
        new = abs(actor.x + step - enemy.x)
        if new < 1:
            break
        zone = control_zone(enemy, actor, assumptions)
        crosses = old == zone and (new > old or zone == 2 and new == 1)
        if crosses:
            if "technique_cutoffs" not in assumptions:
                raise Unresolved("movement_control_technique_mapping_missing")
            ours, theirs = actor.attributes(), enemy.attributes()
            cat = category(2 * theirs["str"] + theirs["dex"], 2 * ours["str"] + ours["dex"], assumptions["technique_cutoffs"])
            if not succeeds(rng.d20(round_number, actor.index, event), cat):
                break
        actor.x += step
        travelled += 1
    actor.stats["move_tiles"] += travelled
    return travelled


def legal_weapon(actor, item, assumptions):
    if assumptions["weapon_handling"] == "halt_on_shortfall" and shortfall(actor.attributes(), [weapon_requirements(item, actor.attributes())]) > 0:
        raise Unresolved("weapon_shortfall_usage_restrictions_missing")


def attack(actor, enemy, item, hand, maneuver, assumptions, rng, round_number, log):
    profile = WEAPONS[item["id"]]
    penalty = range_penalty(profile, distance(actor, enemy))
    if penalty is None:
        return False
    legal_weapon(actor, item, assumptions)
    actor.stats["attacks"] += 1
    points = pressure(enemy, actor)
    baseline = shifted(category(enemy.speeds()[1], actor.speeds()[1]),
                       penalty + int(maneuver == "quick") + pressure_shift(points))
    shield_shift = (2 if enemy.spec["shield"]["class"] == "heavy" else 1) if enemy.shield_ready(points) else 0
    # Trigger is first eligible incoming melee attempt, chosen before its outcome.
    parry_shift, enemy.parry = enemy.parry, 0
    selection, available = None, False
    if targeting.enabled(actor):
        baseline = category(enemy.speeds()[1],actor.speeds()[1])+penalty+int(maneuver=="quick")+pressure_shift(points)
        if getattr(enemy,"board",None) and enemy.board.trapped:
            baseline = 0
        grave = actor.wounds >= (4 if actor.spec["hero"] else 2)
        effect_bonus = max((e.power_bonus(actor.turn, actor.wounds, actor.dash_moved, grave)
                            for e in actor.effects[hand] if hand < 2), default=0)
        estimate = weapon_power(item, actor.attributes()) * {"power":1.25,"double":.60}.get(maneuver,1) * (1+effect_bonus)
        # The hypothetical Sharpness comparator is an independently calculated
        # existing physical term; do not spend or mutate effects during preview.
        estimate *= 1+.05*getattr(actor,"ep",{}).get("sharpness_slots",0)
        selection, _, available = targeting.select(actor,enemy,baseline,estimate,delivery="physical",
            form=profile.form,weapon=True,shield_shift=shield_shift,parry_shift=parry_shift)
        baseline = shifted(baseline,targeting.SHIFTS[selection["kind"]])
    roll = rng.d20(round_number, actor.index, 1, hand)
    outcome = enemy.incoming_route(roll, baseline, shield_shift, parry_shift)
    actual_target = selection if outcome == "body" else targeting.ORDINARY
    enemy.impact_target = actual_target if selection else None
    multiplier = {"power": 1.25, "double": .60}.get(maneuver, 1)
    effects = actor.effects[hand] if hand < 2 else []
    grave = actor.wounds >= (4 if actor.spec["hero"] else 2)
    bonuses = [e.power_bonus(actor.turn, actor.wounds, actor.dash_moved, grave) for e in effects]
    bonus = max(bonuses, default=0)
    power = weapon_power(item, actor.attributes()) * multiplier * (1 + bonus)
    power = actor.completed_physical_power(power, hand)
    if selection:
        power *= targeting.head_multiplier(actual_target,True)
    power = enemy.incoming_physical_power(power, actor, outcome, profile.form, rng, round_number, log)
    power = enemy.mitigate(power, actor, None, rng, round_number, log)
    if power <= 0:
        outcome = "magic_defense"
    if outcome == "parry":
        enemy.stats["parry_prevented"] += 1
        enemy.stats["pressure_generated"] += max(0, parry_shift - enemy.parry_pp)
        enemy.parry_pp = max(enemy.parry_pp, parry_shift)
        enemy.parry_pp_until = enemy.turn + 1
        enemy.next_cooldown = parry_shift == 1
    body_power, shield_taken = power, 0
    if outcome == "shield":
        enemy.stats["shield_contacts"] += 1
        defense = shield_stats(enemy.spec["shield"], enemy.spec["armor"])[0]
        ceramic = enemy.spec["shield"]["material"] in ("glassweave", "nullporcelain")
        enemy.shield_losses, body_power, shield_taken = shield_contact(power, defense, enemy.shield_losses, ceramic)
        enemy.stats["shield_losses"] += shield_taken
    wounds = 0
    naked_defense = enemy.attributes()["end"]**2
    remaining_before = enemy.limit-enemy.wounds
    contact = (outcome == "body" or outcome == "shield") and body_power > 0
    if contact:
        actor.stats["hits"] += 1
        if assumptions["form_injury"] == "unresolved":
            raise Unresolved("final_damage_form_injury_adjustment_missing")
        ar = (targeting.local_ar(enemy,actual_target) if selection else enemy.armor_value()) * (1 - PENETRATION[profile.form])
        defense = enemy.attributes()["end"] ** 2 + ar ** 2
        stages = injury_stages(body_power, defense)
        wounds = targeting.receive_physical(enemy,stages,actual_target) if selection else enemy.receive_physical(stages)
        actor.stats["wounds"] += wounds
        for e in (() if actor.physical_elemental_contact(enemy, effects, outcome, round_number, log) else effects):
            fire = e.fire_power(actor.turn)
            if fire:
                # Shield-overflow heat transmission is unresolved: do not infer it.
                if outcome != "body":
                    raise Unresolved("elemental_shield_breakthrough_pathway_missing")
                prior_pressure = enemy.fire.pressure(enemy.status_resistance("fire"))
                enemy.fire.apply(fire, source=f"combatant_{actor.index}:weapon")
                enemy.elemental_contact("fire")
                if not prior_pressure and enemy.fire.pressure(enemy.status_resistance("fire")):
                    actor.stats["pressure_generated"] += 1
                actor.stats["elemental_contacts"] += 1
    if selection:
        targeting.record(actor,enemy,selection,actual_target,available,outcome,wounds,body_power,profile.form,maneuver,naked_defense,remaining_before)
        log({"round":round_number,"actor":actor.index,"event":"targeting","delivery":"physical",
             "selected":selection["id"],"kind":selection["kind"],"resolved":actual_target["kind"],
             "category_shift":targeting.SHIFTS[selection["kind"]],"local_ar":targeting.local_ar(enemy,actual_target)})
    enemy.impact_target = None
    log({"round": round_number, "actor": actor.index, "event": "attack", "maneuver": maneuver,
         "hand": hand, "roll": roll, "baseline": baseline, "shield_shift": shield_shift,
         "parry_shift": parry_shift, "route": outcome, "power": power, "body_power": body_power,
         "injury_stages": wounds, "target_stage": enemy.wounds, "shield_losses": shield_taken})
    return contact


def take_turn(actor, enemy, m, rng, round_number, log, *, begin=True, finish=True,
              action_budget=2, movement_available=True):
    assumptions = m["assumptions"]
    if begin:
        actor.start()
    actions = action_budget
    profile = WEAPONS[actor.spec["weapon"]["id"]]
    desired = 2 if actor.spec["strategy"] == "reach" and profile.reach == "long" else 1
    if movement_available and (range_penalty(profile, distance(actor, enemy)) is None or distance(actor, enemy) > desired or (actor.spec["strategy"] == "reach" and distance(actor, enemy) < desired)):
        cost, allowance = assumptions["movement_action_cost"], actor.movement_allowance()
        gap = distance(actor, enemy) - desired
        if gap > allowance:
            if gap <= dash_tiles(allowance):
                cost, allowance, actor.dash = 1, dash_tiles(allowance), 1.25
                actor.stats["half_dash"] += 1
            else:
                cost, allowance, actor.dash = 2, dash_tiles(allowance, True), 1.5
                actor.stats["full_dash"] += 1
        if cost <= actions:
            before = actor.x
            move(actor, enemy, desired, allowance, assumptions, rng, round_number, 2)
            if actor.dash > 1:
                actor.dash_moved = actor.x != before
            actions -= cost
            log({"round": round_number, "actor": actor.index, "event": "move", "from": before,
                 "to": actor.x, "cost": cost})
    can_dual = bool(actor.spec["offhand"] and range_penalty(WEAPONS[actor.spec["offhand"]["id"]], distance(actor, enemy)) is not None)
    can_dual = can_dual or bool(actor.spec["shield"] and actor.spec["shield"]["class"] != "heavy" and
                                actor.shield_ready(pressure(actor, enemy)) and distance(actor, enemy) == 1)
    defense = enemy.attributes()["end"] ** 2 + (enemy.armor_value() * (1 - PENETRATION[profile.form])) ** 2
    own_power = weapon_power(actor.spec["weapon"], actor.attributes())
    plan = choose(actor.spec["strategy"], actions, distance(actor, enemy), can_dual,
                  not actor.parry_cooldown, own_power > .75 * defense, own_power * 1.25 > .75 * defense)
    if (targeting.enabled(actor) and actor.spec["targeting"]["strategy"] == "precision"
            and plan.attack in ("full","power") and range_penalty(profile,distance(actor,enemy)) is not None):
        from .duel_strategy import Plan
        baseline = category(enemy.speeds()[1],actor.speeds()[1])+range_penalty(profile,distance(actor,enemy))+pressure_shift(pressure(enemy,actor))
        shield_shift = (2 if enemy.spec["shield"]["class"] == "heavy" else 1) if enemy.shield_ready(pressure(enemy,actor)) else 0
        options = dict(delivery="physical",form=profile.form,weapon=True,shield_shift=shield_shift,parry_shift=enemy.parry)
        full = targeting.select(actor,enemy,baseline,own_power,**options)[1]
        powered = targeting.select(actor,enemy,baseline,own_power*1.25,**options)[1]
        # An equal-yield blow avoids Power Attack's needless self-Pressure.
        plan = Plan("power" if powered > full+1e-12 else "full")
    if plan.defense.endswith("parry"):
        actor.parry = 2 if plan.defense == "full_parry" else 1
        if actor.parry <= actions and not actor.parry_cooldown:
            actions -= actor.parry
            actor.stats["parry_prepared"] += 1
        else:
            actor.parry = 0
    if plan.defense == "half_dash" and actions >= 2 and movement_available:
        # A mobile fighter spends Half Dash to retreat, then can only Quick Attack
        # if its final actual reach still permits it. No free attack before retreat.
        actor.dash = 1.25
        actor.stats["half_dash"] += 1
        target = 2 if profile.reach != "short" else 1
        before = actor.x
        move(actor, enemy, target, dash_tiles(actor.movement_allowance()), assumptions, rng, round_number, 3)
        actor.dash_moved = actor.x != before
        actions -= 1
    cost = 1 if plan.attack == "quick" else 2
    if plan.attack != "none" and actions >= cost and range_penalty(profile, distance(actor, enemy)) is not None:
        assert not actor.offensive_used
        actor.offensive_used = True
        actions -= cost
        if plan.attack in ("power", "double"):
            actor.self_pressure = 1
            actor.stats["pressure_generated"] += 1
        if plan.attack == "double":
            actor.double_committed = True
            actor.stats["double_strike"] += 1
        elif plan.attack == "power":
            actor.stats["power_attack"] += 1
        elif plan.attack == "quick":
            actor.stats["quick_attack"] += 1
        first = attack(actor, enemy, actor.spec["weapon"], 0, plan.attack, assumptions, rng, round_number, log)
        second = False
        if plan.attack == "double" and enemy.alive:
            offhand = actor.spec["offhand"] or {"id": "shield_bash", "quality": actor.spec["shield"]["quality"],
                                                       "material": "boughsteel", "enchantments": []}
            # Special-material bash Power is unresolved, rather than reusing shield Rating.
            if not actor.spec["offhand"] and actor.spec["shield"]["material"] != "boughsteel":
                raise Unresolved("special_material_shield_bash_power_missing")
            second = attack(actor, enemy, offhand, 1, plan.attack, assumptions, rng, round_number, log)
        if first and second:
            # Both contacts resolved before arming; one enchanted hand per exchange.
            for effects in actor.effects:
                eligible = next((e for e in effects if e.spec["id"] == "mantis_blade" and e.active(actor.turn)), None)
                if eligible:
                    eligible.mantis_until = actor.turn + 1
                    break
    actor.actions_remaining = actions
    if finish:
        finish_turn(actor, enemy, round_number, log)


def finish_turn(actor, enemy, round_number, log):
    if actor.alive and enemy.alive:
        fire_wounds = actor.tick_statuses(enemy, round_number, log)
        enemy.stats["elemental_wounds"] += fire_wounds
        enemy.stats["wounds"] += fire_wounds
    log({"round": round_number, "actor": actor.index, "event": "turn_end",
         "actions_remaining": actor.actions_remaining, "offensive_used": actor.offensive_used,
         "injury_stage": actor.wounds, "fire_magnitude": actor.fire.magnitude})
    actor.end()


def encounter(m, rng, trial, trace=False, pulse=lambda: True, *, fighter_class=Fighter, turn_function=take_turn):
    swap = m["swap_sides"] and trial % 2 == 1
    combatants = [fighter_class(c, i, (m["starting_distance"] if (i == 0) == swap else 0)) for i, c in enumerate(m["combatants"])]
    for c in combatants:
        c.targeting_policy = m.get("targeting")
        if hasattr(c, "set_policy"):
            c.set_policy(m["magic"])
    a, b = combatants
    events, truncated = [], False

    def log(event):
        nonlocal truncated
        if trace:
            if len(events) < 256:
                events.append(event)
            else:
                truncated = True

    # Remaining ties are a declared DM coin decision, fixed for this encounter.
    tie_first = (rng.d20(0, 0, 0) % 2) ^ int(swap)

    def ordering():
        return sorted(combatants, key=lambda c: (c.speeds(include_dash=False)[1], c.spec["hero"],
                                                 c.spec["player_character"] if c.spec["hero"] else False,
                                                 c.index == tie_first), reverse=True)

    order = ordering()
    first = order[0].index
    reason, winner, rounds = "round_limit", None, 0
    try:
        for rounds in range(1, m["max_rounds"] + 1):
            if not pulse():
                return None
            if m["assumptions"]["initiative_refresh"] == "round_start":
                order = ordering()
            for actor in order:
                if not a.alive or not b.alive:
                    break
                enemy = combatants[1 - actor.index]
                turn_function(actor, enemy, m, rng, rounds, log)
                if not a.alive or not b.alive:
                    reason = "incapacitation"
                    winner = (0 if a.alive else 1) if a.alive != b.alive else None
                    break
            if reason == "incapacitation":
                break
    except Unresolved as error:
        reason = str(error)
    outcome = ("victory" if winner is not None else "draw") if reason == "incapacitation" else ("timeout" if reason == "round_limit" else "unresolved")
    result = {"winner": winner, "outcome": outcome, "reason": reason, "rounds": rounds, "first_actor": first,
              "sides_swapped": bool(swap), "combatants": [
                  {"metrics": c.stats, "injury_stage": c.wounds, "remaining_stages": c.limit - c.wounds,
                   "shield_losses": c.shield_losses, "remaining_mp": sum(e.remaining_mp for es in c.effects for e in es),
                   "fire_magnitude": c.fire.magnitude, "status_resistance": c.status_resistance("fire"),
                   "effective_attributes": c.attributes(), "actions_remaining": c.actions_remaining,
                   "position": [c.x, 0], **c.extra_result()} for c in combatants]}
    if trace:
        result.update(trace=events, trace_truncated=truncated)
    return result
