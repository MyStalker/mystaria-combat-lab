"""Bounded component feasibility and atomic resources; no combat approximation.

This numerical milestone never certifies complete catalogue or campaign legality.
No resources, costs, module ratings or manufacturing recipes are inferred.
"""
from copy import deepcopy
from fractions import Fraction
import re

from .engine import canonical
from .expressions import Evaluator, fail, validate as expression
from .spatial_schema import check
from .engineering_schema import ENGINE, VERSION, COLORS, LIMITS, PAYLOAD

UNSUPPORTED = [
    'Current character progression, Accuracy/Agility/Poise and cybernetic construction are not implemented in this milestone.',
    'Assembly feasibility is conditional on supplied requirements; material, Tempering, Mastercraft, mount, structure and catalogue legality are not certified.',
    'Composite Quality is an unrounded diagnostic over explicitly selected functional components; optional-component membership is not inferred.',
    'No combat scheduling, powered attacks, control transitions, shared Shimmer, spatial geometry, tactical policies or mission simulation.',
    'Resource transactions use declared accounting steps, not inferred combat turns or action costs; external refueling and servicing require explicit inputs.',
    'No live persistence migration, saved-job resume change or Windows deployment is part of this milestone.'
]


def named(items, path):
    """All dynamic names are bounded, unique and safe expression path segments."""
    result = {}
    for i, item in enumerate(items):
        key = item.get('id', item.get('name'))
        if not isinstance(key, str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,63}', key):
            fail(f'{path}[{i}]', 'identifier [A-Za-z][A-Za-z0-9_-]{0,63}')
        if key in result:
            fail(path, 'unique identifiers: ' + key)
        result[key] = item
    return result


def references(values, available, path):
    if len(values) != len(set(values)) or set(values) - set(available):
        fail(path, 'unique references to declared IDs')


def validate(payload):
    if len(canonical(payload).encode()) > 240000:
        fail('$', 'engineering payload <=240000 bytes')
    check(payload, PAYLOAD, '$')
    entities = named(payload['entities'], '$.entities')
    components = named(payload['components'], '$.components')
    assemblies = named(payload['assemblies'], '$.assemblies')
    pools = named(payload['pools'], '$.pools')
    named(payload['transactions'], '$.transactions')
    entries = sum(2 if op['kind'] == 'transfer' else 1 + len(op.get('waste', []))
                  for tx in payload['transactions'] for op in tx['operations'])
    if entries > LIMITS['ledger_entries']:
        fail('$.transactions', 'worst-case ledger entries <=4096; split the numerical evaluation')
    for entity in entities.values():
        if entity['controller']['entity'] not in entities:
            fail('$.entities.' + entity['id'] + '.controller.entity', 'declared controller entity')
    for entity in entities.values():
        p = '$.entities.' + entity['id']
        control = entity['controller']
        if control['entity'] not in entities:
            fail(p + '.controller.entity', 'declared controller entity')
        if control['mode'] in ('self', 'autonomous') and control['entity'] != entity['id']:
            fail(p + '.controller', 'self-owned controller for self/autonomous mode')
        if control['mode'] in ('occupied', 'remote', 'hybrid', 'prismind') and control['entity'] == entity['id']:
            fail(p + '.controller', 'distinct controller entity')
        if entity['kind'] == 'mechanical' and entity['hero']:
            fail(p + '.hero', 'no automatically heroic independent machine')
        references(entity['pool_ids'], pools, p + '.pool_ids')
        # Ownership cannot form cycles. Ownership grants no actions or attributes.
        seen = set(); current = entity['id']
        while entities[current]['controller']['entity'] != current:
            if current in seen:
                fail(p + '.controller', 'acyclic controller bindings')
            seen.add(current); current = entities[current]['controller']['entity']
    for pool in pools.values():
        if pool['owner'] not in entities or pool['id'] not in entities[pool['owner']]['pool_ids']:
            fail('$.pools.' + pool['id'] + '.owner', 'declared owner referencing its pool')
    assignments = {}
    for component in components.values():
        named(component['ratings'], '$.components.' + component['id'] + '.ratings')
    for assembly in assemblies.values():
        p = '$.assemblies.' + assembly['id']
        if assembly['owner'] not in entities:
            fail(p + '.owner', 'declared entity')
        references(assembly['component_ids'], components, p + '.component_ids')
        references(assembly['composite_component_ids'], assembly['component_ids'], p + '.composite_component_ids')
        named(assembly['context'], p + '.context')
        named(assembly['requirements'], p + '.requirements')
        for cid in assembly['component_ids']:
            assignment = (assembly['owner'], assembly['governing'])
            if cid in assignments and assignments[cid] != assignment:
                fail(p + '.component_ids', 'shared hardware has one owner and governing burden; split custody unsupported')
            assignments[cid] = assignment
        modules = named(assembly['modules'], p + '.modules')
        for module in modules.values():
            references(module['component_ids'], assembly['component_ids'], p + '.modules.component_ids')
            references(module['children'], modules, p + '.modules.children')
        heights = {}
        def visit(mid, active):
            if mid in active:
                fail(p + '.modules', 'acyclic submodules, maximum nesting 16')
            if mid not in heights:
                heights[mid] = 1 + max((visit(child, active | {mid}) for child in modules[mid]['children']), default=0)
            if heights[mid] > 16:
                fail(p + '.modules', 'acyclic submodules, maximum nesting 16')
            return heights[mid]
        for mid in modules:
            visit(mid, set())
        links = set()
        for link in assembly['connections']:
            key = (link['source'], link['target'], link['kind'])
            if link['source'] not in modules or link['target'] not in modules or key in links or link['source'] == link['target']:
                fail(p + '.connections', 'unique connections between distinct declared modules')
            links.add(key)
    if set(assignments) != set(components):
        fail('$.components', 'every installed component referenced by an assembly; spare inventory unsupported')
    last_step = -1
    for transaction in payload['transactions']:
        p = '$.transactions.' + transaction['id']
        if transaction['actor'] not in entities or transaction['step'] < last_step:
            fail(p, 'declared actor and nondecreasing accounting steps')
        last_step = transaction['step']
        for operation in transaction['operations']:
            refs = [operation[k] for k in ('pool', 'source', 'target') if k in operation]
            refs += [w['pool'] for w in operation.get('waste', [])]
            if any(pid not in pools for pid in refs):
                fail(p, 'declared resource pools')
            if any(pid not in entities[transaction['actor']]['pool_ids'] for pid in refs):
                fail(p, 'explicit actor access to each referenced pool')
            for pid in (operation[k] for k in ('pool', 'source', 'target') if k in operation):
                if operation['color'] not in pools[pid]['colors']:
                    fail(p, 'compatible resource color')
            for waste in operation.get('waste', []):
                if pools[waste['pool']]['kind'] != 'hex_cell' or waste['color'] not in pools[waste['pool']]['colors']:
                    fail(p, 'compatible Hex-Cell for generated waste')
            if operation['kind'] == 'transfer':
                if operation['source'] == operation['target'] or pools[operation['source']]['unit'] != pools[operation['target']]['unit']:
                    fail(p, 'distinct resource pools with matching units')
            if operation['kind'] == 'service' and pools[operation['pool']]['kind'] != 'hex_cell':
                fail(p, 'servicing removes waste from a Hex-Cell')
    return entities, components, assemblies, pools


