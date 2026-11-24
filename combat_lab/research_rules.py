"""Versioned research-1 configuration and explicit experimental baseline."""
from copy import deepcopy
from .expressions import ref as R,op as O,fail,validate as expression,dependency_order,Evaluator
from .training_rules import ATTRIBUTES,STATISTICS
from .specialty_fixtures import improved_parameters
from .training_schema import check,PARAMETERS

ENGINE='research-1'
STATS=('max_hp','max_reserve','mp','physical_accuracy','magical_accuracy','evasion','physical_raw',
    'magical_raw','armor','magic_resistance','resistance','fixed_ap','capacity','actions','movement','reflex')
EVENTS=('combat_init','turn_start','turn_end','attack_declared','hit','miss','critical',
    'damage_calculation','damage_received','resource_spent','shimmer_break','hp_threshold','defeat')
STATE=('hp','reserve','mp','actions','movement','guard_broken','defeated',*STATS)
BASE_REFS={'level','hero','is_monster','is_npc','equipment.weight','equipment.cost','equipment.weapon_rating','equipment.armor_rating','equipment.armor_weight','equipment.weapon_weight',
    *('attr.'+k for k in ATTRIBUTES),*('raw_attr.'+k for k in ATTRIBUTES),
    *('allocated.'+k for k in ATTRIBUTES),*('rank.'+k for k in STATISTICS),
    *('unit.'+k for k in STATISTICS),*('legacy.'+k for k in STATS),
    'legacy.natural_hp','legacy.attribute_budget','legacy.tp_budget','legacy.sp_budget'}
EVENT_REFS={'event.round','event.roll','event.confirmation','event.hit','event.critical','event.damage',
    'event.attack','event.defense','event.mp_cost','event.medium_cost',
    *('self.'+k for k in STATE),*('target.'+k for k in STATE)}


def shape(x,allowed,required=(),path='$'):
    if not isinstance(x,dict): fail(path,'object')
    extra=set(x)-set(allowed);missing=set(required)-set(x)
    if extra or missing: fail(path,'allowed '+str(sorted(allowed))+'; missing '+str(sorted(missing))+'; unknown '+str(sorted(extra)))


def number(x,lo,hi,path,integer=False):
    from .expressions import finite
    finite(x,path)
    if type(x) is bool or not lo<=x<=hi or integer and type(x) is not int: fail(path,f'{lo}..{hi}'+(' integer' if integer else ' number'))


def text(x,path):
    if not isinstance(x,str) or not 1<=len(x)<=80 or not all(c.isalnum() or c in '_- ./' for c in x): fail(path,'1..80 simple name characters')


def default_ruleset():
    p=improved_parameters(30)
    p['agile_damage_ratio']=.5;p['agile_reduction_scope']='attribute_only'
    f={
        'natural_hp':O('add',75,O('mul',4,R('attr.end'))),
        'hp_nominal':O('mul',R('rank.hp'),R('unit.hp')),
        'hp_allowance':O('floor',O('mul',1.5,R('formula.natural_hp'))),
        'hp_purchased':O('min',R('formula.hp_nominal'),R('formula.hp_allowance')),
        'max_hp':O('max',1,O('floor',O('add',R('formula.natural_hp'),R('formula.hp_purchased')))),
        'max_reserve':O('if',R('hero'),R('formula.max_hp'),0),
        'mp':R('legacy.mp'),
        'physical_accuracy':O('add',R('legacy.physical_accuracy'),O('mul',R('rank.accuracy'),R('unit.accuracy'))),
        'magical_accuracy':O('add',R('legacy.magical_accuracy'),O('mul',R('rank.magical_accuracy'),R('unit.magical_accuracy'))),
        'evasion':O('add',R('legacy.evasion'),O('mul',R('rank.evasion'),R('unit.evasion'))),
        'physical_raw':O('floor',O('add',R('legacy.physical_raw'),O('mul',R('rank.physical_damage'),R('unit.physical_damage')))),
        'magical_raw':O('floor',O('add',R('legacy.magical_raw'),O('mul',R('rank.magical_damage'),R('unit.magical_damage')))),
        'armor':O('add',R('legacy.armor'),O('mul',R('rank.armor'),R('unit.armor'))),
        'magic_resistance':O('add',R('legacy.magic_resistance'),O('mul',R('rank.magic_resistance'),R('unit.magic_resistance'))),
        'resistance':0,'fixed_ap':R('legacy.fixed_ap'),'capacity':R('legacy.capacity'),
        'actions':1,'movement':R('legacy.movement'),'reflex':O('add',R('legacy.reflex'),O('mul',R('rank.reflex'),R('unit.reflex')))}
    return dict(engine=ENGINE,config_version=1,name='3.4-corrected-control',status='experimental',
        specialty_damage_ratios=dict(conventional=1,hulking=1,precision=.5),base_parameters=p,formulas=f,attribute_formulas={},price_formulas={},properties={},triggers=[],status_names=[],
        combat=dict(natural_miss=1,natural_hit=20,critical_threat=20,confirm=True,critical_multiplier=2,
            defense_base=10,damage_floor=0,damage_ceiling=1e9,break_ratio=1.02),
        progression=dict(attribute_budget=O('mul',2,O('sub',R('level'),1)),
            tp_budget=R('legacy.tp_budget'),sp_budget=R('legacy.sp_budget')))


