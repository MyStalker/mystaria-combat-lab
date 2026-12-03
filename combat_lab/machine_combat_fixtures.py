"""Actual M2 budgets and sourced QV machinery; experimental weapon/stock weights."""
from copy import deepcopy
from .character_fixtures import build,equipment,SOURCE
from .character_rules import construct
from .machine_construction import example,part_profile
from .powered_fixtures import component,assembly
from .expressions import ref


def policy():
    return dict(operating_clock='prepaid_round_test',body_attack_clock='one_offensive_per_body_round_test',integration_output='final_attack_raw_test',prismind_policy='inherited_output_no_discount_test',dex_damage_ratio=.5,poise_strength_divisor=20,
        structure_rounding='floor_test',combined_checks='sustained_then_burst_stop_test',
        stability_clock='next_body_turn_test',stability_damage='structural_bypass_test',
        structure_zero='inoperable_even_if_linked_test',static_overload='reject_unresolved_operation',guard_break='target_hp_plus_shared_reserve_test',
        guard_rebase='exact_fraction_test',guard_overflow='carry_test',transition_actions=1,improved_cover=4,
        unpaid_evasion='zero_active_defense_test',hex_accounting='fractional_environment_only_test',channel_per_int=.1)


def part(identifier,family,**kw):
    p=dict(id=identifier,family=family,quality=5,material='Boughsteel',size='vehicle',design='standard',variant='general',
        task='general',weight=0,sustained=0,burst=0,mp=0,abstract_cost=0)
    if family=='hardware':p['design']='declared_experimental'
    p.update(kw);return p


def scene(mode='occupied',material='Boughsteel',mind=False,hardening=False):
    chars=[build('pilot',100),build('foe',100)]
    for c in chars:
        b=c['build'];b['allocated']['skill']=2
        b['ranks']=dict(accuracy=2,agility=1,physical_damage=2,armor=1,energy_resistance=1)
        b['equipment']=[equipment('weapon','handling',1)]
        p=b['profiles'][0];p.update(id='main',inherent_damage=50 if b['id']=='pilot' else 200,fixed_ap=28)
    natural=construct(chars[0])['attributes']['effective']['int']
    chars[0]['build']['allocated']['int']=int(100-natural)
    if hardening:
        b=chars[0]['build'];b['sp_purchases'].append(dict(id='hardening_craft',cost=1,category='craft',provenance=dict(SOURCE)))
        b['permissions'].append(dict(id='hardening',kind='spell',source='sp_purchase',source_id='hardening_craft',effects=['utility'],provenance=dict(SOURCE)))
    components=[];assemblies=[];loadouts=[];weapons=[]
    for c in chars:
        eid=c['build']['id'];p=c['build']['profiles'][0]
        components.append(component(eid+'_weapon','weapon_body',1,dict(inherent=p['inherent_damage'],ap=28,mp=0,required_str=0,required_dex=0)))
        assemblies.append(assembly(eid+'_gear',eid,'handling',[eid+'_weapon']))
        loadouts.append(dict(actor=eid,equipment='weapon',assemblies=[eid+'_gear']))
        weapons.append(dict(id=eid+'_attack',owner=eid,component=eid+'_weapon',profile='main',attribute_basis='str',damage_type='physical',
            inherent=p['inherent_damage'],ap=28,mp=0,required_str=0,required_dex=0))
    recipe=example();recipe['components']=[part('chassis','structure',material=material),part('frame','frame'),
        part('actuator','actuator'),part('articulation','articulation'),part('engine','propulsion',variant='rotary'),
        part('plating','plating',design='light'),part('mech_weapon','hardware',weight=10,mp=5),
        part('mech_codex','hardware',weight=3,material='Glassweave'),part('mech_hex','hardware',weight=2,material='Glassweave'),
        part('filter','hardware',weight=.5,material='Nullporcelain'),part('orb','hardware',weight=.5),
        part('sensor','hardware',weight=.25),part('transmitter','hardware',weight=.25)]
    if hardening:recipe['components'].append(part('anchor','hardware',weight=.25));recipe['hardening']=2
    recipe['control'].update(mode=mode,active_integration=mode in ('occupied','remote'),active_piloting=mode in ('occupied','remote'),independent_combat=mode in ('autonomous','prismind'))
    extra=dict(mech_weapon=dict(inherent=50,ap=28,mp=5,required_str=20,required_dex=20),
        mech_codex=dict(capacity=90,discharge=36,recharge=45),mech_hex=dict(capacity=180,discharge=180,recharge=180),
        sensor=dict(target_capable=1),orb=dict(bandwidth=16),anchor=dict(hp=10,magical_reinforcement=0,substrate_armor=0))
    for identifier in ('actuator','articulation','engine','mech_weapon'):extra.setdefault(identifier,{})['bandwidth_demand']=1
    classification=dict(mech_weapon='weapon_body',mech_codex='codex',mech_hex='hex_cell',filter='filter',
        orb='prismind_orb' if mind else 'orb',sensor='physical_sensor',transmitter='transmission',anchor='anchor_sigil')
    for p in recipe['components']:
        profile=part_profile(p);ratings={k:profile[k] for k in ('sustained','burst','mp')};ratings.update(extra.get(p['id'],{}))
        c=component(p['id'],classification.get(p['id'],p['family']),profile['weight'],ratings,p['material'])
        c.update(quality=p['quality'],size=p['size']);components.append(c)
    ids=[p['id'] for p in recipe['components']]
    assemblies.append(assembly('machine','mech','installed',ids))
    pools=[dict(id='mech_codex',owner='mech',kind='codex',unit='MP',capacity=90,discharge=36,recharge=45,colors=['red'],
        contents=[dict(color='red',amount=90)],provenance=dict(SOURCE)),
        dict(id='mech_hex',owner='mech',kind='hex_cell',unit='Hex',capacity=180,discharge=180,recharge=180,colors=['neutral'],contents=[],provenance=dict(SOURCE))]
    mp=construct(chars[0])['stats']['usable_personal_mp']
    pools.append(dict(id='personal',owner='pilot',kind='personal_mana',unit='MP',capacity=mp,discharge=mp,recharge=mp,
        colors=['red'],contents=[dict(color='red',amount=mp)],provenance=dict(SOURCE)))
    entities=[dict(id='pilot',team='blue',kind='biological',hero=True,controller=dict(mode='self',entity='pilot'),pool_ids=['personal','mech_codex','mech_hex']),
        dict(id='foe',team='red',kind='biological',hero=True,controller=dict(mode='self',entity='foe'),pool_ids=[]),
        dict(id='mech',team='blue',kind='mechanical',hero=False,controller=dict(mode=mode,entity='mech' if mode=='autonomous' else 'pilot'),pool_ids=['mech_codex','mech_hex'])]
    m=dict(id='mech',assembly='machine',recipe=recipe,operator='pilot',occupant='pilot' if mode=='occupied' else None,
        closed_cockpit=True,training_source='prismind' if mind else 'none' if mode=='autonomous' else 'operator',mind='educated' if mind else None,
        orb='orb',sensor='sensor',remote_component='transmitter',remote_distance=30,remote_path=True,
        draws=[dict(pool='mech_codex',color='red',share=1)],codexes=[dict(pool='mech_codex',component='mech_codex',design='standard',colored=False,base_weight=3,chamber=None)],
        waste=dict(pool='mech_hex',component='mech_hex',filter='filter'),hardening=dict(anchor='anchor',supporter='pilot',permission='hardening',pool='personal',color='red',upkeep=1) if hardening else None)
    weapons.append(dict(id='mounted',owner='mech',component='mech_weapon',profile=None,attribute_basis='str',damage_type='physical',
        inherent=50,ap=28,mp=5,required_str=20,required_dex=20))
    return dict(config_version=1,mode='stationary',characters=chars,
        engineering=dict(config_version=1,mode='numerical',entities=entities,components=components,assemblies=assemblies,pools=pools,transactions=[]),
        loadouts=loadouts,machines=[m],minds=[dict(id='educated',component='orb',teacher='pilot',uncaged=False,
            known_training=['accuracy','agility','physical_damage','armor','energy_resistance'])] if mind else [],weapons=weapons,
        pool_roles=[dict(pool=p['id'],role='personal' if p['kind']=='personal_mana' else 'hardware') for p in pools],policy=policy())