def construction(payload, entities, components, assemblies):
    receipts = []
    budget = [LIMITS['expression_steps']]
    owner_sets = {eid: {k: set() for k in ('weight', 'handling', 'installed')} for eid in entities}
    for assembly in assemblies.values():
        selected = [components[cid] for cid in assembly['component_ids']]
        totals = dict(finished_weight=sum(c['finished_weight'] for c in selected),
                      stock_consumed=sum(c['stock_consumed'] for c in selected),
                      abstract_cost=sum(c['abstract_cost'] for c in selected))
        context = {'assembly.' + k: v for k, v in totals.items()}
        context.update({'owner.' + x['name']: x['value'] for x in assembly['context']})
        for component in selected:
            context.update({'component.' + component['id'] + '.' + k: component[k]
                            for k in ('quality', 'finished_weight', 'stock_consumed', 'abstract_cost')})
            for rating in component['ratings']:
                context['component.' + component['id'] + '.rating.' + rating['name']] = rating['value']
        checks = []
        for requirement in assembly['requirements']:
            p = '$.assemblies.' + assembly['id'] + '.requirements.' + requirement['name']
            expression(requirement['expression'], set(context), p)
            evaluator = Evaluator(context, budget=budget)
            value = evaluator.evaluate(requirement['expression'], p)
            if type(value) is not bool:
                fail(p, 'Boolean requirement result')
            checks.append(dict(name=requirement['name'], passed=value,
                               expression=deepcopy(requirement['expression']),
                               references={k: context[k] for k in sorted(expression(requirement['expression'], set(context), p))},
                               provenance=deepcopy(requirement['provenance'])))
        quality = sum(components[cid]['quality'] for cid in assembly['composite_component_ids']) / len(assembly['composite_component_ids'])
        governing = assembly['governing']
        owner_sets[assembly['owner']][governing].update(assembly['component_ids'])
        receipts.append(dict(id=assembly['id'], owner=assembly['owner'], governing=governing,
            **totals, shared_weight_charge=totals['finished_weight'] if governing == 'weight' else 0,
            handling_requirement=totals['finished_weight'] if governing == 'handling' else 0,
            installed_physical_weight=totals['finished_weight'] if governing == 'installed' else 0,
            composite_quality_unrounded=quality, component_ids=list(assembly['component_ids']),
            modules=deepcopy(assembly['modules']), connections=deepcopy(assembly['connections']),
            checks=checks, feasible=all(x['passed'] for x in checks),
            failure_reasons=[x['name'] for x in checks if not x['passed']]))
    owner_burdens = []
    for eid, sets in owner_sets.items():
        weights = {k: sum(components[cid]['finished_weight'] for cid in sorted(ids)) for k, ids in sets.items()}
        owner_burdens.append(dict(entity=eid, shared_weight_charge=weights['weight'],
            handling_hardware_weight=weights['handling'], installed_physical_weight=weights['installed'],
            note='Handling is checked per assembly, never summed into shared Weight. Installed Weight still needs actual support qualification.'))
    return dict(assemblies=receipts, owners=owner_burdens, components=deepcopy(list(components.values())),
        unique_component_count=len(components), physical_weight=sum(c['finished_weight'] for c in components.values()),
        stock_consumed=sum(c['stock_consumed'] for c in components.values()),
        abstract_cost=sum(c['abstract_cost'] for c in components.values()),
        cost_unit='abstract experimental budget units; no silver/Gem conversion',
        feasible=all(r['feasible'] for r in receipts), catalogue_legality_certified=False,
        expression_steps=LIMITS['expression_steps'] - budget[0])


