"""Bounded asymmetric duels/studies with separate ordinary HP and Shimmer metrics."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import time
from . import VERSION
from .engine import canonical
from .duel_random import EventRolls, SAMPLER
from .duel_batch import Moments, wilson
from .hp_d20_v2_batch import source_provenance as physical_source_provenance
from .training_rules import (RULESET, damage, probabilities, resolve, new_state,
    apply_damage, apply_sleep, technique_probability, flexible)
from .training_schema import validate, TYPES
from . import foundation, specialty_weapons as sw

ROOT=Path(__file__).resolve().parent.parent
MANIFEST=json.loads((ROOT/'docs/training-1-canon-manifest.json').read_text(encoding='utf-8'))


def source_provenance():
    result=physical_source_provenance()
    result['engine_source_base_commit']=MANIFEST['engine_base_commit']
    return result


def distribution(hist):
    n=sum(hist.values())
    if not n:
        return dict(count=0,mean=None,median=None,histogram={})
    def at(position):
        total=0
        for value,count in sorted(hist.items()):
            total+=count
            if total>position:
                return value
    return dict(count=n,mean=sum(k*v for k,v in hist.items())/n,
        median=(at((n-1)//2)+at(n//2))/2,
        histogram={str(k):v for k,v in sorted(hist.items())})


def cluster_interval(moment):
    result=moment.result()
    if moment.n and moment.total in (0,moment.n):
        bound=1-.025**(1/moment.n)
        result['ci95']=[0,bound] if moment.total==0 else [1-bound,1]
        result['method']='Conservative exact boundary bound on independent bounded seed-cluster means; normal interval elsewhere'
    return result


def analysis(a,b,p):
    d=damage(a,b,p)
    chance=probabilities(a['attack_bonus'],b['evasion'],p)
    normal=d['normal']
    status=a['attack']['kind']=='sleep_status'
    return dict(**d,hit_chance=chance['hit_including_critical'],
        confirmed_critical_chance=chance['critical_success'],
        expected_damage_per_attempt=normal*(chance['hit_including_critical']+chance['critical_success']),
        normal_hits_to_ordinary_exhaustion=(b['max_hp']+normal-1)//normal if normal else None,
        normal_one_hit_ordinary_potential=normal>=b['max_hp'],
        critical_one_hit_ordinary_potential=2*normal>=b['max_hp'],
        no_static_offensive_route=chance['hit_including_critical']==0 or (normal==0 and not status),
        technique_contest_probability_candidate=technique_probability(a['technique_proficiency_candidate'],b['technique_proficiency_candidate']),
        scope='initial totals; Sleep changes accuracy/evasion; static route is not a full strategy proof')


def encounter(matchup,p,rolls,trial,study,trace,pulse):
    fighters=matchup['resolved']
    state=[new_state(f) for f in fighters]
    metrics=[Counter(),Counter()]
    hits_taken=[0,0]
    endpoints=[{},{}]
    events=[]
    swapped=not study and matchup['swap_sides'] and trial%2==1
    seats=[1,0] if swapped else [0,1]
    if study:
        order=[0]
    elif matchup['turn_order_policy']=='reflex_d20_fixed_test':
        scores=[rolls.d20(0,seat,5)+fighters[f]['reflex'] for seat,f in enumerate(seats)]
        # Seat0 wins initiative ties as a declared test convention; mirrored seats counter it.
        order=seats if scores[0]>=scores[1] else seats[::-1]
    else:
        order=seats if rolls.d20(0,0,0)<=10 else seats[::-1]
    analytics=[analysis(fighters[i],fighters[1-i],p) for i in (0,1)]
    if all(analytics[i]['no_static_offensive_route'] for i in order):
        return dict(winner=None,reason='no_static_offensive_route',rounds=0,metrics=metrics,
            state=state,endpoints=endpoints,trace=[],first=order[0])
    bound=matchup['max_attempts'] if study else matchup['max_rounds']
    for rnd in range(1,bound+1):
        for actor in order:
            if not pulse():
                return None
            target=1-actor
            f,t=fighters[actor],fighters[target]
            s,ts=state[actor],state[target]
            if s['sleep_pool'] and rnd-s['sleep_last_round']>=3:
                s.update(sleep_pool=0.0,sleep_severity=0)
                metrics[actor]['status_expirations']+=1
            spell=f['attack']['kind']!='physical'
            if spell and (s['mp']<f['attack']['mp_cost'] or
                    (f['resources']['medium_required'] and s['medium']<f['attack']['medium_cost'])):
                metrics[actor]['resource_blocked_turns']+=1
                continue
            if spell:
                s['mp']-=f['attack']['mp_cost']
                metrics[actor]['mp_spent']+=f['attack']['mp_cost']
                if f['resources']['medium_required']:
                    s['medium']-=f['attack']['medium_cost']
                    metrics[actor]['medium_spent']+=f['attack']['medium_cost']
            attack=f['attack_bonus']-(2 if s['sleep_severity']==1 else 0)
            evasion=t['evasion']-(2 if ts['sleep_severity']==1 else 0)
            seat=seats.index(actor)
            roll=rolls.d20(rnd,seat,1)
            confirmation=rolls.d20(rnd,seat,2) if roll==20 else None
            resolution=resolve(roll,attack,evasion,confirmation,p)
            d=damage(f,t,p,resolution['critical'])
            metrics[actor]['attempts']+=1
            metrics[actor]['expected_hits']+=probabilities(attack,evasion,p)['hit_including_critical']
            if flexible(p) or any('temporary_modifiers' in x for x in fighters):
                metrics[actor]['expected_criticals']+=probabilities(attack,evasion,p)['critical_success']
            metrics[actor]['critical_threats']+=int(resolution['critical_threat'])
            metrics[actor]['confirmed_criticals']+=int(resolution['critical'])
            received={}
            status={}
            if resolution['hit']:
                metrics[actor]['hits']+=1
                metrics[actor]['post_mitigation_damage_potential']+=d['delivered']
                was_full=ts['hp']==t['max_hp']
                hits_taken[target]+=1
                received=apply_damage(ts,t,d['delivered'])
                metrics[target].update(received)
                actual=received['ordinary_hp_absorbed']+received['shimmer_absorbed']
                metrics[actor]['actual_damage_inflicted']+=actual
                if received['ordinary_exhaustions']:
                    endpoints[target]['hits_to_ordinary_exhaustion']=hits_taken[target]
                    if was_full:
                        key='critical_one_hit_ordinary_exhaustions' if resolution['critical'] else 'normal_one_hit_ordinary_exhaustions'
                        metrics[target][key]+=1
                if f['attack']['kind']=='sleep_status':
                    status=apply_sleep(ts,t,d['raw'],resolution['critical'],rnd)
                    metrics[actor].update(status)
                    metrics[target]['break_count']+=status['status_breaks']
                    metrics[target]['status_buildup_received']+=status['status_buildup']
                if ts['defeated']:
                    endpoints[target]['hits_to_defeat']=hits_taken[target]
                    if hits_taken[target]==1:
                        metrics[target]['critical_one_hit_defeats' if resolution['critical'] else 'normal_one_hit_defeats']+=1
                    if ts['guard']=='broken':
                        metrics[target]['post_break_defeats']+=1
            if trace and len(events)<128:
                events.append(dict(round=rnd,actor=actor,roll=roll,**resolution,
                    damage=d,absorbed=received,status=status,
                    target_hp=ts['hp'],target_reserve=ts['reserve'],target_guard=ts['guard']))
            if ts['defeated']:
                return dict(winner=actor,reason='advanced_sleep' if ts['sleep_severity']==2 else 'hp_exhaustion',
                    rounds=rnd,metrics=metrics,state=state,endpoints=endpoints,trace=events,first=order[0])
    return dict(winner=None,reason='timeout',rounds=bound,metrics=metrics,
        state=state,endpoints=endpoints,trace=events,first=order[0])


class Aggregate:
    def __init__(self,enhanced=False):
        self.enhanced=enhanced
        self.remaining=[dict(hp=Counter(),reserve=Counter(),guard=Counter()) for _ in (0,1)]
        self.wins=[0,0]
        self.metrics=[Counter(),Counter()]
        self.endpoints=[dict(hits_to_ordinary_exhaustion=Counter(),hits_to_defeat=Counter()) for _ in (0,1)]
        self.reasons=Counter()
        self.rounds=Counter()
        self.intervals=[Moments(),Moments()]
        self.traces=[]

    def add(self,r,trace):
        if r['winner'] is not None:
            self.wins[r['winner']]+=1
        self.reasons[r['reason']]+=1
        self.rounds[r['rounds']]+=1
        for i in (0,1):
            self.metrics[i].update(r['metrics'][i])
            if self.enhanced:
                for key in self.remaining[i]:
                    self.remaining[i][key][r['state'][i][key]]+=1
            for key,value in r['endpoints'][i].items():
                self.endpoints[i][key][value]+=1
        if trace:
            self.traces.append(dict(winner=r['winner'],rounds=r['rounds'],reason=r['reason'],
                events=r['trace'],trace_limit=128,final_state=r['state']))

    def result(self,m,p,paired,study):
        n=sum(self.reasons.values())
        fighters=[]
        for i,f in enumerate(m['resolved']):
            met=self.metrics[i]
            fighters.append(dict(name=f['name'],build=f['build'],hero=f['hero'],level=f['level'],
                wins=self.wins[i],win_rate=self.wins[i]/n,
                win_ci95=cluster_interval(self.intervals[i]),wilson95=None if paired else wilson(self.wins[i],n),
                metric_totals=dict(met),
                mean_hit_chance=met['expected_hits']/met['attempts'] if met['attempts'] else None,
                realized_hit_rate=met['hits']/met['attempts'] if met['attempts'] else None,
                actual_damage_per_success=met['actual_damage_inflicted']/met['hits'] if met['hits'] else None,
                effective_actual_damage_per_attempt=met['actual_damage_inflicted']/met['attempts'] if met['attempts'] else None,
                post_armor_potential_per_success=met['post_mitigation_damage_potential']/met['hits'] if met['hits'] else None,
                break_frequency=met['break_count']/n,
                normal_one_hit_ordinary_frequency=met['normal_one_hit_ordinary_exhaustions']/n,
                critical_one_hit_ordinary_frequency=met['critical_one_hit_ordinary_exhaustions']/n,
                endpoints={k:distribution(v) for k,v in self.endpoints[i].items()}))
        if self.enhanced:
            for i,c in enumerate(fighters):
                met=self.metrics[i]
                attempts=met['attempts']
                c.update(remaining_hp=distribution(self.remaining[i]['hp']),
                    remaining_shimmer=distribution(self.remaining[i]['reserve']),
                    final_guard_counts=dict(self.remaining[i]['guard']),
                    realized_confirmed_critical_probability=met['confirmed_criticals']/attempts if attempts else None,
                    mean_confirmed_critical_probability=met['expected_criticals']/attempts if attempts else None,
                    investment=m['resolved'][i]['ledger'],attributes=m['resolved'][i]['attributes'])
        population=('hero_vs_nonhero' if m['resolved'][0]['hero']!=m['resolved'][1]['hero'] else
                    'hero_vs_hero' if m['resolved'][0]['hero'] else 'nonhero_vs_nonhero')
        return dict(name=m['name'],population=population,trials=n,intentional_counter=m['intentional_counter'],
            asymmetry_label=m['asymmetry_label'],outcomes=dict(self.reasons),duration_rounds=distribution(self.rounds),
            analytic=[analysis(m['resolved'][i],m['resolved'][1-i],p) for i in (0,1)],
            combatants=fighters,traces=self.traces,
            effective_unwinnable_directions=[i for i,c in enumerate(fighters)
                if c['win_ci95']['ci95'] is not None and c['win_ci95']['ci95'][1]<.01] if not study else [],
            no_static_offensive_directions=[i for i in (0,1) if analysis(m['resolved'][i],m['resolved'][1-i],p)['no_static_offensive_route']],
            zero_observed_win_directions=[i for i in (0,1) if self.wins[i]==0],
            interval_note='Independent paired seed clusters; normal 95% descriptive intervals, not independent-trial Wilson intervals' if paired else 'Independent trials')


def simulate(spec,checkpoint):
    raw,cfg=validate(spec)
    study=cfg['experiment_type']==TYPES[0]
    paired=not study and cfg['matchups'][0]['swap_sides']
    enhanced = flexible(cfg['parameters']) or 'build_generation' in cfg or any(
        'temporary_modifiers' in f for m in cfg['matchups'] for f in m['combatants'])
    enhanced = enhanced or foundation.required(cfg) or sw.required(cfg)
    aggregates=[Aggregate(enhanced) for _ in cfg['matchups']]
    completed=0
    last=time.monotonic()
    def pulse(force=False):
        nonlocal last
        if force or time.monotonic()-last>=.1:
            last=time.monotonic()
            return checkpoint(completed)
        return True
    if not pulse(True):
        return None
    previous=None
    for trial in range(cfg['trials']):
        scores=[]
        for m,a in zip(cfg['matchups'],aggregates):
            r=encounter(m,cfg['parameters'],EventRolls(cfg['seed'],trial//2 if paired else trial),
                        trial,study,trial<cfg['trace_trials'],pulse)
            if r is None:
                return None
            a.add(r,trial<cfg['trace_trials'])
            scores.append([int(r['winner']==i) for i in (0,1)])
            completed+=1
        if not paired or trial%2:
            for j,a in enumerate(aggregates):
                for i in (0,1):
                    a.intervals[i].add((scores[j][i]+previous[j][i])/2 if paired else scores[j][i])
        previous=scores
        if not pulse():
            return None
    if not pulse(True):
        return None
    matchups=[a.result(m,cfg['parameters'],paired,study) for a,m in zip(aggregates,cfg['matchups'])]
    if foundation.required(cfg):
        for m,fixture in zip(matchups,cfg['matchups']):
            if {f.get('encounter_kind') for f in fixture['resolved']}=={'player','monster'}:
                m['population']='hero_vs_monster' if any(f['hero'] for f in fixture['resolved']) else 'ordinary_vs_monster'
    summaries={}
    for m in matchups:
        for c in m['combatants']:
            key=f"{m['population']}:{c['build']}:{'hero' if c['hero'] else 'nonhero'}"
            item=summaries.setdefault(key,dict(wins=0,trials=0,opponents=[]))
            item['wins']+=c['wins']
            item['trials']+=m['trials']
            item['opponents'].append(m['name'])
    for value in summaries.values():
        value['win_rate']=value['wins']/value['trials']
    data=dict(ruleset=RULESET,output_schema=3,input=raw,resolved_configuration=cfg,
        sampler=SAMPLER,canon_manifest=MANIFEST,matchups=matchups,
        per_build_population_summary=summaries,
        summary_warning='Descriptive pool results only. Pool weights/opponents must be reviewed; symmetric matrix averages do not prove balance. Attack study rates mean target defeat, not duel victory.')
    if enhanced:
        for m,fixture in zip(matchups,cfg['matchups']):
            for i,a in enumerate(m['analytic']):
                a.update(static_normal_hits_to_defeat=static_hits_to_defeat(fixture['resolved'][1-i],a['normal']),
                    one_shot_scope='Ordinary HP potential is separate from Hero Break/reserve defeat')
            limit=fixture['max_attempts'] if study else fixture['max_rounds']
            m['offensive_route_diagnostics']=[dict(direction=i,
                no_post_armor_route=a['no_static_offensive_route'],
                expected_ordinary_hp_progress_within_limit=(a['expected_damage_per_attempt']*limit/
                    fixture['resolved'][1-i]['max_hp']),
                expected_damage_below_one_ordinary_hp_pool_in_limit=(
                    a['expected_damage_per_attempt']*limit<fixture['resolved'][1-i]['max_hp']),
                scope='Initial-state damage-only warning; not a proof of defeat, status failure or unavailable tactical counterplay')
                for i,a in enumerate(m['analytic'])]
        data['diagnostic_version']='flexible-specialization-1'
        data['upgrade_manifest']=json.loads((ROOT/'docs/training-3.2-canon-manifest.json').read_text(encoding='utf-8'))
        data['balance_preferences']=dict(damage=[.45,.55],evasion=[.45,.55],health=[.40,.55],
            accuracy=[.35,.50],generalist=[.45,.55],intentional_counter_approximate_max=.90,
            status='Flexible preferences only; Hero/ordinary advantage is intentional; no forced counter hierarchy')
        if 'build_generation' in cfg:
            from .training_generation import generation_diagnostics
            if cfg['build_generation']['version']==2:
                from .foundation_generation import generation_diagnostics
            if cfg['build_generation']['version']==3:
                from .specialty_generation import diagnostics as generation_diagnostics
            data['build_generation_diagnostics']=generation_diagnostics(cfg['build_generation'],cfg['matchups'],cfg['parameters'])
    if foundation.required(cfg):
        data['diagnostic_version']='foundational-progression-1'
        data['upgrade_manifest']=json.loads((ROOT/'docs/training-3.3-canon-manifest.json').read_text(encoding='utf-8'))
        data['duplicate_effective_builds']=foundation.duplicate_builds(cfg['matchups'])
        for m,fixture in zip(matchups,cfg['matchups']):
            m['contribution_breakdowns']=[dict(attributes=f.get('attribute_contributions',{}),
                training=f['effects_exact'],equipment_and_damage=damage(f,fixture['resolved'][1-i],cfg['parameters']).get('contributions',{}))
                for i,f in enumerate(fixture['resolved'])]
            m['available_damage_routes']=[foundation.available_routes(f,fixture['resolved'][1-i],cfg['parameters'])
                for i,f in enumerate(fixture['combatants'])]
        if 'attribute_comparisons' in cfg:
            from .attribute_diagnostics import summarize
            data['attribute_economy_diagnostics']=summarize(cfg,matchups)
    if sw.required(cfg):
        data['diagnostic_version']='specialty-weapons-1'
        data['upgrade_manifest']=json.loads((ROOT/'docs/training-3.4-canon-manifest.json').read_text(encoding='utf-8'))
        data['duplicate_effective_builds']=foundation.duplicate_builds(cfg['matchups'])
        data['build_optimization_provenance']=dict(generator_version=cfg.get('build_generation',{}).get('version'),
            opponent_knowledge='none; no counter-building',final_spending='Explicit opt-in per build; receipts in generation diagnostics')
        data['balance_preferences']=dict(generalist_average_ideal=.60,generalist_acceptable=[.75,.80],
            intentional_counter_approximate_max=.90,status='Author preferences only; no enforced win-rate targets')
        for m,fixture in zip(matchups,cfg['matchups']):
            m['specialty_weapons']=[f.get('specialty_weapon',dict(identity='conventional',equipment_eligible=True)) for f in fixture['resolved']]
            m['available_damage_routes']=[foundation.available_routes(f,fixture['resolved'][1-i],cfg['parameters']) for i,f in enumerate(fixture['combatants'])]
            m['damage_hero_survivability']=[dict(side=i,applicable=f['hero'] and not fixture['resolved'][1-i]['hero'],
                ordinary_hp=f['max_hp'],incoming_normal_damage=m['analytic'][1-i]['normal'],
                survives_one_normal_hit_without_shimmer=m['analytic'][1-i]['normal']<f['max_hp'],
                scope='Static full ordinary HP; independent of Shimmer Break/reserve and hit probability') for i,f in enumerate(fixture['resolved'])]
    return dict(**data,simulation_sha256=sha256(canonical(data).encode()).hexdigest(),
        provenance=dict(engine_version=VERSION,**source_provenance(),
            rules_status='EXPERIMENTAL; prices/effects and numerical balance are not approved canon',
            limits='one protected worker; existing pacing/priority/4GiB target/6GiB ceiling; bounded work, 16 matchups, 128 trace events',
            unsupported=['full catalogue/material/wealth conversion','spatial/group tactics','shields/Guard/Parry',
                         'Binding/Freeze/grapple/disarm/trip/shove/Pressure conversion','rest/healing/death',
                         'Coordination in training-1','named spell/Craft full implementations'],
            candidate_policies=cfg['parameters'],
            endpoints='Ordinary exhaustion, reserve exhaustion and advanced Sleep are distinct. No injury/death assertion. Sleep duel ends at incapacitation; no ally rescue model.'),
        performance=dict(completed_trials=completed))


def static_hits_to_defeat(target, normal):
    """Full-health stationary damage-only route, including dormant Break loss."""
    if normal <= 0:
        return None
    hp = target['max_hp']
    if not target['hero']:
        return (hp+normal-1)//normal
    if normal >= (102*hp+99)//100:
        return 1+(hp+normal-1)//normal
    return (2*hp+normal-1)//normal
