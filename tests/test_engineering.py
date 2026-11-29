"""4.1-M1 numerical contracts; these fixtures do not claim full combat legality."""
from copy import deepcopy
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import uuid4
import json
import os
import subprocess
import sys
import unittest

from combat_lab import mcp, store
from combat_lab.engine import canonical
from combat_lab.engineering import evaluate
from combat_lab.engineering_schema import schema

ROOT = Path(__file__).resolve().parent.parent
PROVENANCE = dict(status='experimental', source='explicit numerical test fixture')


def entity(eid='pilot', kind='biological', pools=None):
    return dict(id=eid, team='allies', kind=kind, hero=kind != 'mechanical',
                controller=dict(mode='autonomous' if kind == 'mechanical' else 'self', entity=eid),
                pool_ids=pools or [])


def pool(pid='codex', kind='codex', capacity=90, contents=90, rate=90):
    return dict(id=pid, owner='pilot', kind=kind,
                unit='Hex' if kind == 'hex_cell' else 'count' if kind == 'consumable' else 'MP',
                capacity=capacity, discharge=rate, recharge=rate, colors=['red'],
                contents=[dict(color='red', amount=contents)], provenance=deepcopy(PROVENANCE))


def component(cid='body', weight=5, quality=1):
    return dict(id=cid, material='Boughsteel', quality=quality, size='handheld',
                classification='body', finished_weight=weight, stock_consumed=weight * 3,
                abstract_cost=weight * 10, ratings=[], provenance=deepcopy(PROVENANCE))


def assembly(aid='weapon', ids=None, governing='handling'):
    ids = ids or ['body']
    return dict(id=aid, owner='pilot', governing=governing, component_ids=ids,
                composite_component_ids=ids, modules=[], connections=[], requirements=[], context=[])


def config():
    return dict(config_version=1, mode='numerical', entities=[entity()],
                components=[], assemblies=[], pools=[], transactions=[])


def draw(amount, pid='codex', waste=None):
    return dict(kind='consume', pool=pid, color='red', amount=amount, waste=waste or [])


def tx(tid='attack', amount=9, step=0, operations=None, actor='pilot'):
    return dict(id=tid, step=step, actor=actor, reason='declared numerical expenditure',
                operations=operations if operations is not None else [draw(amount)])


def fueled():
    p = config(); p['pools'] = [pool()]; p['entities'][0]['pool_ids'] = ['codex']
    return p


def request(action, payload=None):
    return dict(experiment_id=str(uuid4()), experiment_type='hp_d20_duel_v1', seed=0, trials=1,
                configuration=dict(schema_version=4, ruleset='research-1',
                    request=dict(api_version=1, action=action, payload=payload or {})))


