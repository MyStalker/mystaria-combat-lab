"""Upgrade 3.1 prices, independent statistics and rounded specialist legality."""
from copy import deepcopy
import json
from pathlib import Path
import unittest
from combat_lab.training_rules import rank_cost, training_cost, resolve_fighter, progression
from combat_lab.training_schema import validate
from combat_lab.training_fixtures import (parameters, fighter, historical_fighter,
    evasion_price_ladder, ROUTINE_BUILDS, specification)
from combat_lab.experiments import simulate
from combat_lab import mcp, store
import tempfile
import time
from uuid import uuid4


class TrainingPriceTests(unittest.TestCase):
    def test_exact_evasion_bands_and_indefinite_pairing(self):
        ladder=evasion_price_ladder()
        self.assertEqual([rank_cost(r,ladder) for r in range(1,23)],
            [2]*4+[8]*2+[14]*2+[22]*2+[32]*2+[44]*2+[58]*2+[74]*2+[92]*2+[112]*2)
        for r in range(5,1001):
            self.assertEqual(rank_cost(r,ladder),rank_cost(2*r-5)+rank_cost(2*r-4))
        schedule=dict(cost_multiplier=1,unit=1,price_ladder=ladder)
        for r in (0,1,4,5,18,19,20,100,100000):
            expected=8+sum(rank_cost(i) for i in range(5,2*r-3)) if r>4 else 2*r
            self.assertEqual(training_cost(r,schedule),expected)

    def test_independent_ladders_units_and_round_once(self):
        p=parameters(prices='evasion_3_1')
        custom=dict(bands=[dict(first_rank=1,last_rank=2,tp_per_rank=3)],
            continuation=dict(kind='quadratic_bands',ranks_per_band=2,initial_cost=5,linear=2,quadratic=1))
        p['training_schedule']['hp'].update(price_ladder=custom,cost_multiplier=.5,unit=40)
        f=fighter('generalist',100,variant='attribute_only',p=p)
        f['training'].update(hp=5,evasion=5,accuracy=5,magical_accuracy=5)
        spec=specification(trials=2)
        spec['parameters']=p
        spec['matchups'][0]['combatants'][0]=f
        spec['matchups'][0]['combatants'][1]=fighter('soldier',100,False,'attribute_only',p)
        _,cfg=validate(spec)
        a=cfg['matchups'][0]['resolved'][0]
        self.assertEqual(a['ledger']['tp_costs']['hp'],12)  # ceil((6+10+7)*.5)
        self.assertEqual(a['ledger']['tp_costs']['evasion'],16)
        self.assertEqual(a['ledger']['tp_costs']['accuracy'],12)
        self.assertEqual(a['ledger']['tp_costs']['magical_accuracy'],12)
        self.assertEqual(a['max_hp'],50+4*a['attributes']['end']+200)
        self.assertEqual(a['evasion'],int((a['attributes']['dex']+a['attributes']['end'])//20)+5)
        self.assertEqual(a['physical_accuracy'],int((a['attributes']['str']+a['attributes']['dex'])//20)+5)
        s=p['training_schedule']['hp']
        for n in range(30):
            costs=[3,3]+[5,5,7,7,10,10,14,14,19,19,25,25,32,32,40,40,49,49,59,59,70,70,82,82,95,95,109,109]
            self.assertEqual(training_cost(n,s),(sum(costs[:n])+1)//2)

    def test_invalid_bands_continuations_and_overbudget_reject(self):
        for mutation in ('gap','overlap','reversed','falling','tail_falls','missing_tail','zero','unit','overbudget'):
            s=specification(trials=2)
            s['parameters']=parameters(prices='evasion_3_1')
            e=s['parameters']['training_schedule']['evasion']
            bands=e['price_ladder']['bands']
            if mutation=='gap': bands[1]['first_rank']=6
            if mutation=='overlap': bands[1]['first_rank']=4
            if mutation=='reversed': bands[1]['last_rank']=4
            if mutation=='falling': bands[1]['tp_per_rank']=1
            if mutation=='tail_falls': e['price_ladder']['continuation']['source_start_rank']=1
            if mutation=='missing_tail': del e['price_ladder']['continuation']
            if mutation=='zero': bands[0]['tp_per_rank']=0
            if mutation=='unit': e['unit']=.5
            if mutation=='overbudget': s['matchups'][0]['combatants'][0]['training']['evasion']=100
            with self.assertRaises(ValueError,msg=mutation): validate(s)

    def test_legacy_default_and_historical_digest_preserved(self):
        for stat,s in parameters()['training_schedule'].items():
            self.assertNotIn('price_ladder',s)
            self.assertEqual(training_cost(20,s),160)
        root=Path(__file__).resolve().parent.parent
        # Frozen input, not regenerated using the new routine build policy.
        for name in ('training-1-attack','training-1-duel'):
            s=json.loads((root/'examples'/f'{name}.json').read_text())
            r=simulate(s,lambda _:True)
            expected=json.loads((root/'docs/training-3.1-regression.json').read_text())[name]
            self.assertEqual(r['simulation_sha256'],expected)

    def test_routine_specialists_legal_and_have_offense(self):
        for prices in ('legacy','evasion_3_1'):
            p=parameters(prices=prices)
            for level in (10,50,100):
                for hero in (False,True):
                    reference=resolve_fighter(fighter('generalist',level,hero,p=p),p)
                    for build in ROUTINE_BUILDS:
                        f=fighter(build,level,hero,p=p)
                        r=resolve_fighter(f,p)
                        self.assertGreaterEqual(r['ledger']['tp_unspent'],0)
                        if build in ('dex_evasion','end_hp','armor','technique'):
                            self.assertGreater(f['training']['physical_damage'],0)
                            self.assertGreater(f['training']['accuracy'],0)
                        else:
                            self.assertGreaterEqual(r['attack_bonus'],reference['physical_accuracy'],build)
        p=parameters()
        f=fighter('damage_strength',100,p=p)
        costs=resolve_fighter(f,p)['ledger']['tp_costs']
        # Discrete costs make 80/20 approximate; verify the specialty stays dominant.
        self.assertGreaterEqual(costs['physical_damage']/sum(costs.values()),.65)
        self.assertGreater(costs['hp']+costs['accuracy']+costs['evasion'],0)

    def test_new_examples_reproduce_with_explicit_prices(self):
        root=Path(__file__).resolve().parent.parent
        for name in ('training-3.1-attack','training-3.1-duel'):
            s=json.loads((root/'examples'/f'{name}.json').read_text())
            a=simulate(s,lambda _:True)
            b=simulate(s,lambda _:True)
            self.assertEqual(a['simulation_sha256'],b['simulation_sha256'])
            self.assertEqual(a['provenance']['engine_version'],__import__('combat_lab').VERSION)

    def test_old_worker_rejects_custom_prices_before_queueing(self):
        root=Path(__file__).resolve().parent.parent
        spec=json.loads((root/'examples/training-3.1-duel.json').read_text())
        args=dict(experiment_id=str(uuid4()),experiment_type=spec['experiment_type'],
            seed=spec['seed'],trials=spec['trials'],configuration={k:v for k,v in spec.items()
                if k not in ('experiment_type','seed','trials')})
        with tempfile.TemporaryDirectory() as temporary:
            db=store.connect(Path(temporary))
            try:
                db.execute('INSERT INTO worker VALUES (1,?)',(time.time(),))
                db.execute("INSERT INTO worker_capabilities VALUES (1,'training-1')")
                db.commit()
                with self.assertRaisesRegex(ValueError,'training-prices-1'):
                    mcp.call(db,'submit_experiment',args)
                self.assertEqual(db.execute('SELECT count(*) FROM jobs').fetchone()[0],0)
                db.execute("UPDATE worker_capabilities SET version='training-prices-1'")
                db.commit()
                self.assertEqual(mcp.call(db,'submit_experiment',args)['state'],'queued')
            finally:
                db.close()

    def test_json_transport_whole_number_ratio(self):
        s=specification(trials=2)
        s['parameters']['agile_damage_ratio']=1
        raw,cfg=validate(s)
        self.assertIs(type(raw['parameters']['agile_damage_ratio']),int)
        self.assertIs(type(cfg['parameters']['agile_damage_ratio']),int)
        self.assertEqual(simulate(s,lambda _:True)['output_schema'],3)
        s['parameters']['agile_damage_ratio']=True
        with self.assertRaises(ValueError): validate(s)
