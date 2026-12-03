"""Bounded actual M2 builds; hardware/stock qualifications remain test controls."""
from copy import deepcopy
from .powered_fixtures import scene as powered_scene, attack as powered_attack, component, assembly
from .expressions import op, ref
from .technology_combat import Session


def policy():
    return dict(hybrid_threshold='pre_hit_test',active_expiry='retain_active_buildup_test',
        burning_upgrade='retain_test',turn_clock='scheduled_turns_including_stun_test',
        field_critical='ordinary_test',field_contest='roll_plus_power_test',field_suppression='until_next_round_test',
        channel_per_int=.1,trapped='reject_attack_test',ammo_waste='one_hex_per_mp_test')


def scene(level=5, mode='sonic_pure'):
    kernel=powered_scene(level,'laser' if mode!='direct' else 'accelerator')
    if level==1:
        for c in kernel['characters']:
            c['build']['ranks']={}
            c['build']['allocated']['skill']=0
    w=kernel['weapons'][0];drive=kernel['engineering']['components'][1]
    w['after_hit']=[]
    power=(25,50,100,150,200,250,292)[drive['quality']]
    if mode!='direct':
        family='sonic_projector' if mode.startswith('sonic') else 'disruptor_emitter'
        old=drive['classification'];drive['classification']=family
        w['required_classes']=[family if c==old else c for c in w['required_classes']]
        drive['ratings'].append(dict(name='status_power',value=power))
        w['damage']=op('max',0,op('sub',ref('event.raw'),op('max',0,op('sub',ref('target.armor'),ref('event.ap')))))
        if mode.startswith('disruptor'):
            w['tariff']=dict(op='lookup',value=ref('event.overcharge'),points=[[0,.5],[1,2],[2,4],[3,8]],default=.5)
    out=dict(config_version=1,kernel=kernel,technology=[
        dict(weapon='hero_weapon',mode=mode,power_component=drive['id'],power=power if mode!='direct' else 0,
             native_enhancement=mode!='direct',required_parts=['arm']),
        dict(weapon='target_weapon',mode='direct',power_component='target_body',power=0,native_enhancement=False,required_parts=['arm'])],
        pool_roles=[dict(pool=p['id'],role='hardware') for p in kernel['engineering']['pools']],
        fields=[],utilities=[],policy=policy())
    return out


def install_component(s,c,owner='hero',equipment='weapon'):
    k=s['kernel'];k['engineering']['components'].append(c)
    link=next(x for x in k['loadouts'] if x['actor']==owner and x['equipment']==equipment)
    a=next(x for x in k['engineering']['assemblies'] if x['id']==link['assemblies'][0])
    a['component_ids'].append(c['id']);a['composite_component_ids'].append(c['id'])
    gear=next(x for x in next(x for x in k['characters'] if x['build']['id']==owner)['build']['equipment'] if x['id']==equipment)
    gear['burden']+=c['finished_weight']


def stock(s):
    k=s['kernel'];c=component('cartridges','consumable',.25,dict(capacity=12,discharge=12,recharge=12,payload_power=50))
    install_component(s,c)
    p=dict(id='cartridges',owner='hero',kind='consumable',unit='count',capacity=12,discharge=12,recharge=12,
           colors=['neutral'],contents=[dict(color='neutral',amount=12)],provenance=deepcopy(c['provenance']))
    k['engineering']['pools'].append(p);k['engineering']['entities'][0]['pool_ids'].append('cartridges')
    k['pool_components'].append(dict(pool='cartridges',component='cartridges'))
    s['pool_roles'].append(dict(pool='cartridges',role='hardware'))
    # Explicit test reservoirs fit the actual rated hardware and real burden.
    for pid,value in (('hero_codex',40),('hero_hex',80)):
        p=next(p for p in k['engineering']['pools'] if p['id']==pid)
        p.update(capacity=value,discharge=value,recharge=value)
        if p['unit']=='MP':p['contents'][0]['amount']=value
        c=next(c for c in k['engineering']['components'] if c['id']==pid)
        for r in c['ratings']:
            if r['name'] in ('capacity','discharge','recharge'):r['value']=value


