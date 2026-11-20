"""Deterministic spatial delivery primitives; no random trials or balance claims.

Final attack Power enters this layer after existing offensive calculations.
Returned delivered Power can feed the existing injury/status engines. Physical
cover is selected once; energy protection is an independent, explicit contest.
"""
from dataclasses import dataclass
from math import cos, dist, hypot, radians

from .duel_rules import PENETRATION, route

EPS = 1e-9


def direction(source, target):
    x, y = source[0] - target[0], source[1] - target[1]
    length = hypot(x, y)
    return (x / length, y / length) if length > EPS else None


def faces(position, normal, arc_degrees, source):
    incoming = direction(source, position)
    # A coincident origin is inside the protection, not an incoming arc.
    return incoming is not None and sum(a*b for a, b in zip(incoming, normal)) >= cos(radians(arc_degrees / 2)) - EPS


@dataclass
class Barrier:
    id: str
    classification: str
    defense: float
    center: list
    normal: list
    half_width: float
    half_height: float
    cover: int = 1
    wounds: int = 0
    max_wounds: int = 3
    material: str = "ice"
    owner: str | None = None
    arc_degrees: float = 0
    expires: int | None = None

    @property
    def broken(self):
        return self.classification != "magical_energy" and self.wounds >= self.max_wounds

    def intersects(self, source, target, endpoints=False):
        """Finite vertical surface, including edges; endpoints are not cover.

        A ray running along the surface is unobstructed. Crossing is symmetric:
        solid walls obstruct allies and enemies from either side.
        """
        if self.broken:
            return False
        n = self.normal
        a = sum((source[i] - self.center[i]) * n[i] for i in (0, 1))
        b = sum((target[i] - self.center[i]) * n[i] for i in (0, 1))
        if abs(a - b) <= EPS:
            return False
        t = a / (a - b)
        if not (-EPS <= t <= 1+EPS if endpoints else EPS < t < 1-EPS):
            return False
        point = [source[i] + t * (target[i] - source[i]) for i in range(3)]
        width = (point[0]-self.center[0]) * -n[1] + (point[1]-self.center[1]) * n[0]
        return abs(width) <= self.half_width + EPS and abs(point[2]-self.center[2]) <= self.half_height + EPS


def ice_wall(identifier, defensive_spell_power, configuration, center, normal,
             half_width, half_height, **kwargs):
    if configuration not in ("standard", "protective"):
        raise ValueError("Unknown Ice Wall configuration")
    return Barrier(identifier, "magical", defensive_spell_power * (1 if configuration == "standard" else .5),
                   list(center), list(normal), half_width, half_height,
                   cover=1 if configuration == "standard" else 2, **kwargs)


def contact(barrier, power, form, policy, ceramic_policy="preserve_material"):
    """Exactly one physical contact. All penetration acts on FINAL Defense.

    Existing contact thresholds are P >= D, 2D, 3D, distinct from body wounds.
    Ceramic shattering/three-capacity absorption takes precedence by default.
    An explicit ceramic alternative is required to apply proposed Piercing
    overflow to that material; it still shatters on its first actual wound.
    """
    if barrier.classification == "magical_energy":
        raise ValueError("Energy shields do not use physical contact/wound rules")
    if policy not in ("legacy", "piercing_blunt_test"):
        raise ValueError("Unknown shield damage policy")
    if ceramic_policy not in ("preserve_material", "piercing_overflow_test"):
        raise ValueError("Unknown ceramic conflict policy")
    if form not in PENETRATION:
        raise ValueError("Unsupported physical damage form")
    if barrier.broken:
        return {"defense": barrier.defense, "wounds_inflicted": 0, "overflow": power, "broken": True}
    defense = barrier.defense * (1-PENETRATION["blunt"] if policy == "piercing_blunt_test" and form == "blunt" else 1)
    remaining = barrier.max_wounds - barrier.wounds
    ceramic = barrier.material in ("glassweave", "nullporcelain")
    piercing = policy == "piercing_blunt_test" and form == "piercing"
    if ceramic and power >= defense:
        # Condition collapse is not three independent wounds from Piercing.
        inflicted, barrier.wounds = 1, barrier.max_wounds
        overflow = max(0, power-defense) if piercing and ceramic_policy == "piercing_overflow_test" else max(0, power-remaining*defense)
    elif piercing:
        inflicted = int(power >= defense)
        barrier.wounds += inflicted
        overflow = max(0, power-defense)
    else:
        inflicted = min(remaining, sum(power >= defense*n for n in (1, 2, 3)))
        barrier.wounds += inflicted
        overflow = max(0, power-remaining*defense) if barrier.broken else 0
    return {"defense": defense, "wounds_inflicted": inflicted, "overflow": overflow, "broken": barrier.broken}


def select_cover(barriers, source, target, held=()):
    eligible = [b for b in barriers if b.classification == "magical" and b.intersects(source, target)] + list(held)
    # Ties choose the physically closest obstruction to the attack origin.
    return min(eligible, key=lambda b: (-b.cover, dist(source, b.center), b.id)) if eligible else None


def route_attack(roll, ordinary_category, cover):
    return route(roll, ordinary_category, cover.cover if cover else 0)


def spell_origin(caster, target, attack_range, origin="caster", medium=None,
                 perceive_target=True, placement_legal=True):
    if not perceive_target or not placement_legal:
        raise ValueError("Spell target perception/placement requirement failed")
    if origin == "caster":
        selected = caster
    elif origin == "medium":
        if not medium or not all(medium[k] for k in ("perceived", "eligible", "remote_capable")) or medium["units"] < 1:
            raise ValueError("Remote origin requires perceived, eligible, available medium and specific spell capability")
        selected = medium["position"]
        if dist(caster, selected) > attack_range/2 + EPS:
            raise ValueError("Medium exceeds Absorption Range (Attack Range / 2)")
    else:
        raise ValueError("Unknown spell origin")
    if dist(selected, target) > attack_range + EPS:
        raise ValueError("Target exceeds Attack Range measured from selected origin")
    return list(selected)


def exposure(speed, threat_speed, roll, policy):
    """An explicitly experimental d20 × Speed-ratio avoidance model.

    All cutoffs and partial Power must be supplied, not inferred as canon.
    """
    score = roll * speed / threat_speed
    if score >= policy["escape_score"]:
        return "escaped", 0
    if score >= policy["partial_score"]:
        return "partial", policy["partial_power_multiplier"]
    return "full", 1