class ResourceNetwork:
    """Exact decimal-input accounting with per-step rate limits and rollback.

    Fractions prevent a nominal 0.3-MP supply failing its third 0.1-MP draw.
    State is local to one numerical evaluation. No database or live queue access.
    """
    def __init__(self, pools, entities):
        self.definitions = deepcopy(pools)
        self.entities = entities
        self.amounts = {}
        self.discharge_used = {pid: Fraction(0) for pid in pools}
        self.recharge_used = dict(self.discharge_used)
        self.step = -1
        self.ids = set()
        for pid, pool in pools.items():
            references(pool['colors'], COLORS, '$.pools.' + pid + '.colors')
            color_ids = [c['color'] for c in pool['contents']]
            references(color_ids, pool['colors'], '$.pools.' + pid + '.contents')
            expected = 'Hex' if pool['kind'] == 'hex_cell' else 'count' if pool['kind'] == 'consumable' else 'MP'
            if pool['unit'] != expected:
                fail('$.pools.' + pid + '.unit', expected)
            self.amounts[pid] = {color: Fraction(0) for color in pool['colors']}
            self.amounts[pid].update({c['color']: self.exact(c['amount']) for c in pool['contents']})
            if sum(self.amounts[pid].values()) > self.exact(pool['capacity']):
                fail('$.pools.' + pid + '.contents', 'shared multicolor capacity')

    @staticmethod
    def exact(value):
        return Fraction(str(value))

    def execute(self, transaction):
        if transaction['id'] in self.ids or transaction['step'] < self.step:
            fail('$.transactions', 'unique IDs and nondecreasing accounting steps')
        if transaction['actor'] not in self.entities:
            fail('$.transactions.actor', 'declared entity')
        self.ids.add(transaction['id'])
        if transaction['step'] != self.step:
            self.discharge_used = {pid: Fraction(0) for pid in self.definitions}
            self.recharge_used = dict(self.discharge_used)
            self.step = transaction['step']
        amounts = deepcopy(self.amounts)
        discharge = dict(self.discharge_used); recharge = dict(self.recharge_used)
        entries = []

        def change(pid, color, value, direction, reason):
            p = '$.transactions.' + transaction['id'] + '.' + str(pid)
            if pid not in self.definitions:
                fail(p, 'declared resource pool')
            if pid not in self.entities[transaction['actor']]['pool_ids']:
                fail(p, 'explicit actor access to resource pool')
            if color not in amounts[pid]:
                fail(p + '.color', 'compatible stored color')
            pool = self.definitions[pid]
            before = amounts[pid][color]
            if direction == 'out':
                if before < value or discharge[pid] + value > self.exact(pool['discharge']):
                    fail(p, 'sufficient balance and remaining discharge')
                amounts[pid][color] -= value; discharge[pid] += value
            else:
                if sum(amounts[pid].values()) + value > self.exact(pool['capacity']) or recharge[pid] + value > self.exact(pool['recharge']):
                    fail(p, 'shared capacity and remaining recharge/containment intake')
                amounts[pid][color] += value; recharge[pid] += value
            entries.append(dict(pool=pid, color=color, direction=direction, amount=float(value),
                                before=float(before), after=float(amounts[pid][color]), reason=reason))

        try:
            for op in transaction['operations']:
                value = self.exact(op['amount'])
                if op['kind'] == 'transfer':
                    src, dst = op['source'], op['target']
                    if src == dst or src not in self.definitions or dst not in self.definitions:
                        fail('$.transactions.transfer', 'two distinct existing resource pools')
                    if self.definitions[src]['unit'] != self.definitions[dst]['unit']:
                        fail('$.transactions.transfer', 'matching resource units; no implicit conversion')
                    change(src, op['color'], value, 'out', 'transfer')
                    change(dst, op['color'], value, 'in', 'transfer')
                elif op['kind'] == 'consume':
                    change(op['pool'], op['color'], value, 'out', 'consume')
                    for waste in op['waste']:
                        if waste['pool'] not in self.definitions or self.definitions[waste['pool']]['kind'] != 'hex_cell':
                            fail('$.transactions.waste', 'declared Hex-Cell containment')
                        change(waste['pool'], waste['color'], self.exact(waste['amount']), 'in', 'generated_waste')
                elif op['kind'] == 'refuel':
                    change(op['pool'], op['color'], value, 'in', 'external_supply:' + op['supply_label'])
                else:
                    if op['pool'] not in self.definitions or self.definitions[op['pool']]['kind'] != 'hex_cell':
                        fail('$.transactions.service', 'Hex-Cell; ordinary resource use is consume')
                    change(op['pool'], op['color'], value, 'out', 'servicing:' + op['service_label'])
        except ValueError as error:
            return dict(id=transaction['id'], step=self.step, actor=transaction['actor'], reason=transaction['reason'],
                        committed=False, failure_reason=str(error), entries=[])
        self.amounts = amounts; self.discharge_used = discharge; self.recharge_used = recharge
        return dict(id=transaction['id'], step=self.step, actor=transaction['actor'], reason=transaction['reason'],
                    committed=True, failure_reason=None, entries=entries)

    def snapshot(self):
        return [dict(id=pid, unit=self.definitions[pid]['unit'],
                     contents=[dict(color=c, amount=float(v)) for c, v in colors.items()],
                     total=float(sum(colors.values())), discharge_used=float(self.discharge_used[pid]),
                     recharge_used=float(self.recharge_used[pid])) for pid, colors in self.amounts.items()]


