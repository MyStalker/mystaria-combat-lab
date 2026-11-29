"""Executable powered attacks, construction/resource invariants and worker jobs."""
from contextlib import closing
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import uuid4
import json
import time
import unittest

from combat_lab import VERSION,mcp,store
from combat_lab.engine import canonical
from combat_lab.expressions import ref as R,op as O
from combat_lab.powered_combat import Session,resolve_script
from combat_lab.powered_jobs import prepare,simulate,duel,empty,add
from combat_lab.powered_fixtures import scene,script,plan,attack,component,assembly
from combat_lab.powered_schema import schema
from combat_lab.training_batch import source_provenance

ROOT=Path(__file__).resolve().parent.parent


def set_pool(s,pid,**changes):
    pool=next(p for p in s['engineering']['pools'] if p['id']==pid)
    pool.update(changes)
    cid=next(b['component'] for b in s['pool_components'] if b['pool']==pid)
    c=next(c for c in s['engineering']['components'] if c['id']==cid)
    for rating in c['ratings']:
        if rating['name'] in ('capacity','discharge','recharge'):rating['value']=pool[rating['name']]


def add_cap(s):
    c=component('capacitor','capacitor',.75,dict(capacity=7.5,discharge=7.5,recharge=7.5),'Glassweave')
    s['engineering']['components'].append(c)
    a=s['engineering']['assemblies'][0]
    a['component_ids'].append('capacitor');a['composite_component_ids'].append('capacitor')
    s['characters'][0]['build']['equipment'][0]['burden']+=.75
    s['engineering']['entities'][0]['pool_ids'].append('capacitor')
    s['engineering']['pools'].append(dict(id='capacitor',owner='hero',kind='capacitor',unit='MP',
        capacity=7.5,discharge=7.5,recharge=7.5,colors=['red'],contents=[],provenance=dict(c['provenance'])))
    s['pool_components'].append(dict(pool='capacitor',component='capacitor'))


def charge(identifier='charge',round_number=1,amount=1):
    return dict(kind='charge',id=identifier,round=round_number,actor='hero',source='hero_codex',
                target='capacitor',color='red',amount=amount)


def third_target(s):
    b=deepcopy(s['characters'][1]);b['build']['id']='other';b['build']['name']='other';s['characters'].append(b)
    s['engineering']['entities'].append(dict(id='other',team='enemy',kind='biological',hero=True,
        controller=dict(mode='self',entity='other'),pool_ids=[]))
    for name in ('body','armor'):
        c=deepcopy(next(c for c in s['engineering']['components'] if c['id']=='target_'+name))
        c['id']='other_'+name;s['engineering']['components'].append(c)
        aid='other_'+name+'_assembly'
        s['engineering']['assemblies'].append(assembly(aid,'other','handling' if name=='body' else 'weight',[c['id']]))
        s['loadouts'].append(dict(actor='other',equipment='weapon' if name=='body' else 'armor',assemblies=[aid]))


def request(action,payload=None,command_id=None):
    return dict(experiment_id=command_id or str(uuid4()),experiment_type='hp_d20_duel_v1',seed=0,trials=1,
        configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action=action,payload=payload or {})))


def online(db):
    db.execute('INSERT OR REPLACE INTO worker VALUES (1,?)',(time.time(),))
    db.execute("INSERT OR REPLACE INTO worker_capabilities VALUES (1,'research-1')")
    source=dict(source_provenance(),extensions=['powered-1'])
    db.execute('INSERT OR REPLACE INTO worker_runtime VALUES (1,?,?)',(VERSION,canonical(source)));db.commit()


