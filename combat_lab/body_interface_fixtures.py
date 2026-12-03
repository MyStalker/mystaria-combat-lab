"""Small explicit research builds; no medical calibration or balance verdict."""
from copy import deepcopy
from .machine_combat_fixtures import scene as machine_scene,plan as machine_plan,turn,operate,attack
from .powered_fixtures import component,assembly
from .character_fixtures import SOURCE
from .character_rules import construct


def biology():return dict(displacement_fraction=0,inoculation_fraction=0,rejection='unresolved_not_simulated',provenance=dict(SOURCE))


def scene(profile='cerebral_coprocessor',quality=3,mode='occupied',power=250):
    kernel=machine_scene(mode);eng=kernel['engineering'];actor='pilot';cid='neural'
    parts=[component(cid,'neural_interface',1,dict(mp=2,integration_requirement=100,bandwidth_demand=2)),
        component('implant_power','codex',1,dict(capacity=30,discharge=10,recharge=10)),
        component('implant_waste','hex_cell',1,dict(capacity=60,discharge=60,recharge=60)),component('implant_filter','filter',.25,{})]
    for c in parts:c['quality']=quality
    eng['components']+=parts;a=assembly('implant_assembly',actor,'weight',[p['id'] for p in parts]);a['composite_component_ids']=[cid];eng['assemblies'].append(a)
    native=[dict(id='implant_power',owner=actor,kind='codex',unit='MP',capacity=30,discharge=10,recharge=10,colors=['red'],contents=[dict(color='red',amount=30)],provenance=dict(SOURCE)),
        dict(id='implant_waste',owner=actor,kind='hex_cell',unit='Hex',capacity=60,discharge=60,recharge=60,colors=['neutral'],contents=[],provenance=dict(SOURCE))]
    eng['pools']+=native;kernel['pool_roles']+=[dict(pool=p['id'],role='hardware') for p in native];eng['entities'][0]['pool_ids'] += [p['id'] for p in native]
    attribute=dict(cerebral_coprocessor='int',wired_reflexes='dex',reinforced_skeleton='str',lightweight_skeleton='dex',restorative=None)[profile]
    rig=dict(actor=actor,systems=[dict(id='neural_system',assembly='implant_assembly',site='declared_interface_site',installed=True,qualification_confirmed=True,
        profile=profile,attribute=attribute,mastercraft=dict(orbcraft=5,anvilcant=5),plating=None)],quality_rounding='floor_composite_test',biology=biology())
    functions=[]
    if profile in ('cerebral_coprocessor','wired_reflexes') and (profile!='wired_reflexes' or quality>=3):
        functions=[dict(id='active_interface',actor=actor,system='neural_system',component=cid,kind='hacking' if profile=='cerebral_coprocessor' else 'perception',
            mp=2,requirement=100,bandwidth=2,draws=[dict(pool='implant_power',color='red',share=1)],waste=dict(pool='implant_waste',filter='implant_filter'),qualification_confirmed=True)]
    foe=kernel['characters'][1];b=foe['build'];b['sp_purchases'].append(dict(id='sleep_craft',cost=1,category='craft',provenance=dict(SOURCE)))
    b['permissions'].append(dict(id='sleep_spell',kind='spell',source='sp_purchase',source_id='sleep_craft',effects=['damage'],provenance=dict(SOURCE)))
    b['profiles'].append(dict(id='sleep_power',kind='magical',accuracy_basis='magical_accuracy',accuracy_bonus=0,inherent_damage=power,attribute_damage=0,fixed_ap=0,permission_ids=['sleep_spell'],provenance=dict(SOURCE)))
    mp=construct(foe)['stats']['usable_personal_mp'];p=dict(id='foe_mana',owner='foe',kind='personal_mana',unit='MP',capacity=mp,discharge=mp,recharge=mp,colors=['blue'],contents=[dict(color='blue',amount=mp)],provenance=dict(SOURCE))
    eng['pools'].append(p);eng['entities'][1]['pool_ids'].append(p['id']);kernel['pool_roles'].append(dict(pool=p['id'],role='personal'))
    return dict(config_version=1,kernel=kernel,rigs=[rig],functions=functions,
        spells=[dict(id='sleep_source',actor='foe',profile='sleep_power',permission='sleep_spell',pool='foe_mana',color='blue',mp=1,status='sleep',delivery='pure',qualification_confirmed=True)],
        policy=dict(shared_sleep='copy_shell_application_no_exit_cleanse_test',sleep_clock='ten_round_minute_test',wake='clear_linked_buildup_test',simultaneous='pre_damage_threshold_test',displacement='additive_hp_fraction_test',controller_penalty='worst_applicable_sleep_check_once_test',active_function_clock='one_action_paid_round_test'))


def use(identifier='use',rnd=1):return dict(kind='implant_use',id=identifier,round=rnd,actor='pilot',function='active_interface',access_confirmed=True)


def cast(identifier='cast',rnd=1,target='mech',**kw):
    e=dict(kind='status_cast',id=identifier,round=rnd,actor='foe',source='sleep_source',target=target,actions=2,roll=20,confirmation=1,access_confirmed=True,stability_rolls=[20,20]);e.update(kw);return e


def construction_request(profile='cerebral_coprocessor',quality=3):
    s=scene(profile,quality);return dict(config_version=1,character=s['kernel']['characters'][0],engineering=s['kernel']['engineering'],rig=s['rigs'][0])


def script():return dict(config_version=1,scene=scene(),events=[turn(),use(),operate(),turn(end=True),turn('foe'),cast(),turn('foe',end=True)])


def plan(trials=4):
    p=machine_plan(trials);p['base']['scene']=scene();p['cases'][0]['label']='conditional_implant_qiii';p['max_rounds']=4;return p
