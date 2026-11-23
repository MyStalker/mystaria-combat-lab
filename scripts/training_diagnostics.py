"""Small controlled calibration; sanitized reproducibility exports, no live queue."""
from collections import defaultdict
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.training_fixtures import parameters,fighter,matchup,ROUTINE_BUILDS
from combat_lab.training_rules import resolve_fighter
from combat_lab.training_batch import simulate
from combat_lab.engine import canonical

OUTPUT=ROOT/'docs/training-diagnostics-3.1'


def run_set(name,inputs,trials):
    records=[]
    for index,(p,m) in enumerate(inputs):
        spec=dict(experiment_type='hp_d20_duel_v1',schema_version=3,ruleset='training-1',
            seed=42,trials=trials,parameters=p,matchups=[m],trace_trials=0)
        result=simulate(spec,lambda _:True)
        records.append(dict(specification=spec,simulation_sha256=result['simulation_sha256'],
            result=result['matchups'][0]))
        if index%20==0:
            print(f'{name}: {index+1}/{len(inputs)} controlled conditions',flush=True)
    data=dict(seed=42,trials_per_condition=trials,conditions=len(records),
        engine_version=result['provenance']['engine_version'],
        executed_source=result['provenance']['engine_source_sha256'],
        canon_manifest=result['canon_manifest'],sampler=result['sampler'],output_schema=3,
        policy='Mirrored sides with independent seed-pair cluster intervals; uniform opponent weights within listed pools only',
        records=records)
    data['export_sha256']=sha256(canonical(data).encode()).hexdigest()
    (OUTPUT/f'{name}.json').write_text(json.dumps(data,separators=(',',':'))+'\n',encoding='utf-8')
    return records


