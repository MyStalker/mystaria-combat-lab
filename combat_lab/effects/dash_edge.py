NAME = "dash_edge"


def bonus(effect, turn, wounds, dashed, grave):
    return (10, 18, 26, 34, 42, 50)[effect.spec["slots"] - 1] / 100 if dashed else 0
