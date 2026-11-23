"""Regenerate only the explicit Upgrade 3.2 candidates and compact example."""
from copy import deepcopy
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.training_generation import candidate_parameters,build_spec,generate_fighter
from combat_lab.training_fixtures import matchup


def main():
    p=candidate_parameters(cap_percent=100)
    a=generate_fighter(build_spec('damage'),10,True,p,'rounded-damage-L10-H')
    b=generate_fighter(build_spec('generalist'),10,False,p,'generalist-L10-N')
    for study in (False,True):
        spec=dict(experiment_type='hp_d20_attack_study_v1' if study else 'hp_d20_duel_v1',
            schema_version=3,ruleset='training-1',seed=42,trials=20,trace_trials=2,
            parameters=deepcopy(p),matchups=[matchup(a,b,'3.2-small-seed-42',study)])
        filename='training-3.2-'+('attack' if study else 'duel')+'.json'
        (ROOT/'examples'/filename).write_text(json.dumps(spec,indent=2)+'\n',encoding='utf-8')
    spec=dict(experiment_type='hp_d20_duel_v1',schema_version=3,ruleset='training-1',
        seed=42,trials=20,trace_trials=2,parameters=p,build_generation=dict(version=1,
        matchups=[dict(name='generated-L10-health-v-generalist',level=10,population='hero_vs_nonhero',
            left=build_spec('health'),right=build_spec('generalist'),intentional_counter=False,limit=100)]))
    (ROOT/'examples/training-3.2-generated.json').write_text(json.dumps(spec,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
