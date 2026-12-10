from copy import deepcopy
from fractions import Fraction as F
from math import floor
import unittest
from combat_lab.hp_projector import Session, prepare, trial, QUALITY_WEIGHT
from combat_lab.hp_projector_fixtures import scene, plan
from combat_lab.hp_hostile import Session as OldSession, trial as old_trial
from combat_lab.hp_hostile_fixtures import plan as old_plan
from combat_lab.hp_barrier import BR, COST
from test_hp_hostile import event, anchor, willing, cast, attack, mana, status_amount

def kernel(d):
    return d['hostile']['interception']['projection']['barrier']['launcher']['area']['spatial']['encounter']['scene']['shared']['body']['kernel']

def spatial(d):
    return d['hostile']['interception']['projection']['barrier']['launcher']['area']['spatial']

def ready(d=None, mode=None):
    s = Session(d or scene(orders=False))
    event(s, 'turn_start')
    r = anchor(s, mode=mode)
    assert r['anchored']
    event(s, 'turn_end')
    event(s, 'turn_start', 'foe')
    return s

def mode_turn(shaper=False, output=None):
    s = Session(scene(output=output, shaper=shaper, orders=False))
    event(s, 'turn_start')
    willing(s)
    event(s, 'turn_end')
    event(s, 'turn_start', rnd=2)
    return s

