"""Finite spellcasting resources and approved implement arithmetic.

The complete INT-to-spell-Power law and cast-unit medium conversion remain
explicit experimental inputs. No resources regenerate inside an encounter.
"""
from dataclasses import dataclass, field
from math import ceil, floor

IMPLEMENT_RATING = (26, 30, 35, 40, 48)
STRAIN = (1, 2, 4, 6, 8)
TUNINGS = ("offense", "defense", "utility", "mana_efficiency", "reservoir", "reach", "soul_strain")
UPGRADE_COST = (0, 1, 3, 9)


def channel_limit(intelligence):
    return ceil(max(1, intelligence - 10) / 5)


def channel_cap(full, actions, mixed=False):
    applicable = floor(full / 2) if mixed else full
    return floor(applicable / 2) if actions == 1 else applicable


def implement_power(item, purpose="offense"):
    if item is None:
        return 0
    return IMPLEMENT_RATING[item["quality"] - 1] ** 2 * (1 + .25 * item["tuning"][purpose])


def spell_power(attributes, item, policy, purpose="offense"):
    if policy["spell_power"] != "int_squared_plus_implement_test":
        raise ValueError("Unsupported complete spell Power formula")
    return attributes["int"] ** 2 * policy["attribute_power_multiplier"] + implement_power(item, purpose)


def mp_cost(item, rounding):
    raw = 1 - .20 * (item["tuning"]["mana_efficiency"] if item else 0)
    return ceil(raw) if rounding == "ceil_test" else round(raw, 10)


def implement_reserve(items):
    strain, capacity = 0, 0
    for item in items:
        step = item["tuning"]["soul_strain"]
        value = STRAIN[item["quality"] - 1]
        strain += -min(0, step) * value
        capacity += max(0, step) * value
    return strain, capacity


@dataclass(slots=True)
class CastingResources:
    spec: dict
    mp: float = 0
    channel_used: int = 0
    channel_reserved: int = 0
    medium: list = field(default_factory=list)
    spent_mp: float = 0
    spent_medium: float = 0

    def __post_init__(self):
        self.mp = self.spec["initial_mp"]
        self.medium = [i["medium_units"] for i in self.spec["implements"]] + [self.spec["loose_medium_units"]]

    def start(self):
        self.channel_used = self.channel_reserved = 0

    def selected(self, index):
        return self.spec["implements"][index] if index is not None else None

    def available_medium(self):
        return sum(self.medium)

    def can_pay(self, index, rounding):
        return self.mp + 1e-9 >= mp_cost(self.selected(index), rounding) and self.available_medium() >= 1

    def pay(self, index, rounding):
        if not self.can_pay(index, rounding):
            return False
        cost = mp_cost(self.selected(index), rounding)
        self.mp = round(max(0, self.mp-cost), 10)
        self.spent_mp = round(self.spent_mp + cost, 10)
        self.consume_medium(index)
        return True

    def pay_cleanse(self, index):
        if self.mp < 1 or self.available_medium() < 1:
            return False
        self.mp = round(self.mp-1, 10)
        self.spent_mp = round(self.spent_mp+1, 10)
        self.consume_medium(index)
        return True

    def consume_medium(self, index):
        # Quantified Level-I aliquots; chosen implement first, compatible pooled
        # reservoirs next, then separately declared loose accessible stock.
        order = ([index] if index is not None else []) + [i for i in range(len(self.medium)) if i != index]
        remaining = 1
        for i in order:
            used = min(remaining, self.medium[i])
            self.medium[i] -= used
            remaining -= used
            if not remaining:
                break
        self.spent_medium += 1


def seize_category(defending_power, attacking_power):
    """Approved ratio odds, separate from unfinished spell takeover timing."""
    if defending_power <= 0 or attacking_power <= 0:
        raise ValueError("A contest needs positive spell Power on both sides")
    ratio = defending_power / attacking_power
    if ratio >= 1:
        shift = -sum(ratio >= edge for edge in (2, 4, 12))
    else:
        shift = sum(1/ratio >= edge for edge in (2, 4, 12))
    return max(0, min(5, 2 + shift))
