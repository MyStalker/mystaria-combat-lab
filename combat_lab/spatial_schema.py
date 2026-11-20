"""Strict, dependency-free schema for one bounded spatial resolution script."""
from copy import deepcopy
from math import hypot, isfinite

from .duel_schema import fighter
from .magic_schema import caster

TYPE = "spatial_resolution_v1"


def obj(properties, required=None):
    return dict(type="object", properties=properties, required=list(properties) if required is None else required, additionalProperties=False)


def num(low=0, high=1e12, integer=False):
    return dict(type="integer" if integer else "number", minimum=low, maximum=high)


def enum(*values):
    return dict(enum=list(values))


def array(items, low=0, high=64):
    return dict(type="array", items=items, minItems=low, maxItems=high)


ID = dict(type="string", minLength=1, maxLength=80)
BOOL = dict(type="boolean")
POINT = array(num(-1e6, 1e6), 3, 3)
NORMAL = array(num(-1, 1), 2, 2)
GEOMETRY = dict(center=POINT, normal=NORMAL, half_width=num(.001, 1e6), half_height=num(.001, 1e6))
WALL = obj(dict(id=ID, configuration=enum("standard", "protective"), **GEOMETRY,
                duration_turns=num(1, 1000, True), placement_legal=BOOL))
MEDIUM = obj(dict(id=ID, position=POINT, perceived=BOOL, eligible=BOOL, remote_capable=BOOL, units=num(0, 100000)))
CAST = dict(actor=ID, implement_index=num(-1, 1, True), actions=num(1, 2, True),
            mixed=BOOL, mana_rounding=enum("ceil_test", "fractional_test"),
            spell_policy=obj(dict(spell_power=enum("int_squared_plus_implement_test"), attribute_power_multiplier=num(.01, 10))))
TARGET = obj(dict(id=ID, roll=num(1, 20, True), ordinary_category=num(0, 5, True)), ["id", "roll"])
AVOIDANCE = obj(dict(policy=enum("speed_ratio_d20_test"), partial_score=num(.001, 1e6),
                     escape_score=num(.001, 1e6), partial_power_multiplier=num(0, 1)))
BLAST = obj(dict(policy=enum("stop", "residual_on_break_test", "wrap_fraction_test"),
                wrap_fraction=num(0, 1)), ["policy"])
ATTACK = obj(dict(kind=enum("attack"), actor=ID, target=ID, delivery=enum("melee", "ranged", "spell"),
                  implement_index=num(-1, 1, True), actions=num(1, 2, True), mixed=BOOL,
                  mana_rounding=enum("ceil_test", "fractional_test"),
                  power=num(.001), form=enum("piercing", "blunt", "slashing"),
                  damage=enum("physical", "magical_energy", "delivery_only"),
                  origin=enum("caster", "medium"), medium=ID, attack_range=num(.001, 1e6),
                  perceive_target=BOOL, placement_legal=BOOL, visible=BOOL,
                  targets=array(TARGET, 1, 32), center=POINT, radius=num(.001, 1e6),
                  threat_speed=num(.001, 1e6), avoidance=AVOIDANCE, blast=BLAST,
                  impact_barrier=ID, simultaneous_group=ID),
                 ["kind", "actor", "target", "delivery", "power", "form", "damage", "origin", "attack_range",
                  "perceive_target", "placement_legal", "visible", "targets"])
EVENT = {"oneOf": [ATTACK,
    obj(dict(kind=enum("cast_wall", "prepare_wall"), **CAST, wall=WALL, qualified=BOOL,
             trigger=obj(dict(kind=enum("next_attack_by", "next_attack_against"), entity=ID)),
             face_threat=BOOL, offset=num(.001, 1e5)),
        ["kind", *CAST, "wall", "qualified"]),
    obj(dict(kind=enum("start_turn"), actor=ID)),
    obj(dict(kind=enum("move"), actor=ID, position=POINT, legal=BOOL)),
    obj(dict(kind=enum("face"), actor=ID, normal=NORMAL, legal=BOOL))]}
