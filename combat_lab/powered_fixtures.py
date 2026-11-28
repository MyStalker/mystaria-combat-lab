"""Sourced working hardware plus explicitly experimental integration fixtures.

No full catalogue, manufacturing, armor ladder or economic certification is claimed.
Templates are ordinary safe expression/effect data consumed by one shared kernel.
"""
from copy import deepcopy
from .character_fixtures import build,equipment,SOURCE
from .expressions import ref as R,op as O

WORKING=dict(status='working_candidate',source='Orbcraft Nov27 QI handheld component/weapon references')
TEST=dict(status='experimental',source='M3 integration fixture: qualification/armor/stock/rate choices')


def component(cid,classification,weight,ratings=None,material='Boughsteel'):
    return dict(id=cid,material=material,quality=1,size='handheld',classification=classification,
        finished_weight=weight,stock_consumed=weight,abstract_cost=1,
        ratings=[dict(name=k,value=v) for k,v in (ratings or {}).items()],provenance=dict(TEST))


def assembly(aid,owner,governing,ids):
    return dict(id=aid,owner=owner,governing=governing,component_ids=list(ids),composite_component_ids=list(ids),
                modules=[],connections=[],context=[],requirements=[])


def weapon(actor,aid,powered=True):
    return dict(id=actor+'_weapon',actor=actor,profile='main',equipment='weapon',assembly=aid,
        inherent_component=actor+'_body',support=[],required_classes=['weapon_body'],parameters=[],
        tariff=.25 if powered else 0,
        draws=[dict(pool=actor+'_codex',color='red',share=1)] if powered else [],
        waste_pool=actor+'_hex' if powered else None,waste_color='neutral',hex_per_mp=1,
        accepted_colors=['red'],operating_requirements=O('and',O('eq',R('event.overcharge'),0),O('eq',R('event.fire_mode'),0)),
        accuracy_bonus=0,ap=R('profile.ap'),raw=R('profile.raw'),
        damage=O('max',0,O('sub',R('event.raw'),O('max',0,O('sub',R('target.armor'),R('event.ap'))))),
        after_hit=[],memory_component=None,memory_limit=0,replacement='oldest',
        unpowered_profile='body',insufficient='unpowered' if powered else 'reject')


