"""Source-qualified enhancement receipts and native direct-packet transactions.

Old engines remain frozen. The two packet entrypoints below deliberately retain
the native direct resolvers, with instance-local rating/type/cost qualification.
"""
from copy import copy, deepcopy
from math import floor
from .engine import canonical
from .expressions import fail
from .spatial_schema import check
from .hp_hostile import Session as HostileSession, prepare as old_prepare, UNSUPPORTED as OLD_GAPS
from .hp_launcher import Session as LauncherSession
from .hp_spatial import F
from .hp_barrier import BR, COST
from .character_rules import commit_action
from .encounters import encounter
from .encounter_random import Rolls
from .powered_jobs import digest
from .research_jobs import patch
from .hp_projector_schema import ENGINE, MILESTONE, LIMITS, SCENE, PLAN
FACTORS = {'amplifier': (F('1.5'), F('1.5')), 'economizer': (F('.9'), F('.75')), 'dual_field': (F(1), F(2))}
# Author decision December 10, 2026: the approved Fabricator Amplifier x Economizer
# multiplicative interaction extends to Barrier Projectors (BR 1.5 x .9, cost 1.5 x .75).
FACTORS['amplifier+economizer'] = tuple(a * b for a, b in zip(FACTORS['amplifier'], FACTORS['economizer']))
COMBINED = 'amplifier_times_economizer_multiplicative_author_approved_2026_12_10'
RATINGS = {'amplifier': {'br_multiplier': 1.5, 'cost_multiplier': 1.5}, 'economizer': {'br_multiplier': 0.9, 'cost_multiplier': 0.75}, 'field_shaper': {'free_mode': 1}}
CLASSES = {'amplifier': 'amplifier', 'economizer': 'economizer', 'dual_field': 'barrier_projector', 'field_shaper': 'field_shaper'}
HANDHELD_WEIGHT = {'amplifier': F('.5'), 'economizer': F('.25'), 'field_shaper': F('.5')}
QUALITY_WEIGHT = tuple(map(F, ('.5', '1', '1.5', '2', '2.5', '3', '3')))
UNSUPPORTED = list(OLD_GAPS) + ['This mode admits one output/cost attachment (Amplifier OR Economizer OR second dual Emitter), plus optional Field Shaper. The author-approved stacking policy also admits one Amplifier with one Economizer, multiplied (BR 1.35x, cost 1.125x); any other output combination, including a dual Emitter with either module, rejects.', 'All attachments require actual separately counted same-Quality handheld hardware in the same equipped item. Complete manufacturing recipes, final attachment Weight/prices and anatomy remain conditional.', 'Field Shaper is required for the inherited once-before-paid-actions free switch test. Dual hardware always protects both types and pays double; no free half-cost single-mode fallback.', 'No Collimated/area packets, multiple fields, Stabilizer disruption checks, Hardlight or physical-shield ordering are added.']

def bounded(value, shape):
    if len(canonical(value).encode()) > LIMITS['payload_bytes']:
        fail('$', 'bounded enhanced projector request')
    check(value, shape, '$')

