"""Research acceptance contracts: transport, formulas, accounting, events and resume."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4
import json
import time
import unittest
from combat_lab import mcp,store,VERSION
from combat_lab.engine import canonical
from combat_lab.expressions import Evaluator,validate,dependency_order,ref as R,op as O
from combat_lab.research_rules import default_ruleset,hp_candidate,validate_ruleset
from combat_lab.research_builds import standard_build,construct
from combat_lab.research_jobs import simulate,expand_plan,digest,patch
from combat_lab.research_combat import encounter
from combat_lab.research_api import handle,initialize


def args(action,payload=None,command_id=None):
    return dict(experiment_id=command_id or str(uuid4()),experiment_type='hp_d20_duel_v1',seed=0,trials=1,
        configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action=action,payload=payload or {})))


def plan(trials=8):
    return dict(kind='tournament',ruleset=default_ruleset(),levels=[25],trials=trials,seed=42,max_rounds=100,max_encounters=10000)


def property_(stat,value,mode='add'):
    return dict(weight=0,cost=0,requirements=True,excludes=[],modifiers=[dict(stat=stat,mode=mode,value=value,when=True)])


class ExpressionTests(unittest.TestCase):
    def test_piecewise_is_marginal_at_boundaries(self):
        for end,expected in ((0,0),(50,200),(75,287.5),(100,375),(150,525)):
            e=dict(op='marginal',value=R('end'),bands=[[50,4],[100,3.5],[None,3]])
            validate(e,{'end'});self.assertEqual(Evaluator({'end':end}).evaluate(e),expected)

    def test_lookup_rounding_boolean_and_curves(self):
        self.assertEqual(Evaluator({}).evaluate(dict(op='curve',value=5,points=[[0,2],[10,4]])),3)
        self.assertEqual(Evaluator({}).evaluate(dict(op='lookup',value=3,points=[[2,5]],default=9)),9)
        self.assertEqual(Evaluator({}).evaluate(O('round',2.5)),2)
        self.assertFalse(Evaluator({}).evaluate(O('and',True,O('not',True))))
        self.assertEqual(Evaluator({}).evaluate(O('if',True,4,O('div',1,0))),4)

    def test_reject_code_undefined_cycles_domains_limits(self):
        for e in ('__import__(os)',{'op':'eval','args':[1]},R('filesystem.path'),O('div',1,0),O('pow',2,10000)):
            with self.assertRaises(ValueError):validate(e,set())
        with self.assertRaises(ValueError):dependency_order({'a':R('formula.b'),'b':R('formula.a')},set())
        e=1
        for _ in range(40):e=O('add',e,1)
        with self.assertRaises(ValueError):validate(e,set())
        with self.assertRaises(ValueError):Evaluator({},steps=1).evaluate(O('add',1,2))
        with self.assertRaises(ValueError):validate(O('random',0,1),set())
        self.assertEqual(Evaluator({},seed=42).evaluate(O('random',0,1)),Evaluator({},seed=42).evaluate(O('random',0,1)))


class ConstructionTests(unittest.TestCase):
    def test_hp_models_and_independent_caps(self):
        b=standard_build('health');b.update(training_weights={},final_spending=[],ranks={'hp':2})
        results=[]
        for kind in ('control','flat-3.5','gentle','moderate'):
            r=hp_candidate(kind);validate_ruleset(r);f=construct(b,100,r);results.append(f['stats']['max_hp'])
            self.assertLessEqual(f['receipt']['named_values']['hp_purchased'],1.5*f['receipt']['named_values']['natural_hp'])
        self.assertGreater(results[0],results[1]);self.assertGreater(results[2],results[3])
        r=default_ruleset();r['formulas']['hp_nominal']=dict(op='marginal',value=R('rank.hp'),bands=[[2,30],[None,10]])
        b['ranks']['hp']=4;f=construct(b,100,r)
        self.assertEqual(f['receipt']['named_values']['hp_nominal'],80)

    def test_exact_equipment_substitution_and_lawful_saved_tp(self):
        r=default_ruleset();r['properties']['accuracy-four']=property_('physical_accuracy',4)
        b=standard_build('damage');b.update(ranks={'accuracy':6},training_weights={},final_spending=[],substitute=['accuracy'])
        plain=construct(b,25,r)
        b['properties']=['accuracy-four'];equipped=construct(b,25,r)
        receipt=equipped['receipt'];saved=receipt['substitution'][0]
        self.assertEqual(saved['ranks_removed'],4)
        self.assertEqual(plain['receipt']['tp_spent']-receipt['tp_spent'],saved['exact_tp_saved'])
        self.assertEqual(plain['stats']['physical_accuracy'],equipped['stats']['physical_accuracy'])
        b['final_spending']=['physical_damage'];spent=construct(b,25,r)
        self.assertLessEqual(spent['receipt']['tp_spent'],spent['receipt']['available_tp'])
        self.assertGreater(spent['receipt']['purchased_ranks']['physical_damage'],0)

    def test_price_curve_and_equipment_exclusion(self):
        r=default_ruleset();r['price_formulas']['physical_damage']=O('mul',R('rank'),2)
        b=standard_build('damage');b.update(ranks={'physical_damage':3},training_weights={},final_spending=[])
        self.assertEqual(construct(b,25,r)['receipt']['tp_costs']['physical_damage'],12)
        r['properties'].update(a=property_('armor',1),b=property_('evasion',1));r['properties']['a']['excludes']=['b']
        b['properties']=['a','b']
        with self.assertRaises(ValueError):construct(b,25,r)

    def test_deflection_all_classes_and_front_loaded_armor(self):
        r=default_ruleset()
        for name,bonus in (('light',1),('medium',2),('heavy',3)):
            r['properties'][name]=property_('armor',.5,'mul')
            r['properties'][name]['modifiers'].append(dict(stat='evasion',mode='add',value=bonus,when=True))
            b=standard_build('armor');b['equipment_profile']=name
            baseline=construct(b,25,r);b['properties']=[name];f=construct(b,25,r)
            self.assertEqual(f['stats']['armor'],baseline['stats']['armor']*.5)
            self.assertEqual(f['stats']['evasion'],baseline['stats']['evasion']+bonus)
        r['formulas']['armor']=O('add',R('legacy.armor'),O('mul',R('rank.armor'),dict(op='curve',value=R('level'),points=[[1,2],[25,3],[100,3]])))
        self.assertTrue(validate_ruleset(r)['valid'])

    def test_programmable_progression_and_attribute_formulas(self):
        r=default_ruleset();r['progression']['attribute_budget']=12
        r['attribute_formulas']['str']=O('mul',R('raw_attr.str'),1.25)
        b=standard_build('damage');f=construct(b,25,r)
        self.assertEqual(sum(f['receipt']['allocated'].values()),12)
        self.assertEqual(f['attributes']['str']%1,.5)


class CombatResearchTests(unittest.TestCase):
    def test_event_effect_changes_combat_without_source_change(self):
        r=default_ruleset();builds=[construct(standard_build(a),25,r) for a in ('damage','health')]
        r['triggers']=[dict(name='opening-damage',event='combat_init',when=True,max_per_combat=1,
            effects=[dict(target='target',field='hp',mode='set',value=1,duration=0)])]
        validate_ruleset(r);a=encounter(builds,r,42,0,trace=True)
        self.assertTrue(any(e.get('trigger')=='opening-damage' for e in a['trace']))
        self.assertEqual(a,encounter(builds,r,42,0,trace=True))

    def test_full_six_ladder_is_derived_and_consistent(self):
        r=simulate(dict(plan=plan()),lambda _:True)
        self.assertEqual(len(r['matchups']),15)
        ladder=r['ladders'][0]['ladder'];self.assertEqual(len(ladder),6)
        for b in ladder:
            self.assertEqual(b['sample_size'],40)
            self.assertAlmostEqual(b['universal_win_rate'],sum(o['win_rate'] for o in b['opponents'])/5)
        self.assertTrue(all(x['totals_valid'] for x in r['consistency_checks']))
        self.assertEqual(r['simulation_sha256'],simulate(dict(plan=plan()),lambda _:True)['simulation_sha256'])

    def test_multi_level_sweep_and_baseline_deltas(self):
        p=plan(4);p.update(kind='sweep',levels=[25,100],sweep=[dict(path=['formulas','natural_hp'],values=[hp_candidate('gentle')['formulas']['natural_hp']])])
        r=simulate(dict(plan=p),lambda _:True)
        self.assertEqual(len(r['ladders']),4)
        self.assertTrue(all(b['delta_pp']==0 for g in r['ladders'] if g['variant']=='baseline' for b in g['ladder']))

    def test_cancel_resume_deterministic(self):
        p=plan(20);batches={};spec=dict(plan=p)
        self.assertIsNone(simulate(spec,lambda n:n<40,lambda i:deepcopy(batches.get(i)),lambda i,a:batches.__setitem__(i,deepcopy(a))))
        resumed=simulate(spec,lambda n:True,lambda i:deepcopy(batches.get(i)),lambda i,a:batches.__setitem__(i,deepcopy(a)))
        self.assertEqual(resumed['simulation_sha256'],simulate(spec,lambda n:True)['simulation_sha256'])

    def test_optimizer_independent_validation_and_budget(self):
        p=plan(4);b=standard_build('damage');p.update(kind='optimize',optimization=dict(base=b,max_candidates=2,candidates=[dict(b,attribute_weights=dict(str=.3,dex=.1,end=.4,int=0,skill=.2))]))
        r=simulate(dict(plan=p),lambda _:True)
        self.assertEqual(len(r['optimization']['ranking']),2)
        self.assertEqual({t['task']['phase'] for t in r['matchups']},{'train','validation'})
        p['validation_seed']=p['seed']
        with self.assertRaises(ValueError):expand_plan(p)
        p=plan();p['max_encounters']=1
        with self.assertRaises(ValueError):expand_plan(p)


class StableAPI(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory();self.db=store.connect(Path(self.tmp.name));initialize(self.db)
    def tearDown(self):self.db.close();self.tmp.cleanup()
    def call(self,action,p=None):return mcp.call(self.db,'submit_experiment',args(action,p))
    def test_current_outer_schema_supports_all_mutations_without_refresh(self):
        before=digest(mcp.TOOLS['submit_experiment']['inputSchema'])
        cap=self.call('capabilities');self.assertEqual(cap['engine'],'research-1')
        h=self.call('ruleset.create')['ruleset_id']
        second=self.call('ruleset.patch',dict(ruleset_id=h,changes=[dict(op='set',path=['formulas','natural_hp'],value=hp_candidate('gentle')['formulas']['natural_hp'])]))['ruleset_id']
        self.call('checkpoint.set',dict(name='baseline',ruleset_id=h,expected_revision=0,tags=['control']))
        self.call('checkpoint.set',dict(name='baseline',ruleset_id=second,expected_revision=1,tags=[]))
        restored=self.call('checkpoint.restore',dict(name='baseline',revision=1,expected_revision=2))
        self.assertEqual(restored['ruleset_id'],h)
        self.assertEqual(before,digest(mcp.TOOLS['submit_experiment']['inputSchema']))
        self.assertEqual(len(self.call('checkpoint.history',dict(name='baseline'))['history']),3)
        self.assertIn('actions',self.call('specification'))
    def test_idempotency_and_precise_invalid_paths(self):
        request=args('ruleset.create');one=mcp.call(self.db,'submit_experiment',request)
        self.assertEqual(one,mcp.call(self.db,'submit_experiment',request))
        request['configuration']['request']['payload']={'ruleset':hp_candidate('gentle')}
        with self.assertRaisesRegex(ValueError,'experiment_id'):mcp.call(self.db,'submit_experiment',request)
        bad=default_ruleset();bad['formulas']['max_hp']=R('undefined')
        with self.assertRaisesRegex(ValueError,'formulas.max_hp'):self.call('ruleset.validate',dict(ruleset=bad))
    def test_submit_persists_immutable_snapshot(self):
        self.db.execute('INSERT OR REPLACE INTO worker VALUES (1,?)',(time.time(),));self.db.execute("INSERT OR REPLACE INTO worker_capabilities VALUES (1,'research-1')");self.db.commit()
        response=self.call('job.submit',dict(plan=plan(2)))
        spec=json.loads(self.db.execute('SELECT spec FROM jobs WHERE id=?',(response['job_id'],)).fetchone()[0])
        self.assertEqual(spec['plan']['ruleset'],default_ruleset())
        self.assertEqual(spec['engine_version'],VERSION)
        self.call('job.cancel',dict(job_id=response['job_id']));resumed=self.call('job.resume',dict(job_id=response['job_id']))
        self.assertEqual(resumed['state'],'queued')

    def test_submit_expands_plan_before_the_queue_write_lock(self):
        # A running job's checkpoints share the queue; building every variant's
        # fighters inside BEGIN IMMEDIATE starved them past the busy timeout.
        from unittest import mock
        from combat_lab import research_api
        self.db.execute('INSERT OR REPLACE INTO worker VALUES (1,?)',(time.time(),));self.db.execute("INSERT OR REPLACE INTO worker_capabilities VALUES (1,'research-1')");self.db.commit()
        seen=[];real=research_api.expand_plan
        def spy(plan):
            seen.append(self.db.in_transaction);return real(plan)
        research_api._SUBMIT.clear()
        with mock.patch.object(research_api,'expand_plan',spy):
            response=self.call('job.submit',dict(plan=plan(2)))
        self.assertEqual(seen,[False])
        self.assertEqual(response['state'],'queued')
        self.assertIsNotNone(self.db.execute('SELECT id FROM jobs WHERE id=?',(response['job_id'],)).fetchone())
    def test_submit_preflight_failures_are_not_cached(self):
        from combat_lab import research_api
        research_api._SUBMIT.clear()
        bad=plan(2);bad['trials']=3
        with self.assertRaises(ValueError):self.call('job.submit',dict(plan=bad))
        self.assertEqual(research_api._SUBMIT,{})


class DeploymentRecoveryTests(unittest.TestCase):
    def test_staged_failure_leaves_running_release_and_install_failure_rolls_back(self):
        from combat_lab.deployment import deploy
        class Actions:
            def __init__(self,fail):self.fail=fail;self.calls=[]
            def __getattr__(self,name):
                def action():
                    self.calls.append(name)
                    if name==self.fail:raise RuntimeError('injected failure')
                return action
        failed_stage=Actions('validate_stage')
        with self.assertRaises(RuntimeError):deploy(failed_stage)
        self.assertEqual(failed_stage.calls,['preflight','validate_stage'])
        for phase in ('stop','install','start','verify'):
            broken=Actions(phase)
            with self.assertRaises(RuntimeError):deploy(broken)
            self.assertEqual(broken.calls[-4:],['stop_failed_release','restore','start_previous','verify_previous'])


class AdditionalContracts(unittest.TestCase):
    def test_corrected_dex_and_precision_bonuses(self):
        from combat_lab.specialty_fixtures import gear
        r=default_ruleset();b=standard_build('generalist');b.update(allocated={k:0 for k in b['attribute_weights']},hero_bonus={k:0 for k in b['attribute_weights']},training_weights={},final_spending=[])
        values={}
        for scaling in ('str','dex','both'):
            b['gear']=gear(25,scaling=scaling);values[scaling]=construct(b,25,r)
        self.assertEqual(values['str']['stats']['physical_raw']-values['dex']['stats']['physical_raw'],5)
        self.assertEqual(values['both']['stats']['physical_raw']-values['str']['stats']['physical_raw'],5)
        self.assertEqual(values['str']['stats']['evasion'],values['dex']['stats']['evasion'])
        bonus={}
        for identity in ('hulking','precision'):
            b['gear']=gear(25,identity=identity);b['gear']['weapon']['specialty']['modifiers']['flat_damage']=20
            bonus[identity]=construct(b,25,r)['stats']['physical_raw']
        self.assertEqual(bonus['hulking']-bonus['precision'],10)

    def test_examples_and_exported_schema_are_synchronized(self):
        from scripts.build_research_examples import examples
        from combat_lab.research_schema import schema
        root=Path(__file__).resolve().parent.parent
        self.assertEqual(json.loads((root/'schemas/research-v1.schema.json').read_text()),schema())
        for name,value in examples().items():
            self.assertEqual(json.loads((root/'examples/research-4'/(name.replace('_','-')+'.json')).read_text()),value)
        self.assertLess(len(canonical(schema('expression'))),10000)

    def test_mirror_reporting_and_programmable_objective(self):
        p=plan(4);p.update(mirror=True,kind='balance',objectives=[dict(metric='expression',expression=R('metric.win_rate'),weight=1)])
        r=simulate(dict(plan=p),lambda _:True)
        self.assertEqual(len(r['matchups']),21)
        self.assertTrue(all(len(b['opponents'])==6 for b in r['ladders'][0]['ladder']))
        self.assertTrue(r['recommendations'])
