"""Small effect modules; no implicit permanent attribute grants or MP assignments."""
from dataclasses import dataclass
from .effects import REGISTRY
from .elemental import Fire  # Backward-compatible interface, shared spell/weapon pool.


@dataclass(slots=True)
class Effect:
    spec: dict
    remaining_mp: int
    expires: int = 0
    mantis_until: int = 0

    @classmethod
    def create(cls, spec):
        return cls(spec, spec["leywell_mp"])

    def active(self, turn):
        return turn <= self.expires

    def activate(self, turn):
        # The caller explicitly selected this NONCANON reactivation schedule.
        cost = self.spec["fixture_mp_cost"]
        if not self.active(turn) and self.remaining_mp >= cost:
            self.remaining_mp -= cost
            self.expires = turn + 4
            return True
        return False

    def power_bonus(self, turn, wounds, dashed, grave=False):
        if not self.active(turn):
            return 0
        full = 2 if self.spec["mode"] == "full" else 1
        hook = getattr(REGISTRY[self.spec["id"]], "bonus", None)
        return hook(self, turn, wounds, dashed, grave) * full if hook else 0

    def fire_power(self, turn):
        hook = getattr(REGISTRY[self.spec["id"]], "fire", None)
        return hook(self) * (2 if self.spec["mode"] == "full" else 1) if hook and self.active(turn) else 0
