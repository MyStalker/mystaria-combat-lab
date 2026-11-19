"""Approved full-coverage armor tables, limited to four complete profiles.

Specialty materials are rejected rather than borrowing their AR without powers.
"""
from math import ceil

AR = {
    "boughsteel": {"light": (25,28,30,32,35), "medium": (45,52,60,67,75), "heavy": (75,85,95,105,115)},
    "adamantite": {"light": (30,35,40,45,50), "medium": (60,70,80,95,110), "heavy": (90,105,120,140,170)},
    "glassweave": {"light": (25,28,30,32,35), "medium": (45,52,60,67,75), "heavy": (75,85,95,105,115)},
    "nullporcelain": {"light": (0,)*5, "medium": (0,)*5, "heavy": (0,)*5},
}
MR = {
    "glassweave": {"light": (25,28,30,32,35), "medium": (45,52,60,67,75), "heavy": (75,85,95,105,115)},
    "nullporcelain": {"light": (45,55,65,75,85), "medium": (65,75,90,105,120), "heavy": (90,105,120,140,170)},
}
SUPPORT = {"boughsteel": (8,20,(45,43,41,39,36)), "adamantite": (20,50,(114,109,103,97,91)),
           "glassweave": (8,19,(44,42,40,38,35)), "nullporcelain": (6,14,(33,32,30,29,26))}
MOBILITY = {"boughsteel": (.96,.89,.80), "adamantite": (.92,.82,.70),
            "glassweave": (.96,.90,.81), "nullporcelain": (.97,.91,.85)}
CLASSES = ("light", "medium", "heavy")
CERAMIC = ("glassweave", "nullporcelain")


def armor_stats(item):
    if not item:
        return 0, 0
    q, material, kind = item["quality"]-1, item["material"], item["class"]
    if material not in AR:
        raise ValueError("Unsupported armor special mechanics")
    return AR[material][kind][q], MR.get(material, {}).get(kind, (0,)*5)[q]


def resolve_armor(item):
    q, material, kind = item["quality"]-1, item["material"], item["class"]
    k = CLASSES.index(kind)
    gate = SUPPORT[material][k]
    if k == 2:
        requirement = gate[q]
    elif q == 4:
        requirement = gate
    else:
        requirement = ceil(ceil(gate/.8) * (1,.95,.90,.85,.80)[q])
    item["fixture_str_requirement"] = requirement
    item["fixture_speed_multiplier"] = MOBILITY[material][k]
    return item
