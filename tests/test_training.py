"""Budget legality, scale boundaries, Hero routing and seeded engine regressions."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import time
import unittest
from uuid import uuid4
from combat_lab.training_rules import (rank_cost, training_cost, progression, resolve_fighter,
    damage,new_state,apply_damage,apply_sleep,status_hp,technique_probability)
from combat_lab.training_schema import validate
from combat_lab.training_fixtures import fighter,parameters,specification,matchup,BUILDS
from combat_lab.experiments import simulate
from combat_lab import mcp,store

class TrainingTests(unittest.TestCase):
    def test_ladder_and_unbounded_extension(self):
        self.assertEqual([rank_cost(r) for r in (1,4,5,8,9,12,13,16,17,20,21,25,29)],
                         [2,2,4,4,7,7,11,11,16,16,22,29,37])
        schedule=dict(cost_multiplier=1,unit=1)
        for r in (0,1,4,8,20,21,100,1000):
            self.assertEqual(training_cost(r,schedule),sum(rank_cost(i) for i in range(1,r+1)))
        self.assertEqual(training_cost(20,schedule),160)

    def test_attribute_progression_and_skill_income(self):
        for level in (1,5,10,50,100):
            f=fighter('dex_skill',level,variant='attribute_only')
            a,ledger=progression(f)
            n=2*(level-1)
            self.assertEqual(ledger['attribute_spent'],n)
            self.assertEqual(a['end'],17+level//5)
            self.assertEqual(ledger['total_sp'],2*level+2*f['progression']['allocated']['skill'])
            self.assertEqual(ledger['total_tp'],ledger['total_sp'])
        f=fighter('pure_strength',50)
        f['progression']['multipliers']['str']=1.25
        self.assertEqual(progression(f)[0]['str'],156.25)
        f['progression']['hero_bonus']['str']=10
        self.assertEqual(progression(f)[0]['str'],168.75)

    def test_illegal_budgets_and_no_implicit_nonhero(self):
        for mutation in ('attributes','tp','sp','nonhero','bonus'):
            spec=specification(trials=2)
            f=spec['matchups'][0]['combatants'][0]
            if mutation=='attributes': f['progression']['allocated']['str']+=1
            if mutation=='tp': f['training']['hp']=100000
            if mutation=='sp': f['sp_purchases']=[dict(name='illegal',category='ability',cost=10000)]
            if mutation=='nonhero': f.update(hero=False,classification='ordinary')
            if mutation=='bonus':
                f.update(hero=False,classification='ordinary')
                f['progression']['budget']=deepcopy(spec['matchups'][0]['combatants'][1]['progression']['budget'])
                f['progression']['hero_bonus']['str']=1
            with self.assertRaises(ValueError,msg=mutation): validate(spec)

    def test_roster_all_levels_variants_populations_are_legal(self):
        for level in (10,50,100):
            for build in BUILDS:
                for hero in (False,True):
                    for variant in ('attribute_only','balanced','extreme'):
                        p=parameters()
                        f=resolve_fighter(fighter(build,level,hero,variant,p),p)
                        self.assertGreaterEqual(f['ledger']['tp_unspent'],0)
                        self.assertLessEqual(f['weight'],f['weight_capacity'])

    def test_stat_symmetry_uncapped_and_training_units(self):
        p=parameters()
        f=fighter('pure_strength',100,variant='attribute_only')
        a=resolve_fighter(f,p)
        g=deepcopy(f)
        g['progression']['allocated']['str'],g['progression']['allocated']['dex']=0,198
        b=resolve_fighter(g,p)
        self.assertEqual(a['physical_accuracy'],b['physical_accuracy'])
        g['training']['accuracy']=21
        c=resolve_fighter(g,p)
        self.assertGreater(c['physical_accuracy'],20)
        self.assertEqual(c['physical_accuracy']-b['physical_accuracy'],21)
        self.assertNotEqual(c['technique_proficiency_candidate'],sum(c['attributes'][k] for k in ('str','dex')))

    def test_equipment_weight_hands_and_requirements(self):
        for mutation in ('weight','hands','armor','weapon'):
            s=specification(trials=2)
            f=s['matchups'][0]['combatants'][0]
            if mutation=='weight': f['equipment']['armor']['weight']=100000
            if mutation=='hands': f['equipment']['available_hands']=0
            if mutation=='armor': f['equipment']['armor']['requirements']['end']=10000
            if mutation=='weapon': f['equipment']['weapon']['modes'][0]['requirements']['str']=10000
            with self.assertRaises(ValueError,msg=mutation): validate(s)

    def test_dex_full_vs_attribute_only_reduction_and_fixed_ap(self):
        p=parameters(agile=.5)
        f=resolve_fighter(fighter('dex_evasion',100,p=p),p)
        t=resolve_fighter(fighter('generalist',100,False,p=p),p)
        a=damage(f,t,p)
        p['agile_reduction_scope']='whole_output'
        b=damage(f,t,p)
        self.assertGreater(a['raw'],b['raw'])
        self.assertEqual(a['ap'],b['ap'])
        self.assertGreaterEqual(a['normal'],b['normal'])

    def test_either_uses_only_qualified_branch(self):
        from combat_lab.training_rules import governing
        mode=dict(scaling='either',requirements=dict(str=1,dex=100,support_str=1))
        self.assertEqual(governing(mode,dict(str=20,dex=90)),(20,False))

    def test_shimmer_overflow_break_boundary_and_post_break(self):
        p=parameters()
        f=resolve_fighter(fighter('generalist',50),p)
        f.update(max_hp=100,max_reserve=100)
        s=new_state(f)
        m=apply_damage(s,f,102)
        self.assertEqual((m['break_count'],s['hp'],s['reserve'],s['guard']),(1,100,0,'broken'))
        m=apply_damage(s,f,100)
        self.assertTrue(s['defeated'])
        self.assertEqual(m['post_break_damage'],100)
        s=new_state(f)
        m=apply_damage(s,f,101)
        self.assertEqual((s['hp'],s['reserve'],s['guard']),(0,99,'active'))
        self.assertEqual((m['ordinary_hp_absorbed'],m['shimmer_absorbed']),(100,1))
        m=apply_damage(s,f,200)
        self.assertEqual(m['break_count'],0)
        self.assertTrue(s['defeated'])
        f.update(hero=False,max_reserve=0)
        s=new_state(f)
        self.assertEqual(apply_damage(s,f,102)['break_count'],0)
        self.assertTrue(s['defeated'])

    def test_status_hp_endurance_resistance_and_dormant_break(self):
        p=parameters()
        f=resolve_fighter(fighter('end_hp',50),p)
        s=new_state(f)
        hp=f['max_hp']
        apply_sleep(s,f,hp*2,False,1)
        self.assertEqual(s['guard'],'broken')
        self.assertFalse(s['defeated'])
        self.assertEqual(s['sleep_pool'],hp)
        s['hp']=0
        self.assertEqual(status_hp(f,s),hp/4)
        s['guard']='active'
        apply_sleep(s,f,hp*2,False,2)
        self.assertTrue(s['defeated'])

    def test_determinism_cancellation_and_interval_clusters(self):
        spec=specification(trials=20)
        a=simulate(spec,lambda _:True)
        b=simulate(spec,lambda _:True)
        self.assertEqual(a['simulation_sha256'],b['simulation_sha256'])
        self.assertEqual(a['matchups'][0]['combatants'][0]['win_ci95']['clusters'],10)
        self.assertIsNone(simulate(spec,lambda _:False))
        self.assertEqual(spec['schema_version'],3)

    def test_mcp_capability_guard_and_schema_export(self):
        spec=specification(trials=2)
        args=dict(experiment_id=str(uuid4()),experiment_type=spec['experiment_type'],seed=42,trials=2,
                  configuration={k:v for k,v in spec.items() if k not in ('experiment_type','seed','trials')})
        root=Path(__file__).resolve().parent.parent
        self.assertEqual(json.loads((root/'schemas/training-v1.schema.json').read_text()),
                         __import__('combat_lab.training_schema',fromlist=['SCHEMA']).SCHEMA)
        with tempfile.TemporaryDirectory() as temporary:
            db=store.connect(Path(temporary))
            try:
                db.execute('INSERT INTO worker VALUES (1,?)',(time.time(),))
                db.execute("INSERT INTO worker_capabilities VALUES (1,'hp-d20-2')")
                db.commit()
                with self.assertRaisesRegex(ValueError,'training-1'): mcp.call(db,'submit_experiment',args)
                db.execute("UPDATE worker_capabilities SET version='training-1'")
                db.commit()
                self.assertEqual(mcp.call(db,'submit_experiment',args)['state'],'queued')
            finally: db.close()

    def test_confirmed_critical_and_ordinary_onehit_metrics(self):
        s=specification(trials=20,study=True)
        f=s['matchups'][0]['combatants'][0]
        f['equipment']['weapon']['modes'][0]['weapon_rating']=10000
        r=simulate(s,lambda _:True)['matchups'][0]
        target=r['combatants'][1]['metric_totals']
        self.assertEqual(target.get('normal_one_hit_defeats',0)+target.get('critical_one_hit_defeats',0),20)
        self.assertEqual(r['combatants'][1]['endpoints']['hits_to_defeat']['mean'],1)

    def test_boundary_intervals_do_not_claim_certainty(self):
        from combat_lab.training_batch import cluster_interval
        from combat_lab.duel_batch import Moments
        m=Moments()
        for _ in range(200): m.add(0)
        self.assertGreater(cluster_interval(m)['ci95'][1],.01)

    def test_decimal_attribute_calculation_retained_before_floor(self):
        p=parameters()
        f=fighter('generalist',1,variant='attribute_only')
        f['progression']['starting_base'].update(str=15.999999999999998,dex=1)
        f['progression']['multipliers']['str']=1.25
        resolved=resolve_fighter(f,p)
        self.assertEqual(resolved['attributes_exact']['str'],'19.99999999999999750')
        self.assertEqual(resolved['physical_accuracy'],1)
