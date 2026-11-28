"""Current-construction, provenance and commitment contracts; no combat batches."""
from contextlib import closing
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import uuid4
import json
import os
import subprocess
import sys
import unittest

from combat_lab import mcp, store
from combat_lab.engine import canonical
from combat_lab.character_rules import construct, evaluate_actions, report, RACES
from combat_lab.character_fixtures import build, enhancement, equipment, action, actions_payload, SOURCE
from combat_lab.character_schema import ATTRIBUTES, schema
from combat_lab.expressions import ref as R, op as O

ROOT = Path(__file__).resolve().parent.parent


def custom(level=1, **base):
    p = build(level=level,race='custom')
    p['build']['custom_race'] = dict(base={k:base.get(k,5) for k in ATTRIBUTES},
        multipliers=dict.fromkeys(ATTRIBUTES,1),mana_mode='ordinary',provenance=dict(SOURCE))
    return p


def request(name, payload):
    return dict(experiment_id=str(uuid4()),experiment_type='hp_d20_duel_v1',seed=0,trials=1,
        configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action=name,payload=payload)))


class ProgressionTests(unittest.TestCase):
    def test_level_one_skill_and_separate_ledgers(self):
        p=build(level=1); p['build']['allocated']['skill']=2
        r=construct(p)['receipt']
        self.assertEqual((r['attribute_budget'],r['earned_sp'],r['earned_tp']),(2,6,3))
        p['build']['allocated']['str']=1
        with self.assertRaisesRegex(ValueError,'attribute budget'): construct(p)

    def test_skill_curve_interpolation_and_recalculation(self):
        for level, skill, expected in ((5,3,11),(10,4,22),(25,4,54),(40,4,86),(50,4,108),(75,4,160),(100,4,210)):
            p=build(level=level);p['build']['allocated']['skill']=skill
            self.assertEqual(construct(p)['receipt']['earned_tp'],expected)
        p=build(level=50);p['build']['allocated']['skill']=4
        r=construct(p)
        self.assertEqual(r['stats']['hp_allowance'],int(r['stats']['natural_hp']*1.5+4))

    def test_racial_skill_multipliers_milestones_and_enhancements_do_not_mint_income(self):
        p=build(level=25,race='vren'); plain=construct(p)
        p['build']['enhancements']=[enhancement(skill=100)]
        r=construct(p)
        self.assertGreater(r['attributes']['effective']['skill'],plain['attributes']['effective']['skill'])
        for key in ('earned_sp','earned_tp','invested_skill'):
            self.assertEqual(r['receipt'][key],plain['receipt'][key])
        p['build']['grants'].update(sp=16,tp=4)
        r=construct(p)
        self.assertEqual(r['receipt']['earned_sp'],plain['receipt']['earned_sp']+16)
        self.assertEqual(r['receipt']['earned_tp'],plain['receipt']['earned_tp']+4)

    def test_current_racial_roster_and_serpentari(self):
        self.assertEqual(len(RACES),13)
        for race in RACES:
            construct(build(level=1,race=race))
        a=construct(build(level=1))['attributes']['natural']
        self.assertEqual(a,dict(str=5,dex=12.5,end=7,int=5,skill=8))
        a=construct(build(level=5))['attributes']['natural']
        self.assertEqual(a['dex'],13.75)

    def test_explicit_nonhero_and_negative_attribute_extension(self):
        p=custom(level=100,str=-10,end=-10);p['build']['hero']=False
        with self.assertRaisesRegex(ValueError,'explicit non-Hero'): construct(p)
        p['build']['nonhero_progression']=dict(attribute_points=0,milestone_all=0,base_sp=0,
            base_tp=0,sp_per_skill=0,tp_per_skill=0,hp_allowance_per_skill=0,provenance=dict(SOURCE))
        r=construct(p)
        self.assertEqual((r['stats']['natural_hp'],r['stats']['str_damage'],r['stats']['max_reserve']),(75,0,0))
        self.assertEqual(r['receipt']['earned_tp'],0)
        p['build']['hero']=True
        with self.assertRaisesRegex(ValueError,'non-Hero only'): construct(p)

    def test_sp_and_tp_spending_are_independent(self):
        p=build(level=25);p['build']['ranks']={'accuracy':1}
        p['build']['sp_purchases']=[dict(id='craft',cost=50,category='craft',provenance=dict(SOURCE))]
        r=construct(p)['receipt']
        self.assertEqual((r['unspent_sp'],r['unspent_tp']),(0,48))
        p['build']['sp_purchases'][0]['cost']=51
        with self.assertRaisesRegex(ValueError,'earned SP'): construct(p)
        p['build']['sp_purchases']=[];p['build']['ranks']['accuracy']=100
        with self.assertRaisesRegex(ValueError,'earned TP'): construct(p)


