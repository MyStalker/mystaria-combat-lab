"""Upgrade 3.2 arithmetic, public generation, diagnostics and compatibility."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import time
import unittest
from uuid import uuid4

from combat_lab import VERSION, mcp, store
from combat_lab.experiments import simulate,total_trials
from combat_lab.training_rules import resolve,probabilities,resolve_fighter,damage,rank_cost
from combat_lab.hp_d20_v2_rules import resolve as frozen_resolve
from combat_lab.training_fixtures import fighter,parameters
from combat_lab.training_schema import validate
from combat_lab.training_generation import (LEVELS,HYBRIDS,build_spec,candidate_parameters,
    diagnostic_batches,generate_fighter)

ROOT=Path(__file__).resolve().parent.parent


def example(name='generated'):
    return json.loads((ROOT/f'examples/training-3.2-{name}.json').read_text())


class FlexibleSpecializationTests(unittest.TestCase):
    def test_retained_candidate_prices(self):
        p=candidate_parameters()
        accuracy=p['training_schedule']['accuracy']['price_ladder']
        self.assertEqual([rank_cost(r,accuracy) for r in (1,5,9,13,17,21,25,29,33)],
            [2,5,10,17,26,37,50,65,82])
        hp=p['training_schedule']['hp']['price_ladder']
        self.assertEqual([rank_cost(r,hp) for r in range(1,13)],[1]*4+[2]*4+[7]*4)

    def test_natural_boundaries_and_400_outcome_analytic_agreement(self):
        p=candidate_parameters()
        for attack,evasion in ((-100,100),(100,-100),(2,4),(4.5,2.5)):
            outcomes=[resolve(r,attack,evasion,c,p) for r in range(1,21) for c in range(1,21)]
            analytic=probabilities(attack,evasion,p)
            self.assertEqual(sum(x['hit'] for x in outcomes)/400,analytic['hit_including_critical'])
            self.assertEqual(sum(x['critical'] for x in outcomes)/400,analytic['critical_success'])
            self.assertGreaterEqual(analytic['hit_including_critical'],.05)
            self.assertLessEqual(analytic['hit_including_critical'],.95)
            self.assertFalse(resolve(1,attack,evasion,20,p)['hit'])
            self.assertTrue(resolve(20,attack,evasion,20,p)['critical'])
            self.assertFalse(resolve(20,attack,evasion,1,p)['critical'])
        self.assertFalse(frozen_resolve(20,-100,100,20)['hit'])
        self.assertTrue(frozen_resolve(1,100,-100,1)['hit'])
        self.assertEqual(probabilities(100,-100,p)['critical_success'],.0475)
        self.assertEqual(probabilities(-100,100,p)['critical_success'],.0025)

    def test_confirmation_snapshot_and_armor_zero_damage(self):
        p=candidate_parameters()
        r=resolve(20,7-2,3-2,6,p)
        self.assertTrue(r['critical'])
        self.assertEqual((r['attack_bonus'],r['defense_target'],r['confirmation_total']),(5,11,11))
        self.assertFalse(resolve(20,5,1,5,p)['critical'])
        s=example('duel')
        for f in s['matchups'][0]['combatants']:
            f['equipment']['armor']['rating']=1000000
        r=simulate(s,lambda _:True)['matchups'][0]
        self.assertEqual(r['no_static_offensive_directions'],[0,1])
        self.assertEqual(r['analytic'][0]['normal'],0)
        self.assertGreater(r['analytic'][0]['hit_chance'],0)

    def test_hp_caps_partial_and_wasted_purchase_rejection(self):
        f=fighter('generalist',100,variant='attribute_only')
        f['progression']['extra_earned_sp']=5000  # Explicit resources isolate cap arithmetic.
        for percent in (50,100,150,37.5):
            p=candidate_parameters(cap_percent=percent)
            base=resolve_fighter(f,p)['max_hp']
            cap=int(base*percent/100)
            ranks=(cap+39)//40
            f['training']['hp']=ranks
            r=resolve_fighter(f,p)
            d=r['ledger']['hp_training']
            self.assertEqual(r['max_hp'],base+cap)
            self.assertEqual(r['max_reserve'],r['max_hp'])
            self.assertEqual(d['cap_hp'],cap)
            self.assertEqual(sum(d['effective_hp_per_rank']),cap)
            self.assertEqual(d['partially_effective_rank'],ranks if cap%40 else None)
            f['training']['hp']+=1
            with self.assertRaisesRegex(ValueError,'no ordinary HP benefit'):
                resolve_fighter(f,p)
            f['training']['hp']=0
        p=candidate_parameters(cap_percent=0)
        f['training']['hp']=1
        with self.assertRaises(ValueError): resolve_fighter(f,p)

    def test_uncapped_static_scaled_and_fractional_noop(self):
        for level in LEVELS:
            f=fighter('generalist',level,variant='attribute_only')
            p=candidate_parameters(hp_per_level=.25)
            before=resolve_fighter(f,p)['max_hp']
            f['training']['hp']=1
            r=resolve_fighter(f,p)
            self.assertEqual(r['max_hp']-before,int(40+.25*(level-1)))
            self.assertIsNone(r['ledger']['hp_training']['cap_hp'])
        p=candidate_parameters()
        p['training_schedule']['hp']['unit']=.1
        with self.assertRaisesRegex(ValueError,'no ordinary HP benefit'): resolve_fighter(f,p)

    def test_all_levels_populations_hybrids_caps_legal_and_reproducible(self):
        self.assertEqual(len(HYBRIDS),6)
        for cap in (None,0,50,100,150,37.5):
            p=candidate_parameters(cap_percent=cap)
            count=0
            for s in diagnostic_batches(p=p):
                raw,cfg=validate(s)
                self.assertEqual(raw,s)
                self.assertEqual(cfg,validate(deepcopy(s))[1])
                self.assertEqual(total_trials(s),s['trials']*len(cfg['matchups']))
                for m in cfg['matchups']:
                    for f in m['resolved']:
                        l=f['ledger']
                        self.assertGreaterEqual(l['tp_unspent'],0)
                        self.assertGreaterEqual(l['sp_unspent'],0)
                        self.assertEqual(l['attribute_unspent'],0)
                        self.assertLessEqual(f['weight'],f['weight_capacity'])
                        self.assertGreater(f['attack_bonus'],0)
                    count+=1
            self.assertEqual(count,252)

    def test_custom_ratios_attributes_and_invalid_generation(self):
        p=candidate_parameters()
        for ratio in (.2,.5,.8):
            spec=build_spec('accuracy','damage',primary_share=ratio,
                attribute_weights=dict(str=.4,dex=.2,end=.3,int=0,skill=.1))
            f=generate_fighter(spec,100,True,p,'custom')
            r=resolve_fighter(f,p)
            self.assertEqual(sum(r['ledger']['attribute_allocation'].values()),198)
            if ratio==.2: damage_lean=f['training']['physical_damage']
            if ratio==.8: self.assertLess(f['training']['physical_damage'],damage_lean)
        for mutation in ('zero_weights','duplicate','generalist_hybrid','bad_level','huge_work','both_inputs'):
            s=example()
            item=s['build_generation']['matchups'][0]
            if mutation=='zero_weights': item['left']['attribute_weights']={k:0 for k in item['left']['attribute_weights']}
            if mutation=='duplicate': item['left']['specializations']=['health','health']
            if mutation=='generalist_hybrid': item['left']['specializations']=['generalist','health']
            if mutation=='bad_level': item['level']=2
            if mutation=='huge_work':
                s.update(trials=20000)
                item['limit']=1000
                s['build_generation']['matchups']=[dict(deepcopy(item),name=f'large-{i}') for i in range(16)]
            if mutation=='both_inputs': s['matchups']=[]
            with self.assertRaises(ValueError,msg=mutation): validate(s)

    def test_result_metrics_and_deterministic_examples(self):
        for name in ('attack','duel','generated'):
            s=example(name)
            a=simulate(s,lambda _:True)
            b=simulate(s,lambda _:True)
            self.assertEqual(a['simulation_sha256'],b['simulation_sha256'])
            expected=json.loads((ROOT/'docs/training-3.2-regression.json').read_text())
            self.assertEqual(a['simulation_sha256'],expected['training-3.2-'+name])
            self.assertEqual(a['provenance']['engine_version'],VERSION)
            self.assertEqual(a['input'],s)
            m=a['matchups'][0]
            for c in m['combatants']:
                self.assertEqual(c['remaining_hp']['count'],20)
                self.assertEqual(c['remaining_shimmer']['count'],20)
                self.assertEqual(sum(c['final_guard_counts'].values()),20)
                self.assertIn('tp_costs',c['investment'])
                self.assertIn('mean_confirmed_critical_probability',c)
            for analytic in m['analytic']:
                self.assertIn('static_normal_hits_to_defeat',analytic)
            if name=='generated':
                self.assertIn('damage_fraction_of_generalist',a['build_generation_diagnostics'][0]['combatants'][0])
            self.assertIsNone(simulate(s,lambda _:False))

    def test_simulated_roll_rates_agree_with_predictions(self):
        s=example('attack')
        s.update(trials=10000,trace_trials=0)
        s['matchups'][0]['max_attempts']=1
        # Huge HP without new training expenditure: legal explicit base END fixture.
        target=s['matchups'][0]['combatants'][1]
        target['progression']['starting_base']['end']=10000
        target['training']['hp']=0
        r=simulate(s,lambda _:True)['matchups'][0]
        c=r['combatants'][0]
        self.assertAlmostEqual(c['realized_hit_rate'],r['analytic'][0]['hit_chance'],delta=.01)
        self.assertAlmostEqual(c['realized_confirmed_critical_probability'],r['analytic'][0]['confirmed_critical_chance'],delta=.003)

    def test_old_worker_rejects_all_new_features_before_queue(self):
        s=example()
        args=dict(experiment_id=str(uuid4()),seed=42,trials=20,experiment_type=s['experiment_type'],
            configuration={k:v for k,v in s.items() if k not in ('seed','trials','experiment_type')})
        with tempfile.TemporaryDirectory() as tmp:
            db=store.connect(Path(tmp))
            try:
                db.execute('INSERT INTO worker VALUES (1,?)',(time.time(),))
                for capability in ('training-1','training-prices-1'):
                    db.execute('INSERT OR REPLACE INTO worker_capabilities VALUES (1,?)',(capability,))
                    db.commit()
                    with self.assertRaisesRegex(ValueError,'flexible-specialization-1'):
                        mcp.call(db,'submit_experiment',args)
                    self.assertEqual(db.execute('SELECT count(*) FROM jobs').fetchone()[0],0)
                db.execute("UPDATE worker_capabilities SET version='flexible-specialization-1'")
                db.execute('INSERT INTO worker_runtime VALUES (1,?,?)',(VERSION,'{}'))
                db.commit()
                result=mcp.call(db,'submit_experiment',args)
                self.assertEqual(result['state'],'queued')
                self.assertEqual(result['worker_runtime']['engine_version'],VERSION)
                self.assertEqual(result['trials'],20)
            finally: db.close()

    def test_weapon_multiplier_does_not_change_fixed_ap(self):
        p=candidate_parameters()
        a=generate_fighter(build_spec('damage'),50,True,p,'attacker')
        b=generate_fighter(build_spec('generalist'),50,False,p,'defender')
        ra,rb=resolve_fighter(a,p),resolve_fighter(b,p)
        boosted=damage(ra,rb,p)
        p['weapon_rating_multiplier']=1
        baseline=damage(ra,rb,p)
        self.assertGreater(boosted['raw'],baseline['raw'])
        self.assertEqual(boosted['ap'],baseline['ap'])