def scene(level=5,family='vibro'):
    chars=[build('hero',level),build('target',level)]
    for f in chars:
        b=f['build'];b['allocated'].update(dex=level,end=max(0,level-2),skill=2)
        b['ranks']={'accuracy':1,'physical_damage':1,'hp':1}
        b['equipment']=[equipment('weapon','handling',8.25 if b['id']=='hero' else 4),equipment('armor','weight',8)]
        b['equipment'][1]['armor']=20 if b['id']=='hero' else 60
        profile=b['profiles'][0];profile.update(id='main',inherent_damage=50 if b['id']=='hero' else 35,
            attribute_damage=O('mul',.5,O('add',10,dict(op='marginal',value=R('attr.dex'),bands=[[50,1],[100,1.5],[None,2]]))),
            fixed_ap=28 if b['id']=='hero' else 10)
        b['profiles'].append(dict(deepcopy(profile),id='body'))
    entities=[dict(id=f['build']['id'],team=f['build']['id'],kind='biological',hero=True,
        controller=dict(mode='self',entity=f['build']['id']),pool_ids=['hero_codex','hero_hex'] if f['build']['id']=='hero' else []) for f in chars]
    components=[component('hero_body','weapon_body',6,dict(inherent_damage=50,reference_ap=28)),
        component('hero_drive','vibrodrive',.75,dict(memory_capacity=1)),
        component('hero_codex','codex',.5,dict(capacity=7.5,discharge=3,recharge=3.75),'Glassweave'),
        component('hero_hex','hex_cell',.5,dict(capacity=15,discharge=15,recharge=15),'Glassweave'),
        component('hero_filter','filter',.25,material='Nullporcelain'),
        component('hero_sensor','acoustic_sensor',.25),
        component('hero_armor','armor',8),component('target_body','weapon_body',4,dict(inherent_damage=35,reference_ap=10)),
        component('target_armor','armor',8)]
    assemblies=[assembly('hero_assembly','hero','handling',[c['id'] for c in components[:6]]),
        assembly('hero_armor_assembly','hero','weight',['hero_armor']),
        assembly('target_assembly','target','handling',['target_body']),
        assembly('target_armor_assembly','target','weight',['target_armor'])]
    # The body includes ordinary structure; this conditional hardware-support check
    # is not a guessed full mechanical-Strain or manufacturing certification.
    components[0]['ratings'].append(dict(name='internal_support_test',value=4))
    assemblies[0]['requirements']=[dict(name='declared_internal_hardware_support',provenance=dict(TEST),
        expression=O('ge',R('component.hero_body.rating.internal_support_test'),O('sub',R('assembly.finished_weight'),R('component.hero_body.finished_weight'))))]
    pools=[dict(id='hero_codex',owner='hero',kind='codex',unit='MP',capacity=7.5,discharge=3,recharge=3.75,
        colors=['red'],contents=[dict(color='red',amount=7.5)],provenance=dict(WORKING)),
        dict(id='hero_hex',owner='hero',kind='hex_cell',unit='Hex',capacity=15,discharge=15,recharge=15,
        colors=['neutral'],contents=[],provenance=dict(TEST))]
    w=weapon('hero','hero_assembly');w['required_classes']+=['vibrodrive','codex','hex_cell','filter','acoustic_sensor']
    w.update(parameters=[dict(name='ap_multiplier',value=2)],
        ap=O('if',R('memory.attuned'),O('floor',O('mul',R('profile.ap'),R('parameter.ap_multiplier'))),R('profile.ap')),
        after_hit=[dict(kind='remember',when=True,value=1)],memory_component='hero_drive',memory_limit=1)
    result=dict(config_version=1,mode='stationary',characters=chars,
        engineering=dict(config_version=1,mode='numerical',entities=entities,components=components,assemblies=assemblies,pools=pools,transactions=[]),
        loadouts=[dict(actor='hero' if a['owner']=='hero' else 'target',equipment='armor' if 'armor' in a['id'] else 'weapon',assemblies=[a['id']]) for a in assemblies],
        pool_components=[dict(pool='hero_codex',component='hero_codex'),dict(pool='hero_hex',component='hero_hex')],
        weapons=[w,weapon('target','target_assembly',False)],
        policy=dict(seconds_per_round=6,guard_overflow='carry_test',capacitor_expiry='reject_stale',
                    containment_overflow='reject_transaction_test',resource_clock='shared_round_test'))
    if family=='conventional':
        result['engineering']['components']=[c for c in components if c['id'] not in {'hero_drive','hero_codex','hero_hex','hero_filter','hero_sensor'}]
        assemblies[0]['component_ids']=['hero_body'];assemblies[0]['composite_component_ids']=['hero_body']
        result['engineering']['pools']=[];entities[0]['pool_ids']=[];result['pool_components']=[]
        chars[0]['build']['equipment'][0]['burden']=6
        result['weapons'][0]=weapon('hero','hero_assembly',False)
    elif family!='vibro':set_family(result,family)
    return result


def overcharge_factor():
    return dict(op='lookup',value=R('event.overcharge'),points=[[0,1],[1,1.25],[2,1.5],[3,2]],default=1)