class ConstructionTests(unittest.TestCase):
    def test_shared_members_and_raw_stock_do_not_duplicate_finished_burden(self):
        p = config(); p['components'] = [component(), component('controller', 1, 3)]
        a = assembly(ids=['body', 'controller']); p['assemblies'] = [a]
        a['modules'] = [dict(id='drive', component_ids=['body', 'controller'], children=['sensor']),
                        dict(id='sensor', component_ids=['controller'], children=[])]
        a['connections'] = [dict(source='drive', target='sensor', kind='data')]
        r = evaluate(p)['construction']; receipt = r['assemblies'][0]
        self.assertEqual(r['unique_component_count'], 2)
        self.assertEqual(receipt['finished_weight'], 6)
        self.assertEqual(receipt['stock_consumed'], 18)
        self.assertEqual(receipt['handling_requirement'], 6)
        self.assertEqual(receipt['shared_weight_charge'], 0)
        self.assertEqual(receipt['composite_quality_unrounded'], 2)
        self.assertFalse(r['catalogue_legality_certified'])

    def test_shared_component_across_assemblies_and_owner_totals(self):
        p = config(); p['components'] = [component()]
        p['assemblies'] = [assembly('primary', governing='weight'), assembly('secondary', governing='weight')]
        r = evaluate(p)['construction']
        self.assertEqual(r['physical_weight'], 5)
        self.assertEqual(r['owners'][0]['shared_weight_charge'], 5)
        p['assemblies'][1]['governing'] = 'handling'
        with self.assertRaisesRegex(ValueError, 'one owner and governing'):
            evaluate(p)

    def test_explicit_requirements_report_values_and_failure_reasons(self):
        p = config(); p['components'] = [component()]; a = assembly(); p['assemblies'] = [a]
        a['context'] = [dict(name='dex', value=4)]
        a['requirements'] = [dict(name='handling', provenance=PROVENANCE,
            expression=dict(op='ge', args=[dict(ref='owner.dex'), dict(ref='assembly.finished_weight')]))]
        r = evaluate(p)['construction']['assemblies'][0]
        self.assertFalse(r['feasible']); self.assertEqual(r['failure_reasons'], ['handling'])
        self.assertEqual(r['checks'][0]['references']['owner.dex'], 4)
        a['context'][0]['value'] = 5
        self.assertTrue(evaluate(p)['construction']['feasible'])

    def test_independent_structure_frame_processing_and_mount_requirements(self):
        p = config(); c = component(); p['components'] = [c]; a = assembly(); p['assemblies'] = [a]
        c['ratings'] = [dict(name='sustained_capacity', value=8), dict(name='frame_hp', value=370)]
        a['requirements'] = [dict(name='sustained', provenance=PROVENANCE,
            expression=dict(op='ge', args=[dict(ref='component.body.rating.sustained_capacity'),
                                           dict(ref='assembly.finished_weight')]))]
        self.assertTrue(evaluate(p)['construction']['feasible'])
        c['ratings'][0]['value'] = 4
        self.assertFalse(evaluate(p)['construction']['feasible'])
        self.assertEqual(evaluate(p)['construction']['components'][0]['ratings'][1]['value'], 370)

    def test_module_cycles_unknown_members_and_duplicate_ids_reject(self):
        p = config(); p['components'] = [component()]; a = assembly(); p['assemblies'] = [a]
        a['modules'] = [dict(id='a', component_ids=['body'], children=['b']),
                        dict(id='b', component_ids=['body'], children=['a'])]
        with self.assertRaisesRegex(ValueError, 'acyclic'):
            evaluate(p)
        a['modules'][1]['children'] = []; a['modules'][0]['component_ids'] = ['missing']
        with self.assertRaisesRegex(ValueError, 'references'):
            evaluate(p)
        a['modules'] = []; p['components'].append(component())
        with self.assertRaisesRegex(ValueError, 'unique identifiers'):
            evaluate(p)

    def test_longest_shared_submodule_path_is_bounded(self):
        p = config(); p['components'] = [component()]; a = assembly(); p['assemblies'] = [a]
        # Children declared before their parents exercise shared DAG height caching.
        a['modules'] = [dict(id='m' + str(i), component_ids=['body'], children=['m' + str(i - 1)] if i else [])
                        for i in range(16)]
        self.assertTrue(evaluate(p)['construction']['feasible'])
        a['modules'].append(dict(id='m16', component_ids=['body'], children=['m15']))
        with self.assertRaisesRegex(ValueError, 'nesting 16'):
            evaluate(p)

    def test_unsafe_undefined_nonnumeric_and_unbounded_formulas_reject(self):
        p = config(); p['components'] = [component()]; a = assembly(); p['assemblies'] = [a]
        for expr in (dict(ref='secret'), dict(op='eval', args=[1]), 2, '__import__(os)'):
            a['requirements'] = [dict(name='bad', expression=expr, provenance=PROVENANCE)]
            with self.assertRaises(ValueError):
                evaluate(p)
        a['requirements'][0]['expression'] = dict(op='eq', args=[1, 1])
        with patch.dict('combat_lab.engineering.LIMITS', expression_steps=1):
            with self.assertRaisesRegex(ValueError, 'budget'):
                evaluate(p)


