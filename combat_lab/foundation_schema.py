"""Strict optional schema pieces for foundational progression."""
from .spatial_schema import obj,num,enum,array,BOOL,ID

ATTRS=('str','dex','end','int','skill')
COEFFICIENTS=obj({k:num(0,1000) for k in ATTRS},[])
BASE_STATS=obj(dict(ordinary_hp=num(0,1000000),hp_per_end=num(0,10000),
    physical_accuracy=num(-1000,1000),magical_accuracy=num(-1000,1000),evasion=num(-1000,1000),
    carrying_capacity=num(0,1000000),capacity_per_str=num(0,10000),capacity_per_end=num(0,10000),
    physical_damage=num(0,1000000),magical_damage=num(0,1000000),
    physical_accuracy_coefficients=COEFFICIENTS,magical_accuracy_coefficients=COEFFICIENTS,
    evasion_coefficients=COEFFICIENTS))
BASE_STATS['required']=[]
ANCHORS=obj(dict(kind=enum('anchors'),anchors=array(obj(dict(level=num(1,100,True),value=num(0,100000))),2,100)))
BENEFIT={'oneOf':[
    obj(dict(kind=enum('static'),value=num(0,100000)),['kind']),
    obj(dict(kind=enum('linear_level'),initial=num(0,100000),per_level=num(0,100000)),['kind','per_level']),
    obj(dict(kind=enum('linear_capped'),initial=num(0,100000),per_level=num(0,100000),maximum=num(0,100000))),
    ANCHORS,
    obj(dict(kind=enum('bands'),bands=array(obj(dict(first_level=num(1,100,True),last_level=num(1,100,True),value=num(0,100000))),1,100)))]}
WEAPON_PROGRESSION=obj(dict(contribution=ANCHORS,reference_rating=ANCHORS,reference_multiplier=num(.001,100),preserve_endpoint=BOOL))
RACIAL_REBASE=obj(dict(kind=enum('reverse_historical_hero_10'),starting_base_includes_increase=BOOL,
    applicable_attributes=array(enum(*ATTRS),1,5),source_status=enum('current_authoritative','historical_example'),
    provisional_skill_label=ID))
MONSTER_MODIFIERS={'oneOf':[
    obj(dict(policy=enum('introductory_guideline'),mode=enum('none','hp_only','damage_only','combined'))),
    obj(dict(policy=enum('custom'),mode=enum('none','hp_only','damage_only','combined'),hp_multiplier=num(.001,100),damage_multiplier=num(0,100)))]}
HP_PURCHASE_HISTORY=array(obj(dict(level=num(1,100,True),untrained_ordinary_hp=num(1,1000000,True))),0,10000)