class DerivedStatisticsTests(unittest.TestCase):
    def test_approved_hp_and_marginal_damage_boundaries(self):
        for value,hp,damage in ((50,315,60),(100,490,135),(120,550,175)):
            r=construct(custom(end=value,str=value,int=value))
            self.assertEqual(r['stats']['natural_hp'],hp)
            self.assertEqual(r['stats']['str_damage'],damage)
            self.assertEqual(r['stats']['int_damage'],damage)

    def test_universal_accuracy_agility_and_strength_only_poise(self):
        p=custom(level=25,str=45,dex=5,end=5,int=25)
        plain=construct(p);p['build']['ranks']={'accuracy':2,'agility':3}
        r=construct(p)
        self.assertEqual(r['stats']['physical_accuracy']-plain['stats']['physical_accuracy'],2)
        self.assertEqual(r['stats']['magical_accuracy']-plain['stats']['magical_accuracy'],2)
        for stat in ('agility','reflex','initiative'):
            self.assertEqual(r['stats'][stat]-plain['stats'][stat],3)
        self.assertEqual(r['stats']['poise'],4)
        p['build']['enhancements']=[enhancement(dex=100)]
        self.assertEqual(construct(p)['stats']['poise'],4)
        p['policy']['poise_strength_bonus']=R('attr.dex')
        with self.assertRaisesRegex(ValueError,'permitted reference'): construct(p)

    def test_initiative_only_bonus_does_not_become_agility_or_reflex(self):
        p=build();plain=construct(p)
        e=enhancement();e['initiative_bonus']=5;p['build']['enhancements']=[e]
        r=construct(p)
        self.assertEqual(r['stats']['initiative'],plain['stats']['initiative']+5)
        self.assertEqual(r['stats']['reflex'],plain['stats']['reflex'])
        self.assertEqual(r['stats']['agility'],plain['stats']['agility'])

    def test_context_specific_equipment_bonuses_do_not_become_general_training(self):
        p=build();g=equipment();g['defense_bonus']=-2;p['build']['equipment']=[g]
        r=construct(p);plain=construct(build())
        self.assertEqual(r['stats']['evasive_defense'],plain['stats']['agility']-2)
        for stat in ('initiative','reflex','agility','poise'):
            self.assertEqual(r['stats'][stat],plain['stats'][stat])
        p['build']['profiles'][0]['accuracy_bonus']=-2
        a=evaluate_actions(actions_payload([action()],actor=p))['actions'][0]
        self.assertEqual(a['attack_bonus'],plain['stats']['physical_accuracy']-4)
        self.assertEqual(construct(p)['stats']['magical_accuracy'],plain['stats']['magical_accuracy'])

    def test_cybernetic_and_enchanted_end_routes(self):
        p=build();plain=construct(p)
        p['build']['enhancements']=[enhancement(end=20)]
        cyber=construct(p)
        self.assertEqual(cyber['stats']['max_hp'],plain['stats']['max_hp'])
        self.assertEqual(cyber['stats']['hp_allowance'],plain['stats']['hp_allowance'])
        self.assertEqual(cyber['stats']['mana_capacity'],plain['stats']['mana_capacity']+20)
        self.assertEqual(cyber['stats']['agility'],plain['stats']['agility']+1)
        p['build']['enhancements'][0]['kind']='enchantment'
        enchanted=construct(p)
        self.assertEqual(enchanted['stats']['max_hp'],plain['stats']['max_hp']+80)
        self.assertEqual(enchanted['stats']['mana_capacity'],plain['stats']['mana_capacity'])
        self.assertEqual(enchanted['stats']['hp_allowance'],plain['stats']['hp_allowance'])
        p['policy']['hp_allowance_basis']='hp_eligible_end'
        self.assertGreater(construct(p)['stats']['hp_allowance'],plain['stats']['hp_allowance'])

    def test_combined_enhancement_source_ceiling(self):
        p=build();p['build']['enhancements']=[enhancement('e'+str(i),kind='enchantment' if i%2 else 'cybernetic',str=1) for i in range(15)]
        self.assertEqual(construct(p)['attributes']['enhancement_sources'],15)
        p['build']['enhancements'].append(enhancement('sixteenth',str=1))
        with self.assertRaisesRegex(ValueError,'15 combined'): construct(p)
        p['build']['enhancements'][-1]['attributes']['str']=0
        self.assertEqual(construct(p)['attributes']['enhancement_sources'],15)

    def test_qualification_bonuses_do_not_increase_damage_or_poise(self):
        p=build();plain=construct(p);e=enhancement()
        e['qualification'].update(str=100,weight_capacity=18,handling=18)
        p['build']['enhancements']=[e];r=construct(p)
        self.assertEqual(r['stats']['str_damage'],plain['stats']['str_damage'])
        self.assertEqual(r['stats']['poise'],plain['stats']['poise'])
        self.assertEqual(r['attributes']['effective'],plain['attributes']['effective'])
        self.assertEqual(r['stats']['weight_capacity'],plain['stats']['weight_capacity']+18)

    def test_handling_frees_shared_weight_for_armor(self):
        p=custom(str=5,end=5,dex=30)
        p['build']['equipment']=[equipment('weapon',burden=20),equipment('armor',burden=20)]
        with self.assertRaisesRegex(ValueError,'shared Weight'): construct(p)
        p['build']['equipment'][0]['governing']='handling'
        r=construct(p)
        self.assertEqual(r['stats']['shared_weight'],20)
        self.assertEqual(r['stats']['weight_capacity'],30)
        p['build']['equipment'][0]['requirements']=[dict(name='actual_recoil',expression=O('ge',R('qualification.str'),50),provenance=dict(SOURCE))]
        with self.assertRaisesRegex(ValueError,'requirements'): construct(p)

    def test_armor_er_and_attribute_damage_are_separate(self):
        p=build();g=equipment();g.update(armor=20,energy_resistance=8);p['build']['equipment']=[g]
        p['build']['ranks']={'armor':1,'energy_resistance':1,'physical_damage':1}
        p['build']['profiles'][0].update(inherent_damage=50,fixed_ap=12)
        r=construct(p)
        self.assertEqual((r['stats']['armor'],r['stats']['energy_resistance']),(21,9))
        self.assertEqual(r['profiles'][0]['raw_damage'],50+r['stats']['str_damage']+12)
        self.assertEqual(r['profiles'][0]['fixed_ap'],12)


