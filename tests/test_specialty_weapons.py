"""3.4 contracts: lawful equipment, independent tuning, transparent generation and replay."""
from copy import deepcopy
import json,sqlite3,tempfile,time,unittest
from pathlib import Path
from uuid import uuid4
from combat_lab import mcp,store
from combat_lab.specialty_fixtures import improved_parameters,gear,build,configuration,examples,TP_TARGETS,HP_MAXIMA
from combat_lab.foundation_fixtures import candidate_parameters,anchors,declaration
from combat_lab.foundation_generation import prepare
from combat_lab.specialty_weapons import ap
from combat_lab.training_rules import resolve_fighter,damage,resolve,probabilities,ATTRIBUTES
from combat_lab.training_schema import validate,SCHEMA
from combat_lab.training_batch import simulate
from combat_lab.engine import canonical

ROOT=Path(__file__).resolve().parent.parent


def fighter(level=25,identity='conventional',scaling='str'):
    p=improved_parameters();f=prepare(build('generalist',level=level),level,True,p,'fixture',{k:5 for k in ATTRIBUTES})
    f['equipment']=gear(level,identity,scaling)
    return f,p


class SpecialtyTests(unittest.TestCase):
    def test_neutral_identities_compare_identical_numerical_foundations(self):
        results=[]
        for identity in ('conventional','hulking','precision'):
            f,p=fighter(identity=identity);r=resolve_fighter(f,p)
            results.append((r['attack_bonus'],r['evasion'],damage(r,r,p)))
        self.assertEqual(results[0],results[1]);self.assertEqual(results[1],results[2])

    def test_independent_gates_support_and_hands(self):
        f,p=fighter(identity='precision');g=f['equipment'];s=g['weapon']['specialty']
        for key in ('str','dex','support_str'):
            v=s['requirements'][key];s['requirements'][key]=10000
            with self.assertRaisesRegex(ValueError,'requirements'):resolve_fighter(f,p)
            s['requirements'][key]=v
        s['restrictions']['required_hands']=2
        with self.assertRaisesRegex(ValueError,'hand'):resolve_fighter(f,p)
        g['weapon']['hands']=2;resolve_fighter(f,p)
        g['available_hands']=1
        with self.assertRaisesRegex(ValueError,'hands'):resolve_fighter(f,p)

    def test_armor_form_scaling_and_weight_restrictions(self):
        f,p=fighter();g=f['equipment'];s=g['weapon']['specialty']
        for restriction,value in (('max_armor_rating',0),('max_armor_weight',0),('allowed_forms',['slashing']),('allowed_scalings',['dex'])):
            s['restrictions']={restriction:value}
            with self.assertRaises(ValueError):resolve_fighter(f,p)
        s['restrictions']={};g['weapon']['weight']=100000
        with self.assertRaisesRegex(ValueError,'Weight'):resolve_fighter(f,p)

    def test_historical_speed_cap_cannot_silently_be_applied(self):
        f,p=fighter(identity='hulking');s=f['equipment']['weapon']['specialty'];s['historical_speed_cap']=30
        s['omitted_mechanics']=[]
        with self.assertRaisesRegex(ValueError,'SPD'):resolve_fighter(f,p)
        s['omitted_mechanics']=['legacy_speed_cap'];r=resolve_fighter(f,p)
        self.assertIn('legacy_speed_cap',r['specialty_weapon']['omitted_mechanics'])
        self.assertEqual(r['movement_feet'],30)

    def test_all_scaling_modes_and_fixed_ap(self):
        for scaling in ('str','dex','both','either'):
            f,p=fighter(scaling=scaling);m=f['equipment']['weapon']['modes'][0]
            m['attribute_scaling']=dict(str=1,dex=1)
            a=resolve_fighter(f,p);s=a['attributes']['str'];d=a['attributes']['dex']
            expected={'str':s,'dex':d,'both':s+d,'either':max(s,d)}[scaling]
            self.assertEqual(float(damage(a,a,p)['contributions']['attribute']),expected)
            fixed=a['fixed_ap'];p['physical_attribute_coefficient']=2;p['damage_identity']['weapon_multiplier']=3
            b=resolve_fighter(f,p);self.assertEqual(b['fixed_ap'],fixed)
            m['construction_ap']=dict(value=7,source_label='explicit retained construction AP receipt')
            self.assertEqual(resolve_fighter(f,p)['fixed_ap'],7)

    def test_new_coefficients_quarters_historical_preserved(self):
        spec=examples()['attack'];spec['parameters']['physical_attribute_coefficient']=.7
        with self.assertRaisesRegex(ValueError,'0.25'):validate(spec)
        for v in (.3,.6,.75,1,1.25):
            spec['parameters']['physical_attribute_coefficient']=v;validate(spec)
        f,p=fighter();f['equipment']['weapon']['modes'][0]['attribute_scaling']=dict(str=.3,dex=1)
        with self.assertRaisesRegex(ValueError,'0.25'):resolve_fighter(f,p)

    def test_damage_components_remain_independent(self):
        f,p=fighter();f['training']['physical_damage']=1;a=resolve_fighter(f,p);base=damage(a,a,p)
        p['damage_identity']['training_multiplier']=2
        changed=damage(a,a,p)
        self.assertEqual(changed['raw']-base['raw'],12)
        self.assertEqual(changed['ap'],base['ap'])
        f['equipment']['weapon']['specialty']['modifiers']['flat_damage']=10
        self.assertEqual(damage(resolve_fighter(f,p),a,p)['raw']-changed['raw'],10)

    def test_armor_zero_natural_roll_and_confirmation_modifiers(self):
        f,p=fighter();a=resolve_fighter(f,p);b=deepcopy(a);b['armor']=1000000
        self.assertEqual(damage(a,b,p,True)['delivered'],0)
        for attack,evasion in ((100,0),(-100,0),(4,9)):
            self.assertFalse(resolve(1,attack,evasion,20,p)['hit'])
            self.assertTrue(resolve(20,attack,evasion,1,p)['hit'])
            self.assertFalse(resolve(20,attack,evasion,1,p)['critical'])
            self.assertTrue(resolve(20,attack,evasion,20,p)['critical'])
            outcomes=[resolve(r,attack,evasion,c,p) for r in range(1,21) for c in range(1,21)]
            expected=probabilities(attack,evasion,p)
            self.assertAlmostEqual(sum(x['hit'] for x in outcomes)/400,expected['hit_including_critical'])
            self.assertAlmostEqual(sum(x['critical'] for x in outcomes)/400,expected['critical_success'])
        self.assertEqual(damage(a,a,p,True)['delivered'],2*damage(a,a,p)['normal'])

    def test_equipment_candidates_reject_and_select_lawfully(self):
        _,cfg=validate(examples()['restrictions']);receipt=cfg['matchups'][0]['_generation_receipts']['equipment'][0]
        self.assertFalse(receipt[0]['eligible']);self.assertTrue(receipt[1]['eligible'])
        self.assertEqual(len(cfg['matchups'][0]['combatants'][0]['equipment']['weapon']['modes']),2)

    def test_complementary_targets_final_spending_and_natural_budgets(self):
        for target in TP_TARGETS:
            b=build(level=100,target=target);b['final_spending']=dict(enabled=False,allowed_statistics=['accuracy','hp'],max_purchases=100)
            spec=configuration([declaration('target',100,'hero_vs_nonhero',b,build('generalist',level=100,philosophy='generalist'))])
            _,cfg=validate(spec);r=cfg['matchups'][0]['resolved'][0]
            self.assertLessEqual(r['ledger']['tp_spent'],r['ledger']['available_tp'])
            self.assertEqual(cfg['matchups'][0]['_generation_receipts']['spending'][0]['final_spending']['tp_spent'],0)
            baseline=r['ledger']['tp_spent'];spec['build_generation']['matchups'][0]['left']['final_spending']['enabled']=True
            _,cfg=validate(spec);r=cfg['matchups'][0]['resolved'][0]
            self.assertGreaterEqual(r['ledger']['tp_spent'],baseline)
            for receipt in cfg['matchups'][0]['_generation_receipts']['spending'][0]['purchases']:
                if receipt['phase']=='final_support':self.assertIn(receipt['statistic'],('accuracy','hp'))
        b=build('damage',level=25);b['attribute_weights']=dict(str=0,dex=0,end=0,int=0,skill=1)
        spec=configuration([declaration('natural',25,left=b,right=build('generalist',level=25,philosophy='generalist'))],policy='natural_skill')
        _,cfg=validate(spec)
        self.assertGreater(cfg['matchups'][0]['resolved'][0]['ledger']['total_tp'],cfg['matchups'][0]['resolved'][1]['ledger']['total_tp'])

    def test_hp_caps_partial_effects_and_purchase_reasons(self):
        b=build('health',level=100,target=1);p=improved_parameters();p['hp_training']['cap']['percent']=1
        spec=configuration([declaration('capped',100,left=b,right=build('generalist',level=100,philosophy='generalist'))],p)
        _,cfg=validate(spec);f=cfg['matchups'][0]['resolved'][0];r=cfg['matchups'][0]['_generation_receipts']['spending'][0]
        self.assertTrue(f['ledger']['hp_training']['cap_reached'])
        self.assertIsNotNone(f['ledger']['hp_training']['partially_effective_rank'])
        # A fractional target can stop before a cap check, so inspect with available TP.
        self.assertIn(r['blocked_next_ranks']['hp']['reason'],('hp_cap_no_further_effect','intended_share_limit'))

    def test_examples_seed_42_repeated_and_unsupported_reporting(self):
        for name,spec in examples().items():
            a=simulate(spec,lambda _:True);b=simulate(spec,lambda _:True)
            self.assertEqual(a['simulation_sha256'],b['simulation_sha256'],name)
            self.assertEqual(a['diagnostic_version'],'specialty-weapons-1')
            self.assertTrue(a['matchups'][0]['specialty_weapons'][0]['omitted_mechanics'])
            self.assertIn('damage_hero_survivability',a['matchups'][0])
            self.assertIn('equipment_choices',a['build_generation_diagnostics'][0]['combatants'][0])

    def test_arbitrary_levels_philosophies_and_unequal_attribute_training(self):
        for level in (1,2,4,5,17,33,99,100):
            for philosophy in ('reinforced','attribute_led','training_led','hybrid','generalist'):
                b=build(level=level,philosophy=philosophy,target=.35)
                if philosophy=='training_led':b['attribute_weights']=dict(str=.15,dex=.25,end=.45,int=0,skill=.15)
                if philosophy=='hybrid':b['specializations']=['damage','health']
                spec=configuration([declaration('arbitrary',level,left=b,right=build('generalist',level=level,philosophy='generalist'))])
                validate(spec)

    def test_equipment_budget_and_effective_duplicates(self):
        spec=examples()['restrictions']
        spec['build_generation']['matchups'][0]['left']['equipment_candidates'][0]['budget_cost']=101
        _,cfg=validate(spec)
        self.assertIn('construction budget',cfg['matchups'][0]['_generation_receipts']['equipment'][0][0]['reason'])
        from combat_lab.foundation import effective_identity
        f,p=fighter();a=resolve_fighter(f,p)
        m=f['equipment']['weapon']['modes'][0]
        m['construction_ap']=dict(value=a['fixed_ap'],source_label='different receipt, same combat power')
        self.assertEqual(effective_identity(a),effective_identity(resolve_fighter(f,p)))

    def test_discovery_schema_and_old_worker_gating(self):
        spec=examples()['attack']
        from combat_lab.spatial_schema import check
        from scripts.validate_examples import arguments
        args=arguments(spec)
        self.assertEqual(mcp.validate('submit_experiment',args),args['experiment_id'])
        with tempfile.TemporaryDirectory() as temporary:
            db=store.connect(Path(temporary));db.execute('INSERT OR REPLACE INTO worker VALUES (1,?)',(time.time(),))
            db.execute("INSERT OR REPLACE INTO worker_capabilities VALUES (1,'foundational-progression-1')");db.commit()
            with self.assertRaisesRegex(ValueError,'specialty-weapons-1'):store.submit(db,str(uuid4()),spec)
            db.execute("UPDATE worker_capabilities SET version='specialty-weapons-1'");db.commit()
            store.submit(db,str(uuid4()),spec);db.close()

    def test_historical_foundation_and_frozen_digests(self):
        data=json.loads((ROOT/'docs/training-3.3-regression.json').read_text())
        for name,record in data['examples'].items():
            spec=json.loads((ROOT/'examples'/f'training-3.3-{name}.json').read_text())
            self.assertEqual(simulate(spec,lambda _:True)['simulation_sha256'],record['simulation_sha256'])