class LedgerTests(unittest.TestCase):
    def test_atomic_costs_including_declared_misses_and_fuel_exhaustion(self):
        p = fueled(); p['transactions'] = [tx('miss', 60), tx('empty', 40)]
        before = deepcopy(p); r = evaluate(p)
        self.assertEqual(p, before)
        self.assertEqual([x['committed'] for x in r['transactions']], [True, False])
        self.assertEqual(r['resources'][0]['total'], 30)
        self.assertEqual(r['resource_totals']['MP']['consumed'], 60)
        self.assertEqual(r['transactions'][1]['entries'], [])

    def test_entire_transaction_rolls_back_when_later_payment_fails(self):
        p = fueled(); p['transactions'] = [tx(operations=[draw(60), draw(40)]), tx('retry', 90)]
        r = evaluate(p)
        self.assertEqual([x['committed'] for x in r['transactions']], [False, True])
        self.assertEqual(r['resources'][0]['total'], 0)

    def test_transfer_counts_once_without_generated_hex_or_consumption(self):
        p = fueled(); p['pools'].append(pool('capacitor', 'capacitor', contents=0)); p['entities'][0]['pool_ids'].append('capacitor')
        p['transactions'] = [tx(operations=[dict(kind='transfer', source='codex', target='capacitor', color='red', amount=30)])]
        r = evaluate(p)
        self.assertEqual([x['total'] for x in r['resources']], [60, 30])
        self.assertEqual(r['resource_totals']['MP']['transferred'], 30)
        self.assertEqual(r['resource_totals']['MP']['consumed'], 0)
        self.assertEqual(r['resource_totals']['Hex']['generated_waste'], 0)

    def test_transfer_recharge_failure_does_not_spend_source(self):
        p = fueled(); p['pools'].append(pool('capacitor', 'capacitor', contents=0, rate=10)); p['entities'][0]['pool_ids'].append('capacitor')
        p['transactions'] = [tx(operations=[dict(kind='transfer', source='codex', target='capacitor', color='red', amount=30)])]
        r = evaluate(p)
        self.assertFalse(r['transactions'][0]['committed']); self.assertEqual(r['resources'][0]['total'], 90)

    def test_multicolor_shared_capacity_and_compatibility(self):
        p = fueled(); p['pools'][0]['colors'].append('blue')
        p['transactions'] = [tx(operations=[dict(kind='refuel', pool='codex', color='blue', amount=1, supply_label='bought_fuel')])]
        self.assertFalse(evaluate(p)['transactions'][0]['committed'])
        p['pools'][0]['contents'][0]['amount'] = 89
        self.assertTrue(evaluate(p)['transactions'][0]['committed'])
        p['pools'][0]['colors'] = ['red']
        with self.assertRaisesRegex(ValueError, 'compatible resource color'):
            evaluate(p)

    def test_step_discharge_recharge_and_failed_transactions_do_not_refund_limits(self):
        p = fueled(); p['pools'][0]['discharge'] = 10
        p['transactions'] = [tx('first', 9), tx('second', 2), tx('third', 1), tx('new_step', 10, step=1)]
        r = evaluate(p)
        self.assertEqual([x['committed'] for x in r['transactions']], [True, False, True, True])
        self.assertEqual(r['resources'][0]['total'], 70)
        p['transactions'].append(tx('past', 1, step=0))
        with self.assertRaisesRegex(ValueError, 'nondecreasing'):
            evaluate(p)

    def test_hex_overflow_rolls_back_fuel_and_servicing_is_explicit(self):
        p = fueled(); p['pools'].append(pool('waste', 'hex_cell', capacity=5, contents=0)); p['entities'][0]['pool_ids'].append('waste')
        waste = [dict(pool='waste', color='red', amount=6)]
        p['transactions'] = [tx(operations=[draw(6, waste=waste)])]
        self.assertFalse(evaluate(p)['transactions'][0]['committed'])
        self.assertEqual(evaluate(p)['resources'][0]['total'], 90)
        waste[0]['amount'] = 5
        p['transactions'].append(tx('service', operations=[dict(kind='service', pool='waste', color='red', amount=5, service_label='workshop')]))
        r = evaluate(p)
        self.assertEqual(r['resources'][1]['total'], 0)
        self.assertEqual(r['resource_totals']['Hex']['generated_waste'], 5)
        self.assertEqual(r['resource_totals']['Hex']['serviced'], 5)

    def test_fractional_fuel_has_no_binary_roundoff_exhaustion(self):
        p = fueled(); p['pools'][0].update(capacity=.3, discharge=.3, recharge=.3, contents=[dict(color='red', amount=.3)])
        p['transactions'] = [tx('a', .1), tx('b', .1), tx('c', .1)]
        r = evaluate(p)
        self.assertTrue(all(x['committed'] for x in r['transactions']))
        self.assertEqual(r['resources'][0]['total'], 0)
        self.assertEqual(r['resource_totals']['MP']['consumed'], .3)

    def test_shared_pool_is_not_duplicated_for_machine_or_team_members(self):
        p = fueled(); machine = entity('drone', 'mechanical', ['codex']); machine['controller'] = dict(mode='remote', entity='pilot')
        p['entities'].append(machine)
        p['transactions'] = [tx('pilot_use', 50), tx('drone_use', 40, actor='drone'), tx('empty', 1, actor='drone')]
        r = evaluate(p)
        self.assertEqual(len(r['resources']), 1); self.assertEqual(r['resources'][0]['total'], 0)
        self.assertFalse(r['transactions'][-1]['committed'])
        self.assertNotIn('shimmer', r['entities'][1])

    def test_consumable_and_personal_mana_are_independent(self):
        p = fueled(); p['pools'] += [pool('personal', 'personal_mana', capacity=10, contents=10), pool('ammo', 'consumable', capacity=3, contents=3)]
        p['entities'][0]['pool_ids'] += ['personal', 'ammo']
        p['transactions'] = [tx(operations=[draw(4, 'personal'), draw(1, 'ammo')])]
        r = evaluate(p)
        self.assertEqual([x['total'] for x in r['resources']], [90, 6, 2])
        p['transactions'] = [tx(operations=[dict(kind='transfer', source='personal', target='ammo', color='red', amount=1)])]
        with self.assertRaisesRegex(ValueError, 'matching units'):
            evaluate(p)


