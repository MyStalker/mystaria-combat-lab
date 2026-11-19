"""Shared contact-only elemental conditions. Timing is selected by the caller.

The Fire class preserves the original warrior interface and cadence exactly.
Water's MR threshold snapshot is deliberately independent of its eroded output.
"""
from dataclasses import dataclass, field


@dataclass(slots=True)
class Condition:
    magnitude: float = 0
    remaining: int = 0
    burning_rounds: int = 0
    peak: float = 0
    sources: dict = field(default_factory=dict)

    def apply(self, power, source="unspecified"):
        if power < 0:
            raise ValueError("Elemental delivery cannot be negative")
        if power == 0:
            return
        self.magnitude += power
        self.peak = max(self.peak, self.magnitude)
        self.sources[source] = self.sources.get(source, 0) + power
        self.remaining = 3

    def cleanse(self):
        self.magnitude = 0
        self.remaining = 0
        self.burning_rounds = 0
        self.sources.clear()

    def expire_turn(self):
        if self.remaining:
            self.remaining -= 1
            if not self.remaining:
                self.cleanse()

    def pressure(self, sr):
        return 0


class Fire(Condition):
    def pressure(self, sr):
        return int(self.remaining > 0 and self.magnitude >= .5 * sr)

    def severity(self, sr):
        if not self.remaining:
            return "none"
        if self.magnitude >= 4 * sr:
            return "engulfed"
        if self.magnitude > sr:
            return "burning"
        return "pressured_smoldering" if self.magnitude >= .5 * sr else "smoldering"

    def tick(self, sr):
        stages = 0
        if self.remaining:
            if self.magnitude >= 4 * sr:
                stages = 2
                self.burning_rounds += 1
            elif self.magnitude > sr:
                self.burning_rounds += 1
                stages = int(self.burning_rounds % 2 == 0)
            self.expire_turn()
        return stages


@dataclass(slots=True)
class Water(Condition):
    threshold_sr: float = 0

    def apply(self, power, source="unspecified", threshold_sr=None):
        if power and not self.remaining:
            if threshold_sr is None or threshold_sr <= 0:
                raise ValueError("Water needs an explicit un-eroded typed-SR snapshot")
            self.threshold_sr = threshold_sr
        Condition.apply(self, power, source)

    def erosion(self):
        if not self.remaining:
            return 0
        if self.magnitude >= 4 * self.threshold_sr:
            return .30
        return .15 if self.magnitude >= self.threshold_sr else 0

    def tick(self, sr=None):
        self.expire_turn()
        return 0


REGISTRY = {"fire": Fire, "water": Water}


def typed_sr(end, mr, resistance, policy):
    """EXPERIMENTAL laws: MR and named elemental protection increase typed SR."""
    weight = policy["mr_weight"]
    if policy["policy"] == "end_plus_mr_squared_test":
        return (end + weight * mr) ** 2 * resistance
    if policy["policy"] == "sum_of_squares_test":
        return (end ** 2 + weight * mr ** 2) * resistance
    raise ValueError("Unsupported typed SR policy")