class TrainingAndManaTests(unittest.TestCase):
    def test_current_level_benefits_exact_prices_partial_hp_and_cap(self):
        p=build(level=25);p['build']['ranks']={'hp':1}
        a=construct(p);self.assertEqual(a['receipt']['effects']['hp'],30)
        p['policy']['training']['hp']['benefit']=100000
        r=construct(p);self.assertEqual(r['receipt']['effects']['hp'],r['stats']['hp_allowance'])
        self.assertEqual(r['receipt']['rank_receipts'][0]['price'],2)
        p['build']['ranks']['hp']=2
        with self.assertRaisesRegex(ValueError,'improves ordinary HP'): construct(p)

    def test_prices_are_explicit_and_equal_accuracy_agility_control(self):
        p=build();p['build']['ranks']={'accuracy':5,'agility':5}
        r=construct(p)['receipt'];self.assertEqual(r['training_costs']['accuracy'],11)
        self.assertEqual(r['training_costs']['agility'],11)
        p['policy']['training']['accuracy']['price']=O('sub',5,R('rank'))
        with self.assertRaisesRegex(ValueError,'nondecreasing'): construct(p)

    def test_mana_capacity_approved_ladder_and_racial_exceptions(self):
        for race in ('untouched_serpentari','moontouched','thornguard'):
            p=build(level=50,race=race);plain=construct(p)
            p['build']['ranks']={'mana_capacity':20};r=construct(p)
            self.assertEqual(r['receipt']['training_costs']['mana_capacity'],70)
            self.assertEqual(r['stats']['mana_capacity'],plain['stats']['mana_capacity']+100)
            self.assertEqual(r['stats']['max_hp'],plain['stats']['max_hp'])
            if race=='moontouched':self.assertEqual(r['stats']['usable_personal_mp'],0)
            if race=='thornguard':self.assertFalse(r['stats']['can_shape_personal_mana'])
        p['build']['ranks']['mana_capacity']=21
        with self.assertRaises(ValueError):construct(p)

    def test_drakyn_capacity_and_feeding_only_recovery_are_distinct(self):
        p=custom();p['build']['custom_race']['mana_mode']='drakyn'
        r=construct(p)['stats']
        self.assertGreater(r['usable_personal_mp'],0);self.assertEqual(r['mana_recovery'],'feeding_only')

    def test_thornguard_retains_twice_floored_capacity_before_trained_addition(self):
        p=custom(end=5.5);p['build']['custom_race']['mana_mode']='thornguard'
        self.assertEqual(construct(p)['stats']['mana_capacity'],30)

    def test_current_level_benefit_is_applied_without_rebuying_rank(self):
        p=build(level=1);p['build']['ranks']={'hp':1}
        a=construct(p);p['build']['level']=25;b=construct(p)
        self.assertEqual(a['receipt']['effects']['hp'],10)
        self.assertEqual(b['receipt']['effects']['hp'],30)
        self.assertEqual(a['receipt']['spent_tp'],b['receipt']['spent_tp'])


