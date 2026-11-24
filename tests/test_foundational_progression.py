"""Upgrade 3.3 contracts: arithmetic, legal generation, replay and live adapter gating."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import time
import unittest
from uuid import uuid4

from combat_lab import mcp,store
from combat_lab.foundation import curve_value,validate_curve,validate_weapon,weapon_contribution,duplicate_builds
from combat_lab.foundation_fixtures import candidate_parameters,candidate_curves,declaration,spec,attribute_experiment,anchors
from combat_lab.foundation_generation import prepare,generate_matchups
from combat_lab.training_generation import build_spec,LEVELS
from combat_lab.training_rules import resolve_fighter,damage,progression,probabilities,resolve,ATTRIBUTES
from combat_lab.training_schema import validate
from combat_lab.training_batch import simulate
from combat_lab.racial_diagnostics import CURRENT,profile,racial_batches

ROOT=Path(__file__).resolve().parent.parent


def fixture(level=1,p=None,hero=True):
    return prepare(build_spec('generalist'),level,hero,p or candidate_parameters(),'fixture',{k:5 for k in ATTRIBUTES})


class FoundationTests(unittest.TestCase):
    def test_independent_bases_and_coefficient_breakdowns(self):
        p=candidate_parameters();f=fixture(p=p);r=resolve_fighter(f,p)
        self.assertEqual((r['max_hp'],r['weight_capacity']),(95,30))
        p['base_stats'].update(ordinary_hp=50,hp_per_end=2,physical_accuracy=7,
            magical_accuracy=3,evasion=4,carrying_capacity=60,capacity_per_str=2,capacity_per_end=3,
            physical_damage=11,magical_damage=17,
            physical_accuracy_coefficients=dict(str=.2,dex=.2,end=0,int=0,skill=0))
        r=resolve_fighter(f,p)
        self.assertEqual((r['max_hp'],r['weight_capacity'],r['physical_accuracy'],r['magical_accuracy'],r['evasion']),
            (60,85,9,3,4))
        self.assertEqual(damage(r,r,p)['contributions']['base'],'11')
        # Partial overrides preserve independently declared historical defaults.
        p['base_stats']=dict(ordinary_hp=100)
        self.assertEqual(resolve_fighter(f,p)['max_hp'],120)

    def test_rebase_before_multiplier_minimum_and_no_double_subtraction(self):
        p=candidate_parameters();f=fixture(p=p)
        for race in CURRENT:
            f['progression'].update(profile(race,5,1))
            current=resolve_fighter(f,p)
            f['progression'].update(profile(race,5,1,True))
            historical=resolve_fighter(f,p)
            self.assertEqual(current['attributes_exact'],historical['attributes_exact'])
            self.assertEqual(current['attributes']['skill'],5)
        f['progression'].update(profile('Kobold',5,1))
        self.assertEqual(resolve_fighter(f,p)['attributes']['str'],1.5)
        f['progression']['starting_base']['str']=10
        self.assertEqual(resolve_fighter(f,p)['attributes']['str'],1)
        s=spec([declaration('all-race-check')]);s['build_generation']['matchups'][0]['left'].update(profile('Kobold',5,1))
        validate(s)
        s['build_generation']['matchups'][0]['left']['racial_rebase']['applicable_attributes'].append('str')
        with self.assertRaises(ValueError):validate(s)

    def test_training_curves_retroactivity_and_independent_prices(self):
        p=candidate_parameters();f=fixture(25,p)
        f['training']['physical_damage']=1;f['training']['hp']=1
        r=resolve_fighter(f,p)
        self.assertEqual((r['effects']['physical_damage'],r['effects']['hp']),(24,40))
        f=fixture(1,p);f['training']['physical_damage']=1;f['training']['hp']=0
        self.assertEqual(resolve_fighter(f,p)['effects']['physical_damage'],4)
        for curve in (dict(kind='static',value=3),dict(kind='linear_level',initial=3,per_level=.5),
            dict(kind='linear_capped',initial=3,per_level=2,maximum=12),anchors([(1,3),(10,12)]),
            dict(kind='bands',bands=[dict(first_level=1,last_level=4,value=3),dict(first_level=5,last_level=100,value=9)])):
            validate_curve(curve)
            p['training_schedule']['physical_damage']['benefit']=curve
            expected=float(curve_value(curve,1,4))
            self.assertEqual(resolve_fighter(f,p)['effects']['physical_damage'],expected)
            self.assertEqual(resolve_fighter(f,p)['ledger']['tp_costs']['physical_damage'],2)
        for name,c in candidate_curves()['damage'].items():
            self.assertEqual(curve_value(c,100),24,name)
        for c in candidate_curves()['hp'].values():self.assertEqual(curve_value(c,100),40)

    def test_partial_caps_and_retaining_early_purchased_ranks(self):
        p=candidate_parameters();f=fixture(1,p);f['progression']['extra_earned_sp']=100
        f['training']['hp']=10
        initial=resolve_fighter(f,p)
        self.assertEqual(initial['ledger']['hp_training']['partial_rank_effective_hp'],5)
        history=[dict(level=1,untrained_ordinary_hp=95) for _ in range(10)]
        f['level']=25;f['hp_purchase_history']=history
        r=resolve_fighter(f,p)
        self.assertEqual(r['max_hp'],2*r['ledger']['hp_training']['untrained_ordinary_hp'])
        self.assertTrue(r['ledger']['hp_training']['retained_earlier_ranks_without_current_benefit'])
        self.assertEqual(r['max_reserve'],r['max_hp'])
        f['training']['hp']=11;f['hp_purchase_history'].append(dict(level=1,untrained_ordinary_hp=95))
        with self.assertRaisesRegex(ValueError,'no benefit when purchased'):resolve_fighter(f,p)
        f=fixture(25,p);f['progression']['extra_earned_sp']=100;f['training']['hp']=1
        for percent in (37.5,50,100,150):
            p['hp_training']['cap']['percent']=percent
            r=resolve_fighter(f,p);self.assertLessEqual(r['effects']['hp'],int(r['ledger']['hp_training']['untrained_ordinary_hp']*percent/100))
        p['hp_training']['cap']=dict(kind='uncapped')
        self.assertIsNone(resolve_fighter(f,p)['ledger']['hp_training']['cap_hp'])

    def test_weapon_anchors_interpolation_endpoint_and_fixed_ap(self):
        p=candidate_parameters()
        for level,target in zip(LEVELS,(14,24,30,47,68,86,107.8)):
            f=resolve_fighter(fixture(level,p),p)
            self.assertAlmostEqual(float(weapon_contribution(f,p)),target)
            ap=f['fixed_ap'];p2=deepcopy(p);p2.pop('weapon_progression')
            self.assertEqual(resolve_fighter(fixture(level,p2),p2)['fixed_ap'],ap)
        self.assertEqual(curve_value(anchors([(1,10),(5,30)]),3),20)
        p['weapon_progression']['contribution']['anchors'][-1]['value']=108
        with self.assertRaises(ValueError):validate_weapon(p['weapon_progression'])
        p['weapon_progression']['preserve_endpoint']=False;validate_weapon(p['weapon_progression'])

    def test_monster_application_stages_modes_and_npc_rejection(self):
        p=candidate_parameters();base=fixture(1,p,False);r=resolve_fighter(base,p)
        target=resolve_fighter(fixture(1,p),p)
        for mode,hp,dmg in [('none',1,1),('hp_only',.5,1),('damage_only',1,1.5),('combined',.5,1.5)]:
            f=deepcopy(base);f.update(encounter_kind='monster',monster_modifiers=dict(policy='introductory_guideline',mode=mode))
            m=resolve_fighter(f,p);self.assertEqual(m['max_hp'],max(1,int(r['max_hp']*hp)))
            d=damage(m,target,p,True)
            self.assertEqual(d['raw'],int(d['contributions']['raw_before_monster']*dmg))
            self.assertEqual(d['delivered'],2*d['normal'])
        f['encounter_kind']='npc'
        with self.assertRaisesRegex(ValueError,'explicit encounter_kind'):resolve_fighter(f,p)
        f['encounter_kind']='monster';f['monster_modifiers']=dict(policy='custom',mode='combined',hp_multiplier=.25,damage_multiplier=2)
        self.assertEqual(resolve_fighter(f,p)['max_hp'],23)

    def test_low_budget_primary_identity_and_budgets(self):
        p=candidate_parameters()
        for specialty,stat in [('damage','physical_damage'),('accuracy','accuracy'),('evasion','evasion'),('health','hp')]:
            s=spec([declaration(specialty,left=build_spec(specialty))],p)
            result=simulate(s,lambda _:True);f=result['resolved_configuration']['matchups'][0]['resolved'][0]
            self.assertGreater(f['ledger']['purchased_ranks'][stat],0)
            d=result['build_generation_diagnostics'][0]['combatants'][0]
            self.assertTrue(d['meaningful_primary_specialization']);self.assertLessEqual(f['ledger']['tp_spent'],f['ledger']['total_tp'])
        s['build_generation'].update(tp_budget_policy='equal_available',equal_tp_budget=1)
        s['build_generation']['matchups'][0]['left']=build_spec('damage')
        r=simulate(s,lambda _:True);d=r['build_generation_diagnostics'][0]['combatants'][0]
        self.assertFalse(d['meaningful_primary_specialization']);self.assertEqual(d['unspent_tp'],1)

    def test_all_levels_armor_populations_and_arbitrary_explicit(self):
        p=candidate_parameters()
        for level in LEVELS:
            for armor in ('light','medium','heavy'):
                for pop in ('hero_vs_nonhero','nonhero_vs_nonhero','hero_vs_hero','hero_vs_monster'):
                    s=spec([declaration(f'{level}-{armor}-{pop}',level,pop,left=build_spec('generalist',equipment_profile=armor))],p)
                    _,cfg=validate(s)
                    self.assertEqual(cfg['matchups'][0]['resolved'][0]['level'],level)
        validate(spec([declaration('arbitrary-L7',7)],p))
        for s in racial_batches([1,5,100],{r:dict(skill_base=5,skill_multiplier=1) for r in CURRENT},p):
            self.assertEqual(len(validate(s)[1]['matchups']),13)
        with self.assertRaises(ValueError):next(racial_batches([1],{}))

    def test_duplicates_and_explicit_build_exports(self):
        s=spec([declaration('duplicates',left=build_spec('generalist'),right=build_spec('generalist'),population='hero_vs_hero')])
        r=simulate(s,lambda _:True)
        self.assertEqual(len(r['duplicate_effective_builds']),1)
        f=deepcopy(r['resolved_configuration']['matchups'][0]['combatants'][0])
        s['build_generation']['matchups'][0]['left']['explicit_fighter']=f
        r2=simulate(s,lambda _:True)
        self.assertEqual(r2['input'],s)

    def test_attribute_economy_direct_and_income_separation(self):
        s=attribute_experiment();r=simulate(s,lambda _:True)
        self.assertEqual(len(r['attribute_economy_diagnostics']),15)
        skill=next(x for x in r['attribute_economy_diagnostics'] if x['attribute']=='skill' and x['effective_attribute_delta']==1)
        self.assertEqual((skill['additional_earned_tp'],skill['additional_earned_sp']),(2,2))
        self.assertEqual(skill['direct_post_armor_damage_delta'],0)
        self.assertTrue(all(x==0 for x in skill['training_effect_deltas'].values()))
        s['matchups'][1]['combatants'][0]['progression']['allocated']['dex']=1
        with self.assertRaisesRegex(ValueError,'unrelated attribute'):validate(s)

    def test_analytic_armor_and_critical_agreement(self):
        p=candidate_parameters();f=resolve_fighter(fixture(p=p),p)
        for attack,evasion in [(-100,100),(0,0),(100,-100)]:
            rolls=[resolve(r,attack,evasion,c,p) for r in range(1,21) for c in range(1,21)]
            prob=probabilities(attack,evasion,p)
            self.assertEqual(sum(x['hit'] for x in rolls)/400,prob['hit_including_critical'])
            self.assertEqual(sum(x['critical'] for x in rolls)/400,prob['critical_success'])
        f['armor']=100000
        self.assertEqual(damage(f,f,p,True)['delivered'],0)

    def test_seeded_sampling_matches_analytical_probabilities_and_damage(self):
        s=spec([declaration('probability-sample')],study=True)
        s['trials']=4000;s['trace_trials']=0
        s['build_generation']['matchups'][0]['limit']=1
        s['parameters']['base_stats']['ordinary_hp']=10000
        r=simulate(s,lambda _:True)['matchups'][0]
        c=r['combatants'][0];a=r['analytic'][0]
        self.assertAlmostEqual(c['realized_hit_rate'],a['hit_chance'],delta=.04)
        self.assertAlmostEqual(c['realized_confirmed_critical_probability'],a['confirmed_critical_chance'],delta=.015)
        self.assertAlmostEqual(c['metric_totals']['post_mitigation_damage_potential']/4000,
            a['expected_damage_per_attempt'],delta=max(1,a['expected_damage_per_attempt']*.12))

    def test_alternative_equipped_routes_and_invalid_curve_rejection(self):
        s=spec([declaration('routes')]);p=s['parameters']
        s['matchups']=generate_matchups(s.pop('build_generation'),p)
        f=s['matchups'][0]['combatants'][0]
        m=deepcopy(f['equipment']['weapon']['modes'][0]);m.update(name='legal-pierce',form='piercing',weapon_rating=100)
        f['equipment']['weapon']['modes'].append(m)
        s['matchups'][0]['combatants'][1]['equipment']['armor']['rating']=40
        r=simulate(s,lambda _:True)['matchups'][0]
        self.assertFalse(r['available_damage_routes'][0]['all_available_damage_routes_zero'])
        self.assertEqual(len(r['available_damage_routes'][0]['routes']),2)
        p['weapon_progression']['contribution']['anchors'][1]['level']=1
        with self.assertRaises(ValueError):validate(s)

    def test_seeded_examples_and_historical_digests(self):
        expected=json.loads((ROOT/'docs/training-3.3-regression.json').read_text())['examples']
        for name in ('duel','attack','generated','races','attributes'):
            s=json.loads((ROOT/f'examples/training-3.3-{name}.json').read_text())
            a=simulate(s,lambda _:True);b=simulate(s,lambda _:True)
            self.assertEqual(a['simulation_sha256'],b['simulation_sha256'])
            self.assertEqual(a['simulation_sha256'],expected[name]['simulation_sha256'])

    def test_capability_gates_new_configuration(self):
        s=spec([declaration('gate')])
        args=dict(experiment_id=str(uuid4()),seed=s['seed'],trials=s['trials'],experiment_type=s['experiment_type'],
            configuration={k:v for k,v in s.items() if k not in ('seed','trials','experiment_type')})
        with tempfile.TemporaryDirectory() as temp:
            db=store.connect(Path(temp));db.execute('INSERT INTO worker VALUES (1,?)',(time.time(),))
            db.execute("INSERT INTO worker_capabilities VALUES (1,'flexible-specialization-1')");db.commit()
            with self.assertRaisesRegex(ValueError,'foundational-progression-1'):mcp.call(db,'submit_experiment',args)
            db.execute("UPDATE worker_capabilities SET version='foundational-progression-1'");db.commit()
            self.assertEqual(mcp.call(db,'submit_experiment',args)['state'],'queued');db.close()


if __name__=='__main__':unittest.main()