class AttunementTests(unittest.TestCase):
    def test_first_contact_subsequent_double_ap_no_exponential_stack(self):
        r=resolve_script(script());events=r['trace']
        self.assertEqual([e['effective_ap'] for e in events],[28,56,56,56])
        self.assertEqual([e['baseline_ap'] for e in events],[28]*4)
        self.assertEqual(events[0]['memory_before'],[])
        self.assertEqual(events[0]['memory_after'],['target'])
        self.assertFalse(events[2]['hit'])
        self.assertEqual(r['state']['resources'][0]['total'],6.5)
        self.assertEqual(r['state']['resources'][1]['total'],1)

    def test_zero_damage_contact_attunes_but_miss_does_not(self):
        s=scene();s['characters'][1]['build']['equipment'][1]['armor']=10000
        session=Session(s)
        miss=session.resolve(attack('miss',roll=1));self.assertEqual(miss['memory_after'],[])
        hit=session.resolve(attack('contact',2));self.assertEqual(hit['normal_damage'],0)
        self.assertEqual(hit['memory_after'],['target'])
        self.assertEqual(session.resolve(attack('again',3))['effective_ap'],56)

    def test_target_specific_memory_and_explicit_replacement_policy(self):
        for policy,last_ap in (('oldest',28),('refuse',56)):
            s=scene();third_target(s);s['weapons'][0]['replacement']=policy;session=Session(s)
            a=session.resolve(attack('a'));b=session.resolve(attack('b',2,target='other'))
            c=session.resolve(attack('c',3))
            self.assertEqual((a['effective_ap'],b['effective_ap'],c['effective_ap']),(28,28,last_ap))

    def test_multiple_profiles_cannot_duplicate_one_actual_controller(self):
        s=scene();w=deepcopy(s['weapons'][0]);w['id']='alternate_mode';s['weapons'].append(w)
        session=Session(s);session.resolve(attack())
        result=session.resolve(attack('alternate',2,weapon='alternate_mode'))
        self.assertEqual(result['effective_ap'],56)
        self.assertEqual(len(session.snapshot()['memories']),2)  # one real controller + conventional target weapon
        s['weapons'][-1]['replacement']='refuse'
        with self.assertRaisesRegex(ValueError,'one consistent'):Session(s)
        s['weapons'][-1]['replacement']='oldest'
        a=deepcopy(s['engineering']['assemblies'][0]);a['id']='second_device'
        s['engineering']['assemblies'].append(a)
        s['loadouts'][0]['assemblies'].append(a['id']);s['weapons'][-1]['assembly']=a['id']
        with self.assertRaisesRegex(ValueError,'multi-device allocation'):Session(s)

    def test_ap_candidates_are_parameters_not_new_canon(self):
        for factor,expected in ((1.5,42),(1.75,49),(2,56)):
            s=scene();s['weapons'][0]['parameters'][0]['value']=factor
            q=Session(s);q.resolve(attack());self.assertEqual(q.resolve(attack('second',2))['effective_ap'],expected)


