"""Explicit stationary research controls, not full Craft/geometry qualification."""
from copy import deepcopy
from .body_interface_fixtures import scene as body_scene
from .machine_combat_fixtures import turn,operate,attack
from .powered_fixtures import component
from .character_fixtures import SOURCE


def add_part(body,owner,c):
    k=body['kernel'];k['engineering']['components'].append(c)
    a=next(a for a in k['engineering']['assemblies'] if a['id']==owner+'_gear');a['component_ids'].append(c['id'])
    b=next(c['build'] for c in k['characters'] if c['build']['id']==owner)
    next(g for g in b['equipment'] if g['id']=='weapon')['burden']+=c['finished_weight']


def add_count(body,owner,pid,amount,ratings=None):
    rates=dict(capacity=amount,discharge=amount,recharge=amount);rates.update(ratings or {})
    add_part(body,owner,component(pid,'consumable',.1,rates))
    body['kernel']['engineering']['pools'].append(dict(id=pid,owner=owner,kind='consumable',unit='count',capacity=amount,discharge=amount,recharge=amount,colors=['neutral'],contents=[dict(color='neutral',amount=amount)],provenance=dict(SOURCE)))
    next(e for e in body['kernel']['engineering']['entities'] if e['id']==owner)['pool_ids'].append(pid)
    body['kernel']['pool_roles'].append(dict(pool=pid,role='hardware'))


def requirement(kind,identifier,parts=None,**kw):
    r=dict(kind=kind,id=identifier,body_parts=parts or [],operator_parts=[],speech=False,sight=False,qualification_confirmed=True);r.update(kw);return r


def scene(mode='occupied',power=250):
    b=body_scene(mode=mode);k=b['kernel'];foe=k['characters'][1]['build']
    for status in ('freeze','binding'):
        foe['permissions'].append(dict(id=status+'_permission',kind='spell',source='sp_purchase',source_id='sleep_craft',effects=['damage'],provenance=dict(SOURCE)))
        foe['profiles'].append(dict(id=status+'_power',kind='magical',accuracy_basis='physical_accuracy',accuracy_bonus=0,inherent_damage=power,attribute_damage=0,fixed_ap=0,permission_ids=[status+'_permission'],provenance=dict(SOURCE)))
    add_part(b,'foe',component('draped','jester_draped',.25,{}))
    add_count(b,'foe','frayed',8,dict(frayed_stitches=1))
    add_part(b,'pilot',component('rescue','rescue_tool',.25,{}));add_part(b,'pilot',component('hearing_cure','hearing_restoration',.25,{}));add_count(b,'pilot','cure_stock',2)
    pilot=k['characters'][0]['build'];pilot['permissions'].append(dict(id='hearing_permission',kind='tool',source='equipment',source_id='weapon',effects=['utility'],provenance=dict(SOURCE)))
    c=next(c for c in k['engineering']['components'] if c['id']=='mech_weapon');c['classification']='sonic_projector';c['ratings'] += [dict(name='status_power',value=power),dict(name='output_limit_test',value=power)]
    sources=[dict(kind='spell',id='freeze',actor='foe',profile='freeze_power',permission='freeze_permission',pool='foe_mana',color='blue',cost=1,fuel='personal_mp',charged_age_seconds=0,status='freeze',delivery='pure',damage_type='energy',medium=None,qualification_confirmed=True),
        dict(kind='spell',id='binding',actor='foe',profile='binding_power',permission='binding_permission',pool='frayed',color='neutral',cost=1,fuel='frayed_stitches',charged_age_seconds=0,status='binding',delivery='pure',damage_type='physical',medium='draped',qualification_confirmed=True),
        dict(kind='mounted',id='sonic',body='mech',weapon='mounted',status='sonic',delivery='hybrid',power=power,qualification_confirmed=True)]
    counters=[dict(id=name,actor='pilot',permission='physical_means' if name!='hearing' else 'hearing_permission',component=None if name=='escape' else 'hearing_cure' if name=='hearing' else 'rescue',stock='cure_stock' if name=='hearing' else None,cost=1 if name=='hearing' else 0,
        effect='escape' if name=='escape' else 'hearing' if name=='hearing' else 'reduce',status='binding' if name in ('escape','cut') else 'sonic' if name=='hearing' else 'freeze',qualification_confirmed=True) for name in ('ice','cut','escape','hearing')]
    requirements=[requirement('weapon',w['id'],['arm']) for w in k['weapons']]
    requirements += [requirement('control',m['id']) for m in k['machines']]+[requirement('recharge',m['id'],['arm']) for m in k['machines']]
    requirements += [requirement('wake',e['id'],['arm']) for e in k['engineering']['entities']]
    requirements += [requirement('function',f['id']) for f in b['functions']]+[requirement('spell',s['id'],['arm'],speech=True) for s in b['spells']]
    requirements += [requirement('spell',s['id'],['arm'],speech=True) for s in sources if s['kind']=='spell']
    requirements += [requirement('counter',c['id'],[] if c['id']=='escape' else ['arm']) for c in counters]
    return dict(config_version=1,body=b,sources=sources,counters=counters,requirements=requirements,sonic_qualified=['pilot','foe','mech'],
        policy=dict(sharing='occupied_copy_no_exit_cleanse_test',binding_sources='one_actual_source_until_cleared_test',shared_counter='same_packet_current_occupancy_test',controller_checks='worst_blind_once_body_pressure_test',
            blind_location='confirmed_stationary_location_test',initiative_pressure='retain_base_initiative_test',counter_action='one_action_paid_attempt_test',
            hearing_restore='clear_sonic_and_stun_test',frayed_clock='round_start_six_seconds_test',emergency_status_break='unsupported_no_automatic_break',unoccupied_sonic='reject_unresolved_susceptibility'))


def condition(identifier='condition',source='freeze',actor='foe',target='mech',rnd=1,**kw):
    e=dict(kind='condition_attack',id=identifier,round=rnd,actor=actor,source=source,target=target,actions=2,roll=20,confirmation=1,access_confirmed=True,binding_part='arm' if source=='binding' else None,stability_rolls=[20,20]);e.update(kw);return e


def counter(identifier='counter',name='ice',target='mech',rnd=1,**kw):
    e=dict(kind='condition_counter',id=identifier,round=rnd,actor='pilot',counter=name,target=target,access_confirmed=True,success_confirmed=True);e.update(kw);return e


def script():return dict(config_version=1,scene=scene(),events=[turn('foe'),condition(),turn('foe',end=True),turn(),counter(),operate(),turn(end=True)])


def plan(trials=4):
    return dict(config_version=1,setup_policy='prepaid_round_and_uncontested_activation_test',outcome_policy='persistent_incapacitation_terminal_test',
        base=dict(scene=scene(),combatants=['mech','foe'],strategies=[dict(actor='pilot',body='mech',source='sonic',actions=2,binding_part=None),dict(actor='foe',body='foe',source='freeze',actions=2,binding_part=None)]),
        cases=[dict(label='conditional_shared_status',changes=[])],trials=trials,seed=20261203,max_rounds=4,trace_trials=1,max_work=50000000)