ENTITY = obj(dict(id=ID, position=POINT, facing=NORMAL, sheet=dict(type="object"),
                  caster=dict(type="object"), attack_range=num(.001, 1e6),
                  extra_mr=num(0, 10000), guard_available=BOOL, net_pressure=num(0, 1000),
                  shield_arc_degrees=num(.001, 360), may_turn_shield=BOOL),
                 ["id", "position", "facing", "sheet", "attack_range", "extra_mr", "guard_available", "net_pressure"])
BARRIER = {"oneOf": [
    obj(dict(id=ID, classification=enum("magical"), defense_power=num(.001), wounds=num(0, 3, True),
             max_wounds=enum(3), cover=num(1, 2, True), material=enum("ice", "blue_construct", "green_structure"), **GEOMETRY)),
    obj(dict(id=ID, classification=enum("physical"), owner=ID, wounds=num(0, 3, True),
             max_wounds=enum(2, 3), defense_multiplier=num(.001, 100), material_policy=enum("equipment_table"))),
    obj(dict(id=ID, classification=enum("magical_energy"), owner=ID, defense_power=num(.001),
             arc_degrees=num(.001, 360), expires_after_owner_turns=num(1, 1000, True),
             defense_policy=enum("power_subtraction_test")))]}
CONFIG = obj(dict(schema_version=enum(1), entities=array(ENTITY, 1, 32),
                  barriers=array(BARRIER, 0, 64), media=array(MEDIUM, 0, 64),
                  events=array(EVENT, 1, 64),
                  shield_damage_policy=enum("legacy", "piercing_blunt_test"),
                  ceramic_conflict_policy=enum("preserve_material", "piercing_overflow_test"),
                  energy_to_solid_policy=enum("unresolved", "physical_thresholds_test", "absorb_no_wear_test")))
SCHEMA = obj(dict(experiment_type=enum(TYPE), seed=num(0, 2**32-1, True), trials=enum(1), **CONFIG["properties"]))


def check(value, schema, path="configuration"):
    if "oneOf" in schema:
        matches = 0
        for alternative in schema["oneOf"]:
            try:
                check(value, alternative, path)
                matches += 1
            except ValueError:
                pass
        if matches != 1:
            raise ValueError(path + " must match exactly one documented variant")
        return
    if "enum" in schema and (type(value) is not type(schema["enum"][0]) or value not in schema["enum"]):
        raise ValueError(path + " has an unsupported value")
    kind = schema.get("type")
    if kind == "object":
        if not isinstance(value, dict):
            raise ValueError(path + " must be an object")
        props = schema.get("properties")
        if props is not None:
            if set(value)-set(props) or set(schema["required"])-set(value):
                raise ValueError(path + " contains missing/unknown fields")
            for key, item in value.items():
                check(item, props[key], path+"."+key)
    elif kind == "array":
        if not isinstance(value, list) or not schema["minItems"] <= len(value) <= schema["maxItems"]:
            raise ValueError(path + " has an invalid array length")
        for item in value:
            check(item, schema["items"], path+"[]")
    elif kind in ("integer", "number"):
        if type(value) not in ((int,) if kind == "integer" else (int, float)) or not isfinite(value) or not schema["minimum"] <= value <= schema["maximum"]:
            raise ValueError(path + " must be a finite bounded " + kind)
    elif kind == "boolean" and type(value) is not bool:
        raise ValueError(path + " must be boolean")
    elif kind == "string" and (not isinstance(value, str) or not schema["minLength"] <= len(value) <= schema["maxLength"]):
        raise ValueError(path + " must be a bounded identifier")