class ConstructionAndAtomicityTests(unittest.TestCase):
    def test_actual_qi_manifest_and_no_shared_structure_double_count(self):
        s=scene();a=s['engineering']['assemblies'][0]
        a['modules']=[dict(id='main',component_ids=['hero_body','hero_drive'],children=['sensor']),
                      dict(id='sensor',component_ids=['hero_drive','hero_sensor'],children=[])]
        q=Session(s);r=q.receipts()
        self.assertEqual(r['construction']['assemblies'][0]['finished_weight'],8.25)
        self.assertEqual(q.characters['hero']['stats']['shared_weight'],8)
        self.assertEqual(q.characters['hero']['stats']['handling'],q.characters['hero']['attributes']['effective']['dex'])
        self.assertFalse(r['canonical_legality_certified'])

    def test_omitted_hardware_burden_missing_components_and_unrated_fallback_reject(self):
        s=scene();s['characters'][0]['build']['equipment'][0]['burden']=6
        with self.assertRaisesRegex(ValueError,'including hardware'):Session(s)
        s=scene();s['engineering']['components'][5]['classification']='unrelated'
        with self.assertRaisesRegex(ValueError,'references|modules'):Session(s)
        s=scene();s['characters'][0]['build']['profiles'][1]['inherent_damage']=500
        with self.assertRaisesRegex(ValueError,'actual physical body'):Session(s)

    def test_resource_ratings_match_real_components(self):
        s=scene();s['engineering']['pools'][0]['capacity']=100
        with self.assertRaisesRegex(ValueError,'actual component ratings'):Session(s)
        s=scene();s['pool_components'].append(dict(pool='hero_hex',component='hero_hex'))
        with self.assertRaisesRegex(ValueError,'distinct real component'):Session(s)

    def test_misses_pay_fuel_and_hex_once(self):
        q=Session(scene());before=q.network.snapshot();r=q.resolve(attack(roll=1))
        self.assertTrue(r['committed']);self.assertFalse(r['hit'])
        self.assertEqual(before[0]['total']-q.network.snapshot()[0]['total'],.25)
        self.assertEqual(q.network.snapshot()[1]['total'],.25)
        self.assertEqual(q.metrics['hero']['attempts'],1)

    def test_exhaustion_and_qualified_unpowered_fallback(self):
        q=Session(scene())
        for i in range(30):self.assertTrue(q.resolve(attack('miss'+str(i),i+1,roll=1))['powered'])
        r=q.resolve(attack('empty',31,roll=1))
        self.assertTrue(r['committed']);self.assertFalse(r['powered']);self.assertTrue(r['fallback'])
        self.assertEqual(r['effective_ap'],28);self.assertEqual(q.metrics['hero']['mp_spent'],7.5)
        self.assertEqual(q.network.snapshot()[0]['total'],0)

    def test_pure_powered_emitter_cannot_fallback_when_empty(self):
        s=scene(family='laser');set_pool(s,'hero_codex',contents=[])
        q=Session(s);r=q.resolve(attack())
        self.assertFalse(r['committed']);self.assertEqual(q.metrics['hero']['attempts'],0)
        self.assertEqual(q.states['target']['armor_loss'],0)

    def test_containment_overflow_rolls_back_all_fuel_and_effects(self):
        s=scene();set_pool(s,'hero_hex',capacity=.1,recharge=.1)
        q=Session(s);r=q.resolve(attack())
        self.assertTrue(r['fallback']);self.assertEqual(q.network.snapshot()[0]['total'],7.5)
        self.assertEqual(q.network.snapshot()[1]['total'],0)
        self.assertEqual(r['memory_after'],[])

    def test_invalid_effect_domain_fails_before_payment_or_combat_mutation(self):
        s=scene();s['weapons'][0]['after_hit'][0]['value']=O('div',1,R('event.ap'))
        s['weapons'][0]['ap']=0;q=Session(s)
        state=deepcopy(q.states);resources=q.network.snapshot()
        with self.assertRaises(ValueError):q.resolve(attack())
        self.assertEqual(q.states,state);self.assertEqual(q.network.snapshot(),resources)
        self.assertEqual(q.metrics['hero']['attempts'],0)

    def test_duplicate_attack_modes_still_share_one_offensive_action(self):
        s=scene();w=deepcopy(s['weapons'][0]);w['id']='second';s['weapons'].append(w)
        q=Session(s);q.resolve(attack(actions=1))
        r=q.resolve(attack('second',weapon='second',actions=1))
        self.assertFalse(r['committed']);self.assertEqual(q.metrics['hero']['mp_spent'],.25)

    def test_duplicate_personal_pools_cannot_mint_extra_body_mana(self):
        s=scene();p=dict(id='personal',owner='hero',kind='personal_mana',unit='MP',capacity=1,
            discharge=1,recharge=1,colors=['red'],contents=[],provenance=s['engineering']['pools'][0]['provenance'])
        s['engineering']['pools'] += [p,dict(p,id='personal2')]
        s['engineering']['entities'][0]['pool_ids'] += ['personal','personal2']
        with self.assertRaisesRegex(ValueError,'one real personal'):Session(s)

    def test_unknown_spatial_modes_unsafe_expressions_and_step_order_reject(self):
        p=script();p['events'][0]['firing_mode']='sweeping_auto'
        with self.assertRaises(ValueError):resolve_script(p)
        p=script();p['scene']['weapons'][0]['ap']=R('filesystem.path')
        with self.assertRaises(ValueError):resolve_script(p)
        p=script();p['events'][1]['round']=0
        with self.assertRaises(ValueError):resolve_script(p)