def evaluate(payload):
    """Mode I only: no RNG, hidden live state, queue writes or inferred recovery."""
    entities, components, assemblies, pools = validate(payload)
    receipt = construction(payload, entities, components, assemblies)
    ledger = ResourceNetwork(pools, entities)
    transactions = [ledger.execute(tx) for tx in payload['transactions']]
    totals = {unit: dict(consumed=Fraction(0), transferred=Fraction(0), external_supplied=Fraction(0), generated_waste=Fraction(0), serviced=Fraction(0))
              for unit in ('MP', 'Hex', 'count')}
    for tx in transactions:
        for entry in tx['entries']:
            reason = entry['reason']
            key = ('consumed' if reason == 'consume' else
                   'transferred' if reason == 'transfer' and entry['direction'] == 'out' else
                   'external_supplied' if reason.startswith('external_supply:') else
                   'generated_waste' if reason == 'generated_waste' else
                   'serviced' if reason.startswith('servicing:') else None)
            if key:
                totals[pools[entry['pool']]['unit']][key] += ledger.exact(entry['amount'])
    totals = {unit: {key: float(value) for key, value in values.items()} for unit, values in totals.items()}
    from .training_batch import source_provenance
    from hashlib import sha256
    result = dict(engine=ENGINE, milestone=VERSION, config_version=1, mode='numerical',
        configuration=deepcopy(payload), configuration_sha256=sha256(canonical(payload).encode()).hexdigest(),
        provenance=source_provenance(), construction=receipt, entities=deepcopy(payload['entities']),
        transactions=transactions, resources=ledger.snapshot(), resource_totals=totals,
        limits=dict(LIMITS), unsupported=list(UNSUPPORTED),
        resource_failures=sum(not x['committed'] for x in transactions),
        canonical_defaults_inferred=False, computational_work=dict(expression_steps=receipt['expression_steps'],
        transactions=len(transactions), operations=sum(len(tx['operations']) for tx in payload['transactions'])))
    if len(canonical(result).encode()) > LIMITS['result_bytes']:
        fail('$', 'result <=1048576 bytes; split the numerical evaluation')
    return result
