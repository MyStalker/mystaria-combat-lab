"""Upgrade 2 arithmetic, isolation, dispatch and genuine turn decisions."""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import time
import unittest

from test_hp_d20 import specification, arguments, mode
from combat_lab import mcp, store
from combat_lab.experiments import simulate
from combat_lab.hp_d20_v2_rules import (resolve, probabilities, fixed_ap, raw_damage,
    coordination_eligible, mitigate)
from combat_lab.hp_d20_v2_schema import validate, SCHEMA
from combat_lab.hp_d20_v2_batch import encounter, analysis, choose_stance, active_bonus, totals
from combat_lab.duel_random import EventRolls
from combat_lab.spatial_schema import check

ROOT = Path(__file__).resolve().parent.parent


def upgraded(trials=20, study=False):
    spec = specification(trials, study)
    spec.update(schema_version=2, ruleset='hp-d20-2', trace_trials=2)
    for fighter in spec['matchups'][0]['combatants']:
        fighter['attributes'].update(str=86, dex=86)
        fighter['coordination'] = dict(strength=1,strategy='none',initial_stance='none',
                                        cap_policy='outside_permanent_cap')
    return spec


class CriticalTests(unittest.TestCase):
    def test_threat_confirmation_and_exact_modifier_snapshots(self):
        # +3 Attack and +5 Evasion represent temporary/situational totals.
        self.assertFalse(resolve(19,8,7,20)['critical'])
        success = resolve(20,8,7,9)
        self.assertTrue(success['critical'])
        self.assertEqual((success['attack_bonus'], success['defense_target'],
                          success['confirmation_total']), (8,17,17))
        failed = resolve(20,8,7,8)
        self.assertTrue(failed['hit'])
        self.assertFalse(failed['critical'])
        self.assertTrue(failed['critical_threat'])
        self.assertEqual(success['status_buildup_multiplier'],2)
        self.assertEqual(failed['status_buildup_multiplier'],1)
        self.assertEqual(mitigate(100,25,60,success['critical']),130)
        self.assertEqual(mitigate(100,25,60,failed['critical']),65)

    def test_no_automatic_natural20_hit(self):
        self.assertFalse(resolve(20,-20,20,20)['hit'])
        self.assertFalse(resolve(20,-20,20,20)['critical_threat'])

    def test_exact_400_roll_probability_and_mean(self):
        for delta in (-30,-10,-4,0,4,10,30):
            outcomes = [resolve(a,delta,0,b) for a in range(1,21) for b in range(1,21)]
            p = probabilities(delta,0)
            self.assertAlmostEqual(p['critical_success'],sum(x['critical'] for x in outcomes)/400)
            self.assertAlmostEqual(p['hit_including_critical'],sum(x['hit'] for x in outcomes)/400)
            expected = sum((2 if x['critical'] else 1)*100 if x['hit'] else 0 for x in outcomes)/400
            self.assertAlmostEqual(expected,100*(p['hit_including_critical']+p['critical_success']))
        self.assertAlmostEqual(probabilities(0,0)['critical_success'],.0275)

    def test_corrected_scaling_and_construction_ap(self):
        both = mode(scaling='both',requirements=dict(str=22,dex=15))
        self.assertEqual(raw_damage(both,dict(str=86,dex=86)),249)
        self.assertEqual(fixed_ap(both),28)  # floor((22+15+77)*.25)
        self.assertEqual(fixed_ap(both),fixed_ap(deepcopy(both)))
        for scaling,req,raw,ap in [('str',dict(str=11),163,22),
                ('dex',dict(dex=15,support_str=11),163,23),
                ('either',dict(str=11,dex=15,support_str=11),163,22)]:
            profile = mode(scaling=scaling,requirements=req)
            self.assertEqual(raw_damage(profile,dict(str=86,dex=86)),raw)
            self.assertEqual(fixed_ap(profile),ap)


