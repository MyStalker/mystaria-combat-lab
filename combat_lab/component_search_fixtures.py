"""Small explicit research controls; not canonical prices or balance studies."""
from copy import deepcopy
from .encounter_fixtures import scenario
from .encounters import validate_scenario
from .component_search import kernel,account
from .machine_construction import part_profile


def plan(trials=2,waves=False):
    base=scenario(waves=waves);k=kernel(base);m=k['machines'][0]
    components={c['id']:c for c in k['engineering']['components']}
    for p in m['recipe']['components']:p['abstract_cost']=components[p['id']]['abstract_cost']
    frame=deepcopy(next(p for p in m['recipe']['components'] if p['id']=='frame'))
    options=[]
    for material in ('Boughsteel','Springsteel'):
        part=deepcopy(frame);part['material']=material
        options.append(dict(label=material,part=part,stock_consumed=part_profile(part)['weight'],provenance=deepcopy(components['frame']['provenance'])))
    s=validate_scenario(base);party={e for e,x in s.entities.items() if x['team']=='blue'}
    budget=dict(cost_unit='declared_abstract_units_test',abstract_cost=1e6,stock_consumed=1e6,finished_weight=1e6,
        initial_mp=1e6,mp_capacity=1e6,hex_capacity=1e6,consumables=1e6,max_quality=5,
        characters=[dict(actor=a,attribute_points=s.characters[a]['receipt']['attribute_spent'],sp=s.characters[a]['receipt']['spent_sp'],tp=s.characters[a]['receipt']['spent_tp']) for a in sorted(party&set(s.characters))])
    totals=account(s,party,budget)['totals'];budget.update(totals);budget['mp_capacity']+=90
    return dict(config_version=1,base=base,dimensions=[
        dict(kind='machine_part',label='frame_material',machine='mech',component='frame',values=options),
        dict(kind='codex_design',label='fuel_design',machine='mech',component='mech_codex',values=[
            dict(label='standard',design='standard',fill=1),dict(label='reservoir_same_stock',design='reservoir',fill=.5)])],
        budget=budget,train_trials=trials,validation_trials=trials,train_seed=20261204,validation_seed=91726013,
        max_rounds=2,max_candidates=8,max_expansions=8,max_work=50000000,trace_trials=0,
        objective='party_win_rate',selection='train_win_rate_then_cost_weight_id_test')
