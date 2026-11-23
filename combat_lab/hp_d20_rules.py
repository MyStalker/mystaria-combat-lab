"""Batch 1 arithmetic only. No legacy Power, wounds or maneuver conversions."""
from decimal import Decimal, ROUND_FLOOR

RULESET = "hp-d20-1"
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
    return {"str": s, "dex": d, "either": max(s, d), "both": Decimal(".65") * (s+d)}[scaling]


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


def resolve(roll, attack, evasion):
    margin = roll + attack - (10 + evasion)
    return dict(margin=margin, hit=margin >= 0, critical=margin >= 10,
                critical_failure=margin <= -10)


def probabilities(attack, evasion):
    outcomes = [resolve(roll, attack, evasion) for roll in range(1, 21)]
    return dict(hit_including_critical=sum(x["hit"] for x in outcomes)/20,
                normal_hit=sum(x["hit"] and not x["critical"] for x in outcomes)/20,
                critical_success=sum(x["critical"] for x in outcomes)/20,
                critical_failure=sum(x["critical_failure"] for x in outcomes)/20,
                miss=sum(not x["hit"] for x in outcomes)/20)
