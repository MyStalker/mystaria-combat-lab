"""Source status, actual qualification, matrix completeness and bounded compile."""
from copy import deepcopy
from contextlib import closing
from tempfile import TemporaryDirectory
from pathlib import Path
import json
import unittest
from combat_lab import mcp,store
from combat_lab.engine import canonical
from combat_lab.technology_research import (compile_case,matrix_page,descriptors,example_case,
    example_study,CONSTRUCTIONS,OPPONENTS,SHAPES,ARMOR,schema,control)
from combat_lab.powered_combat import Session,resolve_script
from combat_lab.powered_jobs import prepare,simulate
from combat_lab.powered_fixtures import attack


class CatalogueCompilerTests(unittest.TestCase):
    def test_complete_required_matrix_and_source_qualified_profiles(self):
        p=example_study(4);cases=descriptors(p)
        self.assertEqual(len(cases),390)
        for row in p['rows']:
            for kind in CONSTRUCTIONS:
                for opponent in OPPONENTS:
                    selected=[c for c in cases if c['level']==row['level'] and c['construction']==kind and c['opponent']==opponent]
                    self.assertEqual(len(selected),3 if kind.endswith('_vibro') else 2 if kind=='conventional' else 1)
                    for c in selected:
                        r=compile_case(dict(config_version=1,mode='numerical',case=c,tuning=p['tuning'],training_policy=p['training_policy']))
                        self.assertFalse(r['receipts']['canonical_legality_certified'])
                        for f in r['receipts']['characters']:
                            self.assertLessEqual(f['receipt']['spent_tp'],f['receipt']['earned_tp'])
                            self.assertEqual(f['receipt']['attribute_spent'],2*c['level'])
                            self.assertLessEqual(f['stats']['shared_weight'],f['stats']['weight_capacity'])

    def test_actual_qi_hardware_burden_and_higher_quality_supply(self):
        for q,weight,capacity in ((1,8.25,7.5),(5,51.75,22.5)):
            r=compile_case(example_case(100,q));s=Session(r['scene'])
            self.assertAlmostEqual(s.engineering['assemblies'][0]['finished_weight'],weight)
            self.assertEqual(s.pools['hero_codex']['capacity'],capacity)
            self.assertEqual(s.weapons['hero_weapon']['memory_limit'],1)
            self.assertFalse(any(c['classification']=='orb' for c in s.components.values()))

    def test_honed_preserves_weight_and_is_construction_fixed(self):
        a=compile_case(example_case(25,2,'conventional'));b=compile_case(example_case(25,2,'honed'))
        x,y=a['receipts']['characters'][0],b['receipts']['characters'][0]
        self.assertEqual(x['configuration']['build']['equipment'][0]['burden'],y['configuration']['build']['equipment'][0]['burden'])
        self.assertAlmostEqual(y['profiles'][0]['inherent_damage'],79-.7*26)
        self.assertEqual(x['profiles'][0]['fixed_ap'],y['profiles'][0]['fixed_ap'])
        self.assertEqual(2*x['profiles'][0]['attribute_contribution'],y['profiles'][0]['attribute_contribution'])

    def test_hulking_uses_actual_str_shape_and_caps_both_power_choices(self):
        c=example_case(100,5,'conventional');c['case']['shape']='war_pick'
        a=compile_case(c);b=compile_case(example_case(100,5,'hulking'))
        self.assertEqual(a['scene']['characters'][0]['build']['allocated'],b['scene']['characters'][0]['build']['allocated'])
        for power in ('powered','unpowered'):
            s=Session(b['scene']);r=s.resolve(attack(power=power))
            self.assertLessEqual(r['attack_bonus'],16)
        x,y=a['receipts']['characters'][0],b['receipts']['characters'][0]
        self.assertEqual(2*x['profiles'][0]['attribute_contribution'],y['profiles'][0]['attribute_contribution'])
        self.assertAlmostEqual(y['configuration']['build']['equipment'][0]['burden'],1.5*x['configuration']['build']['equipment'][0]['burden'])
        p=example_case(25,2,'hulking');p['case']['shape']='rapier'
        with self.assertRaisesRegex(ValueError,'STR-mode'):compile_case(p)

    def test_zero_armor_is_no_fictitious_equipped_component(self):
        r=compile_case(example_case(opponent='unarmored'))
        self.assertFalse(any(c['id']=='target_armor' for c in r['scene']['engineering']['components']))
        self.assertFalse(any(g['id']=='armor' for g in r['scene']['characters'][1]['build']['equipment']))

    def test_material_controls_use_identical_actual_attribute_allocation(self):
        actors=[]
        for opponent in ('unarmored','light_armor','heavy_boughsteel','heavy_adamantite'):
            r=compile_case(example_case(5,1,opponent=opponent));actors.append(r['scene']['characters'][1]['build']['allocated'])
        self.assertTrue(all(a==actors[0] for a in actors))

    def test_reinvestment_moves_real_points_and_never_duplicates_weight(self):
        p=example_case(100,5,'lightweight_vibro');fixed=compile_case(p)
        p['tuning']['allocation']='handling_floor';reinvest=compile_case(p)
        a,b=[x['receipts']['characters'][0] for x in (fixed,reinvest)]
        self.assertLess(b['attributes']['effective']['dex'],a['attributes']['effective']['dex'])
        self.assertGreater(b['stats']['max_hp'],a['stats']['max_hp'])
        self.assertEqual(a['receipt']['attribute_spent'],b['receipt']['attribute_spent'])
        gear=b['configuration']['build']['equipment']
        self.assertEqual(sum(g['burden'] for g in gear if g['governing']=='weight'),b['stats']['shared_weight'])
        self.assertGreaterEqual(b['stats']['handling'],gear[0]['burden'])

    def test_structure_unknown_demands_are_explicit_and_enforced(self):
        p=example_case();p['tuning']['active_burst_load']=1000
        with self.assertRaisesRegex(ValueError,'feasible'):compile_case(p)

    def test_no_level_gate_but_real_handling_still_required(self):
        compile_case(example_case(100,1))
        with self.assertRaisesRegex(ValueError,'qualification'):compile_case(example_case(5,5))

    def test_target_memory_and_ap_variants_use_same_kernel(self):
        for m in (1.5,1.75,2):
            p=example_case(5,1);p['case']['ap_multiplier']=m;r=compile_case(p);s=Session(r['scene'])
            first=s.resolve(attack());second=s.resolve(attack('second',2))
            self.assertEqual(first['effective_ap'],28);self.assertEqual(second['effective_ap'],int(28*m))

    def test_mutation_unsafe_policy_and_unknown_fields_reject(self):
        p=example_case();before=canonical(p);compile_case(p);self.assertEqual(canonical(p),before)
        p['extra']=True
        with self.assertRaises(ValueError):compile_case(p)
        p=example_case();p['training_policy']['training']['accuracy']['price']={'op':'exec','args':[1]}
        with self.assertRaises(ValueError):compile_case(p)
        p=example_case(construction='conventional');p['case']['ap_multiplier']=1.5
        with self.assertRaisesRegex(ValueError,'Vibro attunement'):compile_case(p)


