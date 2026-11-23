"""Upgrade 2 isolated arithmetic. No legacy Power, wounds or maneuver conversions."""
from decimal import Decimal, ROUND_FLOOR

RULESET = "hp-d20-2"
RATES = {"slashing": Decimal(0), "blunt": Decimal(".25"), "piercing": Decimal(".5")}


def decimal(value):
    return Decimal(str(value))


def floor(value):
    return int(decimal(value).to_integral_value(rounding=ROUND_FLOOR))


def effective(value):
    """Existing hard minimum; retain fractions above it."""
    return max(Decimal(1), decimal(value))


def maximum_hp(end):
    return max(1, floor(50 + 4 * effective(end)))


def capacity(strength, end):
    return floor(effective(strength) + effective(end))


def contribution(scaling, strength, dexterity):
    s, d = effective(strength), effective(dexterity)
    return {"str": s, "dex": d, "either": max(s, d), "both": (s+d)}[scaling]


def baseline(mode):
    r, scaling = mode["requirements"], mode["scaling"]
    if scaling == "str":
        return effective(r["str"])
    if scaling == "dex":
        return effective(r["dex"])
    if scaling == "both":
        return contribution(scaling, r["str"], r["dex"])
    # STR branch has no reciprocal DEX gate; DEX branch retains support STR.
    return min(max(effective(r["str"]), Decimal(1)),
               max(effective(r["support_str"]), effective(r["dex"])))


def fixed_ap(mode):
    return floor(floor(baseline(mode) + decimal(mode["weapon_rating"])) * RATES[mode["form"]])


def qualified(mode, attrs):
    s, d = effective(attrs["str"]), effective(attrs["dex"])
    r, scaling = mode["requirements"], mode["scaling"]
    if scaling == "str":
        return s >= decimal(r["str"])
    if scaling == "dex":
        return d >= decimal(r["dex"]) and s >= decimal(r["support_str"])
    if scaling == "both":
        return s >= decimal(r["str"]) and d >= decimal(r["dex"])
    return s >= decimal(r["str"]) or (d >= decimal(r["dex"]) and s >= decimal(r["support_str"]))


def raw_damage(mode, attrs, bonus=0):
    return max(0, floor(contribution(mode["scaling"], attrs["str"], attrs["dex"])
                        + decimal(mode["weapon_rating"]) + decimal(bonus)))


def mitigate(raw, ap, armor, critical=False):
    return max(0, raw - max(0, armor-ap)) * (2 if critical else 1)


def proficiency(attrs, level, ranks, temporary, kind):
    primary = attrs["str" if kind == "attack" else "end"]
    attribute = min(10, floor((effective(primary) + effective(attrs["dex"])/2)/20))
    ceiling = min(20, 10 + level//10)
    permanent = attribute + ranks
    if permanent > ceiling:
        raise ValueError(f"Invalid {kind} ranks: permanent proficiency exceeds level ceiling {ceiling}")
    return dict(attribute=attribute, purchased=ranks, permanent=permanent,
                ceiling=ceiling, temporary=temporary, total=permanent+temporary)


def resolve(roll, attack, evasion, confirmation=None):
    # Snapshot totals supplied by the primary attack; no natural-20 auto-hit.
    defense = 10 + evasion
    margin = roll + attack - defense
    hit = margin >= 0
    threat = hit and roll == 20
    critical = threat and confirmation is not None and confirmation + attack >= defense
    return dict(margin=margin, hit=hit, critical=critical,
        critical_failure=margin <= -10, critical_threat=threat,
        attack_bonus=attack, defense_target=defense,
        confirmation_roll=confirmation if threat else None,
        confirmation_total=confirmation+attack if threat and confirmation is not None else None,
        status_buildup_multiplier=2 if critical else 1)


def probabilities(attack, evasion):
    hits = sum(roll+attack >= 10+evasion for roll in range(1,21))
    h = hits/20
    critical = h/20 if hits else 0.0
    return dict(hit_including_critical=h, normal_hit=h-critical,
        critical_success=critical,
        critical_failure=sum(roll+attack-(10+evasion) <= -10 for roll in range(1,21))/20,
        miss=1-h)


def coordination_eligible(attrs):
    s, d = effective(attrs['str']), effective(attrs['dex'])
    return min(s,d) >= Decimal('.90')*max(s,d)
