"""Sanitized developmental acceptance study; does not assert connected installation."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.research_jobs import simulate,digest
from scripts.build_research_examples import study_plan


def main():
    plan=study_plan(200)
    first=simulate(dict(plan=plan),lambda _:True);second=simulate(dict(plan=plan),lambda _:True)
    assert first['simulation_sha256']==second['simulation_sha256']
    out=dict(status='EXPERIMENTAL DEVELOPMENT ACCEPTANCE; live Windows installation not verified',
        date='2026-11-24',engine_version=first['provenance']['engine_version'],source_sha256=first['provenance']['engine_source_sha256'],
        seed=42,trials_per_matchup=200,levels=[25,100],completed_encounters=first['completed_encounters'],repeat_matched=True,
        simulation_sha256=first['simulation_sha256'],ruleset_ids=list(first['ruleset_snapshots']),ladders=first['ladders'],
        consistency_valid=all(x['totals_valid'] for x in first['consistency_checks']),
        policy='Six existing archetype attribute/TP shares, research-1 generator; conventional equipment, +30 maximum HP/rank current-level curve, 150% natural HP cap. Not a historical generator-3 replay.')
    (ROOT/'docs/research-4-acceptance.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
    lines=['# Upgrade 4.0 developmental HP acceptance study','','**Experimental. This verifies the development engine, not installation on the connected PC.**','',
        'Seed 42; 200 paired-seat encounters per matchup; 15 non-mirror pairs per level and candidate; 24,000 encounters total, repeated identically. The existing six archetype allocation shares use the new research builder and conventional equipment. Historical generator-3 percentages are not directly comparable.','',
        'Natural HP starts at 75. Purchased HP retains the existing level curve (10 at L1, 30 at L25, then 30) and cap of 150% of natural HP. Each configuration constructs fighters lawfully under its own caps. Full-price partially effective HP ranks are reported.','']
    for level in (25,100):
        groups=[g for g in out['ladders'] if g['level']==level]
        lines+=['## Level '+str(level),'','| Archetype | 4/END control | Flat 3.5 | Gentle | Moderate |','|---|---:|---:|---:|---:|']
        by={g['variant']:{b['name']:b for b in g['ladder']} for g in groups}
        for name in ('damage','accuracy','evasion','health','armor','generalist'):
            cells=[]
            for variant in ('baseline','flat-3.5','gentle','moderate'):
                b=by[variant][name];cells.append(f"{100*b['universal_win_rate']:.1f}% ({b['delta_pp']:+.1f} pp)")
            lines.append('| '+name.title()+' | '+' | '.join(cells)+' |')
        lines+=['','Each entry averages the five opponent win rates. Each archetype has 1,000 encounters per candidate and level. Confidence intervals, counter matchups, draws, timeouts and durations are in `research-4-acceptance.json`. Shared random seeds are accounted for by averaging paired-seed results across opponents before estimating uncertainty.','']
    lines+=['## Interpretation','','This is an acceptance study, not a selection of final values. The candidates alter both natural HP and the proportional purchase allowance. Rebuilding may redirect TP when a cap is reached, so the experiment measures the complete lawful model rather than changing HP on frozen illegal purchases. Small differences require larger independent-seed studies. No candidate has been canonized.','',
        'Deflection is separately defined and tested as ordinary ruleset properties in `examples/research-4/deflection.json`: light/medium/heavy evasion bonuses 1/2/3 and mitigation retention 75%, 50%, 25%. These values are example candidates only. Actual MCP stdio protected-worker verification also defines Deflection without source edits.','',
        'Reproduce: `python scripts/research_acceptance_study.py`. Submit the same plan through the stable research API after deployment for connected verification.']
    (ROOT/'docs/RESEARCH_ACCEPTANCE.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps(dict(repeat_matched=True,digest=out['simulation_sha256'],encounters=out['completed_encounters'],
        ladders=[dict(level=g['level'],variant=g['variant'],rates={b['name']:round(100*b['universal_win_rate'],1) for b in g['ladder']}) for g in out['ladders']]),indent=2))

if __name__=='__main__':main()
