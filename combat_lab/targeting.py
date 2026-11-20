"""Pure public-state targeting. No random draws, resource spending or canon changes.

Ongoing elemental pools retain their original whole-body SR. Localized MR is a
direct-impact experiment only; the explicit status_mr policy makes this limit
inspectable instead of inventing a new multi-location status formula.
"""
from .duel_rules import injury_stages, shifted, route, shield_contact, PENETRATION

ORDINARY = {"id": "ordinary", "kind": "ordinary"}
SHIFTS = {"ordinary": 0, "exposed": 1, "armor_gap": 2, "head_gap": 2}


def enabled(actor):
    return actor.targeting_policy is not None


def locations(actor, enemy, delivery):
    if delivery != "physical" and actor.spec["targeting"]["spell_delivery"] != "focused":
        return []
    separation = abs(actor.x - enemy.x)
    return [p for p in enemy.spec["targeting"]["locations"] if p["visible"] and p["accessible"]
            and p["min_distance"] <= separation <= p["max_distance"] and delivery in p["trajectories"]]


def local_ar(enemy, target):
    covered = enemy.armor_value()
    return covered if not target or target["kind"] == "ordinary" else min(covered, target["fixture_ar"])


def local_mr(enemy, target):
    mr = enemy.effective_mr()
    if not target or target["kind"] == "ordinary" or enemy.targeting_policy["mr"] == "whole_body_test":
        return mr
    base = enemy.base_mr()
    independent = enemy.spec["magic_defense"]["fixture_extra_mr"]
    armor = max(0, base - independent)
    # Preserve the engine's ordinary Water erosion, including its existing
    # treatment of independent MR. Targeting itself never deletes innate MR.
    return (independent + min(armor, target["fixture_armor_mr"])) * (mr/base if base else 1)


def head_multiplier(target, weapon):
    return 1.25 if weapon and target["kind"] == "head_gap" else 1


def defense(enemy, target, form=None):
    protection = local_ar(enemy, target)*(1-PENETRATION[form]) if form else local_mr(enemy, target)
    return enemy.attributes()["end"]**2 + protection**2


def preview(actor, enemy, target, baseline, power, *, form=None, weapon=False,
            shield_shift=0, parry_shift=0, element=None, status_factor=0, direct=True,
            mr_bypass=0, flame_forecast=False):
    """Exact 20-face expected current injury, then bounded status utility.

    This is a greedy diagnostic policy, not an optimal-combat solver. All
    effective sheets/defenses are declared public by the experiment fixture.
    """
    cat = shifted(baseline, SHIFTS[target["kind"]])
    score = 0
    flame_body_score = None
    for roll in range(1, 21):
        outcome = route(roll, cat, shield_shift, parry_shift)
        if outcome not in ("body", "shield"):
            continue
        if flame_forecast and outcome == "body" and flame_body_score is not None:
            score += flame_body_score
            continue
        actual = target if outcome == "body" else ORDINARY
        incoming = power * head_multiplier(actual, weapon)
        ward = getattr(enemy, "prepared", None)
        ward_power = ward["power"] if ward and ward["response"] == "ward" else 0
        delivery_chance = 1
        if ward and ward["response"] == "seize_compatible" and element == getattr(enemy, "element", None):
            from .spellcasting import seize_category
            delivery_chance -= sum(route(r,seize_category(ward["power"],incoming))=="body" for r in range(1,21))/20
        def residual(value):
            p = max(0,value-ward_power)
            if enemy.spec["shield"]:
                from .duel_equipment import shield_stats
                from .duel_engine import pressure
                s=enemy.spec["shield"]
                if outcome=="shield":
                    p=shield_contact(p,shield_stats(s,enemy.spec["armor"])[0],enemy.shield_losses,
                        s["material"] in ("glassweave","nullporcelain"))[1]
                elif form is None and s["material"] in ("glassweave","nullporcelain") and enemy.shield_ready(pressure(enemy,actor)):
                    factor=3 if s["material"]=="nullporcelain" else 1.75
                    p=max(0,p-shield_stats(s,enemy.spec["armor"])[0]*factor**2)
            return p
        p=residual(incoming)
        d = defense(enemy, actual, form)
        if mr_bypass:
            from .pyromancy import effective_mr
            d = enemy.attributes()["end"]**2 + effective_mr(enemy,actual,mr_bypass)**2
        board = getattr(enemy, "board", None)
        frozen=board and (board.severity("ice")=="frozen" or board.severity("ice")=="entombed" and enemy.epolicy["shatter_entombed"]=="include_entombed_test")
        if form and frozen and injury_stages(p,d):
            p=residual(incoming*2)
        injuries = min(enemy.limit-enemy.wounds, injury_stages(p,d)) if direct else 0
        utility = 0
        if flame_forecast:
            from .pyromancy import burning_utility
            utility = burning_utility(enemy, p*status_factor, injuries)
        elif status_factor and element:
            # Existing SR and existing magnitude/Power conversion, no new
            # delivery normalization or covert spell-Power increase.
            sr = max(1,enemy.status_resistance(element))
            current = board.effective(element)/sr if board else 0
            utility = (min(4,current+p*status_factor/sr)-min(4,current))/4
        contribution = delivery_chance*(injuries + (utility if flame_forecast else .1*utility))
        score += contribution
        if flame_forecast and outcome == "body":
            flame_body_score = contribution
    return score/20


def select(actor, enemy, baseline, power, *, delivery, **kwargs):
    available = locations(actor, enemy, delivery)
    candidates = [ORDINARY]
    if actor.spec["targeting"]["strategy"] == "precision":
        candidates += available
    scored = [(preview(actor,enemy,t,baseline,power,**kwargs),t) for t in candidates]
    value, target = max(scored, key=lambda pair:pair[0])  # ordinary wins exact ties
    return target, value, bool(available)


def count(actor, name, value=1):
    key = "targeting_" + name
    actor.stats[key] = actor.stats.get(key,0)+value


def record(actor, enemy, selected, actual, available, outcome, wounds, power, form=None, maneuver=None, naked_defense=None, remaining_before=None, direct=True):
    kind = selected["kind"]
    count(actor, kind+"_attempts")
    count(actor, kind+("_hits" if outcome == "body" and power > 0 else "_misses_or_interceptions"))
    count(actor, actual["kind"]+"_wounds", wounds)
    if not available:
        count(actor,"no_legal_opening_attempts")
    if maneuver == "power" and kind != "ordinary":
        count(actor,"power_precision_combinations")
    if outcome == "body" and power > 0 and direct:
        before = remaining_before if remaining_before is not None else max(0,enemy.limit-enemy.wounds+wounds)
        naked = min(before,injury_stages(power,naked_defense if naked_defense is not None else enemy.attributes()["end"]**2))
        # Descriptive conditional-on-contact counterfactual only. Not a count
        # of whole attacks, and not actual extra wounds.
        count(actor,("ar" if form else "mr")+"_prevented_stages",max(0,naked-wounds))


def receive_physical(enemy, stages, target):
    # An injury through a real opening does not strike/break the ceramic panel.
    return enemy.receive(stages) if target["kind"] != "ordinary" else enemy.receive_physical(stages)