class ProjectorTests(unittest.TestCase):

    def test_attachment_preview_reports_actual_effect_and_tariff(self):
        for kind, br, cost in [('amplifier', 75, 1.125), ('economizer', 45, 0.5625), ('dual_field', 50, 1.5), (None, 50, 0.75)]:
            with self.subTest(kind=kind):
                s = Session(scene(output=kind))
                p = s.preview_field('ward')
                self.assertEqual(p['br'], br)
                self.assertEqual(p['mp_per_upkeep_and_hit'], cost)
                self.assertIsNone(p['shield_hp'])
                self.assertEqual(len(p['attachments']), int(kind is not None))

    def test_quality_specific_ratings_apply_once_without_mutating_hardware(self):
        for q in range(7):
            d = scene(output='economizer', orders=False)
            k = kernel(d)
            for c in k['engineering']['components']:
                if c['id'].startswith('barrier_') or c['id'] == 'ward_economizer':
                    c['quality'] = q
                if c['id'] == 'barrier_emitter':
                    c['ratings'] = [dict(name='br', value=BR[q]), dict(name='mp', value=COST[q])]
                if c['id'] == 'ward_economizer':
                    c['finished_weight'] = float(F('.25') * QUALITY_WEIGHT[q])
            next(e for char in k['characters'] if char['build']['id']=='pilot' for e in char['build']['equipment'] if e['id']=='barrier_equipment')['burden'] += float(F('.25') * QUALITY_WEIGHT[q] - F('.25'))
            s = Session(d)
            b = s.barrier('ward')
            self.assertEqual(s.field_rating(b), F(str(BR[q])) * F('.9'))
            self.assertEqual(s.field_cost(b), F(str(COST[q])) * F('.75'))
            self.assertEqual(s.ratings('barrier_emitter')['br'], BR[q])
            self.assertEqual(s.components['barrier_emitter']['quality'], q)

    def test_amplified_outgoing_hybrid_pays_once_and_preserves_source_cost(self):
        s = ready()
        before = s.network.amounts['foe_mana']['red']
        r = cast(s)
        self.assertTrue(r['barrier_interception']['paid'])
        self.assertEqual(status_amount(s, 'burning'), 5)
        self.assertEqual(mana(s), 5.25)
        self.assertEqual(before - s.network.amounts['foe_mana']['red'], 1)
        self.assertEqual(s.metrics['pilot']['barrier_intercepts'], 1)
        self.assertEqual(s.metrics['pilot']['hostile_outgoing_intercepts'], 1)
        self.assertEqual(s.barrier_states['ward']['target'], 'foe')

    def test_economizer_trades_br_for_real_fractional_savings(self):
        s = ready(scene(output='economizer', orders=False))
        cast(s)
        self.assertEqual(status_amount(s, 'burning'), 35)
        self.assertEqual(mana(s), 6.375)
        self.assertEqual(s.network.amounts['barrier_waste']['neutral'], F('1.125'))

    def test_dual_matches_physical_hp_and_energy_status_for_one_double_charge(self):
        d = scene(output='dual_field', orders=False, source='freeze')
        next((x for x in spatial(d)['encounter']['scene']['shared']['sources'] if x['id'] == 'freeze'))['damage_type'] = 'physical'
        s = ready(d, mode='kinetic')
        s.characters['foe2']['stats']['armor'] = 20
        hp = s.vitals['foe2']['hp']
        r = cast(s, 'freeze')
        self.assertEqual(hp - s.vitals['foe2']['hp'], 10)
        self.assertEqual(status_amount(s, 'freeze'), 0)
        self.assertEqual(mana(s), 4.5)
        self.assertEqual(s.metrics['pilot']['barrier_intercepts'], 1)
        self.assertEqual(r['barrier_interception']['transaction']['mp'], 1.5)
        self.assertTrue(r['barrier_interception']['damage_eligible'])
        self.assertTrue(r['barrier_interception']['status_eligible'])

    def test_dual_energy_packet_intercepts_even_with_kinetic_selected(self):
        s = ready(scene(output='dual_field', orders=False), mode='kinetic')
        r = cast(s)
        self.assertTrue(r['barrier_interception']['paid'])
        self.assertEqual(status_amount(s, 'burning'), 30)
        self.assertEqual(mana(s), 4.5)

    def test_amplified_physical_critical_subtracts_br_before_armor_and_critical(self):
        s = ready(scene(orders=False, status=False))
        s.characters['foe2']['stats']['armor'] = 20
        r = attack(s, confirmation=20)
        raw = r['barrier_interception']['raw_before']
        self.assertEqual(r['damage_applied'], 2 * floor(max(0, raw - 75 - max(0, 20 - s.weapons['foe_attack']['ap']))))
        self.assertEqual(mana(s), 5.25)

    def test_status_critical_keeps_native_explicit_buildup_order(self):
        s = ready()
        r = cast(s, confirmation=20)
        self.assertTrue(r['critical'])
        self.assertEqual(status_amount(s, 'burning'), 85)

    def test_incoming_enemy_protection_uses_same_enhanced_rating(self):
        s = Session(scene(orders=False, status=False))
        event(s, 'turn_start')
        anchor(s)
        event(s, 'turn_end')
        event(s, 'turn_start', 'foe2')
        r = attack(s, target='foe', actor='foe2', weapon='foe2_foe_attack')
        self.assertEqual(r['anchor_crossing']['direction'], 'incoming')
        self.assertEqual(r['barrier_interception']['raw_after'], max(0, r['barrier_interception']['raw_before'] - 75))
        self.assertEqual(mana(s), 5.25)

    def test_willing_outgoing_remains_free_with_enhancement(self):
        d = scene(orders=False)
        for e in kernel(d)['engineering']['entities']:
            if e['id'] == 'foe':
                e['team'] = 'blue'
            elif e['id'] == 'foe2':
                e['team'] = 'red'
        s = Session(d)
        event(s, 'turn_start')
        willing(s, 'foe')
        event(s, 'turn_end')
        event(s, 'turn_start', 'foe')
        r = cast(s)
        self.assertIsNone(r['barrier_interception'])
        self.assertEqual(status_amount(s, 'burning'), 80)
        self.assertEqual(mana(s), 6.375)

    def test_resisted_attempt_preserves_explicit_fuel_policy_and_commitment(self):
        s = Session(scene(orders=False))
        event(s, 'turn_start')
        before = s.network.snapshot()
        r = anchor(s, (20, 20))
        self.assertFalse(r['anchored'])
        self.assertEqual(s.network.snapshot(), before)
        self.assertTrue(s.budget('pilot')['offensive_used'])

    def test_failed_full_activation_or_discharge_has_no_partial_debit(self):
        for kind, available in [('amplifier', 1), ('dual_field', 1.25)]:
            s = Session(scene(output=kind, orders=False))
            event(s, 'turn_start')
            s.network.amounts['barrier_power']['white'] = F(str(available))
            before = s.network.snapshot()
            r = anchor(s)
            self.assertFalse(r['committed'])
            self.assertEqual(s.network.snapshot(), before)
            self.assertFalse(s.budget('pilot')['offensive_used'])

    def test_enhancement_discharge_uses_whole_cost(self):
        d = scene(output='dual_field', orders=False)
        k = kernel(d)
        next((p for p in k['engineering']['pools'] if p['id'] == 'barrier_power'))['discharge'] = 1
        next((r for c in k['engineering']['components'] if c['id'] == 'barrier_power' for r in c['ratings'] if r['name'] == 'discharge'))['value'] = 1
        s = Session(d)
        event(s, 'turn_start')
        self.assertFalse(anchor(s)['committed'])
        self.assertEqual(mana(s), 7.5)

    def test_failed_interception_passes_full_packet_without_partial_spend(self):
        s = ready()
        s.network.amounts['barrier_power']['white'] = F(1)
        r = cast(s)
        self.assertFalse(r['barrier_interception']['paid'])
        self.assertEqual(status_amount(s, 'burning'), 80)
        self.assertEqual(mana(s), 1)

    def test_miss_and_ineligible_type_spend_no_interception(self):
        s = ready()
        r = cast(s, roll=1)
        self.assertIsNone(r['barrier_interception'])
        self.assertEqual(mana(s), 6.375)
        s = ready(mode='kinetic')
        r = cast(s)
        self.assertIsNone(r['barrier_interception'])
        self.assertEqual(mana(s), 6.375)

    def test_source_failure_and_status_exception_roll_back_all_candidate_costs(self):
        for error in (False, True):
            s = ready()
            before = s.network.snapshot()
            hp = deepcopy(s.vitals)
            metrics = deepcopy(s.metrics)
            if error:

                def broken(*a, **k):
                    raise ValueError('forced enhanced status failure')
                s.conditions['foe2'].add = broken
                with self.assertRaisesRegex(ValueError, 'forced enhanced'):
                    cast(s)
            else:
                s.network.amounts['foe_mana']['red'] = F(0)
                before = s.network.snapshot()
                self.assertFalse(cast(s)['committed'])
            self.assertEqual(s.network.snapshot(), before)
            self.assertEqual(s.vitals, hp)
            self.assertEqual(s.metrics, metrics)
            self.assertEqual(s.barrier_states['ward']['target'], 'foe')

    def test_actual_shaper_is_required_for_free_mode_change(self):
        s = mode_turn()
        r = event(s, 'anchor_mode', barrier='ward', mode='kinetic', free=True)
        self.assertFalse(r['committed'])
        self.assertIn('Field Shaper', r['reason'])
        self.assertEqual(s.budget('pilot')['actions_remaining'], 2)

    def test_shaper_grants_one_free_native_start_turn_switch_without_free_attack(self):
        s = mode_turn(shaper=True)
        before = mana(s)
        r = event(s, 'anchor_mode', barrier='ward', mode='kinetic', free=True)
        self.assertTrue(r['committed'])
        self.assertEqual(mana(s), before)
        self.assertEqual(s.budget('pilot')['actions_remaining'], 2)
        self.assertFalse(event(s, 'anchor_mode', barrier='ward', mode='energy', free=True)['committed'])

    def test_shaper_free_switch_respects_actual_arm_and_turn_timing(self):
        s = mode_turn(shaper=True)
        s.conditions['pilot'].add('binding', s.basis('pilot'), s.basis('pilot'), 2, 'arm')
        self.assertFalse(event(s, 'anchor_mode', barrier='ward', mode='kinetic', free=True)['committed'])
        s = mode_turn(shaper=True)
        s.budgets[s.round, 'pilot'] = dict(s.budget('pilot'), actions_remaining=1)
        self.assertFalse(event(s, 'anchor_mode', barrier='ward', mode='kinetic', free=True)['committed'])

    def test_paid_native_mode_switch_does_not_gain_free_shaper(self):
        s = mode_turn()
        before = mana(s)
        r = event(s, 'anchor_mode', barrier='ward', mode='kinetic', free=False)
        self.assertTrue(r['committed'])
        self.assertEqual(s.budget('pilot')['actions_remaining'], 1)
        self.assertEqual(mana(s), before)

    def test_dual_cannot_drop_to_one_type_for_lower_cost(self):
        s = mode_turn(output='dual_field', shaper=True)
        before = s.field_cost(s.barrier('ward'))
        self.assertFalse(event(s, 'anchor_mode', barrier='ward', mode='kinetic', free=True)['committed'])
        self.assertEqual(s.field_cost(s.barrier('ward')), before)

    def test_attachment_burden_is_real_and_cannot_be_faked(self):
        d = scene()
        base = Session(scene(output=None))
        s = Session(d)
        item = next((e for e in kernel(d)['characters'][0]['build']['equipment'] if e['id'] == 'barrier_equipment')) if kernel(d)['characters'][0]['build']['id'] == 'pilot' else next((e for c in kernel(d)['characters'] if c['build']['id'] == 'pilot' for e in c['build']['equipment'] if e['id'] == 'barrier_equipment'))
        item['burden'] -= 0.25
        with self.assertRaises(ValueError):
            Session(d)
        self.assertGreater(sum((s.components[c]['finished_weight'] for a in s.scene['loadouts'] if a['equipment'] == 'barrier_equipment' for aid in a['assemblies'] for c in s.assemblies[aid]['component_ids'])), 2.25)

    def test_missing_wrong_size_quality_weight_class_and_ratings_reject(self):
        for mutate in (lambda c: c.update(size='personal'), lambda c: c.update(quality=2), lambda c: c.update(finished_weight=0), lambda c: c.update(classification='unknown'), lambda c: c['ratings'][0].update(value=100)):
            d = scene()
            mutate(next((c for c in kernel(d)['engineering']['components'] if c['id'] == 'ward_amplifier')))
            with self.assertRaises(ValueError):
                Session(d)
        d = scene()
        d['devices'][0]['component'] = 'not_actual'
        with self.assertRaises(ValueError):
            Session(d)

    def test_unbound_equipped_module_and_unequipped_claim_reject(self):
        d = scene()
        d['devices'] = []
        with self.assertRaisesRegex(ValueError, 'bound exactly'):
            Session(d)
        d = scene()
        next((l for l in kernel(d)['loadouts'] if l['equipment'] == 'barrier_equipment'))['assemblies'].remove(d['devices'][0]['assembly'])
        with self.assertRaises(ValueError):
            Session(d)

    def test_missing_second_emitter_or_ordinary_projector_cannot_fake_dual(self):
        d = scene(output='dual_field')
        d['devices'][0]['component'] = 'barrier_emitter'
        with self.assertRaises(ValueError):
            Session(d)
        d = scene(output='dual_field')
        next((c for c in kernel(d)['engineering']['components'] if c['id'] == 'ward_dual_field'))['classification'] = 'dual_label_only'
        with self.assertRaises(ValueError):
            Session(d)

    def test_duplicate_and_unresolved_output_stacking_reject(self):
        d = scene()
        d['devices'] *= 2
        with self.assertRaisesRegex(ValueError, 'unique actual'):
            Session(d)
        d = scene(output='amplifier')
        other = scene(output='economizer')
        cid = other['devices'][0]['component']
        aid = other['devices'][0]['assembly']
        k = kernel(d)
        o = kernel(other)
        k['engineering']['components'] += deepcopy([c for c in o['engineering']['components'] if c['id'] == cid])
        k['engineering']['assemblies'] += deepcopy([a for a in o['engineering']['assemblies'] if a['id'] == aid])
        d['devices'] += other['devices']
        next((l for l in k['loadouts'] if l['equipment'] == 'barrier_equipment'))['assemblies'].append(aid)
        next((e for c in k['characters'] if c['build']['id'] == 'pilot' for e in c['build']['equipment'] if e['id'] == 'barrier_equipment'))['burden'] += 0.25
        with self.assertRaisesRegex(ValueError, 'unresolved multi-output'):
            Session(d)
        d['policy']['stacking'] = 'amplifier_times_economizer_multiplicative_author_approved_2026_12_10'
        s = Session(d)
        b = next(iter(s.barriers.values()))
        self.assertEqual((s.field_rating(b), s.field_cost(b)), (F(135, 2), F(27, 32)))
        d['devices'][1]['kind'] = 'amplifier'
        with self.assertRaises(ValueError):
            Session(d)

    def test_enhanced_field_keeps_actual_range_and_free_escape(self):
        d = scene(orders=False)
        spatial(d)['world']['width'] = 16
        s = ready(d)
        self.assertEqual(s.conditions['foe'].entries, {})
        self.assertTrue(event(s, 'move', 'foe', body='foe', destination=[9, 5, 0], mode='walk')['committed'])
        self.assertFalse(s.barrier_states['ward']['active'])

    def test_fresh_state_preserves_hardware_without_resources_or_target_leak(self):
        s = ready()
        f = s.fresh()
        self.assertIsInstance(f, Session)
        self.assertEqual(mana(f), 7.5)
        self.assertFalse(f.barrier_states['ward']['active'])
        self.assertEqual(f.preview_field('ward')['br'], 75)
        self.assertIs(f.conditions['foe2'].session, f)

    def test_no_attachment_packet_parity_and_legacy_engine_digest(self):
        d = scene(output=None, orders=False)
        a = trial(Session(d), d, 42, 0, 1, True, lambda: True)
        inner = d['hostile']
        b = old_trial(OldSession(inner), inner, 42, 0, 1, True, lambda: True)
        for k, v in b['state'].items():
            self.assertEqual(a['state'][k], v, k)
        self.assertEqual(a['metrics'], b['metrics'])

    def test_work_and_scope_bounds_reject_before_execution(self):
        for mutate in (lambda p: p.update(trials=3), lambda p: p.update(max_work=1), lambda p: p['cases'][1].update(label='amplifier')):
            p = plan()
            mutate(p)
            with self.assertRaises(ValueError):
                prepare(p)
        s = Session(scene(orders=False))
        for kind in ('wall_activate', 'grenade_throw', 'launcher_fire'):
            with self.assertRaises(ValueError):
                event(s, kind)
if __name__ == '__main__':
    unittest.main()
