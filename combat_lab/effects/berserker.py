NAME = "berserker"


def bonus(effect, turn, wounds, dashed, grave):
    return (3, 5, 7, 9, 11, 13)[effect.spec["slots"] - 1] / 100 * (2 if grave else 1) if wounds else 0
