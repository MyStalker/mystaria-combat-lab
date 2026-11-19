"""Deterministic policies consult only the current public state, never future rolls."""
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Plan:
    attack: str
    defense: str = "none"
    retreat: bool = False


def choose(style, actions, distance, can_dual, can_parry, can_wound_full, can_wound_power):
    if actions <= 0:
        return Plan("none")
    if actions == 1:
        return Plan("quick")
    if style == "dual" and can_dual:
        return Plan("double")
    if style == "defensive" and can_parry:
        return Plan("quick", "half_parry") if can_wound_full else Plan("none", "full_parry")
    if style == "mobile":
        return Plan("quick", "half_dash", True)
    if style == "balanced" and can_parry and can_wound_full:
        return Plan("quick", "half_parry")
    if style == "reach":
        return Plan("full") if distance == 2 else Plan("quick", "half_parry" if can_parry else "none")
    if style in ("heavy", "aggressive") or (not can_wound_full and can_wound_power):
        return Plan("power")
    return Plan("full")
