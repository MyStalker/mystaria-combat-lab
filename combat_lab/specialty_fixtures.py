"""Small reusable 3.4 controls/candidates. Not converted equipment catalogue entries."""
from copy import deepcopy
from .foundation_fixtures import candidate_parameters as control_parameters,anchors,declaration
from .foundation_generation import equipment,prepare
from .training_generation import build_spec,LEVELS
from .training_rules import ATTRIBUTES,STATISTICS

TP_TARGETS=(.05,.20,.35,.50,.65,.80)
HP_MAXIMA=(25,30,35,40)


def improved_parameters(hp_maximum=30):
    p=control_parameters();p.update(label='3.4 improved experimental foundation; HP maximum '+str(hp_maximum),
        physical_attribute_coefficient=1.0,damage_identity=dict(weapon_multiplier=2,training_multiplier=1))
    p['training_schedule']['physical_damage']['benefit']['maximum']=12
    p['hp_training'].update(cap=dict(kind='percent_untrained',percent=150),benefit=anchors([(1,10),(25,hp_maximum)]))
    p['training_schedule']['armor']['benefit']=anchors([(1,1),(25,2),(100,3)])
    return p


def weapon_policy(identity):
    # Neutral identical controls isolate labels/handling; no canonical bonus inferred.
    return dict(identity=identity,status='experimental_policy',source_label='3.4 neutral policy control; source gap, no inferred specialty bonus',
        requirements=dict(str=1,dex=1,support_str=1),
        modifiers=dict(attribute_multiplier=1,weapon_multiplier=1,training_multiplier=1,flat_damage=0,attack_bonus=0,evasion_bonus=0),
        restrictions={},omitted_mechanics=['legacy_speed_cap','movement','clearance','reach','action_economy',
            'reactions','pressure','dual_wield','shield_interaction','unknown_historical_restrictions'])


def gear(level=25,identity='conventional',scaling='str',profile='medium',form='blunt'):
    p=improved_parameters();f=prepare(build_spec('generalist',equipment_profile='light'),level,True,p,'gear-fixture',{k:5 for k in ATTRIBUTES})
    g=deepcopy(f['equipment']);eq=equipment(level,profile)
    g['armor'].update(rating=eq['rating'],weight=eq['weight'])
    w=g['weapon'];w.update(name=identity+' '+scaling+' diagnostic weapon',weight=2,hands=2 if identity=='hulking' else 1,specialty=weapon_policy(identity))
    requirements={'str':dict(str=1),'dex':dict(dex=1,support_str=1),
        'both':dict(str=1,dex=1),'either':dict(str=1,dex=1,support_str=1)}
    w['modes']=[dict(name='primary',scaling=scaling,form=form,weapon_rating=eq['wr'],requirements=requirements[scaling])]
    g['attack_mode']='primary';g['budget_cost']=100;return g


def build(specialty='damage',identity='conventional',scaling='str',level=25,philosophy='attribute_led',target=.2,profile='medium'):
    b=build_spec(specialty,equipment_profile=profile)
    b.update(philosophy=philosophy,specialty_tp_target=target,equipment=gear(level,identity,scaling,profile),
        equipment_budget=100,equipment_budget_label='equal abstract construction budget; no Gem conversion')
    # Attribute-led: strongest attribute follows the requested identity; TP supports weakness.
    if scaling=='dex':b['attribute_weights']=dict(str=.10,dex=.55,end=.20,int=0,skill=.15)
    elif scaling=='both':b['attribute_weights']=dict(str=.30,dex=.30,end=.25,int=0,skill=.15)
    b['support_weights']={k:0 for k in STATISTICS}
    supports={'damage':dict(accuracy=3,evasion=2,hp=3), 'accuracy':dict(physical_damage=4,evasion=2,hp=3),
        'evasion':dict(accuracy=3,physical_damage=3,hp=2),'health':dict(accuracy=3,physical_damage=4,evasion=1),
        'armor':dict(accuracy=3,physical_damage=4,hp=1),'generalist':dict(accuracy=1,physical_damage=1,hp=1,evasion=1)}
    b['support_weights'].update(supports[specialty]);return b


def configuration(items,p=None,study=False,policy='equal_available'):
    return dict(experiment_type='hp_d20_attack_study_v1' if study else 'hp_d20_duel_v1',schema_version=3,
        ruleset='training-1',parameters=p or improved_parameters(),seed=42,trials=20,trace_trials=1,
        build_generation=dict(version=3,starting_base={k:5 for k in ATTRIBUTES},tp_budget_policy=policy,matchups=items))


def examples():
    pairs=[('conventional','hulking'),('conventional','precision'),('hulking','precision')]
    comparisons=[declaration(a+'-vs-'+b,25,'hero_vs_hero',build(identity=a),build(identity=b)) for a,b in pairs]
    # These intentionally neutral identity controls are identical numerical foundations.
    result={'weapons':configuration(comparisons)}
    result['attack']=configuration([deepcopy(comparisons[0])],study=True)
    items=[]
    for specialty,target in zip(('damage','accuracy','evasion','health','armor','generalist'),TP_TARGETS):
        b=build(specialty,level=50,target=target,philosophy='generalist' if specialty=='generalist' else 'attribute_led')
        if specialty=='armor':b['equipment']=gear(50,profile='heavy')
        b['final_spending']=dict(enabled=True,allowed_statistics=[k for k in ('accuracy','physical_damage','hp','evasion') if k!={'damage':'physical_damage','accuracy':'accuracy','health':'hp','evasion':'evasion'}.get(specialty)],max_purchases=100)
        items.append(declaration(specialty+'-target-'+str(target),50,'hero_vs_nonhero',b,build('generalist',level=50,philosophy='generalist')))
    result['builds']=configuration(items)
    result['progression']=configuration([declaration('L'+str(l),l,'hero_vs_monster' if l<5 else 'hero_vs_nonhero',
        build(level=l),build('generalist',level=l,philosophy='generalist')) for l in LEVELS])
    result['scaling']=configuration([declaration('scale-'+scaling,25,pop,build(identity='precision' if scaling=='dex' else 'hulking' if scaling=='both' else 'conventional',scaling=scaling),build('generalist',level=25,philosophy='generalist'))
        for scaling,pop in (('str','hero_vs_hero'),('dex','hero_vs_nonhero'),('both','nonhero_vs_nonhero'),('either','hero_vs_monster'))])
    # Enforced stationary restriction + explicit damage-form alternate + rejected first candidate.
    left=build(identity='precision');g=left.pop('equipment');bad=deepcopy(g)
    bad['weapon']['specialty']['requirements']['dex']=1000
    g['weapon']['specialty']['restrictions']=dict(required_hands=1,max_armor_weight=30,allowed_forms=['piercing','slashing'])
    g['weapon']['modes'][0]['form']='piercing'
    alt=deepcopy(g['weapon']['modes'][0]);alt.update(name='slash',form='slashing');g['weapon']['modes'].append(alt)
    left['equipment_candidates']=[bad,g]
    result['restrictions']=configuration([declaration('precision-lawful-choice',25,'hero_vs_hero',left,build(identity='hulking'))])
    return result