def validate(spec):
    raw, normalized = deepcopy(spec), deepcopy(spec)
    check(normalized, SCHEMA)
    ids = [e["id"] for e in normalized["entities"]]
    barrier_ids = [b["id"] for b in normalized["barriers"]]
    medium_ids = [m["id"] for m in normalized["media"]]
    if any(len(values) != len(set(values)) for values in (ids, barrier_ids, medium_ids)):
        raise ValueError("Duplicate entity, barrier or medium identifier")
    def entity(identifier):
        if identifier not in ids:
            raise ValueError("Unknown entity: " + identifier)
    def normal(value):
        if abs(hypot(*value)-1) > 1e-6:
            raise ValueError("Facing/wall normal must be a unit vector")
    for e in normalized["entities"]:
        normal(e["facing"])
        armor = e["sheet"].get("armor")
        if armor and set(armor) == {"class", "quality", "material"}:
            from .magic_equipment import AR, resolve_armor
            from .duel_schema import choice, number
            choice(armor["material"], tuple(AR), "armor material")
            choice(armor["class"], ("light", "medium", "heavy"), "armor class")
            number(armor["quality"], 1, 5, "armor quality", True)
            armor = resolve_armor(deepcopy(armor))
            e["sheet"]["armor"] = {**armor, "material": "boughsteel", "quality": armor["quality"] if armor["class"] == "heavy" else 1}
        fighter(e["sheet"])
        if armor:
            e["sheet"]["armor"] = armor
        if e.get("caster") is not None:
            caster(e["caster"], e["sheet"])
        if e["sheet"].get("shield") and ("shield_arc_degrees" not in e or "may_turn_shield" not in e):
            raise ValueError("A held shield needs explicit experimental arc and turning legality")
    for b in normalized["barriers"]:
        if b["classification"] == "magical":
            normal(b["normal"])
        else:
            entity(b["owner"])
        if b.get("wounds", 0) > b.get("max_wounds", 3):
            raise ValueError("Shield wounds exceed capacity")
    physical_owners = [b["owner"] for b in normalized["barriers"] if b["classification"] == "physical"]
    energy_owners = [b["owner"] for b in normalized["barriers"] if b["classification"] == "magical_energy"]
    if len(physical_owners) != len(set(physical_owners)) or len(energy_owners) != len(set(energy_owners)):
        raise ValueError("One physical held shield and one ordinary anchored energy shield per bearer")
    if set(physical_owners) != {e["id"] for e in normalized["entities"] if e["sheet"].get("shield")}:
        raise ValueError("Every carried shield requires exactly one explicit physical barrier condition")
    for event in normalized["events"]:
        entity(event["actor"])
        if event["kind"] in ("cast_wall", "prepare_wall"):
            normal(event["wall"]["normal"])
            if event["wall"]["id"] in barrier_ids:
                raise ValueError("Duplicate wall identifier")
            barrier_ids.append(event["wall"]["id"])
            if event["kind"] == "prepare_wall":
                if not all(k in event for k in ("trigger", "face_threat", "offset")):
                    raise ValueError("Prepared wall needs a predefined trigger and explicit deployment geometry")
                entity(event["trigger"]["entity"])
            elif any(k in event for k in ("trigger", "face_threat", "offset")):
                raise ValueError("Immediate wall cannot declare a prepared trigger")
        elif event["kind"] == "face":
            normal(event["normal"])
        elif event["kind"] == "attack":
            entity(event["target"])
            target_ids = [t["id"] for t in event["targets"]]
            if len(target_ids) != len(set(target_ids)):
                raise ValueError("An attack resolves each target at most once")
            for identifier in target_ids:
                entity(identifier)
            if event["delivery"] == "spell" and not all(k in event for k in ("implement_index", "actions", "mixed", "mana_rounding")):
                raise ValueError("Spell delivery requires explicit existing casting/resource settings")
            if event["origin"] == "medium" and (event["delivery"] != "spell" or event.get("medium") not in medium_ids):
                raise ValueError("Remote origins require a known medium and a spell")
            if event["origin"] == "caster" and "medium" in event:
                raise ValueError("Caster-origin attack cannot spend an unrelated remote medium")
            if "radius" in event:
                if not all(k in event for k in ("center", "threat_speed", "avoidance", "blast")):
                    raise ValueError("Area attack requires center, explicit avoidance and blast policies")
                p = event["avoidance"]
                if p["escape_score"] <= p["partial_score"]:
                    raise ValueError("Escape cutoff must exceed partial cutoff")
                if event["blast"]["policy"] == "wrap_fraction_test" and "wrap_fraction" not in event["blast"]:
                    raise ValueError("Blast wrap policy needs an explicit fraction")
            elif len(target_ids) != 1 or target_ids[0] != event["target"] or "ordinary_category" not in event["targets"][0]:
                raise ValueError("Single-target attack requires one matching target and ordinary difficulty")
            elif any(k in event for k in ("center", "threat_speed", "avoidance", "blast", "impact_barrier")):
                raise ValueError("Area-only fields require radius")
    return raw, normalized
