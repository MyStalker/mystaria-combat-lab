"""Editable experimental candidates and bounded reusable diagnostics, not canon."""
from copy import deepcopy
from .training_rules import ATTRIBUTES,STATISTICS,resolve_fighter,progression
from .training_generation import candidate_parameters as previous_candidates,build_spec,LEVELS,GEAR
from .foundation import BASE_STATS
from .foundation_generation import prepare,generate_matchups
from .training_fixtures import matchup


def anchors(values):
    return dict(kind='anchors',anchors=[dict(level=l,value=v) for l,v in values])


def candidate_parameters(base_hp=75,hp_max_level=25,damage_growth=1):
    p=previous_candidates(cap_percent=100)
    p.update(label='Upgrade 3.3 foundational experimental reference',physical_attribute_coefficient=.6,
        magic_attribute_coefficient=.6,base_stats=deepcopy(BASE_STATS))
    p['base_stats'].update(ordinary_hp=base_hp,carrying_capacity=20)
    p['training_schedule']['physical_damage'].update(unit=4,
        benefit=dict(kind='linear_capped',initial=4,per_level=damage_growth,maximum=24))
    p['training_schedule']['hp']['unit']=10
    p['hp_training']['benefit']=anchors([(1,10),(hp_max_level,40)])
    p['weapon_progression']=dict(reference_rating=anchors([(l,g['wr']) for l,g in GEAR.items()]),
        reference_multiplier=1.4,preserve_endpoint=True,
        contribution=anchors(zip(LEVELS,(14,24,30,47,68,86,107.8))))
    return p


def candidate_curves():
    return dict(hp={str(l):anchors([(1,10),(l,40)]) for l in (10,25,50)},
        damage={name:dict(kind='linear_capped',initial=4,per_level=rate,maximum=24)
                for name,rate in (('slower',.5),('reference',1),('faster',2))},base_hp=[50,75,100])


def generation(items,policy='natural_skill'):
    return dict(version=2,tp_budget_policy=policy,starting_base={k:5 for k in ATTRIBUTES},matchups=items)


def spec(items,p=None,study=False):
    return dict(experiment_type='hp_d20_attack_study_v1' if study else 'hp_d20_duel_v1',
        schema_version=3,ruleset='training-1',parameters=p or candidate_parameters(),seed=42,
        trials=20,trace_trials=1,build_generation=generation(items))


def declaration(name,level=1,population='hero_vs_nonhero',left=None,right=None):
    return dict(name=name,level=level,population=population,left=left or build_spec('damage'),
        right=right or build_spec('generalist'),intentional_counter=False,limit=60)


def attribute_experiment(level=25,investments=(1,10,48),p=None):
    p=p or candidate_parameters()
    zero={k:0 for k in ATTRIBUTES}
    b=build_spec('generalist');b['allocated']=zero
    a=prepare(b,level,True,p,'attribute-baseline',{k:5 for k in ATTRIBUTES})
    opponent=prepare(b,level,False,p,'fixed-opponent',{k:5 for k in ATTRIBUTES})
    matches=[matchup(a,opponent,'attribute-baseline')];comparisons=[]
    for stat in ATTRIBUTES:
        for amount in investments:
            if amount>2*(level-1):continue
            f=deepcopy(a);f['name']=f'{stat}-{amount}';f['progression']['allocated'][stat]=amount
            name=f'attribute-{stat}-{amount}'
            matches.append(matchup(f,opponent,name))
            comparisons.append(dict(label=name,baseline_matchup='attribute-baseline',variant_matchup=name,
                side=0,attribute=stat,scope='direct_only'))
    if len(matches)>16:raise ValueError('Split attribute diagnostics into bounded batches of at most 16 matchups')
    return dict(experiment_type='hp_d20_duel_v1',schema_version=3,ruleset='training-1',
        parameters=p,seed=42,trials=20,trace_trials=0,matchups=matches,attribute_comparisons=comparisons)