def set_family(s,family):
    w=s['weapons'][0];drive=s['engineering']['components'][1]
    w.update(after_hit=[],memory_limit=0,memory_component=None,unpowered_profile=None,insufficient='reject',parameters=[])
    w['required_classes']=['weapon_body','codex','hex_cell','filter',family+'_emitter'];drive['classification']=family+'_emitter'
    drive['ratings'].append(dict(name='output_limit_test',value=200))
    output_check=O('le',O('mul',R('profile.inherent'),overcharge_factor()),R('component.hero_drive.rating.output_limit_test'))
    w['operating_requirements']=O('and',O('eq',R('event.fire_mode'),0),output_check)
    w['tariff']=dict(op='lookup',value=R('event.overcharge'),points=[[0,.25],[1,2],[2,4],[3,8]],default=.25)
    w['ap']=0
    w['raw']=O('add',O('mul',R('profile.inherent'),overcharge_factor()),R('profile.attribute'),R('profile.training'))
    if family=='laser':
        s['engineering']['components'][5]['classification']='focuser'
        w['required_classes'].append('focuser')
        w['damage']=O('max',0,O('sub',R('event.raw'),R('target.er')))
        w['after_hit']=[dict(kind='armor_loss',when=True,value=O('floor',O('mul',R('profile.ap'),.5)))]
    elif family=='plasma':
        s['engineering']['components'][5]['classification']='containment_field'
        w['required_classes'].append('containment_field')
        base=O('max',0,O('sub',R('event.raw'),O('mul',2,R('target.er'))))
        w['parameters']=[dict(name='hp_fraction',value=.1)]
        w['damage']=O('if',O('gt',base,0),O('add',base,O('mul',R('target.max_hp'),R('parameter.hp_fraction'))),0)
    elif family=='accelerator':
        s['engineering']['components'][5]['classification']='projectile_delivery'
        w['required_classes'].append('projectile_delivery')
        drive['classification']='field_modulator'
        w['required_classes']=['field_modulator' if c=='accelerator_emitter' else c for c in w['required_classes']]
        for cid,cl in [('hero_core','matter_core'),('hero_ignition','ignition_chamber')]:
            s['engineering']['components'].append(component(cid,cl,.25))
            s['engineering']['assemblies'][0]['component_ids'].append(cid)
            s['engineering']['assemblies'][0]['composite_component_ids'].append(cid)
            w['required_classes'].append(cl)
        s['characters'][0]['build']['equipment'][0]['burden']+=.5
        for profile in s['characters'][0]['build']['profiles']:profile['attribute_damage']=0
        factor=dict(op='lookup',value=R('event.fire_mode'),points=[[0,1],[1,3],[2,5]],default=1)
        w['tariff']=O('mul',factor,w['tariff'])
        w['accuracy_bonus']=O('if',O('eq',R('event.fire_mode'),1),2,0)
        w['raw']=O('add',O('mul',R('profile.inherent'),overcharge_factor(),O('if',O('eq',R('event.fire_mode'),2),1.25,1)),R('profile.training'))
        w['ap']=R('profile.ap')
        w['damage']=O('max',0,O('sub',R('event.raw'),O('max',0,O('sub',R('target.armor'),R('event.ap')))))
        w['operating_requirements']=O('and',O('or',O('eq',R('event.fire_mode'),0),O('eq',R('event.actions'),2)),output_check)
    else:raise ValueError('family: vibro/laser/plasma/accelerator')
    # A functioning emitter/modulator is the single rated inherent contribution.
    drive['ratings'].append(dict(name='inherent_damage',value=s['characters'][0]['build']['profiles'][0]['inherent_damage']))
    drive['ratings'].append(dict(name='reference_ap',value=s['characters'][0]['build']['profiles'][0]['fixed_ap']))
    w['inherent_component']=drive['id']


def attack(identifier='hit',round_number=1,**changes):
    e=dict(kind='attack',id=identifier,round=round_number,actor='hero',target='target',weapon='hero_weapon',
        actions=2,power='powered',overcharge=0,firing_mode='single',full_channel_limit=0,minimum_one_mp_eligible=False,roll=20,confirmation=1)
    e.update(changes);return e


def script():
    return dict(config_version=1,scene=scene(),events=[attack('first'),attack('attuned',2),attack('miss',3,roll=1),attack('still_attuned',4)])


def plan(trials=8):
    strategy={k:v for k,v in attack().items() if k in ('actor','weapon','actions','power','overcharge','firing_mode','full_channel_limit','minimum_one_mp_eligible')}
    return dict(config_version=1,base=dict(scene=scene(),combatants=['hero','target'],strategies=[strategy,dict(strategy,actor='target',weapon='target_weapon')]),
        cases=[dict(label='approved_ap2',changes=[]),dict(label='experimental_ap175',changes=[dict(op='set',path=['scene','weapons',0,'parameters',0,'value'],value=1.75)]),
               dict(label='experimental_ap15',changes=[dict(op='set',path=['scene','weapons',0,'parameters',0,'value'],value=1.5)])],
        trials=trials,seed=20261128,max_rounds=60,trace_trials=2,max_work=50000000)


def comparison_plan(trials=16):
    """QI prototype/coefficient screen, not the required complete L5–100 matrix."""
    p=plan(trials)
    p['cases'].append(dict(label='conventional_control',changes=[dict(op='set',path=['scene'],value=scene(family='conventional'))]))
    for name,damage_factor,weight in (('lightweight_vibro',.75,3),('reinforced_vibro',1.5,9)):
        s=scene();s['engineering']['components'][0]['finished_weight']=weight
        s['characters'][0]['build']['equipment'][0]['burden']=weight+2.25
        for profile in s['characters'][0]['build']['profiles']:
            profile['inherent_damage']=int(50*damage_factor);profile['fixed_ap']=int(28*damage_factor)
        for rating in s['engineering']['components'][0]['ratings']:
            if rating['name']=='inherent_damage':rating['value']=int(50*damage_factor)
            if rating['name']=='reference_ap':rating['value']=int(28*damage_factor)
        p['cases'].append(dict(label=name,changes=[dict(op='set',path=['scene'],value=s)]))
    return p
