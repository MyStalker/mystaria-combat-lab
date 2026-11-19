NAME = "mantis_blade"


def bonus(effect, turn, wounds, dashed, grave):
    return (20, 32, 48, 65, 80, 95)[effect.spec["slots"] - 1] / 100 if turn <= effect.mantis_until else 0


def after_double(effect, turn):
    effect.mantis_until = turn + 1
