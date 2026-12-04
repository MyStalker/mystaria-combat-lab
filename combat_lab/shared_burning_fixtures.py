"""Conditional ordinary-fire fixtures; no recipe, material or balance certificate."""
from copy import deepcopy
from fractions import Fraction
from .shared_status_fixtures import scene as shared_scene,add_part,add_count,requirement,condition,counter,operate,attack
from .machine_combat_fixtures import turn as old_turn
from .powered_fixtures import component


def turn(actor='pilot',rnd=1,end=False,roll_bodies=()):
    e=old_turn(actor,rnd,end)
    if end:e['tick_stability']=[dict(body=b,rolls=[20,20]) for b in roll_bodies]
    return e


def scene(mode='occupied',power=200):
    shared=shared_scene(mode=mode,power=power);body=shared['body'];k=body['kernel']
    shared['sources']=[s for s in shared['sources'] if s['id']!='sonic']
    next(c for c in k['engineering']['components'] if c['id']=='mech_weapon')['classification']='flame_projector'
    foe=k['characters'][1]['build'];permission=deepcopy(next(p for p in foe['permissions'] if p['id']=='freeze_permission'))
    purchase=deepcopy(foe['sp_purchases'][0]);purchase['id']='ordinary_fire_test';foe['sp_purchases'].append(purchase)
    permission.update(id='fire_permission',source_id='ordinary_fire_test');foe['permissions'].append(permission)
    profile=deepcopy(next(p for p in foe['profiles'] if p['id']=='freeze_power'));profile.update(id='fire_power',permission_ids=['fire_permission']);foe['profiles'].append(profile)
    pool=next(p for p in k['engineering']['pools'] if p['id']=='foe_mana');total=sum(c['amount'] for c in pool['contents'])
    pool['colors']=sorted(set(pool['colors'])|{'red'});pool['contents']=[dict(color='blue',amount=total/2),dict(color='red',amount=total/2)]
    add_part(body,'pilot',component('water_applicator','water_applicator',.25,{}));add_count(body,'pilot','water_stock',3,dict(extinguishing_supply=1))
    for link in k['loadouts']:
        ids={cid for a in k['engineering']['assemblies'] if a['id'] in link['assemblies'] for cid in a['component_ids']}
        weight=sum(Fraction(str(c['finished_weight'])) for c in k['engineering']['components'] if c['id'] in ids)
        gear=next(g for c in k['characters'] if c['build']['id']==link['actor'] for g in c['build']['equipment'] if g['id']==link['equipment']);gear['burden']=float(weight)
    sources=[dict(kind='spell',id='fire',actor='foe',profile='fire_power',permission='fire_permission',pool='foe_mana',color='red',cost=1,
        fuel='personal_mp',charged_age_seconds=0,status='burning',delivery='pure',damage_type='energy',medium=None,qualification_confirmed=True,family='ordinary_fire_test'),
        dict(kind='mounted',id='flame',body='mech',weapon='mounted',status='burning',delivery='hybrid',power=power,qualification_confirmed=True,family='ordinary_fire_test')]
    counters=[dict(id=name,actor='pilot',permission='physical_means',component='water_applicator' if name=='douse' else 'rescue',
        stock='water_stock' if name=='douse' else None,cost=1 if name=='douse' else 0,effect='extinguish' if name=='douse' else 'reduce',status='burning',qualification_confirmed=True) for name in ('douse','fire_rescue')]
    req=[requirement('spell','fire',['arm'],speech=True)]+[requirement('counter',c['id'],['arm']) for c in counters]
    return dict(config_version=1,shared=shared,sources=sources,counters=counters,requirements=req,burning_qualified=['pilot','foe','mech'],
        policy=dict(upgrade_clock='preserve_test',same_turn_contact='next_proper_turn_test',occupied_ticks='independent_bodies_one_shared_reserve_test',
            tick_order='entity_id_order_test',end_phase='ticks_before_remote_expiry_test',water='qualified_water_clears_accumulation_test',
            tick_damage='final_ceil_maximum_ordinary_hp_third',attribution='receiver_packet_totals_only_test'))


def script():
    return dict(config_version=1,scene=scene(),events=[turn('foe'),condition(source='fire'),turn('foe',end=True),turn(),turn(end=True,roll_bodies=['mech'])])


def plan(trials=4):
    return dict(config_version=1,setup_policy='prepaid_round_and_uncontested_activation_test',outcome_policy='proper_end_ticks_then_terminal_incapacitation_test',
        base=dict(scene=scene(),combatants=['mech','foe'],strategies=[dict(actor='pilot',body='mech',source='flame',actions=2,binding_part=None),dict(actor='foe',body='foe',source='fire',actions=2,binding_part=None)]),
        cases=[dict(label='conditional_body_burning',changes=[])],trials=trials,seed=20261203,max_rounds=4,trace_trials=1,max_work=50000000)