def add_field(s):
    c=component('barrier','magical_barrier',.25,dict(hp=80,integrity=60,reinforcement=5))
    install_component(s,c,'target')
    s['fields'].append(dict(id='barrier',owner='target',component='barrier',kind='magical_barrier',hp=80,integrity=60,reinforcement=5))


def personal(s, amount=4):
    k=s['kernel']
    p=dict(id='personal',owner='hero',kind='personal_mana',unit='MP',capacity=amount,discharge=amount,recharge=amount,
        colors=['red'],contents=[dict(color='red',amount=amount)],provenance=deepcopy(k['engineering']['pools'][0]['provenance']))
    k['engineering']['pools'].append(p);k['engineering']['entities'][0]['pool_ids'].append('personal')
    s['pool_roles'].append(dict(pool='personal',role='personal'))


def utility(s,effect='reduce',status='binding',owner='hero'):
    k=s['kernel'];classification=dict(reduce='rescue_tool',extinguish='water_supply',restore_hearing='hearing_restoration')[effect]
    c=component('rescue',classification,.25)
    install_component(s,c,owner)
    c=component('supplies','consumable',.25,dict(capacity=4,discharge=4,recharge=4))
    install_component(s,c,owner)
    p=dict(id='supplies',owner=owner,kind='consumable',unit='count',capacity=4,discharge=4,recharge=4,
        colors=['neutral'],contents=[dict(color='neutral',amount=4)],provenance=deepcopy(c['provenance']))
    k['engineering']['pools'].append(p);next(e for e in k['engineering']['entities'] if e['id']==owner)['pool_ids'].append('supplies')
    k['pool_components'].append(dict(pool='supplies',component='supplies'))
    s['pool_roles'].append(dict(pool='supplies',role='hardware'))
    build=next(c['build'] for c in k['characters'] if c['build']['id']==owner)
    build['permissions'].append(dict(id='rescue',kind='tool',source='equipment',source_id='weapon',effects=['utility'],provenance=deepcopy(c['provenance'])))
    s['utilities'].append(dict(id='rescue',actor=owner,permission='rescue',component='rescue',effect=effect,status=status,
        pool='supplies',color='neutral',cost=1))


def turn(actor='hero',round_number=1,end=False):
    return dict(kind='turn_end' if end else 'turn_start',id=f'{actor}_{round_number}_'+('end' if end else 'start'),round=round_number,actor=actor)


def attack(s, identifier='hit', round_number=1, **changes):
    e=powered_attack(identifier,round_number,**changes)
    e['full_channel_limit']=Session(s).channel(e['actor'])
    return e


def script(mode='sonic_pure'):
    s=scene(mode=mode)
    if mode.startswith('disruptor'):add_field(s)
    kwargs=dict(field='barrier') if mode.startswith('disruptor') else {}
    return dict(config_version=1,scene=s,events=[turn(),attack(s,**kwargs),turn(end=True),turn('target'),turn('target',end=True)])


def payload_script():
    s=scene(mode='direct');stock(s)
    ammo=dict(kind='inferno',investment=2,funding='hero_codex',color='red',stock='cartridges')
    return dict(config_version=1,scene=s,events=[turn(),attack(s,roll=1,ammunition=ammo),turn(end=True)])


def plan(trials=4):
    s=scene();hero=attack(s)
    target=attack(s,actor='target',weapon='target_weapon',power='unpowered')
    strategies=[]
    for e in (hero,target):
        strategies.append({k:v for k,v in e.items() if k not in ('id','round','target','kind','roll','confirmation')})
    return dict(config_version=1,base=dict(scene=s,combatants=['hero','target'],strategies=strategies),
        cases=[dict(label='sonic_qi_conditional',changes=[])],trials=trials,seed=20261203,
        max_rounds=12,trace_trials=1,max_work=50000000)