class TechnologyTemplateTests(unittest.TestCase):
    def test_laser_sunder_adds_and_clamps_without_eroding_training(self):
        s=scene(family='laser');s['characters'][1]['build']['ranks']['armor']=1
        q=Session(s)
        for i in range(5):q.resolve(attack('laser'+str(i),i+1))
        self.assertEqual(q.states['target']['armor_loss'],60)
        self.assertEqual(q.context(q.weapons['hero_weapon'],'target',attack())['target.armor'],1)
        self.assertEqual(q.fresh().states['target']['armor_loss'],0)

    def test_plasma_uses_doubled_er_and_no_percentage_if_fully_negated(self):
        s=scene(family='plasma');s['characters'][1]['build']['equipment'][1]['energy_resistance']=1000
        q=Session(s);self.assertEqual(q.resolve(attack())['normal_damage'],0)
        s['characters'][1]['build']['equipment'][1]['energy_resistance']=30;q=Session(s)
        r=q.resolve(attack());expected=int(max(0,r['raw_damage']-60)+.1*q.characters['target']['stats']['max_hp'])
        self.assertEqual(r['normal_damage'],expected)

    def test_plasma_critical_doubles_whole_post_mitigation_damage(self):
        q=Session(scene(family='plasma'));r=q.resolve(attack(confirmation=20))
        self.assertTrue(r['critical']);self.assertGreater(r['normal_damage'],0)
        # A devastating hit is negated by dormant Guard; its ordinary HP remains.
        self.assertEqual(r['target_after']['guard'],'broken')
        self.assertEqual(r['damage_applied'],0)
        self.assertEqual(r['target_after']['hp'],r['target_before']['hp'])

    def test_overcharge_cost_and_only_inherent_output_increases(self):
        s=scene(family='laser');set_pool(s,'hero_codex',capacity=5.625,discharge=9,recharge=2.8125,contents=[dict(color='red',amount=5.625)])
        q=Session(s);r=q.resolve(attack(overcharge=2))
        base=q.characters['hero']['profiles'][0]
        self.assertEqual(r['raw_damage'],base['raw_damage']+.5*base['inherent_damage'])
        self.assertEqual(q.metrics['hero']['mp_spent'],4)
        self.assertEqual(q.network.snapshot()[0]['total'],1.625)

    def test_accelerator_burst_full_only_cost_three_and_no_extra_damage(self):
        s=scene(family='accelerator');q=Session(s)
        self.assertFalse(q.resolve(attack('quick',actions=1,firing_mode='burst'))['committed'])
        r=q.resolve(attack('burst',2,firing_mode='burst'))
        base=q.characters['hero']['profiles'][0]
        self.assertEqual(r['raw_damage'],base['raw_damage']);self.assertEqual(q.metrics['hero']['mp_spent'],.75)
        self.assertEqual(r['attack_bonus'],q.characters['hero']['stats']['physical_accuracy']+2)
        self.assertEqual(q.metrics['hero']['attempts'],1)

    def test_concentrated_auto_amplifies_only_inherent_and_charges_five(self):
        q=Session(scene(family='accelerator'));r=q.resolve(attack(firing_mode='concentrated_auto'))
        base=q.characters['hero']['profiles'][0]
        self.assertEqual(r['raw_damage'],base['raw_damage']+.25*base['inherent_damage'])
        self.assertEqual(q.metrics['hero']['mp_spent'],1.25)
        self.assertEqual(base['attribute_contribution'],0)

    def test_actual_output_requirements_prevent_unqualified_overcharge(self):
        s=scene(family='laser')
        rating=next(r for r in s['engineering']['components'][1]['ratings'] if r['name']=='output_limit_test')
        rating['value']=60
        q=Session(s);r=q.resolve(attack(overcharge=2))
        self.assertFalse(r['committed']);self.assertEqual(q.network.snapshot()[0]['total'],7.5)
        for family,required in (('laser','focuser'),('plasma','containment_field'),('accelerator','projectile_delivery')):
            s=scene(family=family)
            next(c for c in s['engineering']['components'] if c['classification']==required)['classification']='missing'
            with self.assertRaises(ValueError):Session(s)