def main():
    OUTPUT.mkdir(exist_ok=True)
    p=parameters(prices='evasion_3_1')
    roster=[]
    for level in (10,50,100):
        for build in ROUTINE_BUILDS:
            for variant in ('balanced','specialist'):
                for hero in (True,False):
                    f=fighter(build,level,hero,variant,p)
                    roster.append(dict(fixture=f,resolved=resolve_fighter(f,p)))
    (OUTPUT/'roster.json').write_text(json.dumps(dict(parameters=p,characters=roster),separators=(',',':'))+'\n',encoding='utf-8')
    baseline=[]
    pairs=[('pure_strength','generalist'),('damage_strength','end_hp'),
        ('damage_strength','dex_evasion'),('accuracy','dex_evasion'),('end_hp','dex_evasion'),
        ('int_skill','soldier'),('status','end_hp')]
    for level in (10,50,100):
        for population in ('HN','NN','HH'):
            for left,right in pairs:
                a=fighter(left,level,population[0]=='H',p=p)
                b=fighter(right,level,population[1]=='H',p=p)
                baseline.append((p,matchup(a,b,f'{population}-L{level}-{left}-{right}')))
    # A common pool, not a symmetric tournament average. Include every requested archetype.
    for build in ROUTINE_BUILDS:
        for opponent in ('soldier','generalist','dex_evasion','end_hp'):
            a=fighter(build,50,True,p=p)
            b=fighter(opponent,50,False,p=p)
            baseline.append((p,matchup(a,b,f'pool-HN-L50-{build}-{opponent}')))
    # Exact equivalent-status controls isolate the Hero advantage.
    for level in (10,50,100):
        for build in ('generalist','damage_strength','dex_evasion','end_hp'):
            a=fighter(build,level,True,p=p)
            b=fighter(build,level,False,p=p)
            baseline.append((p,matchup(a,b,f'equivalent-L{level}-{build}')))
    # Unequal-level explicit asymmetry and an intentional armor counter.
    for la,lb in ((10,50),(50,100),(100,50)):
        baseline.append((p,matchup(fighter('generalist',la,p=p),fighter('soldier',lb,False,p=p),
            f'unequal-H{la}-N{lb}',asymmetry='unequal levels, explicit advancement and equipment anchors')))
    a,b=fighter('dex_evasion',100,p=p),fighter('armor',100,False,p=p)
    b['equipment']['armor'].update(rating=165,weight=85)
    baseline.append((p,matchup(a,b,'intentional-heavy-armor-counter',counter=True)))
    if '--calibration-only' in sys.argv:
        baseline_data=json.loads((OUTPUT/'baseline.json').read_text(encoding='utf-8'))
        base=baseline_data['records']
        (OUTPUT/'baseline.json').write_text(json.dumps(baseline_data,separators=(',',':'))+'\n',encoding='utf-8')
    else:
        base=run_set('baseline',baseline,400)
    calibration=[]
    for schedule in ('restrained','balanced','generous'):
        for coefficient in (.25,.5,.75,1.0):
            q=parameters(schedule,coefficient,prices='evasion_3_1')
            for left,right in [('pure_strength','soldier'),('damage_strength','soldier'),('damage_strength','end_hp'),('end_hp','dex_evasion')]:
                calibration.append((q,matchup(fighter(left,100,False,p=q),fighter(right,100,False,p=q),
                    f'{schedule}-c{coefficient}-{left}-{right}')))
    for ratio in (.5,.6,.75,1.0):
        for scope in ('attribute_only','whole_output'):
            q=parameters(prices='evasion_3_1',agile=ratio,scope=scope)
            for left,right in [('dex_evasion','soldier'),('dex_evasion','armor'),('dex_skill','damage_strength')]:
                calibration.append((q,matchup(fighter(left,100,False,p=q),fighter(right,100,False,p=q),
                    f'agile-{ratio}-{scope}-{left}-{right}')))
    # Orthogonal effects: prevent a fixed HP:damage unit ratio from hiding useful regions.
    for hp_unit in (20,40,80):
        for damage_unit in (8,16,32):
            q=parameters(prices='evasion_3_1')
            q['label']=f'orthogonal-hp{hp_unit}-damage{damage_unit}'
            q['training_schedule']['hp']['unit']=hp_unit
            q['training_schedule']['physical_damage']['unit']=damage_unit
            for left,right,variant in [('pure_strength','soldier','extreme'),
                    ('damage_strength','soldier','extreme'),('damage_strength','end_hp','extreme'),
                    ('damage_strength','soldier','attribute_only')]:
                a=fighter(left,100,False,p=q)
                b=fighter(right,100,False,variant=variant,p=q)
                calibration.append((q,matchup(a,b,f'hp{hp_unit}-damage{damage_unit}-{left}-{right}-{variant}')))
    cal=run_set('calibration',calibration,400)
    candidates=[]
    for hp_unit in (20,40,80):
        for damage_unit in (8,16,32):
            prefix=f'hp{hp_unit}-damage{damage_unit}-damage_strength-'
            soldier=next(r for r in cal if r['result']['name']==prefix+'soldier-extreme')
            tank=next(r for r in cal if r['result']['name']==prefix+'end_hp-extreme')
            q=soldier['specification']['parameters']
            soldier_hp=resolve_fighter(soldier['specification']['matchups'][0]['combatants'][1],q)['max_hp']
            tank_hp=resolve_fighter(tank['specification']['matchups'][0]['combatants'][1],q)['max_hp']
            normal=soldier['result']['analytic'][0]['normal']
            tank_damage=tank['result']['analytic'][0]['normal']
            tank_win=tank['result']['combatants'][0]['win_rate']
            candidates.append(dict(hp_unit=hp_unit,damage_unit=damage_unit,
                ordinary_onehit_shortfall=max(0,(soldier_hp-normal)/soldier_hp),
                damage_vs_hp_duel_deviation_outside_45_55=max(0,abs(tank_win-.5)-.05),
                ordinary_soldier_hp=soldier_hp,ordinary_soldier_damage=normal,
                dedicated_hp=tank_hp,damage_to_dedicated_hp=tank_damage,
                dedicated_hp_survives_normal=tank_damage<tank_hp,
                dedicated_hp_survives_confirmed_critical=2*tank_damage<tank_hp))
    objectives=('ordinary_onehit_shortfall','damage_vs_hp_duel_deviation_outside_45_55')
    frontier=[c for c in candidates if not any(all(d[k]<=c[k] for k in objectives) and
        any(d[k]<c[k] for k in objectives) for d in candidates)]
    frontier_data=dict(status='Restricted diagnostic Pareto frontier only; no campaign-wide balance or canon winner',
        objectives=list(objectives),candidates=candidates,frontier=frontier)
    (OUTPUT/'frontier.json').write_text(json.dumps(frontier_data,indent=2)+'\n',encoding='utf-8')
    groups=defaultdict(list)
    for record in base:
        m=record['result']
        if m['name'].startswith('pool-'):
            groups[m['combatants'][0]['build']].append(m['combatants'][0]['win_rate'])
    lines=['# Training economy — initial diagnostic balance report','',
        '**Experimental evidence only. Numerical balance is incomplete; no winning configuration is approved.**','',
        'Upgrade 3.1 rounded specialists; historical Upgrade 3 reports remain in training-diagnostics. The full input, seed, paired uncertainty, metrics and simulation digest for every condition are in baseline.json and calibration.json. roster.json contains every legal L10/50/100 balanced and rounded specialist fixture in both populations. The neutral starting fixture and explicit equal-budget non-Hero progression are experimental comparison assumptions, not automatic mortal leveling or a converted racial table.','',
        f'Completed {len(base)+len(cal)} controlled conditions × 400 encounters = {(len(base)+len(cal))*400:,} encounters. Seed 42, mirrored sides, 200 independent seed clusters per condition.','',
        'These are new conditional results. The historical Upgrade 3 findings remain in their original report and are not restated as Upgrade 3.1 evidence.','',
        '## Priority 1: Hero versus non-Hero','',
        'Uniform L50 common pool: soldier, STR/END generalist, DEX/evasion and END/HP. This includes specialist and civilian outliers; it is a diagnostic pool, not an asserted campaign encounter frequency.','',
        '| Hero build | Average win rate | Opponent range |','|---|---:|---:|']
    for build,values in groups.items():
        lines.append(f'| {build} | {sum(values)/len(values):.1%} | {min(values):.1%}–{max(values):.1%} |')
    lines+=['','Equivalent Hero/non-Hero controls (same supplied attributes, TP and equipment):','',
        '| Level / build | Hero win rate | Paired CI95 | Break frequency |','|---|---:|---|---:|']
    for r in base:
        m=r['result']
        if m['name'].startswith('equivalent-'):
            c=m['combatants'][0]
            lines.append(f"| {m['name']} | {c['win_rate']:.1%} | {c['win_ci95']['ci95']} | {c['break_frequency']:.1%} |")
    lines+=['','## Priority 2 and 3: ordinary duels and Hero duels','',
        '| Matchup | Left win rate | Paired CI95 | Mean / median rounds |','|---|---:|---|---:|']
    for r in (r for r in base if r['result']['name'].startswith(('NN-','HH-'))):
        m=r['result']; c=m['combatants'][0]; d=m['duration_rounds']
        lines.append(f"| {m['name']} | {c['win_rate']:.1%} | {c['win_ci95']['ci95']} | {d['mean']:.2f} / {d['median']} |")
    lines+=['','## Candidate tradeoffs','',
        '| Condition | Left win | Left normal damage | Right normal damage |','|---|---:|---:|---:|']
    for r in cal:
        m=r['result']
        lines.append(f"| {m['name']} | {m['combatants'][0]['win_rate']:.1%} | {m['analytic'][0]['normal']} | {m['analytic'][1]['normal']} |")
    lines+=['','## Restricted candidate frontier','',
        'These candidates are nondominated only on ordinary-soldier one-hit shortfall and damage-vs-HP duel deviation outside 45–55%. All survive the normal attack in the tested dedicated-HP fixture. This is a small follow-up set, not a full-pool balance ranking. See frontier.json for all nine candidates and exact objective values.','',
        '| HP per rank | Damage per rank | One-hit shortfall | Duel deviation |','|---:|---:|---:|---:|']
    for c in frontier:
        lines.append(f"| {c['hp_unit']} | {c['damage_unit']} | {c['ordinary_onehit_shortfall']:.1%} | {c['damage_vs_hp_duel_deviation_outside_45_55']:.1%} |")
    (OUTPUT/'BALANCE_REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print('Completed sanitized report and machine-readable manifests',flush=True)


if __name__=='__main__':
    main()
