"""Approved physical pilot primitives. No additive Weapon Rating replacement."""
from math import ceil

RULESET = "physical-pilot-2026-11-19/duel-2-combat-speed-initiative"
CUTOFFS = (0.20, 0.80, 1.25, 2.50, 5.00)
MIN_ROLL = (1, 4, 8, 12, 17, 21)
PENETRATION = {"slashing": 0.0, "blunt": 0.25, "piercing": 0.50}


def category(defense_speed, attack_speed, cutoffs=CUTOFFS):
    ratio = defense_speed / attack_speed
    return sum(ratio >= edge for edge in cutoffs)


def shifted(category_index, shift):
    return min(5, max(0, category_index + shift))


def succeeds(roll, category_index):
    return roll >= MIN_ROLL[category_index]


def injury_stages(power, defense):
    # Strict lower thresholds; equality remains in the less severe band.
    return sum(power > defense * edge for edge in (0.75, 1.75, 3.0))


def wound_factor(stage, hero):
    if stage == 0:
        return 1.0
    return 0.95 if (stage <= 3 if hero else stage == 1) else (0.90 if stage < (5 if hero else 3) else 0.85)


def pressure_shift(points):
    return 0 if points <= 0 else (-1 if points < 3 else -2)


def dash_tiles(ordinary, full=False):
    return ceil(ordinary * (2 if full else 1.5))


def shield_contact(power, defense, losses, ceramic=False):
    """Return new losses, residual torso Power, and losses actually inflicted."""
    if ceramic:
        broken = power >= defense
        return (3, max(0.0, power - 3 * defense), 3 - losses) if broken else (losses, 0.0, 0)
    taken = min(3 - losses, sum(power >= defense * n for n in (1, 2, 3)))
    return losses + taken, (max(0.0, power - (3 - losses) * defense) if losses + taken == 3 else 0.0), taken


def route(roll, baseline, shield_shift=0, parry_shift=0):
    """One d20: natural miss, shield first, then one prepared Parry, then body."""
    if not succeeds(roll, baseline):
        return "miss"
    shielded = shifted(baseline, shield_shift)
    if not succeeds(roll, shielded):
        return "shield"
    if not succeeds(roll, shifted(shielded, parry_shift)):
        return "parry"
    return "body"
