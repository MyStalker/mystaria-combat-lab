from copy import deepcopy
from fractions import Fraction
import unittest
from combat_lab.component_search_fixtures import plan
from combat_lab.component_search import prepare,kernel,select,account
from combat_lab.encounter_jobs import empty
from combat_lab.component_search_jobs import simulate
from combat_lab.machine_construction import part_profile


def training_dimension(p):
    c=kernel(p['base'])['characters'][0]['build'];values=[]
    for label,accuracy,damage in [('current',2,2),('accurate',3,1)]:
        ranks=deepcopy(c['ranks']);ranks.update(accuracy=accuracy,physical_damage=damage)
        values.append(dict(label=label,allocated=deepcopy(c['allocated']),ranks=ranks))
    return dict(kind='character_training',label='training',actor='pilot',values=values)


class ComponentSearchTests(unittest.TestCase):
    def test_complete_cartesian_search_real_materials_and_deduplicated_baseline(self):
        r=prepare(plan());self.assertEqual(r['raw_expansions'],4);self.assertEqual(len(r['rows']),4)
        self.assertEqual(len(r['aliases']),1);self.assertFalse(r['rejected'])
        self.assertEqual({r['template'].components['frame']['material'] for r in r['rows']},{'Boughsteel','Springsteel'})
        self.assertEqual(r['rows'][0]['id'],'baseline')

    def test_compiler_derives_actual_frame_weight_hp_and_stock(self):
        r=prepare(plan());row=next(x for x in r['rows'] if x['template'].components['frame']['material']=='Springsteel')
        s=row['template'];part=next(p for p in s.machines['mech']['recipe']['components'] if p['id']=='frame')
        profile=part_profile(part)
        self.assertEqual(s.components['frame']['finished_weight'],profile['weight'])
        self.assertEqual(s.vitals['mech']['maximum'],profile['hp'])
        self.assertEqual(s.components['frame']['stock_consumed'],profile['weight'])
        self.assertFalse(row['receipts']['canonical_legality_certified'])

    def test_codex_capacity_design_and_actual_fill_are_independent(self):
        r=prepare(plan());reservoir=next(x for x in r['rows'] if x['template'].pools['mech_codex']['capacity']==180)
        pool=reservoir['template'].pools['mech_codex']
        self.assertEqual(pool['discharge'],18);self.assertEqual(pool['recharge'],33.75)
        self.assertEqual(sum(x['amount'] for x in pool['contents']),90)
        self.assertEqual(reservoir['accounting']['totals']['initial_mp'],r['rows'][0]['accounting']['totals']['initial_mp'])

    def test_full_reservoir_cannot_create_free_initial_fuel(self):
        p=plan();p['dimensions'][1]['values'][1]['fill']=1
        r=prepare(p);self.assertEqual(len(r['rows']),2)
        self.assertEqual(len(r['rejected']),2);self.assertTrue(all('initial_mp' in x['reason'] for x in r['rejected']))

    def test_all_codex_designs_requalify_against_frozen_resolver(self):
        p=plan();p['dimensions']=p['dimensions'][1:]
        p['dimensions'][0]['values']=[dict(label=d,design=d,fill=.5) for d in ('standard','reservoir','pulse','rapid_cycle')]
        r=prepare(p);self.assertEqual(len(r['rows']),5);self.assertFalse(r['rejected'])

    def test_character_training_uses_fixed_real_tp_and_attribute_budgets(self):
        p=plan();p['dimensions']=[training_dimension(p)]
        r=prepare(p);self.assertEqual(len(r['rows']),2)
        for row in r['rows']:
            receipt=row['template'].characters['pilot']['receipt']
            self.assertEqual(receipt['spent_tp'],14);self.assertEqual(receipt['attribute_spent'],77)
            self.assertEqual(row['accounting']['characters']['pilot']['spending']['tp'],14)

    def test_overspent_training_is_rejected_without_changing_prices_or_grants(self):
        p=plan();d=training_dimension(p);d['values'][1]['ranks']['accuracy']=100;p['dimensions']=[d]
        r=prepare(p);self.assertEqual(len(r['rows']),1);self.assertEqual(len(r['rejected']),1)
        self.assertEqual(kernel(r['rows'][0]['data'])['characters'][0]['policy'],kernel(p['base'])['characters'][0]['policy'])

    def test_effective_operator_int_is_derived_after_allocation_and_implants(self):
        p=plan();d=training_dimension(p);a=d['values'][1]['allocated'];a['int']+=1;a['skill']-=1;p['dimensions']=[d]
        r=prepare(p);self.assertEqual(len(r['rows']),2)
        for row in r['rows']:
            s=row['template'];self.assertEqual(s.machines['mech']['recipe']['control']['capability'],s.characters['pilot']['attributes']['effective']['int'])

    def test_enemies_and_overlapping_physical_targets_are_not_search_knobs(self):
        p=plan();d=training_dimension(p);d['actor']='foe';p['dimensions']=[d]
        with self.assertRaises(ValueError):prepare(p)
        p=plan();p['dimensions'].append(deepcopy(p['dimensions'][0]));p['dimensions'][-1]['label']='alias'
        with self.assertRaisesRegex(ValueError,'overlapping'):prepare(p)

    def test_identity_and_family_cannot_be_rewritten(self):
        for field,value in [('id','foe_weapon'),('family','hardware')]:
            p=plan();p['dimensions'][0]['values'][1]['part'][field]=value
            with self.assertRaises(ValueError):prepare(p)

    def test_arbitrary_patches_and_budget_policy_changes_reject(self):
        for key in ('changes','policy','grants'):
            p=plan();p['dimensions'][0][key]=[]
            with self.assertRaises(ValueError):prepare(p)

    def test_quality_material_and_static_overload_rejections_are_reported(self):
        for mutate in (lambda part:part.update(quality=6),lambda part:part.update(material='Unknown'),lambda part:part.update(design='fortress')):
            p=plan();mutate(p['dimensions'][0]['values'][1]['part'])
            r=prepare(p);self.assertTrue(r['rejected'])
            self.assertTrue(all(not x['receipts']['canonical_legality_certified'] for x in r['rows']))

    def test_unique_inventory_not_duplicate_assembly_sums(self):
        p=plan();row=prepare(p)['rows'][0];s=row['template'];ids={c for c,o in s.owners.items() if o in ('pilot','mech')}
        self.assertEqual(row['accounting']['component_ids'],sorted(ids))
        self.assertEqual(row['accounting']['totals']['abstract_cost'],sum(s.components[c]['abstract_cost'] for c in ids))

    def test_baseline_must_fit_every_budget_before_any_trial(self):
        for key in ('abstract_cost','stock_consumed','finished_weight','initial_mp','mp_capacity','hex_capacity','consumables'):
            p=plan();p['budget'][key]=0
            with self.assertRaisesRegex(ValueError,'budget'):prepare(p)

    def test_limits_cover_all_training_and_holdout_work_without_truncation(self):
        for key,value in [('max_work',1),('max_candidates',1),('max_expansions',1),('validation_seed',20261204),('train_trials',3)]:
            p=plan();p[key]=value
            with self.assertRaises(ValueError):prepare(p)
        p=plan();r=prepare(p)
        self.assertEqual(r['planned_sequences'],16);self.assertEqual(r['worst_case_encounters'],16)

    def test_semantic_duplicate_options_do_not_run_extra_candidates(self):
        p=plan();p['dimensions'][0]['values'].append(deepcopy(p['dimensions'][0]['values'][0]))
        p['dimensions'][0]['values'][-1]['label']='same_physical_part'
        r=prepare(p);self.assertEqual(len(r['rows']),4);self.assertEqual(r['raw_expansions'],6);self.assertEqual(len(r['aliases']),3)

    def test_seed_changes_do_not_change_qualification_or_candidate_identity(self):
        p=plan();a=prepare(p);p['validation_seed']+=1;b=prepare(p)
        self.assertEqual([r['id'] for r in a['rows']],[r['id'] for r in b['rows']])

    def test_selection_function_accepts_training_only_and_stable_cost_ties(self):
        rows=prepare(plan())['rows'];training={r['id']:dict(completed=2,wins=[0,2]) for r in rows}
        training[rows[-1]['id']]['wins']=[2,0]
        r=select(training,rows);self.assertEqual(r['selected'],rows[-1]['id'])
        self.assertFalse(r['holdout_used_for_selection']);self.assertFalse(r['global_optimum_claimed'])

    def test_separate_trials_preserve_team_wave_carryover(self):
        p=plan(waves=True);p['dimensions']=p['dimensions'][:1];p['max_rounds']=4;p['trace_trials']=1
        r=simulate(dict(plan=p),lambda _:True)
        self.assertEqual(r['completed_sequences'],8)
        for row in r['cases']:
            self.assertTrue(row['summary']['train']['totals_valid']);self.assertTrue(row['summary']['validation']['totals_valid'])
            self.assertTrue(row['aggregate']['traces'])

    def test_close_declared_cost_ties_use_exact_accounting(self):
        rows=prepare(plan())['rows'][:2];training={r['id']:dict(completed=2,wins=[1,1]) for r in rows}
        for row in rows:
            row['accounting']['totals'].update(abstract_cost=1e9,finished_weight=100)
            row['accounting']['exact_totals']['finished_weight']='100'
        rows[0]['accounting']['exact_totals']['abstract_cost']='100000000000000001/100000000'
        rows[1]['accounting']['exact_totals']['abstract_cost']='1000000000'
        self.assertEqual(select(training,rows)['selected'],rows[1]['id'])


if __name__=='__main__':unittest.main()