class CoordinationTests(unittest.TestCase):
    def test_boundaries_and_effective_minimum(self):
        for s,d,want in [(100,90,True),(90,100,True),(100,89.999,False),
                          (100,90.001,True),(-10,-20,True)]:
            self.assertEqual(coordination_eligible(dict(str=s,dex=d)),want)

    def test_all_strengths_one_destination_and_initial_stance(self):
        for strength in (1,2,3,4):
            spec = upgraded(2)
            spec['matchups'][0]['combatants'][0]['coordination'].update(strength=strength,strategy='always_attack')
            f = validate(spec)[1]['matchups'][0]['resolved']
            self.assertEqual(totals(f,['attack','none'],0), (f[0]['attack']['total']+strength,f[1]['evasion']['total']))
            self.assertEqual(totals(f,['evasion','none'],1), (f[1]['attack']['total'],f[0]['evasion']['total']+strength))
            self.assertEqual(active_bonus(f[0],'none'),0)
            f[0]['coordination']['strategy']='none'
            self.assertEqual(active_bonus(f[0],'attack'),0)
            check(spec,SCHEMA)

    def test_snapshot_temporary_modifiers_and_seeded_confirmation(self):
        class Rolls:
            def d20(self,round_number,actor,event,strike=0):
                return 20 if event == 1 else 10
        spec = upgraded(2)
        spec['matchups'][0].update(swap_sides=False,max_rounds=1,turn_order_policy='combatant_0_first_test')
        a,b = spec['matchups'][0]['combatants']
        a['temporary_modifiers']=dict(attack=3,evasion=0,raw_damage_bonus=0)
        b['temporary_modifiers']=dict(attack=0,evasion=5,raw_damage_bonus=0)
        a['coordination'].update(strategy='always_attack',strength=4)
        b['coordination'].update(strategy='always_evasion',strength=2,initial_stance='evasion')
        m = validate(spec)[1]['matchups'][0]
        event = encounter(m,Rolls(),0,False,True,lambda:True)['trace'][0]
        self.assertEqual(event['attack_bonus'],m['resolved'][0]['attack']['total']+4)
        self.assertEqual(event['defense_target'],10+m['resolved'][1]['evasion']['total']+2)
        self.assertEqual(event['confirmation_total'],10+event['attack_bonus'])
        self.assertEqual(event['status_buildup_multiplier'],2 if event['critical'] else 1)

    def test_adaptive_changes_with_current_hp_and_switches_in_encounter(self):
        spec = upgraded(2)
        for f in spec['matchups'][0]['combatants']:
            f['coordination'].update(strategy='adaptive',strength=4)
        matchup = validate(spec)[1]['matchups'][0]
        fighters = matchup['resolved']
        damages = [analysis(fighters[i],fighters[1-i]) for i in (0,1)]
        self.assertEqual(choose_stance(fighters,['none','none'],0,[1,594],damages,False)[0],'evasion')
        self.assertEqual(choose_stance(fighters,['none','none'],0,[594,1],damages,False)[0],'attack')
        found = False
        for sample in range(20):
            result=encounter(matchup,EventRolls(42,sample),sample,False,True,lambda:True)
            for actor in (0,1):
                seen={e['coordination']['stance'] for e in result['trace'] if e['actor']==actor}
                found |= seen == {'attack','evasion'}
        self.assertTrue(found,'must switch during real encounters')

    def test_duration_until_next_own_turn_and_no_bonus_in_ineligible_build(self):
        spec=upgraded(2)
        a,b=spec['matchups'][0]['combatants']
        a['attributes'].update(str=100,dex=89)
        a['coordination'].update(strategy='always_attack')
        b['coordination'].update(strategy='always_evasion')
        result=simulate(spec,lambda _:True)
        trace=result['matchups'][0]['traces'][0]['trace']
        for e in trace:
            if e['actor']==0:
                self.assertFalse(e['coordination']['eligible'])
                self.assertEqual(e['coordination']['stance'],'none')
        self.assertTrue(any(e['coordination']['defender_stance']=='evasion' for e in trace))

    def test_coordination_is_not_silently_charged_to_permanent_cap(self):
        spec=upgraded(2)
        f=spec['matchups'][0]['combatants'][0]
        f['attributes']=dict(str=200,dex=200,end=200)
        f['purchased_ranks']=dict(attack=10,evasion=10)
        f['temporary_modifiers']=dict(attack=3,evasion=2,raw_damage_bonus=0)
        f['coordination'].update(strength=4,strategy='always_attack')
        resolved=validate(spec)[1]['matchups'][0]['resolved']
        self.assertEqual(resolved[0]['attack']['permanent'],20)
        self.assertEqual(totals(resolved,['attack','none'],0)[0],27)
        self.assertEqual(totals(resolved,['none','none'],0)[0],23)


class IntegrationTests(unittest.TestCase):
    def test_frozen_upgrade1_example_digests(self):
        for filename,digest in [
                ('hp-d20-attack.json','6f1948a3f4c8466bada7c60e935b834777bdc44698a82f857342ba23bf358119'),
                ('hp-d20-duel.json','1e253bfe467c5d0a987bae029f7d1f65cbc87059bf32f311e7ec61e58c9f6884')]:
            spec=json.loads((ROOT/'examples'/filename).read_text())
            self.assertEqual(simulate(spec,lambda _:True)['simulation_sha256'],digest)

    def test_strict_schema_exports_version_dispatch_and_reproduction(self):
        self.assertEqual(json.loads((ROOT/'schemas/hp-d20-v2.schema.json').read_text()),SCHEMA)
        for study in (False,True):
            spec=upgraded(study=study)
            mcp.validate('submit_experiment',arguments(spec))
            a=simulate(spec,lambda _:True)
            b=simulate(spec,lambda _:True)
            self.assertEqual(a['simulation_sha256'],b['simulation_sha256'])
            self.assertEqual(a['ruleset'],'hp-d20-2')
            self.assertEqual(a['provenance']['output_schema'],2)
            for wrong in ('hp-d20-1','bogus'):
                rejected=deepcopy(spec)
                rejected['ruleset']=wrong
                with self.assertRaises(ValueError):
                    mcp.validate('submit_experiment',arguments(rejected))
        for field,value in [('strength',5),('strategy','split'),('cap_policy','silently_cap')]:
            spec=upgraded()
            spec['matchups'][0]['combatants'][0]['coordination'][field]=value
            with self.assertRaises(ValueError):
                validate(spec)

    def test_worker_capability_rejects_stale_and_accepts_both_rulesets(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=store.connect(Path(tmp))
            try:
                with db:
                    db.execute('INSERT INTO worker VALUES (1,?)',(time.time(),))
                    db.execute("INSERT INTO worker_capabilities VALUES (1,'hp-d20-1')")
                with self.assertRaisesRegex(ValueError,'hp-d20-2'):
                    mcp.call(db,'submit_experiment',arguments(upgraded()))
                with db:
                    db.execute("UPDATE worker_capabilities SET version='hp-d20-2'")
                for spec in (upgraded(),specification()):
                    self.assertEqual(mcp.call(db,'submit_experiment',arguments(spec))['state'],'queued')
            finally:
                db.close()


if __name__=='__main__':
    unittest.main()