class Session(HostileSession):

    def __init__(self, data, budget=None):
        bounded(data, SCENE)
        super().__init__(data['hostile'], budget)
        self.projector_scene = deepcopy(data)
        self.devices = deepcopy(data['devices'])
        self.output_device = None
        self.has_shaper = False
        used = set()
        kinds = set()
        b = next(iter(self.barriers.values()))
        q = self.components[b['component']]['quality']
        equipped = {cid for x in self.scene['loadouts'] if x['actor'] == b['body'] and x['equipment'] == b['equipment'] for aid in x['assemblies'] for cid in self.assemblies[aid]['component_ids']}
        for d in self.devices:
            c = self.components.get(d['component'])
            a = self.assemblies.get(d['assembly'])
            kind = d['kind']
            if kind in kinds or d['component'] in used:
                fail('$.devices', 'unique actual attachment kinds and components')
            if c is None or c['classification'] != CLASSES[kind] or c['size'] != 'handheld' or (c['quality'] != q) or (c['finished_weight'] <= 0):
                fail('$.devices', 'actual positive-Weight same-size/Quality enhancement hardware')
            expected = {'br': BR[q], 'mp': COST[q]} if kind == 'dual_field' else RATINGS[kind]
            if self.ratings(c['id']) != expected:
                fail('$.devices', 'exact sourced attachment ratings; no arbitrary output/cost override')
            if kind in HANDHELD_WEIGHT and F(c['finished_weight']) != HANDHELD_WEIGHT[kind] * QUALITY_WEIGHT[q]:
                fail('$.devices', 'approved working handheld module Weight and Quality multiplier')
            if a is None or a['owner'] != b['body'] or a['component_ids'] != [c['id']] or (d['assembly'] == b['assembly']):
                fail('$.devices', 'distinct owned one-component attachment assembly')
            if not any((x['actor'] == b['body'] and x['equipment'] == b['equipment'] and ({b['assembly'], d['assembly']} <= set(x['assemblies'])) for x in self.scene['loadouts'])):
                fail('$.devices', 'same equipped item pays actual complete attachment burden')
            if any((c['id'] in other['component_ids'] for aid, other in self.assemblies.items() if aid != d['assembly'])):
                fail('$.devices', 'attachment cannot reuse actual functional hardware')
            if kind == 'field_shaper':
                self.has_shaper = True
            elif self.output_device is not None:
                if data['policy']['stacking'] != COMBINED or {self.output_device, kind} != {'amplifier', 'economizer'}:
                    fail('$.devices', 'one output/cost attachment; unresolved multi-output stacking')
                self.output_device = 'amplifier+economizer'
            else:
                self.output_device = kind
            kinds.add(kind)
            used.add(c['id'])
        actual = {cid for cid in equipped if self.components[cid]['classification'] in set(CLASSES.values()) and cid != b['component']}
        if actual != used:
            fail('$.devices', 'every actual equipped enhancement or second emitter must be bound exactly once')

    def fresh(self):
        s = super().fresh()
        s.__class__ = Session
        s.bind_receivers()
        return s

    def field_rating(self, b):
        return F(BR[self.components[b['component']]['quality']]) * FACTORS.get(self.output_device, (F(1), F(1)))[0]

    def field_cost(self, b):
        return F(COST[self.components[b['component']]['quality']]) * FACTORS.get(self.output_device, (F(1), F(1)))[1]

    def matches_field(self, b, kind):
        return kind in ('physical', 'energy') and (self.output_device == 'dual_field' or kind == ('physical' if self.barrier_states[b['id']]['mode'] == 'kinetic' else 'energy'))

    def preview_barrier(self, bid):
        out = super().preview_barrier(bid)
        b = self.barrier(bid)
        out.update(br=float(self.field_rating(b)), mp_per_upkeep_and_hit=float(self.field_cost(b)), types=['physical', 'energy'] if self.output_device == 'dual_field' else ['physical' if self.barrier_states[bid]['mode'] == 'kinetic' else 'energy'], attachments=deepcopy(self.devices), free_mode_hardware=self.has_shaper)
        return out

    def control_barrier(self, e):
        if e['kind'] == 'barrier_mode' and self.output_device == 'dual_field':
            return dict(committed=False, reason='dual Emitter already protects both types; no single-mode cost fallback')
        if e['kind'] == 'barrier_mode' and e['free'] and (not self.has_shaper):
            return dict(committed=False, reason='actual equipped Field Shaper required for free mode switching')
        return super().control_barrier(e)

    def attack(self, e):
        return self.direct_field(e['body'], e['target'], lambda: self.weapon_packet(e))

    def condition_attack(self, e):
        return self.direct_field(self.packet(e['source'])['body'], e['target'], lambda: self.status_packet(e))

    def resolve(self, e):
        out = super().resolve(e)
        out['engine'] = ENGINE
        return out

    def snapshot(self):
        out = super().snapshot()
        if hasattr(self, 'projector_scene'):
            out['projector'] = dict(devices=deepcopy(self.devices), policy=deepcopy(self.projector_scene['policy']))
        return out

    def pay_barrier(self, b, identifier):
        amount = self.field_cost(b)
        pid = b['hex_cell']
        p = self.pools[pid]
        capture = max(F(0), 1 - F(max(0, self.components[b['codex']]['quality'] - self.components[b['filter']]['quality'])) / 3)
        used = self.network.recharge_used[pid] if self.network.step == self.round else F(0)
        room = min(F(p['capacity']) - sum(self.network.amounts[pid].values()), F(p['recharge']) - used)
        contained = max(F(0), min(amount * capture, room))
        escaped = amount - contained
        tx = self.network.execute(dict(id=identifier, step=self.round, actor=b['body'], reason='actual projector MP and Hex', operations=[dict(kind='consume', pool=b['codex'], color=b['color'], amount=float(amount), waste=[dict(pool=pid, color='neutral', amount=float(contained))] if contained else [])]))
        if tx['committed']:
            self.metrics[b['body']]['mp_spent'] += float(amount)
            self.metrics[b['body']]['barrier_mp_spent'] += float(amount)
        return dict(tx, mp=float(amount) if tx['committed'] else 0, escaped_hex=float(escaped) if tx['committed'] else 0)

    def weapon_packet(self, e):
        if e['anchor'] is not None:
            fail('$.scope', 'structural Anchor/barrier interaction is unsupported')
        self.refresh_links()
        b = next((b for b in self.barriers.values() if self.barrier_states[b['id']]['active'] and self.barrier_states[b['id']]['target'] == e['target']), None)
        w = self.weapons.get(e['weapon'])
        receipt = None
        context = None
        if b is not None and w is not None and (w['owner'] == e['body']) and (e['body'] != e['target']) and self.alive(e['body']) and self.alive(e['target']):
            mode = self.barrier_states[b['id']]['mode']
            if self.matches_field(b, w['damage_type']):
                source = self.interface(e['body'], w)
                receiver = self.interface(e['target'])
                pid = w['profile'] if e['body'] in self.characters else w['id']
                p = next((p for p in source['profiles'] if p['id'] == pid))
                action = dict(id=e['id'], turn=self.round, actor=e['body'], target=e['target'], profile=pid, permission=p['permission_ids'][0], effect='damage', actions=e['actions'], geometry_confirmed=e['access_confirmed'], mana_source='external' if w['mp'] else 'none', mana_investment=w['mp'], full_channel_limit=0, minimum_one_mp_eligible=False, roll=e['roll'], confirmation=e['confirmation'])
                check_result, _ = commit_action(action, source, receiver, self.budget(e['actor']))
                if check_result['commitment_legal'] and check_result['hit']:
                    tx = self.pay_barrier(b, e['id'] + '_intercept')
                    raw = F(check_result['raw_damage'])
                    rating = self.field_rating(b)
                    receipt = dict(barrier=b['id'], target=e['target'], eligible=True, paid=tx['committed'], transaction=tx, raw_before=float(raw), raw_after=float(max(F(0), raw - rating)) if tx['committed'] else float(raw))
                    if tx['committed']:
                        context = dict(body=e['body'], weapon=w['id'], raw_after=receipt['raw_after'])
                        self.metrics[b['body']]['barrier_intercepts'] += 1
                        self.metrics[b['body']]['barrier_raw_prevented'] += float(min(raw, rating))
        self.barrier_raw_context = context
        try:
            result = LauncherSession.attack(self, e)
        finally:
            self.barrier_raw_context = None
        if not result['committed'] and receipt is not None:
            receipt = dict(eligible=False, paid=False, reason='attack did not commit; candidate interception rolled back')
        result['barrier_interception'] = receipt
        return result

    def status_packet(self, e):
        p = self.packet(e['source'])
        s = p['source']
        body = p['body']
        target = e['target']
        w = p['weapon']
        b = self.field_at(target)
        receipt = None
        source = self.interface(body, w)
        receiver = self.interface(target)
        pid = w['id'] if p['mounted'] else s['profile']
        profile = next((x for x in source['profiles'] if x['id'] == pid))
        cost = w['mp'] if p['mounted'] else s['cost']
        frayed = not p['mounted'] and s['fuel'] == 'frayed_stitches'
        action = dict(id=e['id'], turn=self.round, actor=body, target=target, profile=pid, permission='hardware' if p['mounted'] else s['permission'], effect='damage', actions=e['actions'], geometry_confirmed=e['access_confirmed'], mana_source='external' if p['mounted'] or frayed else 'personal', mana_investment=cost, full_channel_limit=0 if p['mounted'] else floor(F(self.characters[body]['attributes']['effective']['int']) * F(self.policy['channel_per_int'])), minimum_one_mp_eligible=False, roll=e['roll'], confirmation=e['confirmation'])
        checked, _ = commit_action(action, source, receiver, self.budget(e['actor']))
        ctx = None
        if b is not None and checked['commitment_legal'] and checked['hit']:
            typ = 'physical' if self.barrier_states[b['id']]['mode'] == 'kinetic' else 'energy'
            dmg = self.matches_field(b, p['damage_type'])
            status = self.matches_field(b, p['binding']['status_type'])
            if dmg or status:
                tx = self.pay_barrier(b, 'ci_' + digest([e['id'], e['source'], target]))
                rating = self.field_rating(b)
                raw = F(checked['raw_damage'])
                ap = w['ap'] if p['mounted'] else profile['fixed_ap']
                mit = max(F(0), F(receiver['stats']['armor']) - F(ap)) if p['damage_type'] == 'physical' else F(receiver['stats']['energy_resistance'])
                ctx = dict(target=target, status=s['status'], owner=b['body'], paid=tx['committed'], br=rating, raw=raw, mitigation=mit, critical_factor=2 if checked['critical_confirmed'] else 1, damage_eligible=dmg, status_eligible=status, damage_used=False, applications=[])
                receipt = dict(barrier=b['id'], target=target, paid=tx['committed'], transaction=tx, damage_eligible=dmg, status_eligible=status, damage_raw_before=float(raw) if p['damage_type'] else None, damage_raw_after=float(max(F(0), raw - rating)) if tx['committed'] and dmg else float(raw) if p['damage_type'] else None)
                if tx['committed']:
                    self.metrics[b['body']]['barrier_intercepts'] += 1
                    self.metrics[b['body']]['barrier_condition_intercepts'] += 1
                    if dmg:
                        self.metrics[b['body']]['barrier_raw_prevented'] += float(min(raw, rating))
        self.interception_context = ctx
        try:
            result = LauncherSession.condition_attack(self, e)
            if ctx is not None:
                if 'binding_restore' in ctx:
                    if ctx['binding_restore'] is None:
                        self.conditions[target].entries.pop('binding', None)
                    else:
                        self.conditions[target].entries['binding'] = ctx['binding_restore']
                if receipt is not None:
                    receipt['status_packets'] = deepcopy(ctx['applications'])
                if ctx['applications'] and (not any((a['after'] for a in ctx['applications']))):
                    result['affected'] = []
                if ctx['applications'] and 'buildup' in result:
                    result['native_buildup'] = result['buildup']
                    result['buildup'] = ctx['applications'][0]['after']
        finally:
            self.interception_context = None
        if not result['committed'] and receipt is not None:
            receipt = dict(paid=False, reason='uncommitted source attack; interception rolled back')
        result['barrier_interception'] = receipt
        return result