def validate_ruleset(r):
    shape(r,('engine','config_version','name','status','base_parameters','formulas','attribute_formulas',
        'price_formulas','properties','triggers','status_names','combat','progression','specialty_damage_ratios'),
        ('engine','config_version','name','status','base_parameters','formulas','attribute_formulas',
        'price_formulas','properties','triggers','status_names','combat','progression','specialty_damage_ratios'))
    if r['engine']!=ENGINE or r['config_version']!=1 or r['status']!='experimental': fail('$','research-1/config_version 1/status experimental')
    shape(r['specialty_damage_ratios'],('conventional','hulking','precision'),('conventional','hulking','precision'),'$.specialty_damage_ratios')
    for k,v in r['specialty_damage_ratios'].items():number(v,0,10,'$.specialty_damage_ratios.'+k)
    text(r['name'],'$.name');check(r['base_parameters'],PARAMETERS)
    from .training_rules import validate_ladder
    from .foundation import validate_curve,validate_weapon
    for schedule in r['base_parameters']['training_schedule'].values():
        if 'price_ladder' in schedule:validate_ladder(schedule['price_ladder'])
        if 'benefit' in schedule:validate_curve(schedule['benefit'])
    if 'hp_training' in r['base_parameters']:validate_curve(r['base_parameters']['hp_training']['benefit'])
    if 'weapon_progression' in r['base_parameters']:validate_weapon(r['base_parameters']['weapon_progression'])
    order=dependency_order(r['formulas'],BASE_REFS)
    if set(STATS)-set(r['formulas']): fail('$.formulas','all outputs '+str(STATS))
    if not isinstance(r['status_names'],list) or len(r['status_names'])>16 or len(set(r['status_names']))!=len(r['status_names']):fail('$.status_names','<=16 distinct names')
    for n in r['status_names']:text(n,'$.status_names')
    for key in ('price_formulas','attribute_formulas','progression'):
        allowed=set(STATISTICS) if key=='price_formulas' else set(ATTRIBUTES) if key=='attribute_formulas' else {'attribute_budget','tp_budget','sp_budget'}
        shape(r[key],allowed,allowed if key=='progression' else (),path='$.'+key)
        refs=(BASE_REFS-{'rank.'+k for k in STATISTICS})|{'rank','default_price'} if key=='price_formulas' else {'level','hero',*('raw_attr.'+k for k in ATTRIBUTES),*('allocated.'+k for k in ATTRIBUTES)} if key=='attribute_formulas' else BASE_REFS
        for n,e in r[key].items():expression(e,{'level','hero','legacy.attribute_budget'} if key=='progression' and n=='attribute_budget' else refs,'$.'+key+'.'+n)
    shape(r['properties'],r['properties'],path='$.properties')
    if len(r['properties'])>32:fail('$.properties','<=32 definitions')
    modifier_refs=BASE_REFS|{'formula.'+n for n in r['formulas']}|{'stat.'+n for n in STATS}
    for name,p in r['properties'].items():
        text(name,'$.properties');path='$.properties.'+name
        shape(p,('weight','cost','requirements','excludes','modifiers'),('weight','cost','requirements','excludes','modifiers'),path)
        number(p['weight'],0,1e5,path+'.weight');number(p['cost'],0,1e9,path+'.cost')
        expression(p['requirements'],{'level','hero',*('attr.'+k for k in ATTRIBUTES),'equipment.weight','equipment.cost','equipment.weapon_rating','equipment.armor_rating','equipment.armor_weight','equipment.weapon_weight'},path+'.requirements')
        if not isinstance(p['excludes'],list) or any(x not in r['properties'] for x in p['excludes']):fail(path+'.excludes','defined property names')
        if not isinstance(p['modifiers'],list) or len(p['modifiers'])>32:fail(path+'.modifiers','<=32 modifiers')
        for i,m in enumerate(p['modifiers']):
            q=path+f'.modifiers[{i}]';shape(m,('stat','mode','value','when'),('stat','mode','value','when'),q)
            if m['stat'] not in STATS or m['mode'] not in ('add','mul','set','min','max'):fail(q,'known stat and add/mul/set/min/max')
            expression(m['value'],modifier_refs,q+'.value');expression(m['when'],modifier_refs,q+'.when')
    c=r['combat'];shape(c,('natural_miss','natural_hit','critical_threat','confirm','critical_multiplier','defense_base','damage_floor','damage_ceiling','break_ratio'),
        ('natural_miss','natural_hit','critical_threat','confirm','critical_multiplier','defense_base','damage_floor','damage_ceiling','break_ratio'),'$.combat')
    for k in ('natural_miss','natural_hit','critical_threat'):number(c[k],0,20,'$.combat.'+k,True)
    if type(c['confirm']) is not bool:fail('$.combat.confirm','Boolean')
    for k in ('critical_multiplier','defense_base','damage_floor','damage_ceiling','break_ratio'):number(c[k],0,1e9,'$.combat.'+k)
    if c['damage_floor']>c['damage_ceiling'] or c['break_ratio']<1:fail('$.combat','ordered damage bounds and break_ratio >=1')
    status_refs={'self.status.'+n for n in r['status_names']}|{'target.status.'+n for n in r['status_names']}
    if not isinstance(r['triggers'],list) or len(r['triggers'])>32:fail('$.triggers','<=32 triggers')
    for i,t in enumerate(r['triggers']):
        path=f'$.triggers[{i}]';shape(t,('name','event','when','effects','max_per_combat'),('name','event','when','effects','max_per_combat'),path)
        text(t['name'],path+'.name')
        if t['event'] not in EVENTS:fail(path+'.event','one of '+str(EVENTS))
        number(t['max_per_combat'],1,1000,path+'.max_per_combat',True)
        expression(t['when'],BASE_REFS|EVENT_REFS|status_refs,path+'.when',random=True)
        if not isinstance(t['effects'],list) or not 1<=len(t['effects'])<=16:fail(path+'.effects','1..16 bounded effects')
        for j,e in enumerate(t['effects']):
            q=path+f'.effects[{j}]';shape(e,('target','field','mode','value','duration'),('target','field','mode','value','duration'),q)
            if e['target'] not in ('self','target') or e['field'] not in (*STATE,*('status.'+n for n in r['status_names']),'event.damage','event.attack','event.defense'):fail(q,'permitted target and mutable field')
            if e['mode'] not in ('add','mul','set','min','max'):fail(q+'.mode','add/mul/set/min/max')
            number(e['duration'],0,100,q+'.duration',True)
            if e['duration'] and e['field'] not in STATS:fail(q+'.duration','temporary stat modifiers only; status duration can be authored via turn events')
            expression(e['value'],BASE_REFS|EVENT_REFS|status_refs,q+'.value',random=True)
    return dict(valid=True,engine=ENGINE,dependency_order=order)


def apply_mode(old,value,mode):
    if mode=='add':return old+value
    if mode=='mul':return old*value
    if mode=='set':return value
    if mode=='min':return min(old,value)
    return max(old,value)


def hp_candidate(kind):
    r=default_ruleset();r['name']=kind
    if kind=='flat-3.5':r['formulas']['natural_hp']=O('add',75,O('mul',3.5,R('attr.end')))
    elif kind in ('gentle','moderate'):
        rates=[4,3.5,3] if kind=='gentle' else [4,3,2]
        r['formulas']['natural_hp']=O('add',75,dict(op='marginal',value=R('attr.end'),bands=[[50,rates[0]],[100,rates[1]],[None,rates[2]]]))
    elif kind!='control':fail('kind','control, flat-3.5, gentle, moderate')
    return r
