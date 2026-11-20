"""Opt-in scripted spatial encounter, one deterministic resolution per input.

This delivery foundation deliberately does not replace autonomous duel tactics,
elemental lifecycles or their frozen digests. Injury uses the existing physical
thresholds on actual sheets; 'delivery_only' exposes post-cover Power for a
future elemental adapter without pretending to run that adapter now.
"""
from copy import deepcopy
from dataclasses import asdict
from hashlib import sha256
from math import dist

from . import VERSION
from .duel_engine import Fighter
from .duel_equipment import shield_stats
from .duel_rules import PENETRATION, injury_stages
from .magic_equipment import armor_stats
from .engine import canonical
from .spatial import Barrier, contact, direction, exposure, faces, ice_wall, select_cover, route_attack, spell_origin
from .spatial_schema import validate
from .spellcasting import CastingResources, channel_cap, channel_limit, mp_cost, spell_power

RULESET = "spatial-1/shields-origins-area/conditional"


def snapshot(barrier):
    result = asdict(barrier)
    if barrier.classification == "magical_energy":
        for field in ("wounds", "max_wounds", "cover", "material"):
            result.pop(field)
    return result


class Scene:
    def __init__(self, spec):
        self.spec = spec
        self.entities = {e["id"]: deepcopy(e) for e in spec["entities"]}
        self.fighters = {key: Fighter(e["sheet"], i, 0) for i, (key, e) in enumerate(self.entities.items())}
        self.resources = {key: CastingResources(e["caster"]) for key, e in self.entities.items() if e.get("caster")}
        self.media = {m["id"]: deepcopy(m) for m in spec["media"]}
        self.barriers, self.prepared, self.group_interceptions = {}, {}, set()
        for b in spec["barriers"]:
            kind = b["classification"]
            if kind == "physical":
                owner = self.entities[b["owner"]]
                item = owner["sheet"].get("shield")
                if not item:
                    raise ValueError("Physical barrier owner must actually carry a shield")
                if b["max_wounds"] == 2 and (item["material"] != "boughsteel" or item["quality"] != 1 or b["defense_multiplier"] != .9):
                    raise ValueError("Junk track requires QI Boughsteel and exactly 90% final Defense")
                if b["max_wounds"] == 3 and b["defense_multiplier"] != 1:
                    raise ValueError("Unsupported material multiplier; use existing equipment table")
                rating_defense = shield_stats(item, owner["sheet"]["armor"])[0]
                barrier = Barrier(b["id"], kind, rating_defense*b["defense_multiplier"], list(owner["position"]),
                                  list(owner["facing"]), 0, 0, cover=2 if item["class"] == "heavy" else 1,
                                  wounds=b["wounds"], max_wounds=b["max_wounds"], material=item["material"], owner=b["owner"])
            elif kind == "magical_energy":
                owner = self.entities[b["owner"]]
                barrier = Barrier(b["id"], kind, b["defense_power"], list(owner["position"]), list(owner["facing"]),
                                  0, 0, owner=b["owner"], arc_degrees=b["arc_degrees"], expires=b["expires_after_owner_turns"])
            else:
                barrier = Barrier(b["id"], kind, b["defense_power"], list(b["center"]), list(b["normal"]),
                                  b["half_width"], b["half_height"], cover=b["cover"], wounds=b["wounds"],
                                  max_wounds=3, material=b["material"])
            self.barriers[barrier.id] = barrier

    def casting(self, event, reserve=False):
        key = event["actor"]
        actor, e = self.fighters[key], self.entities[key]
        r = self.resources.get(key)
        if not r or not actor.alive:
            raise ValueError("Casting requires an eligible living caster")
        index = event["implement_index"]
        index = None if index == -1 else index
        if index is not None and index >= len(e["caster"]["implements"]):
            raise ValueError("Unknown carried implement")
        actions = event["actions"]
        full = channel_limit(actor.attributes()["int"])
        if actor.actions_remaining < actions or channel_cap(full, actions, event["mixed"]) < 1:
            raise ValueError("Insufficient actions or Channel Limit")
        if r.channel_used+r.channel_reserved+1 > channel_cap(full, 2, event["mixed"]):
            raise ValueError("Channel Limit exhausted/reserved")
        if not r.can_pay(index, event["mana_rounding"]):
            raise ValueError("Insufficient finite MP/medium")
        pending = self.prepared.get(key)
        reserved_mp = pending["reserved_mp"] if pending else 0
        if r.mp < mp_cost(r.selected(index), event["mana_rounding"])+reserved_mp or r.available_medium() < 1+int(pending is not None):
            raise ValueError("Casting would spend resources reserved for a prepared defense")
        actor.actions_remaining -= actions
        if reserve:
            r.channel_reserved += 1
        else:
            r.pay(index, event["mana_rounding"])
            r.channel_used += 1
        return spell_power(actor.attributes(), r.selected(index), event["spell_policy"], "defense") if "spell_policy" in event else None

    def deploy(self, event, power, source=None):
        key, wall = event["actor"], event["wall"]
        owner = self.entities[key]
        center, normal = wall["center"], wall["normal"]
        if source is not None and event["face_threat"]:
            protected_id = event["trigger"]["entity"] if event["trigger"]["kind"] == "next_attack_against" else key
            protected = self.entities[protected_id]["position"]
            normal = direction(source, protected)
            if normal is None:
                raise ValueError("No legal incoming direction for prepared wall")
            center = [protected[0]+normal[0]*event["offset"], protected[1]+normal[1]*event["offset"], protected[2]]
        spell_origin(owner["position"], center, owner["attack_range"], placement_legal=wall["placement_legal"])
        b = ice_wall(wall["id"], power, wall["configuration"], center, normal, wall["half_width"], wall["half_height"],
                     owner=key, expires=self.fighters[key].turn+wall["duration_turns"])
        self.barriers[b.id] = b
        return {"event": "wall_deployed", "barrier": snapshot(b)}

    def triggers(self, attack, source):
        results = []
        if not attack["visible"]:
            return results
        for key, prepared in list(self.prepared.items()):
            event = prepared["event"]
            trigger = event["trigger"]
            matches = attack["actor"] == trigger["entity"] if trigger["kind"] == "next_attack_by" else trigger["entity"] in [t["id"] for t in attack["targets"]]
            if not matches:
                continue
            if not self.fighters[key].alive:
                continue
            r = self.resources[key]
            index = None if event["implement_index"] == -1 else event["implement_index"]
            if not r.can_pay(index, event["mana_rounding"]):
                continue
            # Deployment legality precedes expenditure. No hit outcome is known.
            results.append(self.deploy(event, prepared["power"], source))
            r.pay(index, event["mana_rounding"])
            r.channel_reserved -= 1
            r.channel_used += 1
            del self.prepared[key]
        return results

    def held(self, key, source, attack, barriers):
        e, actor = self.entities[key], self.fighters[key]
        if not e["guard_available"] or not actor.shield_ready(e["net_pressure"]):
            return []
        group = attack.get("simultaneous_group")
        if group and (key, group) in self.group_interceptions:
            return []
        results = []
        for b in barriers:
            if b.classification != "physical" or b.owner != key or b.broken:
                continue
            b.center = list(e["position"])
            # A permitted visible shield turn is distinct from torso orientation.
            normal = direction(source, e["position"]) if attack["visible"] and e["may_turn_shield"] else e["facing"]
            if normal and faces(e["position"], normal, e["shield_arc_degrees"], source):
                results.append(b)
        return results

    def attack(self, event):
        key = event["actor"]
        e, actor = self.entities[key], self.fighters[key]
        if not actor.alive or actor.offensive_used:
            raise ValueError("Actor is defeated or has already used this turn's attack")
        target = event.get("center", self.entities[event["target"]]["position"])
        if event["attack_range"] > e["attack_range"]:
            raise ValueError("Attack exceeds actor's declared legal range")
        medium = self.media.get(event.get("medium"))
        source = spell_origin(e["position"], target, event["attack_range"], event["origin"], medium,
                              event["perceive_target"], event["placement_legal"])
        if event["delivery"] == "spell":
            # Remote stock is real and finite. It supplies the same single cast
            # aliquot, rather than charging a second medium at the caster.
            r = self.resources.get(key)
            carried = list(r.medium) if r else None
            if medium and r:
                r.medium[-1] += 1
            try:
                self.casting(event)
            finally:
                if medium and r:
                    # This cast consumed its remote aliquot, not carried stock.
                    r.medium[:] = carried
            if medium:
                medium["units"] -= 1
        else:
            if actor.actions_remaining < 1:
                raise ValueError("Insufficient actions")
            actor.actions_remaining -= 1
        actor.offensive_used = True
        deployments = self.triggers(event, event.get("center", source))
        area = "radius" in event
        origin = event["center"] if area else source
        # Snapshot geometry/condition for simultaneous per-target blast exposure.
        barriers = deepcopy(list(self.barriers.values()))
        contacts = {}
        def hit_barrier(b, power):
            if b.id not in contacts:
                actual = self.barriers[b.id]
                energy_contact = event["damage"] == "magical_energy"
                policy = self.spec["energy_to_solid_policy"]
                if energy_contact and policy == "unresolved":
                    raise ValueError("Magical energy versus solid shield requires an explicit experimental policy")
                if energy_contact and policy == "absorb_no_wear_test":
                    multiplier = {"nullporcelain": 3, "glassweave": 1.75}.get(actual.material, 1)
                    defense = actual.defense*multiplier**2
                    contacts[b.id] = {"defense": defense, "wounds_inflicted": 0, "overflow": max(0, power-defense), "broken": False}
                else:
                    contacts[b.id] = contact(actual, power, event["form"], self.spec["shield_damage_policy"], self.spec["ceramic_conflict_policy"])
                if actual.classification == "physical":
                    self.fighters[actual.owner].shield_losses = 3 if actual.broken else actual.wounds
            return contacts[b.id]
        impact = event.get("impact_barrier")
        impact_geometry = None
        if impact:
            b = next((b for b in barriers if b.id == impact), None)
            if not b or not b.intersects(source, origin, endpoints=True):
                raise ValueError("Impact blast requires a real barrier contact along its incoming path")
            impact_geometry = b
            hit_barrier(b, event["power"])
        outputs = []
        for t in event["targets"]:
            entity, defender = self.entities[t["id"]], self.fighters[t["id"]]
            if not defender.alive:
                outputs.append({"target": t["id"], "outcome": "defeated", "delivered_power": 0})
                continue
            position = entity["position"]
            if area and dist(origin, position) > event["radius"]:
                outputs.append({"target": t["id"], "exposure": "escaped", "reason": "outside_area", "delivered_power": 0})
                continue
            outcome, fraction = exposure(defender.speeds()[1], event["threat_speed"], t["roll"], event["avoidance"]) if area else ("single", 1)
            candidates = self.held(t["id"], origin, event, barriers)
            cover = select_cover(barriers, origin, position, candidates)
            routing = "body" if area else route_attack(t["roll"], t["ordinary_category"], cover)
            power = event["power"]*fraction if routing != "miss" else 0
            shield_result = None
            if power and cover and (area or routing == "shield"):
                # A blast contacts each surface once at its full incident Power,
                # independent of the number/order of sheltered creatures.
                shield_result = hit_barrier(cover, event["power"] if area else power)
                if cover.classification == "physical" and event.get("simultaneous_group"):
                    self.group_interceptions.add((t["id"], event["simultaneous_group"]))
                if area:
                    policy = event["blast"]
                    if event["damage"] == "magical_energy" and self.spec["energy_to_solid_policy"] == "absorb_no_wear_test":
                        power = shield_result["overflow"]*fraction
                    elif policy["policy"] == "stop":
                        power = 0
                    elif policy["policy"] == "residual_on_break_test":
                        power = shield_result["overflow"]*fraction if shield_result["broken"] else 0
                    else:
                        power *= policy["wrap_fraction"]
                else:
                    power = shield_result["overflow"]
            # Impact propagation remains an explicit experiment, even if the
            # blast's chosen center lies beyond/inside the struck wall.
            if area and impact and impact_geometry.intersects(source, position) and (not cover or cover.id != impact):
                p, hit = event["blast"], contacts[impact]
                if p["policy"] == "stop":
                    power = 0
                elif p["policy"] == "residual_on_break_test":
                    power = min(power, hit["overflow"]*fraction) if hit["broken"] else 0
                else:
                    power *= p["wrap_fraction"]
            energy_absorbed = 0
            for b in barriers:
                if b.classification == "magical_energy" and b.owner == t["id"] and faces(position, entity["facing"], b.arc_degrees, origin):
                    absorbed = min(power, self.barriers[b.id].defense)
                    energy_absorbed += absorbed
                    power -= absorbed
            armor = entity["sheet"]["armor"]
            ar, armor_mr = (defender.armor_value(), 0) if armor and armor["material"] == "trufula" else armor_stats(armor)
            defense = defender.attributes()["end"]**2 + ((ar*(1-PENETRATION[event["form"]]))**2 if event["damage"] == "physical" else (armor_mr+entity["extra_mr"])**2)
            stages = injury_stages(power, defense) if power > 0 and event["damage"] != "delivery_only" else 0
            wounds = defender.receive_physical(stages) if event["damage"] == "physical" else defender.receive(stages)
            outputs.append({"target": t["id"], "exposure": outcome, "routing": routing, "origin": list(origin),
                            "cover": cover.id if cover else None, "shield_contact": shield_result,
                            "energy_absorbed": energy_absorbed, "delivered_power": power, "body_defense": defense, "wounds": wounds})
        return {"event": "attack", "origin": source, "absorption_range": event["attack_range"]/2 if event["delivery"] == "spell" else None,
                "area_origin": origin if area else None,
                "deployments": deployments, "targets": outputs, "contacts": contacts}

    def event(self, event):
        key, kind = event["actor"], event["kind"]
        actor = self.fighters[key]
        if kind == "attack":
            return self.attack(event)
        if kind in ("cast_wall", "prepare_wall"):
            if not event["qualified"] or self.entities[key].get("caster", {}).get("discipline") != "wakecraft":
                raise ValueError("Ice Wall requires an explicitly qualified Wakecrafter fixture")
            if key in self.prepared:
                raise ValueError("A defense is already prepared this turn")
            # Validate fixed placement before paying or reserving resources.
            spell_origin(self.entities[key]["position"], event["wall"]["center"], self.entities[key]["attack_range"], placement_legal=event["wall"]["placement_legal"])
            power = self.casting(event, reserve=kind == "prepare_wall")
            if kind == "cast_wall":
                return self.deploy(event, power)
            r = self.resources[key]
            item = r.selected(None if event["implement_index"] == -1 else event["implement_index"])
            self.prepared[key] = {"event": event, "power": power, "reserved_mp": mp_cost(item, event["mana_rounding"])}
            return {"event": "wall_prepared", "actor": key, "trigger": event["trigger"]}
        if kind == "start_turn":
            self.prepared.pop(key, None)
            actor.start()
            if key in self.resources:
                self.resources[key].start()
            for b in list(self.barriers.values()):
                if b.owner == key and b.expires is not None and actor.turn >= b.expires:
                    del self.barriers[b.id]
            return {"event": "start_turn", "actor": key}
        if not event["legal"] or not actor.alive:
            raise ValueError("Movement/facing requires explicit legal timing and a living actor")
        entity = self.entities[key]
        if kind == "move":
            if any(b.classification == "magical" and b.intersects(entity["position"], event["position"], endpoints=True) for b in self.barriers.values()):
                raise ValueError("A solid magical wall obstructs movement")
            entity["position"] = list(event["position"])
        else:
            entity["facing"] = list(event["normal"])
        return {"event": kind, "actor": key}