class ActionTests(unittest.TestCase):
    def test_quick_full_and_one_offense_even_after_miss(self):
        p=actions_payload([action(roll=1),action('second'),action('new_turn',turn=1,actions=2)])
        r=evaluate_actions(p);a=r['actions']
        self.assertEqual([x['commitment_legal'] for x in a],[True,False,True])
        self.assertFalse(a[0]['hit']);self.assertEqual(a[0]['budget_after']['actions_remaining'],1)
        self.assertEqual(a[2]['attack_bonus'],a[0]['attack_bonus']+2)
        self.assertEqual(a[0]['raw_damage'],a[2]['raw_damage'])

    def test_quick_utility_and_full_action_budgets(self):
        p=actions_payload([action(),action('utility',effect='utility'),action('third',effect='utility')])
        a=evaluate_actions(p)['actions']
        self.assertEqual([x['commitment_legal'] for x in a],[True,True,False])
        self.assertEqual(a[1]['attack_bonus'],a[0]['attack_bonus']+2)

    def test_personal_channel_caps_shared_budget_and_external_exemption(self):
        actions=[action('too_much',mana_source='personal',mana_investment=6,full_channel_limit=10),
                 action('utility1',effect='utility',mana_source='personal',mana_investment=5,full_channel_limit=10),
                 action('utility2',effect='utility',mana_source='personal',mana_investment=5,full_channel_limit=10),
                 action('external',turn=1,actions=2,mana_source='external',mana_investment=1000)]
        a=evaluate_actions(actions_payload(actions))['actions']
        self.assertEqual([x['commitment_legal'] for x in a],[False,True,True,True])
        self.assertEqual(a[2]['budget_after']['personal_channel_used'],10)
        self.assertFalse(a[3]['resource_resolution_supported'])

    def test_minimum_one_mp_exception_requires_actual_eligibility(self):
        a=action(mana_source='personal',mana_investment=1,full_channel_limit=1)
        p=actions_payload([a]);self.assertFalse(evaluate_actions(p)['actions'][0]['commitment_legal'])
        a['minimum_one_mp_eligible']=True
        self.assertTrue(evaluate_actions(p)['actions'][0]['commitment_legal'])

    def test_physical_control_uses_max_agility_poise_feint_does_not(self):
        target=custom(level=25,str=395,dex=5,end=5);target['build']['id']='target'
        p=actions_payload([action(effect='physical_control'),action('feint',effect='feint',turn=1)],target=target)
        r=evaluate_actions(p);control,feint=r['actions']
        self.assertEqual(control['defense_target'],30)
        self.assertLess(feint['defense_target'],control['defense_target'])

    def test_actual_spell_capability_is_required_for_control(self):
        actor=build();b=actor['build']
        b['sp_purchases']=[dict(id='pyromancy',cost=5,category='craft',provenance=dict(SOURCE))]
        b['permissions']=[dict(id='fire',kind='spell',source='sp_purchase',source_id='pyromancy',effects=['damage'],provenance=dict(SOURCE))]
        b['profiles'][0].update(id='spell',kind='magical',accuracy_basis='magical_accuracy',permission_ids=['fire'],attribute_damage=R('stat.int_damage'))
        a=action(effect='physical_control',profile='spell',permission='fire')
        p=actions_payload([a],actor=actor)
        self.assertFalse(evaluate_actions(p)['actions'][0]['commitment_legal'])
        b['sp_purchases'][0]['id']='wakecraft';b['permissions'][0]['source_id']='wakecraft'
        b['permissions'][0]['effects'].append('physical_control')
        b['permissions'][0]['provenance']['source']='explicit eligible water grapple fixture'
        self.assertTrue(evaluate_actions(p)['actions'][0]['commitment_legal'])
        a['geometry_confirmed']=False
        self.assertFalse(evaluate_actions(p)['actions'][0]['commitment_legal'])

    def test_natural_rolls_and_confirmation_use_actual_modified_bonus(self):
        actor=custom(str=1,dex=1,int=1);target=custom(dex=1,end=1);target['build']['id']='target'
        actions=[action('a',roll=20,confirmation=11),action('b',turn=1,roll=20,confirmation=12),
                 action('c',turn=2,roll=1,confirmation=20),action('d',turn=3,roll=20)]
        a=evaluate_actions(actions_payload(actions,actor,target))['actions']
        self.assertEqual(a[0]['attack_bonus'],-2)
        self.assertFalse(a[0]['critical_confirmed']);self.assertTrue(a[1]['critical_confirmed'])
        self.assertFalse(a[2]['hit']);self.assertTrue(a[3]['confirmation_pending'])

    def test_shared_actor_id_does_not_grant_extra_actions(self):
        p=actions_payload([action(),action('another_profile')])
        self.assertFalse(evaluate_actions(p)['actions'][1]['commitment_legal'])
        p=actions_payload([action(),action('other_actor',actor='target',target='hero')])
        self.assertTrue(all(a['commitment_legal'] for a in evaluate_actions(p)['actions']))

    def test_moontouched_and_thornguard_personal_mana_restrictions(self):
        for race in ('moontouched','thornguard'):
            p=actions_payload([action(mana_source='personal',mana_investment=1,full_channel_limit=10)],actor=build(race=race))
            self.assertFalse(evaluate_actions(p)['actions'][0]['commitment_legal'])