class MatrixTransportTests(unittest.TestCase):
    def test_pages_have_no_missing_cases_and_respect_worker_admission(self):
        p=example_study(100);labels=[];encounters=0
        while True:
            r=matrix_page(p);prepare(r['plan']);labels += [c['label'] for c in r['plan']['cases']];encounters+=r['planned_encounters']
            self.assertLessEqual(r['conservative_work'],50000000)
            self.assertLessEqual(r['compiler_expression_steps'],2000000)
            if r['next_offset'] is None:break
            p['offset']=r['next_offset']
        self.assertEqual(len(labels),390);self.assertEqual(len(set(labels)),390);self.assertEqual(encounters,39000)

    def test_compiled_plan_repeats_and_old_shape_accepted(self):
        p=example_study(4);p['page_size']=2;r=matrix_page(p)
        a=simulate(dict(plan=r['plan']),lambda n:True);b=simulate(dict(plan=r['plan']),lambda n:True)
        self.assertEqual(a['simulation_sha256'],b['simulation_sha256'])

    def test_invalid_offset_duplicate_rows_and_odd_trials_reject(self):
        for change in (dict(offset=390),dict(trials=3),dict(rows=[dict(level=5,quality=1)]*2)):
            p=example_study();p.update(change)
            with self.assertRaises(ValueError):matrix_page(p)

    def test_api_is_read_only_and_four_tool_transport_stays_frozen(self):
        with TemporaryDirectory() as tmp,closing(store.connect(Path(tmp))) as db:
            transport=canonical(mcp.TOOLS)
            for i,(action,payload) in enumerate((('technology.specification',{}),('technology.construct',example_case()),('technology.matrix',dict(example_study(4),page_size=1)))):
                req=dict(experiment_id=f'00000000-0000-4000-8400-{i:012d}',experiment_type='hp_d20_duel_v1',seed=0,trials=1,
                    configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action=action,payload=payload)))
                self.assertEqual(mcp.call(db,'submit_experiment',req)['engine'],'technology-research-1')
            self.assertEqual(db.execute('SELECT count(*) FROM jobs').fetchone()[0],0)
            self.assertEqual(db.execute('SELECT count(*) FROM research_commands').fetchone()[0],0)
            self.assertEqual(canonical(mcp.TOOLS),transport)


if __name__=='__main__':unittest.main()
