"""Compact versioned schemas for research payload discovery (outer MCP stays frozen)."""
from .research_rules import STATS,EVENTS,STATE,ATTRIBUTES,STATISTICS
from .expressions import ARITY


def obj(p,required=None):return dict(type='object',properties=p,required=list(p) if required is None else required,additionalProperties=False)
def arr(items,maximum=32,minimum=0):return dict(type='array',items=items,minItems=minimum,maxItems=maximum)
def enum(*values):return dict(enum=list(values))
NUM=dict(type='number',minimum=-1e12,maximum=1e12)
NAME=dict(type='string',minLength=1,maxLength=80)
BOOL=dict(type='boolean')
INT=dict(type='integer',minimum=0,maximum=10000)
E={'$ref':'#/$defs/expression'}
PATCH=arr(obj(dict(op=enum('set','remove'),path=arr({'oneOf':[NAME,INT]},32,1),value={}),['op','path']),128)


def schema(section='ruleset'):
    expression={'oneOf':[NUM,BOOL,obj(dict(ref=NAME)),
        obj(dict(op=enum(*ARITY),args=arr(E,32,1))),
        obj(dict(op=enum('marginal'),value=E,bands=arr(dict(type='array',prefixItems=[{'oneOf':[NUM,{'type':'null'}]},E],minItems=2,maxItems=2),32,1))),
        obj(dict(op=enum('curve'),value=E,points=arr(dict(type='array',prefixItems=[NUM,E],minItems=2,maxItems=2),32,1))),
        obj(dict(op=enum('lookup'),value=E,points=arr(dict(type='array',prefixItems=[NUM,E],minItems=2,maxItems=2),32,1),default=E))]}
    modifier=obj(dict(stat=enum(*STATS),mode=enum('add','mul','set','min','max'),value=E,when=E))
    prop=obj(dict(weight=NUM,cost=NUM,requirements=E,excludes=arr(NAME),modifiers=arr(modifier)))
    effect=obj(dict(target=enum('self','target'),field=NAME,mode=enum('add','mul','set','min','max'),value=E,duration=INT))
    trigger=obj(dict(name=NAME,event=enum(*EVENTS),when=E,effects=arr(effect,16,1),max_per_combat=INT))
    from .training_schema import PARAMETERS,GEAR,FIGHTER
    formulas=dict(type='object',additionalProperties=E,minProperties=1,maxProperties=128)
    rule=obj(dict(engine=enum('research-1'),config_version=enum(1),name=NAME,status=enum('experimental'),base_parameters=PARAMETERS,specialty_damage_ratios=obj(dict(conventional=NUM,hulking=NUM,precision=NUM)),
        formulas=formulas,attribute_formulas=obj({k:E for k in ATTRIBUTES},[]),price_formulas=obj({k:E for k in STATISTICS},[]),
        properties=dict(type='object',additionalProperties=prop,maxProperties=32),triggers=arr(trigger),status_names=arr(NAME,16),
        combat=obj(dict(natural_miss=INT,natural_hit=INT,critical_threat=INT,confirm=BOOL,critical_multiplier=NUM,defense_base=NUM,
            damage_floor=NUM,damage_ceiling=NUM,break_ratio=NUM)),progression=obj(dict(attribute_budget=E,tp_budget=E,sp_budget=E))))
    attrs=obj({k:NUM for k in ATTRIBUTES},[]);ranks=obj({k:INT for k in STATISTICS},[]);stats=obj({k:NUM for k in STATS},[])
    build=obj(dict(name=NAME,archetype=NAME,classification=enum('representative','optimized','counter','unrestricted'),hero=BOOL,kind=enum('player','npc','monster'),
        attribute_weights=attrs,training_weights=obj({k:NUM for k in STATISTICS},[]),allocated=attrs,starting_base=attrs,multipliers=attrs,hero_bonus=attrs,
        tp_limit=INT,ranks=ranks,min_ranks=ranks,max_ranks=ranks,min_attributes=attrs,max_attributes=attrs,equipment_profile=enum('light','medium','heavy'),
        gear=GEAR,properties=arr(NAME),equipment_candidates=arr(obj(dict(name=NAME,gear=GEAR,properties=arr(NAME))),16,1),equipment_budget=NUM,
        final_spending=arr(enum(*STATISTICS),12),substitute=arr(enum(*STATISTICS),12),effective_targets=stats,equipment_objective=stats,
        attack=FIGHTER['properties']['attack'],resources=FIGHTER['properties']['resources'],sp_purchases=FIGHTER['properties']['sp_purchases']),
        ['name','archetype','classification','hero','attribute_weights','training_weights','equipment_profile','properties'])
    knob=obj(dict(path=arr({'oneOf':[NAME,INT]},32,1),values=arr({},32,1)))
    plan=obj(dict(kind=enum('duel','tournament','sweep','optimize','balance'),ruleset=rule,variants=arr(obj(dict(label=NAME,changes=PATCH))),
        sweep=arr(knob,8,1),levels=arr(INT,16,1),builds=arr(build,16,2),trials=INT,seed=dict(type='integer',minimum=0,maximum=4294967295),
        validation_seed=dict(type='integer',minimum=0,maximum=4294967295),max_rounds=INT,mirror=BOOL,max_encounters=dict(type='integer',minimum=1,maximum=2000000),
        max_work=dict(type='integer',minimum=1,maximum=1000000000),aggregate_levels=BOOL,trace_trials=INT,
        objectives=arr(obj(dict(metric=enum('win_rate','duration','timeout_rate','survivability','damage_output','resource_efficiency','equipment_efficiency','robustness','identity','expression'),expression=E,
            archetype=NAME,min=NUM,max=NUM,target=NUM,weight=NUM),['metric','weight'])),
        optimization=obj(dict(base=build,candidates=arr(build),sample=arr(knob,8,1),max_candidates=INT,allow_single_opponent=BOOL),['base','max_candidates'])),
        ['kind','ruleset','levels','trials','seed','max_rounds','max_encounters'])
    rule['properties']['base_parameters']={'$ref':'#/$defs/legacy_parameters'}
    build['properties']['gear']={'$ref':'#/$defs/legacy_gear'}
    build['properties']['equipment_candidates']['items']['properties']['gear']={'$ref':'#/$defs/legacy_gear'}
    plan['properties']['ruleset']={'$ref':'#/$defs/ruleset'}
    plan['properties']['builds']['items']={'$ref':'#/$defs/build'}
    plan['properties']['optimization']['properties']['base']={'$ref':'#/$defs/build'}
    plan['properties']['optimization']['properties']['candidates']['items']={'$ref':'#/$defs/build'}
    definitions=dict(expression=expression,ruleset=rule,build=build,plan=plan,legacy_parameters=PARAMETERS,legacy_gear=GEAR)
    if section not in definitions:raise ValueError('section: expression/ruleset/build/plan')
    needed=set()
    def include(name):
        if name in needed:return
        needed.add(name)
        def walk(x):
            if isinstance(x,dict):
                if isinstance(x.get('$ref'),str) and x['$ref'].startswith('#/$defs/'):include(x['$ref'].split('/')[-1])
                for v in x.values():walk(v)
            elif isinstance(x,list):
                for v in x:walk(v)
        walk(definitions[name])
    include(section)
    definitions={k:v for k,v in definitions.items() if k in needed}
    return {'$schema':'https://json-schema.org/draft/2020-12/schema','$ref':'#/$defs/'+section,'$defs':definitions,
        'description':'Research-1 versioned shape. Executable validators also enforce reference scopes, operation arities, domains, resource bounds and lawful budgets.'}