class QVReferenceTests(unittest.TestCase):
    """Fuel benchmark from Codex; supplied rates are not a full machine profile."""
    def test_autonomy_and_active_pilot_reference_endurance(self):
        for cost, expected in ((18 + 12, 3), (18 * .5, 10)):
            p = fueled(); p['transactions'] = [tx('round' + str(i), cost, step=i) for i in range(expected + 1)]
            r = evaluate(p)
            self.assertEqual(sum(t['committed'] for t in r['transactions']), expected)
            self.assertEqual(r['resources'][0]['total'], 0)

    def test_documented_integration_fuel_examples(self):
        # Explicit documented multiplier table, not an invented general INT curve.
        for multiplier, expected_cost in ((8, 72), (4, 36), (2, 18), (1, 9), (.75, 6.75), (.5, 4.5), (.25, 2.25)):
            p = fueled(); p['transactions'] = [tx(amount=18 * .5 * multiplier)]
            r = evaluate(p)
            self.assertEqual(r['resource_totals']['MP']['consumed'], expected_cost)

    def test_day_uses_real_refuel_and_two_recharge_steps(self):
        p = fueled(); p['pools'][0].update(discharge=36, recharge=45)
        p['transactions'] = [tx('travel_interval' + str(i), 3, step=i) for i in range(16)]
        p['transactions'] += [tx('battle1_round' + str(i), 9, step=16 + i) for i in range(4)]
        # Remaining 6 MP cannot fund another full round. Refill is supplied, not generated.
        p['transactions'] += [tx('refuel1', step=20, operations=[dict(kind='refuel', pool='codex', color='red', amount=45, supply_label='carried_fuel')]),
                              tx('refuel2', step=21, operations=[dict(kind='refuel', pool='codex', color='red', amount=21, supply_label='carried_fuel')])]
        p['transactions'] += [tx('remaining_round' + str(i), 9, step=i + 22) for i in range(8)]
        r = evaluate(p)
        self.assertTrue(all(t['committed'] for t in r['transactions']))
        self.assertEqual(r['resource_totals']['MP']['consumed'], 156)
        self.assertEqual(r['resource_totals']['MP']['external_supplied'], 66)
        self.assertEqual(r['resources'][0]['total'], 0)
        p['transactions'][20]['operations'][0]['amount'] = 66
        self.assertFalse(evaluate(p)['transactions'][20]['committed'])


