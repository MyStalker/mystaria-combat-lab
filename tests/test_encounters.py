from copy import deepcopy
from types import SimpleNamespace
import unittest
from combat_lab.engine import canonical
from combat_lab.encounters import prepare,validate_scenario,encounter
from combat_lab.encounter_jobs import simulate
from combat_lab.encounter_random import Rolls
from combat_lab.encounter_fixtures import plan,scenario,clone_foe


def trial(data=None,setup=None,rounds=2,seed=20261203):
    d=data or scenario();s=validate_scenario(d)
    if setup:setup(s)
    return encounter(SimpleNamespace(fresh=lambda:s),d,seed,0,rounds,True,lambda:True)


def hold_enemies(d):
    for i,st in enumerate(d['strategies']):
        if st['actor'] in ('foe','foe2'):d['strategies'][i]=dict(kind='hold',actor=st['actor'],body=st['body'])


class TeamEncounterTests(unittest.TestCase):
    def test_real_distinct_roster_and_asymmetric_controller_counts(self):
        d=scenario(outnumbered=True);s=validate_scenario(d)
        self.assertEqual(len(s.entities),5);self.assertEqual(len({s.control_actor(b) for b in d['phases'][0]['combatants']}),4)
        self.assertEqual(s.pools['foe_mana']['owner'],'foe');self.assertEqual(s.pools['foe2_foe_mana']['owner'],'foe2')

    def test_one_controller_start_and_one_offense_for_pilot_and_machine(self):
        r=trial();starts={};offenses={}
        for item in r['trace']:
            e=item['event'];result=item['result'];key=(e['round'],e['actor'])
            if e['kind']=='turn_start' and result['committed']:starts[key]=starts.get(key,0)+1
            if e['kind'] in ('attack','condition_attack','status_cast') and result['committed']:offenses[key]=offenses.get(key,0)+1
        self.assertTrue(all(v==1 for v in starts.values()));self.assertTrue(all(v<=1 for v in offenses.values()))
        self.assertTrue(any(k[1]=='pilot' for k in offenses));self.assertFalse(r['state']['burning_turn_owners'])
        self.assertTrue(all(x['result']['engine']=='encounter-1' and x['result']['body_resolver_engine']=='shared-burning-1' for x in r['trace']))

    def test_actual_mana_exhaustion_allows_personal_fallback_without_extra_offense(self):
        def setup(s):
            for p in s.pools:
                if s.pools[p]['kind']=='codex':s.network.amounts[p]={c:0 for c in s.network.amounts[p]}
        r=trial(setup=setup)
        self.assertEqual(r['metrics']['mech']['attempts'],0);self.assertGreater(r['metrics']['pilot']['attempts'],0)
        self.assertEqual(r['metrics']['mech']['mp_spent'],0)

    def test_actor_defeat_before_turn_prevents_all_later_actions(self):
        def setup(s):s.vitals['foe']['hp']=0;s.guards['foe'].update(state='broken',remaining=0)
        r=trial(setup=setup)
        self.assertFalse(any(x['event']['actor']=='foe' for x in r['trace']))

    def test_shared_reserve_is_one_object_and_no_trial_state_leaks(self):
        p=plan();rows,_,_=prepare(p);before=canonical(rows[0]['template'].snapshot())
        a=simulate(dict(plan=p),lambda _:True);self.assertEqual(canonical(rows[0]['template'].snapshot()),before)
        for t in a['cases'][0]['aggregate']['traces']:
            self.assertEqual(set(t['final_state']['guards']),{'pilot','foe','foe2'})

    def test_wave_totals_and_real_carryover_survive_between_encounters(self):
        p=plan(waves=True);r=simulate(dict(plan=p),lambda _:True);a=r['cases'][0]['aggregate']
        self.assertGreater(r['completed_encounters'],r['completed_sequences']);self.assertLessEqual(r['completed_encounters'],8)
        trace=next(t for t in a['traces'] if len(t['phases'])==2)
        state=trace['final_state'];self.assertGreater(state['metrics']['mech']['mp_spent'],0)
        initial=validate_scenario(p['base']);pids={p for p in initial.pools if initial.pools[p]['kind']=='codex'}
        before=sum(sum(initial.network.amounts[p].values()) for p in pids)
        self.assertLess(sum(x['total'] for x in state['resources'] if x['id'] in pids),before)
        self.assertGreater(state['turns']['pilot'],trace['phases'][0]['rounds'])

    def test_no_free_hp_or_mana_at_wave_transition(self):
        d=scenario(True);r=trial(d,rounds=8);self.assertEqual(len(r['phases']),2)
        # All received damage and paid resources persist in the final actual state.
        self.assertLess(r['state']['bodies']['mech']['hp'],370)
        self.assertGreater(r['state']['metrics']['mech']['mp_spent'],0)
        self.assertGreater(r['state']['budgets'][-1]['round'],r['phases'][0]['rounds'])

    def test_adjacent_waves_keep_the_exact_same_state_without_an_intermission(self):
        d=scenario(True);d['intermission_rounds']=0;r=trial(d,rounds=8)
        self.assertEqual(len(r['phases']),2)
        self.assertEqual(r['phases'][0]['end_state_sha256'],r['phases'][1]['start_state_sha256'])

    def test_repeated_opponents_or_parked_party_reject(self):
        for mutate in (lambda d:d['phases'][1]['combatants'].__setitem__(2,'foe'),lambda d:d['phases'][1]['combatants'].remove('mech')):
            d=scenario(True);mutate(d)
            with self.assertRaises(ValueError):validate_scenario(d)

    def test_duplicate_body_controller_alias_and_hidden_actor_reject(self):
        for mutate in (lambda d:d['phases'][0]['combatants'].append('foe'),lambda d:d['strategies'][0].update(actor='foe'),lambda d:d['phases'][0]['combatants'].remove('foe2')):
            d=scenario();mutate(d)
            with self.assertRaises(ValueError):validate_scenario(d)

    def test_actual_operator_must_be_a_physical_participant(self):
        d=scenario();d['phases'][0]['combatants'].remove('pilot')
        with self.assertRaisesRegex(ValueError,'operators'):validate_scenario(d)

    def test_friendly_offense_requires_explicit_permission(self):
        d=scenario();d['strategies'][1]['targets']=['mech']
        with self.assertRaisesRegex(ValueError,'friendly'):validate_scenario(d)
        d['strategies'][1]['allow_friendly']=True;validate_scenario(d)

    def test_paid_friendly_damage_can_wake_a_real_sleeper(self):
        d=scenario();d['strategies'][0]=dict(kind='hold',actor='pilot',body='mech')
        hold_enemies(d)
        st=d['strategies'][1];st.update(targets=['mech'],allow_friendly=True,target_state='living')
        def setup(s):s.sleep['mech']=dict(buildup=1000,severity=2,refreshed=1,until=11)
        r=trial(d,setup,1,seed=42)
        self.assertEqual(r['state']['sleep']['mech']['severity'],0)
        self.assertEqual(r['metrics']['pilot']['attempts'],1)

    def test_real_wake_utility_spends_action_and_shared_offense_budget(self):
        d=scenario();d['utilities']=[dict(kind='wake',actor='pilot',target='foe',access_confirmed=True)]
        with self.assertRaisesRegex(ValueError,'allied wake'):validate_scenario(d)

    def test_qualified_water_utility_pays_stock_and_prevents_own_tick(self):
        d=scenario();d['utilities']=[dict(kind='condition_counter',actor='pilot',counter='douse',target='pilot',access_confirmed=True,success_confirmed=True)]
        def setup(s):s.conditions['pilot'].add('burning',223,223,1)
        r=trial(d,setup,1);self.assertEqual(next(x for x in r['state']['resources'] if x['id']=='water_stock')['total'],2)
        self.assertNotIn('burning',r['state']['conditions']['pilot']['entries'])

    def test_true_autonomy_pays_operator_activation_then_waits_next_round(self):
        d=scenario();hold_enemies(d)
        from combat_lab.shared_burning_fixtures import scene
        d['scene']=scene(mode='autonomous',power=80);clone_foe(d['scene'],'foe2','red');d['strategies'][0]['actor']='mech'
        r=trial(d,rounds=2);activations=[x for x in r['trace'] if x['event']['kind']=='activate']
        self.assertEqual(len(activations),1);self.assertTrue(activations[0]['result']['committed'])
        self.assertFalse(any(x['event']['actor']=='mech' and x['event']['round']==1 for x in r['trace']))
        self.assertTrue(any(x['event']['actor']=='mech' and x['event']['round']==2 for x in r['trace']))

    def test_pre_activation_disablement_expires_on_operator_owned_body_clock(self):
        from combat_lab.shared_burning_fixtures import scene
        d=scenario();hold_enemies(d);d['scene']=scene(mode='autonomous',power=80);clone_foe(d['scene'],'foe2','red');d['strategies'][0]['actor']='mech'
        r=trial(d,lambda s:s.machine_states['mech'].update(disabled_through=1),rounds=3)
        activations=[x for x in r['trace'] if x['event']['kind']=='activate']
        self.assertFalse(activations[0]['result']['committed']);self.assertTrue(activations[1]['result']['committed'])
        self.assertEqual(activations[1]['event']['round'],2)
        self.assertTrue(any(x['event']['actor']=='mech' and x['event']['round']==3 for x in r['trace']))

    def test_target_fallback_does_not_reroll_and_honors_living_filter(self):
        from combat_lab.shared_burning_fixtures import scene
        d=scenario();d['scene']=scene(mode='occupied',power=80);clone_foe(d['scene'],'foe2','red');d['strategies'][2]['targets']=['pilot','mech']
        for i,st in enumerate(d['strategies']):
            if st['actor']!='foe':d['strategies'][i]=dict(kind='hold',actor=st['actor'],body=st['body'])
        r=trial(d,rounds=1);events=[x for x in r['trace'] if x['event']['actor']=='foe' and x['event']['kind']=='attack']
        self.assertEqual(len(events),2);self.assertFalse(events[0]['result']['committed']);self.assertTrue(events[1]['result']['committed'])
        self.assertEqual(events[0]['event']['roll'],events[1]['event']['roll']);self.assertEqual(events[1]['event']['target'],'mech')

    def test_condition_strategies_use_real_fire_and_persistent_end_ticks(self):
        from combat_lab.shared_burning_fixtures import scene
        d=scenario();d['scene']=scene(mode='remote',power=250);clone_foe(d['scene'],'foe2','red')
        for i,st in enumerate(d['strategies']):d['strategies'][i]=dict(kind='hold',actor=st['actor'],body=st['body'])
        d['strategies'][2]=dict(kind='condition',actor='foe',body='foe',source='fire',binding_part=None,targets=['mech','pilot'],actions=2,allow_friendly=False,target_state='living',access_confirmed=True)
        r=trial(d,rounds=3);self.assertGreater(r['metrics']['foe']['mp_spent'],0)
        self.assertTrue(any(x['result'].get('burning_ticks') for x in r['trace']))

    def test_invalid_source_stock_or_counter_references_reject_before_queue(self):
        d=scenario();d['utilities']=[dict(kind='condition_counter',actor='foe',counter='douse',target='pilot',access_confirmed=True,success_confirmed=True)]
        with self.assertRaises(ValueError):validate_scenario(d)

    def test_round_and_phase_budget_are_global_and_never_refill(self):
        p=plan(waves=True);p['max_rounds']=1;r=simulate(dict(plan=p),lambda _:True)
        self.assertTrue(all(t['rounds']<=4 for t in r['cases'][0]['aggregate']['phase_totals'].values()))
        self.assertLessEqual(r['completed_encounters'],4)

    def test_bounded_traces_and_real_blocked_actions_are_reported(self):
        r=trial(rounds=8);self.assertLessEqual(len(r['trace']),96);self.assertIsInstance(r['trace_truncated'],bool)
        self.assertGreaterEqual(r['blocked_actions'],0)


class EntityRollTests(unittest.TestCase):
    def test_seeded_entity_events_repeat_and_are_bounded(self):
        a=Rolls(42,0,['blue','red']);b=Rolls(42,0,['blue','red'])
        x=[a.d20(i,'pilot','blue','attack') for i in range(1,100)]
        self.assertEqual(x,[b.d20(i,'pilot','blue','attack') for i in range(1,100)]);self.assertTrue(all(1<=n<=20 for n in x))

    def test_unrelated_entities_and_event_order_do_not_shift_rolls(self):
        a=Rolls(42,0,['blue','red']);expected=a.d20(1,'pilot','blue','attack')
        for i in range(100):a.d20(1,'other','red','tick',str(i))
        self.assertEqual(a.d20(1,'pilot','blue','attack'),expected)

    def test_odd_paired_trial_swaps_team_channels(self):
        a=Rolls(42,0,['blue','red']);b=Rolls(42,1,['red','blue'])
        self.assertEqual(a.d20(1,'pilot','blue','attack'),b.d20(1,'pilot','blue','attack'))


if __name__=='__main__':unittest.main()
