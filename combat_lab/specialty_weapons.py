"""Opt-in specialty policies, never inferred catalogue conversions or opponent AI."""
from copy import deepcopy
from .hp_d20_v2_rules import decimal as D, floor, fixed_ap, qualified
from .spatial_schema import obj,num,enum,array,BOOL,ID

IDENTITIES=('conventional','hulking','precision')
SCALING=obj(dict(str=num(0,10),dex=num(0,10)))
CONSTRUCTION_AP=obj(dict(value=num(0,1000000,True),source_label=ID))
RESTRICTIONS=obj(dict(required_hands=enum(1,2),max_armor_rating=num(0,1000000),
    max_armor_weight=num(0,100000),allowed_forms=array(enum('slashing','blunt','piercing'),1,3),
    allowed_scalings=array(enum('str','dex','either','both'),1,4)))
RESTRICTIONS['required']=[]
OMITTED=array(enum('legacy_speed_cap','movement','clearance','reach','action_economy',
    'reactions','pressure','dual_wield','shield_interaction','unknown_historical_restrictions'),0,10)
SPECIALTY=obj(dict(identity=enum(*IDENTITIES),status=enum('experimental_policy'),source_label=ID,
    requirements=obj(dict(str=num(1,10000),dex=num(1,10000),support_str=num(1,10000))),
    modifiers=obj(dict(attribute_multiplier=num(0,10),weapon_multiplier=num(0,10),
        training_multiplier=num(0,10),flat_damage=num(0,100000),attack_bonus=num(-1000,1000),evasion_bonus=num(-1000,1000))),
    restrictions=RESTRICTIONS,omitted_mechanics=OMITTED,
    historical_speed_cap=num(0,10000)),
    ['identity','status','source_label','requirements','modifiers','restrictions','omitted_mechanics'])
DAMAGE_IDENTITY=obj(dict(weapon_multiplier=num(0,10),training_multiplier=num(0,10)))
FINAL_SPENDING=obj(dict(enabled=BOOL,allowed_statistics=array(ID,1,12),max_purchases=num(1,10000,True)))


def required(spec):
    if spec.get('ruleset')!='training-1':return False
    return 'damage_identity' in spec.get('parameters',{}) or spec.get('build_generation',{}).get('version')==3 or any(
        equipment_active(f['equipment']) for m in spec.get('matchups',[]) for f in m['combatants'])


def equipment_active(gear):
    return 'budget_cost' in gear or 'specialty' in gear['weapon'] or any('attribute_scaling' in m or 'construction_ap' in m for m in gear['weapon']['modes'])


def quarter(value):
    return D(value)*4 == (D(value)*4).to_integral_value()


def validate_parameters(p):
    # Historical research coefficients remain replayable, not newly recommended.
    v=p['physical_attribute_coefficient']
    if v not in (.3,.6) and not quarter(v):
        raise ValueError('New physical attribute coefficients must be multiples of 0.25')


def policy(gear):
    return gear['weapon'].get('specialty')


def eligibility(gear,attrs):
    s=policy(gear)
    for m in gear['weapon']['modes']:
        if 'attribute_scaling' in m and not all(quarter(v) for v in m['attribute_scaling'].values()):
            raise ValueError('New mode attribute coefficients must be multiples of 0.25')
    if not s:return
    if any(D(attrs['str' if k=='support_str' else k])<D(v) for k,v in s['requirements'].items()):
        raise ValueError('Specialty independent STR/DEX/support requirements not met')
    restrictions=s['restrictions']; weapon=gear['weapon']
    mode=next(m for m in weapon['modes'] if m['name']==gear['attack_mode'])
    if 'required_hands' in restrictions and weapon['hands']!=restrictions['required_hands']:
        raise ValueError('Specialty requires declared hand count')
    for field in ('rating','weight'):
        if 'max_armor_'+field in restrictions and D(gear['armor'][field])>D(restrictions['max_armor_'+field]):
            raise ValueError('Specialty armor '+field+' restriction')
    for field in ('form','scaling'):
        if 'allowed_'+field+'s' in restrictions and mode[field] not in restrictions['allowed_'+field+'s']:
            raise ValueError('Specialty selected mode '+field+' restriction')
    if 'historical_speed_cap' in s and 'legacy_speed_cap' not in s['omitted_mechanics']:
        raise ValueError('Historical SPD cap has no approved conversion; mark legacy_speed_cap omitted')
    if len(set(s['omitted_mechanics']))!=len(s['omitted_mechanics']):
        raise ValueError('Duplicate omitted specialty mechanic')


def ap(mode):
    return mode['construction_ap']['value'] if 'construction_ap' in mode else fixed_ap(mode)


def attribute_value(mode,attrs,legacy_governing):
    if 'attribute_scaling' not in mode:return legacy_governing(mode,attrs)
    c=mode['attribute_scaling'];r=mode['requirements'];kind=mode['scaling']
    s,d=D(attrs['str'])*D(c['str']),D(attrs['dex'])*D(c['dex'])
    if kind=='both':return s+d,False
    if kind=='str':return s,False
    if kind=='dex':return d,True
    choices=[]
    if D(attrs['str'])>=D(r['str']):choices.append((s,False))
    if D(attrs['dex'])>=D(r['dex']) and D(attrs['str'])>=D(r['support_str']):choices.append((d,True))
    return max(choices,key=lambda x:x[0])


def resolved_policy(gear):
    s=policy(gear)
    return dict(identity=s['identity'] if s else 'conventional',
        status='Experimental approximation; no full specialty conversion',
        policy=deepcopy(s),applied_restrictions=deepcopy(s['restrictions']) if s else {},
        omitted_mechanics=deepcopy(s['omitted_mechanics']) if s else [],
        source_gap='Current Codex names specialty restrictions but does not specify their detailed historical values; no identity bonus is inferred',
        equipment_eligible=True)


def augment_resolved(result,gear,p):
    if not equipment_active(gear) and 'damage_identity' not in p:return
    eligibility(gear,result['attributes_exact'])
    s=policy(gear); result['specialty_weapon']=resolved_policy(gear)
    result['specialty_modifiers']=deepcopy(s['modifiers']) if s else dict(
        attribute_multiplier=1,weapon_multiplier=1,training_multiplier=1,flat_damage=0,attack_bonus=0,evasion_bonus=0)
    result['fixed_ap']=ap(result['mode'])
    mod=result['specialty_modifiers']
    result['attack_bonus']+=mod['attack_bonus'] if result['attack']['kind']=='physical' else 0
    result['physical_accuracy']+=mod['attack_bonus']
    result['evasion']+=mod['evasion_bonus']
    result['specialty_weapon']['fixed_ap']=result['fixed_ap']
    result['specialty_weapon']['ap_source']=deepcopy(result['mode'].get('construction_ap',dict(source_label='Frozen hp-d20-2 minimum-stat construction formula')))