class CapacitorTests(unittest.TestCase):
    def test_transfer_is_not_consumption_and_costs_an_action(self):
        s=scene();add_cap(s);q=Session(s)
        r=q.resolve(charge(amount=2))
        self.assertTrue(r['committed']);self.assertEqual(q.metrics['hero']['mp_spent'],0)
        self.assertEqual([p['total'] for p in q.network.snapshot()],[5.5,0,2])
        self.assertFalse(q.resolve(charge('again',amount=1))['committed'])
        self.assertFalse(q.resolve(attack('full_same_turn'))['committed'])
        self.assertTrue(q.resolve(attack('quick_same_turn',actions=1,roll=1))['committed'])

    def test_capacitor_supplements_real_source_discharge_without_amplification(self):
        s=scene(family='laser');add_cap(s)
        set_pool(s,'hero_codex',capacity=15,discharge=1.5,recharge=2.8125,contents=[dict(color='red',amount=15)])
        s['weapons'][0]['draws']=[dict(pool='hero_codex',color='red',share=.1875),dict(pool='capacitor',color='red',share=.8125)]
        q=Session(s)
        for i,amount in enumerate((1.5,1.5,1.5,1.5,.5)):self.assertTrue(q.resolve(charge('charge'+str(i),i+1,amount))['committed'])
        r=q.resolve(attack('supreme',6,overcharge=3,roll=1))
        self.assertTrue(r['committed']);self.assertEqual(q.metrics['hero']['mp_spent'],8)
        self.assertEqual([p['total'] for p in q.network.snapshot()],[7,8,0])

    def test_initial_charge_clock_does_not_refresh_on_topup(self):
        s=scene();add_cap(s);s['weapons'][0]['draws']=[dict(pool='capacitor',color='red',share=1)]
        s['weapons'][0].update(unpowered_profile=None,insufficient='reject')
        q=Session(s);q.resolve(charge(amount=1));q.resolve(charge('topup',9,1))
        r=q.resolve(attack('expired',11,roll=1))
        self.assertFalse(r['committed']);self.assertEqual(q.charges['capacitor'],1)
        self.assertEqual(q.network.snapshot()[2]['total'],2)
        # A transfer must not turn a one-minute buffer into indefinite storage.
        s=scene();add_cap(s)
        c=deepcopy(s['engineering']['components'][-1]);c['id']='second_cap'
        s['engineering']['components'].append(c)
        p=deepcopy(s['engineering']['pools'][-1]);p['id']='second_cap'
        s['engineering']['pools'].append(p);s['engineering']['entities'][0]['pool_ids'].append('second_cap')
        s['pool_components'].append(dict(pool='second_cap',component='second_cap'))
        for key in ('component_ids','composite_component_ids'):s['engineering']['assemblies'][0][key].append('second_cap')
        s['characters'][0]['build']['equipment'][0]['burden']+=.75
        q=Session(s);q.resolve(charge(amount=1));e=charge('rollover',2,1)
        e.update(source='capacitor',target='second_cap')
        with self.assertRaisesRegex(ValueError,'must not refresh expiry'):q.resolve(e)

    def test_fully_used_capacitor_can_start_a_new_charge_cycle(self):
        s=scene();add_cap(s);s['weapons'][0]['draws']=[dict(pool='capacitor',color='red',share=1)]
        q=Session(s);q.resolve(charge(amount=.25));q.resolve(attack('use',2,roll=1))
        self.assertEqual(q.network.snapshot()[2]['total'],0)
        self.assertTrue(q.resolve(charge('new_cycle',20,.25))['committed'])
        self.assertEqual(q.charges['capacitor'],20)

    def test_failed_transfer_preserves_source_and_action_budget(self):
        s=scene();add_cap(s);q=Session(s)
        self.assertFalse(q.resolve(charge(amount=4))['committed'])
        self.assertEqual(q.network.snapshot()[0]['total'],7.5)
        self.assertTrue(q.resolve(attack('still_full',actions=2,roll=1))['committed'])


