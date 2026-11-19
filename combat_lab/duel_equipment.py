"""Versioned approved primary F catalogue and explicit equipment fixtures."""
from dataclasses import dataclass
from math import ceil, floor

QUALITY_F = (1.00, 1.01, 1.02, 1.03, 1.04)
QUALITY_REQ = (1.00, 0.95, 0.90, 0.85, 0.80)


@dataclass(frozen=True, slots=True)
class WeaponProfile:
    name: str
    weight: str
    reach: str
    scaling: str
    f: float
    form: str
    str_req: float
    dex_req: float
    support: float = 0


# Complete primary F values; requirements for Light/Medium are approved TEST BASELINES.
# Numeric alternate modes and non-primary construction are deliberately not inferred.
_ROWS = [
    ("dagger", "light", "short", "dex", 1.00, "piercing", 0, 5, 3),
    ("stiletto", "light", "short", "dex", 1.04, "piercing", 0, 7, 3),
    ("short_knife", "light", "short", "either", .97, "slashing", 5, 5, 3),
    ("cestus", "light", "short", "str", 1, "blunt", 4, 0),
    ("hand_axe", "light", "short", "str", 1.05, "slashing", 6, 0),
    ("light_pick", "light", "short", "str", 1.05, "piercing", 6, 0),
    ("short_club", "light", "short", "str", .97, "blunt", 3, 0),
    ("sickle", "light", "short", "dex", 1, "slashing", 0, 6, 4),
    ("arming_sword", "medium", "medium", "either", 1.14, "slashing", 9, 9, 5),
    ("longsword", "medium", "medium", "both", 1.10, "slashing", 12, 10),
    ("rapier", "medium", "medium", "dex", 1.13, "piercing", 0, 12, 5),
    ("sabre", "medium", "medium", "dex", 1.15, "slashing", 0, 11, 6),
    ("falchion", "medium", "medium", "str", 1.19, "slashing", 12, 0),
    ("mace", "medium", "medium", "str", 1.17, "blunt", 10, 0),
    ("warhammer", "medium", "medium", "str", 1.18, "blunt", 11, 0),
    ("war_pick", "medium", "medium", "str", 1.20, "piercing", 11, 0),
    ("battleaxe", "medium", "medium", "str", 1.20, "slashing", 13, 0),
    ("short_spear", "medium", "medium", "either", 1.12, "piercing", 9, 9, 5),
    ("quarterstaff", "medium", "medium", "both", 1.07, "blunt", 8, 8),
    ("greatsword", "heavy", "long", "both", 1.40, "slashing", 23, 15),
    ("zweihander", "heavy", "long", "both", 1.42, "slashing", 25, 16),
    ("greataxe", "heavy", "medium", "str", 1.52, "slashing", 24, 0),
    ("maul", "heavy", "medium", "str", 1.45, "blunt", 24, 0),
    ("great_hammer", "heavy", "medium", "str", 1.36, "blunt", 25, 0),
    ("poleaxe", "heavy", "long", "both", 1.21, "piercing", 22, 15),
    ("halberd", "heavy", "long", "both", 1.30, "slashing", 22, 15),
    ("glaive", "heavy", "long", "both", 1.39, "slashing", 21, 14),
    ("pike", "heavy", "long", "both", 1.21, "piercing", 20, 14),
    ("long_spear", "heavy", "long", "either", 1.20, "piercing", 16, 16, 8),
    ("lance", "heavy", "long", "str", 1.18, "piercing", 24, 0),
    ("heavy_flail", "heavy", "medium", "str", 1.50, "blunt", 25, 0),
]
WEAPONS = {row[0]: WeaponProfile(*row) for row in _ROWS}
WEAPONS["shield_bash"] = WeaponProfile("shield_bash", "medium", "short", "str", 1.05, "blunt", 0, 0)
ARMOR_AR = {"boughsteel": (75, 85, 95, 105, 115), "trufula": (60, 70, 80, 90, 100),
            "adamantite": (90, 105, 120, 140, 170)}
SHIELD_RATING = {"light": (18, 32, 53, 78, 105), "medium": (24, 43, 71, 104, 140),
                 "heavy": (31, 55, 90, 135, 180)}
SHIELD_MATERIAL = {"boughsteel": (1, 1), "trufula": (.90, .60), "adamantite": (1.15, 2.50),
                   "glassweave": (1.25, .95), "nullporcelain": (1.15, .75)}


def weapon_attribute(profile, attributes):
    s, d = attributes["str"], attributes["dex"]
    return {"str": s, "dex": d, "either": max(s, d), "both": .65 * (s + d)}[profile.scaling]


def weapon_power(item, attributes):
    p = WEAPONS[item["id"]]
    factor = {"boughsteel": 1, "trufula": .95,
              "adamantite": {"light": 1.15, "medium": 1.20, "heavy": 1.25}[p.weight]}[item["material"]]
    return (weapon_attribute(p, attributes) * p.f * QUALITY_F[item["quality"] - 1] * factor) ** 2


def weapon_requirements(item, attributes):
    p = WEAPONS[item["id"]]
    factor = {"boughsteel": 1, "trufula": .5, "adamantite": 2.5}[item["material"]]
    quality = QUALITY_REQ[item["quality"] - 1]
    s, d = ceil(p.str_req * factor * quality), ceil(p.dex_req * quality)
    support = ceil(p.support * factor * quality)
    if p.scaling == "either":
        # Match the path actually used by max(STR, DEX); never qualify a stronger
        # DEX attack using the unrelated lower STR gate.
        return (s, 0) if attributes["str"] >= attributes["dex"] else (support, d)
    return (max(s, support), d)


def shortfall(attributes, requirements):
    return max([0.0] + [max(0, 1 - attributes[stat] / amount)
                       for pair in requirements for stat, amount in zip(("str", "dex"), pair) if amount])


def armor_rating(armor):
    if armor is None:
        return 0
    if armor["class"] == "heavy":
        return ARMOR_AR[armor["material"]][armor["quality"] - 1]
    return {"light": 25, "medium": 45}[armor["class"]]


def shield_stats(item, armor):
    if item is None:
        return None
    q, kind = item["quality"] - 1, item["class"]
    rating_factor, support_factor = SHIELD_MATERIAL[item["material"]]
    rating = floor(SHIELD_RATING[kind][q] * rating_factor + .5)
    base_s, base_d = {"light": (10, 12), "medium": (27, 14), "heavy": (62, 16)}[kind]
    synergy = {None: .75, "light": .8, "medium": .9, "heavy": 1}[None if armor is None else armor["class"]]
    return (rating ** 2, (ceil(base_s * support_factor * QUALITY_REQ[q] * synergy),
                         ceil(base_d * QUALITY_REQ[q])))