class BoundaryAndAPITests(unittest.TestCase):
    def test_missing_fields_unknown_fields_modes_limits_and_nonfinite_reject(self):
        mutations = [lambda p: p.update(mode='spatial'), lambda p: p.update(mode='tactical'),
                     lambda p: p.update(unknown=True), lambda p: p.pop('pools'),
                     lambda p: p['entities'].extend(entity('e' + str(i)) for i in range(32))]
        for mutation in mutations:
            p = config(); mutation(p)
            with self.assertRaises(ValueError):
                evaluate(p)
        for amount in (True, -1, float('nan'), float('inf')):
            p = fueled(); p['transactions'] = [tx(amount=amount)]
            with self.assertRaises(ValueError):
                evaluate(p)

    def test_unknown_pool_access_and_duplicate_transactions_reject_before_execution(self):
        p = fueled(); p['transactions'] = [tx('a'), tx('a')]
        with self.assertRaisesRegex(ValueError, 'unique identifiers'):
            evaluate(p)
        p['transactions'] = [tx(operations=[draw(1, 'undeclared')])]
        with self.assertRaisesRegex(ValueError, 'declared resource pools'):
            evaluate(p)
        p['entities'].append(entity('outsider')); p['transactions'] = [tx(actor='outsider')]
        with self.assertRaisesRegex(ValueError, 'actor access'):
            evaluate(p)

    def test_cyclic_controllers_and_implicit_hero_machines_reject(self):
        p = config(); p['entities'].append(entity('machine', 'mechanical'))
        p['entities'][0]['controller'] = dict(mode='remote', entity='machine')
        p['entities'][1]['controller'] = dict(mode='remote', entity='pilot')
        with self.assertRaisesRegex(ValueError, 'acyclic controller'):
            evaluate(p)
        p['entities'][0]['controller'] = dict(mode='self', entity='pilot'); p['entities'][1]['hero'] = True
        with self.assertRaisesRegex(ValueError, 'heroic'):
            evaluate(p)
        p['entities'][1]['hero'] = False; p['entities'][1]['controller']['entity'] = 'missing'
        with self.assertRaisesRegex(ValueError, 'declared controller'):
            evaluate(p)

    def test_numerical_api_keeps_discovery_queue_and_existing_records(self):
        with TemporaryDirectory() as tmp, closing(store.connect(Path(tmp))) as db:
            before = canonical(mcp.TOOLS)
            tables_before = set(x[0] for x in db.execute("SELECT name FROM sqlite_master WHERE type='table'"))
            cap = mcp.call(db, 'submit_experiment', request('engineering.specification'))
            r = mcp.call(db, 'submit_experiment', request('engineering.evaluate', fueled()))
            self.assertEqual(cap['schema'], schema()); self.assertEqual(r['engine'], 'engineering-1')
            self.assertEqual(canonical(mcp.TOOLS), before)
            self.assertEqual(db.execute('SELECT count(*) FROM jobs').fetchone()[0], 0)
            self.assertEqual(db.execute('SELECT count(*) FROM research_commands').fetchone()[0], 0)
            self.assertTrue(tables_before <= set(x[0] for x in db.execute("SELECT name FROM sqlite_master WHERE type='table'")))
            r2 = mcp.call(db, 'submit_experiment', request('engineering.evaluate', fueled()))
            self.assertEqual(r, r2)

    def test_actual_stdio_numerical_transport_in_disposable_state(self):
        with TemporaryDirectory() as tmp:
            rpc = dict(jsonrpc='2.0', id=1, method='tools/call',
                       params=dict(name='submit_experiment', arguments=request('engineering.evaluate', fueled())))
            process = subprocess.run([sys.executable, str(ROOT / 'run_mcp.py')], cwd=ROOT,
                env=dict(os.environ, LOCALAPPDATA=tmp), input=canonical(rpc) + '\n',
                capture_output=True, text=True, encoding='utf-8', timeout=15)
            self.assertEqual(process.returncode, 0, process.stderr)
            reply = json.loads(process.stdout)
            self.assertNotIn('error', reply)
            data = json.loads(reply['result']['content'][0]['text'])
            self.assertEqual(data['engine'], 'engineering-1')
            self.assertEqual(data['resources'][0]['total'], 90)

    def test_old_records_checkpoints_and_standard_capabilities_survive_numerical_calls(self):
        with TemporaryDirectory() as tmp, closing(store.connect(Path(tmp))) as db:
            old_id = str(uuid4())
            db.execute("INSERT INTO jobs (id,spec,state,result) VALUES (?,?,'completed',?)",
                       (old_id, '{"historical":"frozen"}', '{"saved_result":true}'))
            db.commit()
            h = mcp.call(db, 'submit_experiment', request('ruleset.create'))['ruleset_id']
            mcp.call(db, 'submit_experiment', request('checkpoint.set',
                dict(name='old_checkpoint', ruleset_id=h, expected_revision=0, tags=['historical'])))
            saved = tuple(db.execute('SELECT * FROM jobs WHERE id=?', (old_id,)).fetchone())
            checkpoint = mcp.call(db, 'submit_experiment', request('checkpoint.get', dict(name='old_checkpoint')))
            mcp.call(db, 'submit_experiment', request('engineering.specification'))
            mcp.call(db, 'submit_experiment', request('engineering.evaluate', fueled()))
            self.assertEqual(saved, tuple(db.execute('SELECT * FROM jobs WHERE id=?', (old_id,)).fetchone()))
            self.assertEqual(checkpoint, mcp.call(db, 'submit_experiment', request('checkpoint.get', dict(name='old_checkpoint'))))
            cap = mcp.call(db, 'submit_experiment', request('capabilities'))
            self.assertEqual(cap['engine'], 'research-1')

    def test_trace_and_result_budgets_are_enforced(self):
        p = fueled(); p['transactions'] = [tx()]
        with patch.dict('combat_lab.engineering.LIMITS', ledger_entries=0):
            with self.assertRaisesRegex(ValueError, 'ledger entries'):
                evaluate(p)
        with patch.dict('combat_lab.engineering.LIMITS', result_bytes=10):
            with self.assertRaisesRegex(ValueError, 'result <='):
                evaluate(p)

    def test_schema_and_examples_are_synchronized(self):
        self.assertEqual(json.loads((ROOT / 'schemas/engineering-v1.schema.json').read_text()), schema())
        for path in (ROOT / 'examples/engineering-4.1-m1').glob('*.json'):
            p = json.loads(path.read_text())['configuration']['request']['payload']
            r = evaluate(p)
            self.assertIn('unsupported', r)
            self.assertFalse(r['canonical_defaults_inferred'])


if __name__ == '__main__':
    unittest.main()
