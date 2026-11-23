"""Author-declared calibration fixtures, never an interpolated equipment catalogue."""

ARMOR_ANCHORS = {
    10: {"light": (10, 6), "medium": (20, 12), "heavy": (35, 22)},
    50: {"light": (40, 20), "medium": (75, 35), "heavy": (110, 55)},
    100: {"light": (65, 35), "medium": (115, 55), "heavy": (165, 85)},
}


def generalist(level):
    if type(level) is not int or not 1 <= level <= 100:
        raise ValueError("Reference level must be 1..100")
    advancement = level-1 + level//5
    return dict(str=17+advancement, dex=16+level//5, end=17+advancement)


def armor_anchor(reference, armor_class):
    try:
        armor, weight = ARMOR_ANCHORS[reference][armor_class]
    except KeyError:
        raise ValueError("Missing armor anchor: interpolation is unsupported") from None
    return dict(rating=armor, weight=weight)