class StudyAndAPITests(unittest.TestCase):
    def test_seeded_paired_cases_repeat_and_totals_ci_are_valid(self):
        p=plan(8);a=simulate(dict(plan=p),lambda _:True);b=simulate(dict(plan=p),lambda _:True)
        self.assertEqual(a['simulation_sha256'],b['simulation_sha256'])
        self.assertEqual(a['completed_encounters'],24)
        for c in a['cases']:
            r=c['summary'];self.assertTrue(r['totals_valid']);self.assertEqual(sum(r['wins'])+r['draws'],8)
            self.assertEqual(len(r['ci95']),2)
            self.assertTrue(c['receipts']['construction']['assemblies'])

    def test_cancel_and_resume_completed_batches_reproduce_exact_digest(self):
        p=plan(32);p['cases']=p['cases'][:1];saved={}
        a=simulate(dict(plan=p),lambda n:n<16,lambda i:deepcopy(saved.get(i)),lambda i,v:saved.__setitem__(i,deepcopy(v)))
        self.assertIsNone(a);self.assertEqual(saved[0]['completed'],16)
        b=simulate(dict(plan=p),lambda _:True,lambda i:deepcopy(saved.get(i)),lambda i,v:saved.__setitem__(i,deepcopy(v)))
        self.assertEqual(b['simulation_sha256'],simulate(dict(plan=p),lambda _:True)['simulation_sha256'])

    def test_bounds_odd_trials_invalid_patches_and_groups_reject(self):
        for mutate in (lambda p:p.update(trials=3),lambda p:p.update(max_work=1),
                       lambda p:p['cases'][1].update(label=p['cases'][0]['label']),
                       lambda p:p['base']['combatants'].append('third')):
            p=plan();mutate(p)
            with self.assertRaises(ValueError):prepare(p)
        p=plan();p['cases'][0]['changes']=[dict(op='set',path=['scene','missing','x'],value=1)]
        with self.assertRaises(ValueError):prepare(p)

    def test_trace_size_is_bounded_and_fresh_encounters_reset_resources(self):
        p=plan();p['cases']=p['cases'][:1]
        with patch.dict('combat_lab.powered_jobs.LIMITS',trace_bytes=500):
            r=simulate(dict(plan=p),lambda _:True)
            for t in r['cases'][0]['aggregate']['traces']:self.assertLessEqual(len(canonical(t['events']).encode()),500)
        q=Session(scene());q.resolve(attack(roll=1));fresh=q.fresh()
        self.assertEqual(fresh.network.snapshot()[0]['total'],7.5)
        self.assertEqual(fresh.metrics['hero']['attempts'],0)

    def test_specification_script_and_queue_admission_preserve_transport(self):
        with TemporaryDirectory() as tmp,closing(store.connect(Path(tmp))) as db:
            before=canonical(mcp.TOOLS)
            self.assertEqual(mcp.call(db,'submit_experiment',request('powered.specification'))['engine'],'powered-1')
            self.assertEqual(mcp.call(db,'submit_experiment',request('powered.resolve',script()))['engine'],'powered-1')
            req=request('powered.job.submit',dict(plan=plan(2)))
            with self.assertRaisesRegex(ValueError,'online existing'):mcp.call(db,'submit_experiment',req)
            online(db);one=mcp.call(db,'submit_experiment',req)
            self.assertEqual(one,mcp.call(db,'submit_experiment',req));self.assertEqual(db.execute('SELECT count(*) FROM jobs').fetchone()[0],1)
            spec=json.loads(db.execute('SELECT spec FROM jobs').fetchone()[0])
            self.assertEqual(spec['plan'],req['configuration']['request']['payload']['plan'])
            self.assertEqual(canonical(mcp.TOOLS),before)
            status=mcp.call(db,'experiment_status',dict(experiment_id=one['job_id']))
            self.assertEqual(status['trials'],6)

    def test_source_extension_mismatch_and_source_drift_resume_reject(self):
        with TemporaryDirectory() as tmp,closing(store.connect(Path(tmp))) as db:
            online(db);row=json.loads(db.execute('SELECT source_json FROM worker_runtime').fetchone()[0]);row.pop('extensions')
            db.execute('UPDATE worker_runtime SET source_json=?',(canonical(row),));db.commit()
            with self.assertRaisesRegex(ValueError,'installed powered-1'):mcp.call(db,'submit_experiment',request('powered.job.submit',dict(plan=plan(2))))
            online(db);j=mcp.call(db,'submit_experiment',request('powered.job.submit',dict(plan=plan(2))))['job_id']
            mcp.call(db,'submit_experiment',request('job.cancel',dict(job_id=j)))
            spec=json.loads(db.execute('SELECT spec FROM jobs WHERE id=?',(j,)).fetchone()[0]);spec['engine_source_sha256']='old'
            db.execute('UPDATE jobs SET spec=? WHERE id=?',(canonical(spec),j));db.commit()
            with self.assertRaisesRegex(ValueError,'same version'):mcp.call(db,'submit_experiment',request('job.resume',dict(job_id=j)))

    def test_results_pages_and_legacy_checkpoint_survive(self):
        with TemporaryDirectory() as tmp,closing(store.connect(Path(tmp))) as db:
            online(db);h=mcp.call(db,'submit_experiment',request('ruleset.create'))['ruleset_id']
            mcp.call(db,'submit_experiment',request('checkpoint.set',dict(name='old',ruleset_id=h,expected_revision=0,tags=[])))
            j=mcp.call(db,'submit_experiment',request('powered.job.submit',dict(plan=plan(2))))['job_id']
            spec=json.loads(db.execute('SELECT spec FROM jobs WHERE id=?',(j,)).fetchone()[0]);r=simulate(spec,lambda _:True)
            db.execute("UPDATE jobs SET state='completed',result=? WHERE id=?",(canonical(r),j));db.commit()
            for view in ('summary','cases','receipts','traces'):
                out=mcp.call(db,'submit_experiment',request('job.results',dict(job_id=j,view=view)))
                self.assertEqual(out['engine'],'powered-1')
            self.assertEqual(mcp.call(db,'submit_experiment',request('checkpoint.get',dict(name='old')))['checkpoint']['hash'],h)

    def test_exported_schemas_are_synchronized(self):
        for section in ('scene','script','plan'):
            self.assertEqual(json.loads((ROOT/f'schemas/powered-v1-{section}.schema.json').read_text()),schema(section))


if __name__=='__main__':unittest.main()
