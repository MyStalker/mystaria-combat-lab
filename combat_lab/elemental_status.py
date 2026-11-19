"""Schema-2 elemental state machine. No sampling, damage formulas or hidden policies.

Pools store real delivered magnitude. Air is a read-only derived view, never a
second application. All unresolved procedures are selected by validated inputs.
"""
from dataclasses import dataclass, field
from math import isfinite

ELEMENTS = ("fire", "ice", "lightning", "water", "air", "hex", "acid", "toxic")
ELEMENTAL_POWER = (430, 1350, 3800, 5800, 8100, 15000)


@dataclass(frozen=True)
class Definition:
    element: str
    pressure: bool = False
    lifetime: int = 3


DEFINITIONS = {e: Definition(e, e in ("fire", "ice", "hex", "acid")) for e in ELEMENTS}


@dataclass
class Pool:
    element: str
    magnitude: float = 0
    remaining: int = 0
    peak: float = 0
    cadence: int = 0
    snapshot_sr: float = 0
    sources: dict = field(default_factory=dict)

    def clear(self):
        self.magnitude = 0
        self.remaining = 0
        self.cadence = 0
        self.snapshot_sr = 0
        self.sources.clear()

    def reduce(self, amount):
        removed = min(self.magnitude, max(0, amount))
        old = self.magnitude
        self.magnitude -= removed
        if self.magnitude <= 0:
            self.clear()
        elif old:
            self.sources = {s: v * self.magnitude / old for s, v in self.sources.items()}
        return removed