class ValidationAndAPITests(unittest.TestCase):
    def test_reject_old_training_names_unknown_fields_unsafe_code_and_missing_sources(self):
        for key in ('technique','evasion','reflex','magical_accuracy','poise'):
            p=build();p['build']['ranks']={key:1}
            with self.assertRaises(ValueError):construct(p)
        p=build();p['policy']['training']['hp']['benefit']=R('attr.end')
        with self.assertRaises(ValueError):construct(p)
        p=build();p['build']['profiles'][0]['attribute_damage']=dict(op='eval',args=[1])
        with self.assertRaises(ValueError):construct(p)
        p=build();p['build']['permissions'][0].update(source='sp_purchase',source_id='missing')
        with self.assertRaisesRegex(ValueError,'actual declared'):construct(p)

    def test_bounds_domains_and_duplicate_ids(self):
        for value in (True,-1,float('nan'),float('inf')):
            p=build();p['build']['equipment']=[equipment(burden=value)]
            with self.assertRaises(ValueError):construct(p)
        p=build();p['build']['profiles']*=2
        with self.assertRaisesRegex(ValueError,'unique'):construct(p)
        with patch.dict('combat_lab.character_rules.LIMITS',expression_steps=0):
            with self.assertRaisesRegex(ValueError,'budget'):construct(build())
        with patch.dict('combat_lab.character_rules.LIMITS',result_bytes=10):
            with self.assertRaisesRegex(ValueError,'result <='):report(build(),'character.construct')
        p=actions_payload();p['characters']*=17
        with self.assertRaises(ValueError):evaluate_actions(p)

    def test_numerical_api_preserves_four_tools_jobs_and_historical_checkpoints(self):
        with TemporaryDirectory() as tmp,closing(store.connect(Path(tmp))) as db:
            before=canonical(mcp.TOOLS)
            h=mcp.call(db,'submit_experiment',request('ruleset.create',{}))['ruleset_id']
            mcp.call(db,'submit_experiment',request('checkpoint.set',dict(name='old',ruleset_id=h,expected_revision=0,tags=[])))
            old=mcp.call(db,'submit_experiment',request('checkpoint.get',dict(name='old')))
            for name,payload in (('character.specification',{}),('character.construct',build()),('actions.evaluate',actions_payload())):
                r=mcp.call(db,'submit_experiment',request(name,payload));self.assertEqual(r['engine'],'character-1')
            self.assertEqual(canonical(mcp.TOOLS),before)
            self.assertEqual(db.execute('SELECT count(*) FROM jobs').fetchone()[0],0)
            self.assertEqual(old,mcp.call(db,'submit_experiment',request('checkpoint.get',dict(name='old'))))
            self.assertEqual(mcp.call(db,'submit_experiment',request('capabilities',{}))['engine'],'research-1')

    def test_stdio_constructor_and_exported_schemas(self):
        with TemporaryDirectory() as tmp:
            rpc=dict(jsonrpc='2.0',id=1,method='tools/call',params=dict(name='submit_experiment',arguments=request('character.construct',build())))
            p=subprocess.run([sys.executable,str(ROOT/'run_mcp.py')],cwd=ROOT,env=dict(os.environ,LOCALAPPDATA=tmp),
                input=canonical(rpc)+'\n',capture_output=True,text=True,encoding='utf-8',timeout=15)
            self.assertEqual(p.returncode,0,p.stderr)
            r=json.loads(json.loads(p.stdout)['result']['content'][0]['text'])
            self.assertEqual(r['engine'],'character-1')
        for section in ('construct','actions'):
            self.assertEqual(json.loads((ROOT/f'schemas/character-v1-{section}.schema.json').read_text()),schema(section))

    def test_snapshots_are_deterministic_and_do_not_alias_input_profiles(self):
        p=build();first=report(p,'character.construct');second=report(p,'character.construct')
        self.assertEqual(first,second)
        first['profiles'][0]['permission_ids'].append('mutated')
        self.assertEqual(p['build']['profiles'][0]['permission_ids'],['physical_means'])


if __name__=='__main__':unittest.main()
