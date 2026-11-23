"""Strict versioned HP/d20 fixtures. Every item and attack mode is explicit."""
from copy import deepcopy

from .duel_schema import MAX_ENCOUNTERS, MAX_WORK
from .engine import MAX_TRIALS
from .spatial_schema import array, check, enum, num, obj, ID
from .hp_d20_v2_rules import capacity, decimal, effective, fixed_ap, floor, maximum_hp, proficiency, qualified

TYPES = ("hp_d20_attack_study_v1", "hp_d20_duel_v1")
ATTRS = obj({key: num(-10000, 10000) for key in ("str", "dex", "end")})
REQ = {
    "str": obj(dict(str=num(1, 10000))),
    "dex": obj(dict(dex=num(1, 10000), support_str=num(1, 10000))),
    "both": obj(dict(str=num(1, 10000), dex=num(1, 10000))),
    "either": obj(dict(str=num(1, 10000), dex=num(1, 10000), support_str=num(1, 10000))),
}
MODE = {"oneOf": [obj(dict(name=ID, scaling=enum(scaling),
    form=enum("slashing", "blunt", "piercing"), weapon_rating=num(0, 1000000),
    requirements=requirements)) for scaling, requirements in REQ.items()]}
WEAPON = obj(dict(name=ID, construction_label=ID, weight=num(0, 100000),
                  modes=array(MODE, 1, 4)))
ARMOR = obj(dict(rating=num(0, 1000000, True), weight=num(0, 100000)))
MODIFIERS = obj(dict(attack=num(-100, 100, True), evasion=num(-100, 100, True),
                     raw_damage_bonus=num(-1000000, 1000000)))
FIGHTER = obj(dict(name=ID, level=num(1, 100, True), attributes=ATTRS,
    purchased_ranks=obj(dict(attack=num(0, 10, True), evasion=num(0, 10, True))),
    temporary_modifiers=MODIFIERS, weapon=WEAPON, attack_mode=ID, armor=ARMOR,
    other_equipped_items=array(obj(dict(name=ID, weight=num(0, 100000))), 0, 16)),
    ["name", "level", "attributes", "purchased_ranks", "weapon", "attack_mode", "armor"])
COORDINATION = obj(dict(strength=enum(1,2,3,4),
    strategy=enum('none','always_attack','always_evasion','adaptive'),
    initial_stance=enum('none','attack','evasion'),
    cap_policy=enum('outside_permanent_cap')))
FIGHTER['properties']['coordination'] = COORDINATION
FIGHTER['required'].append('coordination')
COMMON = dict(name=ID, combatants=array(FIGHTER, 2, 2))
STUDY = obj(dict(**COMMON, max_attempts=num(1, 1000, True)))
DUEL = obj(dict(**COMMON, max_rounds=num(1, 1000, True), swap_sides=dict(type="boolean"),
    turn_order_policy=enum("seeded_coin_fixed_test", "combatant_0_first_test")))
CONFIGS = {mode: obj(dict(schema_version=enum(2), ruleset=enum("hp-d20-2"),
    matchups=array(STUDY if mode == TYPES[0] else DUEL, 1, 16), trace_trials=num(0, 2, True)),
    ["schema_version", "ruleset", "matchups"]) for mode in TYPES}
CONFIG = {"oneOf": list(CONFIGS.values())}
SCHEMAS = {mode: obj(dict(experiment_type=enum(mode), seed=num(0, 2**32-1, True),
    trials=num(1, MAX_TRIALS, True), **config["properties"]),
    ["experiment_type", "seed", "trials", *config["required"]]) for mode, config in CONFIGS.items()}
SCHEMA = {"oneOf": list(SCHEMAS.values())}


def fighter(value):
    # Validation does not mutate submitted effective attributes into fake legal gear.
    attrs = {k: effective(v) for k, v in value["attributes"].items()}
    modifiers = value.get("temporary_modifiers", dict(attack=0, evasion=0, raw_damage_bonus=0))
    modes = value["weapon"]["modes"]
    if len({m["name"] for m in modes}) != len(modes):
        raise ValueError("Duplicate weapon mode name")
    selected = next((m for m in modes if m["name"] == value["attack_mode"]), None)
    if selected is None:
        raise ValueError("Unsupported selected weapon mode")
    # An unavailable alternate may be described, but cannot be used by this fighter.
    if not qualified(selected, attrs):
        raise ValueError("Invalid fixture: inadequate equipment attributes for selected mode")
    weight = floor(sum((decimal(i["weight"]) for i in [
        value["weapon"], value["armor"], *value.get("other_equipped_items", [])]), decimal(0)))
    limit = capacity(attrs["str"], attrs["end"])
    if weight > limit:
        raise ValueError("Invalid fixture: equipped Weight exceeds shared STR + END capacity")
    return dict(coordination=deepcopy(value["coordination"]), name=value["name"], attributes={k: float(v) for k, v in attrs.items()},
        minimum_stat_convention="effective attributes clamped to at least 1; fractions retained",
        max_hp=maximum_hp(attrs["end"]), weight=weight, weight_capacity=limit,
        mode=deepcopy(selected), fixed_ap=fixed_ap(selected),
        mode_ap={m["name"]: fixed_ap(m) for m in modes},
        armor=value["armor"]["rating"], temporary_raw_damage_bonus=modifiers["raw_damage_bonus"],
        **{kind: proficiency(attrs, value["level"], value["purchased_ranks"][kind],
                            modifiers[kind], kind) for kind in ("attack", "evasion")})


def validate(spec):
    raw, config = deepcopy(spec), deepcopy(spec)
    mode = spec.get("experiment_type")
    if mode not in TYPES:
        raise ValueError("Unsupported HP/d20 experiment type")
    check(config, SCHEMAS[mode], "hp_d20")
    if config["trials"] * len(config["matchups"]) > MAX_ENCOUNTERS:
        raise ValueError("HP/d20 exceeds existing total experiment trial ceiling")
    bound = "max_attempts" if mode == TYPES[0] else "max_rounds"
    if sum(config["trials"] * m[bound] for m in config["matchups"]) > MAX_WORK:
        raise ValueError("HP/d20 exceeds existing bounded work ceiling")
    names = [m["name"] for m in config["matchups"]]
    if len(set(names)) != len(names):
        raise ValueError("Matchup names must be unique")
    if mode == TYPES[1]:
        paired = {m["swap_sides"] for m in config["matchups"]}
        if len(paired) != 1:
            raise ValueError("Paired comparisons require a consistent side-swap policy")
        if True in paired and config["trials"] % 2:
            raise ValueError("Side-swapped experiments need an even trial count")
    config.setdefault("trace_trials", 0)
    for m in config["matchups"]:
        if m["combatants"][0]["name"] == m["combatants"][1]["name"]:
            raise ValueError("Combatant names must be distinct")
        m["resolved"] = [fighter(c) for c in m["combatants"]]
    return raw, config
