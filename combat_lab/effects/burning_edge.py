NAME = "burning_edge"
ELEMENT_POWER = (430, 1350, 3800, 5800, 8100, 15000)


def fire(effect):
    return ELEMENT_POWER[effect.spec["slots"] - 1]