def trial(template, data, seed, index, max_rounds, trace, pulse):
    bound = copy(template)
    scenario = data['hostile']['interception']['projection']['barrier']['launcher']['area']['spatial']['encounter']
    bound.rolls = Rolls(seed, index, scenario['teams'])
    return encounter(bound, scenario, seed, index, max_rounds, trace, pulse)

def prepare(plan):
    bounded(plan, PLAN)
    rows = []
    work = 0
    size = len(canonical(plan).encode()) + 65536
    budget = [LIMITS['construction_steps']]
    if len({c['label'] for c in plan['cases']}) != len(plan['cases']) or plan['trials'] * len(plan['cases']) > LIMITS['encounters']:
        fail('$.plan', 'unique bounded enhanced projector cases')
    for case in plan['cases']:
        data = patch(plan['base'], case['changes'])
        s = Session(data, budget)
        baseline, bw = old_prepare(dict(plan, base=data['hostile'], cases=[dict(label=case['label'], changes=[])]))
        extra = plan['max_rounds'] * len(s.entities) * 1024 + len(s.devices) * 1024
        work += bw + plan['trials'] * extra
        receipts = dict(baseline[0]['receipts'], projector=s.preview_field(next(iter(s.barriers))), enhancement_policy=deepcopy(data['policy']), unsupported=list(UNSUPPORTED))
        size += len(canonical(receipts).encode()) + 131072 + plan['trials'] * 128 + plan['trace_trials'] * (LIMITS['trace_bytes'] + len(canonical(s.snapshot()).encode()) + plan['max_rounds'] * len(s.entities) * 2048)
        rows.append(dict(label=case['label'], data=data, template=s, receipts=receipts))
    if work > plan['max_work'] or size > LIMITS['result_bytes']:
        fail('$.plan', 'bounded combined enhancement work and stored result')
    return (rows, work)