def turn(actor='pilot',rnd=1,end=False):return dict(kind='turn_end' if end else 'turn_start',id=f'{actor}_{rnd}_'+('end' if end else 'start'),round=rnd,actor=actor)


def operate(identifier='operate',rnd=1,actor='pilot',activate=False,**kw):
    e=dict(kind='activate' if activate else 'operate',id=identifier,round=rnd,actor=actor,machine='mech',burst=False,override=False,
        sustained_roll=20,burst_roll=20,stability_rolls=[20,20]);e.update(kw);return e


def attack(identifier='attack',rnd=1,actor='pilot',body='mech',target='foe',weapon='mounted',**kw):
    e=dict(kind='attack',id=identifier,round=rnd,actor=actor,body=body,target=target,weapon=weapon,actions=2,
        roll=20,confirmation=1,stability_rolls=[20,20],access_confirmed=True,anchor=None);e.update(kw);return e


def script():return dict(config_version=1,scene=scene(),events=[turn(),operate(),attack(),turn(end=True),
    turn('foe'),attack('incoming',actor='foe',body='foe',target='mech',weapon='foe_attack'),turn('foe',end=True)])


def full_output_scene(mode='occupied'):
    s=scene(mode,material='Adamantite')
    from .machine_construction import evaluate
    r=evaluate(s['machines'][0]['recipe'])
    # Declared carried cargo brings actual burden to the rated Rotary Torque.
    # This is a loaded engineering fixture, not a universal body-weight rule.
    s['machines'][0]['recipe']['cargo_weight']=192-r['weight']
    return s


def plan(trials=4):
    return dict(config_version=1,setup_policy='prepaid_round_and_uncontested_activation_test',base=dict(scene=scene(),combatants=['mech','foe'],strategies=[
        dict(actor='pilot',body='mech',weapon='mounted',actions=2,override=False),
        dict(actor='foe',body='foe',weapon='foe_attack',actions=2,override=False)]),cases=[dict(label='qv_conditional',changes=[])],
        trials=trials,seed=20261203,max_rounds=8,trace_trials=1,max_work=50000000)