def simulate(spec, checkpoint):
    _, spec = validate(spec)
    if not checkpoint(0):
        return None
    scene = Scene(spec)
    events = []
    for event in spec["events"]:
        events.append(scene.event(event))
        if not checkpoint(0):
            return None
    result = {"ruleset": RULESET, "seed": spec["seed"], "trials": 1, "events": events,
              "barriers": {key: snapshot(b) for key, b in scene.barriers.items()},
              "entities": {key: {"wounds": a.wounds, "position": scene.entities[key]["position"],
                                   "mp": scene.resources[key].mp if key in scene.resources else None,
                                   "channel_used": scene.resources[key].channel_used if key in scene.resources else 0,
                                   "medium_units": scene.resources[key].available_medium() if key in scene.resources else None}
                           for key, a in scene.fighters.items()},
              "provenance": {"engine_version": VERSION, "model": "deterministic_scripted_spatial_delivery",
                             "canon_commit": "b45375ac8d2dd095f49c704f1bee51debe856dee",
                             "author_prompt": "Magical Shields, Attack Origins, and Area Combat; 2026-11-20",
                             "shield_damage_policy": spec["shield_damage_policy"],
                             "ceramic_conflict_policy": spec["ceramic_conflict_policy"],
                             "energy_to_solid_policy": spec["energy_to_solid_policy"],
                             "area_policies": [{"avoidance": e["avoidance"], "blast": e["blast"]} for e in spec["events"] if "radius" in e],
                             "status": "CONDITIONAL: explicit avoidance/blast/form-injury fixtures; not a balance result"}}
    result["simulation_sha256"] = sha256(canonical(result).encode()).hexdigest()
    return result if checkpoint(1) else None
