"""Regenerate small, reviewable Upgrade 3.3 fixtures only."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.foundation_fixtures import candidate_parameters,candidate_curves,declaration,spec,attribute_experiment
from combat_lab.foundation_generation import generate_matchups
from combat_lab.training_generation import build_spec
from combat_lab.racial_diagnostics import CURRENT,racial_batches,source_tables
from combat_lab.training_schema import validate


def examples():
    p=candidate_parameters()
    items=[declaration('intro-L1-monster',population='hero_vs_monster'),
        declaration('L5-heavy',5,left=build_spec('health',equipment_profile='heavy')),
        declaration('L10-hybrid',10,left=build_spec('damage','accuracy'))]
    generated=spec(items,p)
    explicit=spec([items[0]],p)
    explicit['matchups']=generate_matchups(explicit.pop('build_generation'),p)
    attack={**explicit,'experiment_type':'hp_d20_attack_study_v1'}
    attack['matchups']=generate_matchups(spec([items[0]],p)['build_generation'],p,True)
    races=next(racial_batches([1],{r:dict(skill_base=5,skill_multiplier=1) for r in CURRENT},p))
    return dict(duel=explicit,attack=attack,generated=generated,races=races,attributes=attribute_experiment())


def main():
    for name,s in examples().items():
        validate(s)
        (ROOT/f'examples/training-3.3-{name}.json').write_text(json.dumps(s,indent=2)+'\n',encoding='utf-8')
    (ROOT/'docs/training-3.3-candidates.json').write_text(json.dumps(candidate_curves(),indent=2)+'\n',encoding='utf-8')
    (ROOT/'docs/training-3.3-racial-sources.json').write_text(json.dumps(source_tables(),indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':main()