class StatusBoard:
    def __init__(self, policy, resistance, emit=lambda event: None, definitions=None):
        self.policy, self.resistance, self.emit = policy, resistance, emit
        self.definitions = definitions or DEFINITIONS
        self.pools = {e: Pool(e) for e in self.definitions}
        self.shocked = self.stunned = self.trapped = 0
        self.levels = dict.fromkeys(self.pools, "none")

    def sr(self, element):
        pool = self.pools[element]
        # Water's own erosion never changes the denominator of its active pool.
        return pool.snapshot_sr if element == "water" and pool.remaining else self.resistance(element)

    def effective(self, element):
        pool = self.pools[element]
        if not pool.remaining:
            return 0
        value = pool.magnitude
        air = self.pools.get("air")
        if element == "air" or not air or not air.remaining:
            return value
        sr = self.resistance("air")
        addition = air.magnitude / 2 if air.magnitude >= .5 * sr else 0
        multiplier = 2 if air.magnitude > sr else 1
        if self.policy["air_order"] == "add_then_double_test":
            return (value + addition) * multiplier
        return value * multiplier + addition

    def severity(self, element):
        pool = self.pools[element]
        if not pool.remaining:
            return "none"
        n, sr = self.effective(element), self.sr(element)
        if element == "lightning":
            return "static"  # build-only, with no passive effect at any magnitude
        if element == "toxic":
            return "tracked"  # biological outcomes have not been approved
        if element == "ice":
            return "entombed" if n >= 12*sr else "frozen" if n >= 4*sr else "slowed" if n >= sr else "pressured" if n >= .5*sr else "trace"
        if element == "water":
            return "erosion_30" if n >= 4*sr else "erosion_15" if n >= sr else "trace"
        if element == "fire":
            return "engulfed" if n >= 4*sr else "burning" if n > sr else "pressured" if n >= .5*sr else "trace"
        return "intense" if n >= 4*sr else "substantial" if n > sr else "pressured" if n >= .5*sr else "trace"

    def pressure(self, element):
        return int(self.definitions[element].pressure and self.pools[element].remaining > 0 and
                   self.effective(element) >= .5*self.sr(element))

    def transitions(self):
        for e in self.pools:
            level = self.severity(e)
            if level != self.levels[e]:
                self.emit({"event": "status_transition", "element": e, "from": self.levels[e], "to": level,
                           "magnitude": self.pools[e].magnitude, "effective_magnitude": self.effective(e), "sr": self.sr(e)})
                self.levels[e] = level

    def apply(self, element, magnitude, source):
        if not isfinite(magnitude) or magnitude < 0:
            raise ValueError("Elemental magnitude must be finite and nonnegative")
        pool = self.pools[element]
        if not magnitude:
            return
        refresh = pool.remaining > 0
        if not refresh:
            pool.snapshot_sr = self.resistance(element)
        pool.magnitude += magnitude
        pool.remaining = self.definitions[element].lifetime
        pool.peak = max(pool.peak, pool.magnitude)
        pool.sources[source] = pool.sources.get(source, 0) + magnitude
        self.emit({"event": "status_refresh" if refresh else "status_application", "element": element,
                   "added": magnitude, "magnitude": pool.magnitude, "remaining": pool.remaining, "source": source})
        self.transitions()

    def clear(self, element, reason):
        pool = self.pools[element]
        magnitude = pool.magnitude
        pool.clear()
        self.emit({"event": "status_clear", "element": element, "removed": magnitude, "reason": reason})
        self.transitions()

    def convert_water(self):
        water = self.pools["water"]
        amount, sources = water.magnitude, dict(water.sources)
        if amount:
            self.clear("water", "freeze_conversion")
            for source, contribution in sources.items():
                self.apply("ice", contribution, source + ":converted")
            self.emit({"event": "water_to_freeze", "magnitude": amount})
        return amount

    def reduce(self, element, amount, reason):
        removed = self.pools[element].reduce(amount)
        self.emit({"event": reason, "element": element, "removed": removed,
                   "magnitude": self.pools[element].magnitude})
        self.transitions()
        return removed

    def cleanse(self, amount, selected):
        elements = list(self.pools) if self.policy["cleanse_scope"] == "all_pools_test" else [selected]
        removed = 0
        for e in elements:
            if self.policy["cleanse_active"] == "refuse_active_test" and self.severity(e) not in ("none", "trace", "static", "tracked", "pressured"):
                continue
            removed += self.reduce(e, amount, "cleanse_reduction")
        if self.policy["cleanse_active"] == "recompute_and_clear_discharge_test" and ("lightning" in elements):
            self.shocked = self.stunned = self.trapped = 0
            self.emit({"event": "cleanse_discharge_conditions"})
        return removed

    def discharge(self):
        magnitude, sr = self.effective("lightning"), self.sr("lightning")
        success = magnitude >= sr
        strong = magnitude >= 4*sr
        if success:
            self.clear("lightning", "discharge")
            # Explicit no-chain policy: reapplication does not extend a live stun.
            if self.policy["lightning_stacking"] == "refresh_shock_no_stun_chain_test":
                self.shocked = 3
            elif not self.shocked:
                self.shocked = 3
            if strong and not self.stunned:
                self.stunned = self.trapped = 1
        elif self.policy["subthreshold_discharge"] == "consume_test":
            self.clear("lightning", "failed_discharge")
        self.emit({"event": "lightning_discharge", "success": success, "strong": success and strong,
                   "magnitude": magnitude, "sr": sr, "shocked": self.shocked, "stunned": self.stunned})
        return success

    def explosion(self):
        air = self.pools["air"]
        if not air.remaining or air.magnitude < 4*self.resistance("air"):
            return 0
        mode = self.policy["air_explosion"]
        if mode == "unresolved":
            from .duel_engine import Unresolved
            raise Unresolved("air_explosion_damage_conversion_unresolved")
        total = sum(p.magnitude for p in self.pools.values()) if mode == "raw_sum_times_four_test" else sum(self.effective(e) for e in self.pools)
        power = total * 4
        # Clear atomically before emitting; one delivery can never recursively detonate.
        consumed = {e: p.magnitude for e, p in self.pools.items() if p.remaining}
        for p in self.pools.values():
            p.clear()
        self.shocked = self.stunned = self.trapped = 0
        self.emit({"event": "air_explosion", "power": power, "consumed": consumed})
        self.transitions()
        return power

    def fire_tick(self):
        pool = self.pools["fire"]
        level = self.severity("fire")
        if level in ("burning", "engulfed"):
            pool.cadence += 1
            return 2 if level == "engulfed" else int(pool.cadence % 2 == 0)
        return 0

    def expire_turn(self):
        stunned = bool(self.stunned)
        for e, pool in self.pools.items():
            if pool.remaining:
                pool.remaining -= 1
                if not pool.remaining:
                    self.clear(e, "three_turn_expiry")
        self.stunned = max(0, self.stunned-1)
        self.trapped = max(0, self.trapped-1)
        if not (stunned and self.policy["shock_duration"] == "three_after_stun_test"):
            self.shocked = max(0, self.shocked-1)
        self.transitions()

    def erosion(self):
        return {"erosion_15": .15, "erosion_30": .30}.get(self.severity("water"), 0)

    def snapshot(self):
        return {e: {"magnitude": p.magnitude, "remaining": p.remaining, "peak": p.peak,
                    "effective_magnitude": self.effective(e), "sr": self.sr(e), "severity": self.severity(e),
                    "cadence": p.cadence, "source_contributions": dict(p.sources)} for e, p in self.pools.items()}
