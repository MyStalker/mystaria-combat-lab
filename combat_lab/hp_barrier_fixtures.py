"""Conditional handheld self-projector receipts and direct-weapon controls."""
from copy import deepcopy
from .hp_area_fixtures import scene as area_scene
from .hp_spatial_fixtures import scene as spatial_scene
from .hp_barrier import BR,COST
from .character_fixtures import equipment
from .powered_fixtures import component,assembly

SOURCE=dict(status='experimental',source='Handheld self-projector fixture; recipes/Weight and timing conditional')


def scene(quality=1,mode='kinetic',orders=True):
    a=area_scene(orders=False);a['grenades']=[]
    l=dict(config_version=1,area=a,launchers=[],orders=[],policy=dict(supply='quantity_includes_held_and_ready_reservations_test',
        mechanism='manual_mechanical_fixture_no_native_fuel_test',hands='no_held_hand_grenade_during_launcher_use_test',timing='after_paid_movement_before_utilities_test'))
    k=a['spatial']['encounter']['scene']['shared']['body']['kernel'];owner='pilot'
    parts=[component('barrier_emitter','barrier_projector',.75,dict(br=BR[quality],mp=COST[quality])),
        component('barrier_mount','gadget_mount',.25,dict(capacity=1)),
        component('barrier_power','codex',.5,dict(capacity=7.5,discharge=3,recharge=7.5),'Glassweave'),
        component('barrier_waste','hex_cell',.5,dict(capacity=15,discharge=15,recharge=15),'Glassweave'),
        component('barrier_filter','filter',.25,{},'Nullporcelain')]
    for p in parts:p['quality']=quality
    ids=[p['id'] for p in parts];k['engineering']['components']+=parts
    rig=assembly('barrier_gear',owner,'weight',ids)
    rig['modules']=[dict(id=p['id']+'_module',component_ids=[p['id']],children=[]) for p in parts]
    rig['connections']=[dict(source='barrier_mount_module',target='barrier_emitter_module',kind='structure'),
        dict(source='barrier_power_module',target='barrier_emitter_module',kind='power'),
        dict(source='barrier_emitter_module',target='barrier_filter_module',kind='fluid'),dict(source='barrier_filter_module',target='barrier_waste_module',kind='fluid')]
    k['engineering']['assemblies'].append(rig)
    b=next(c for c in k['characters'] if c['build']['id']==owner)['build'];b['equipment'].append(equipment('barrier_equipment','weight',sum(p['finished_weight'] for p in parts)))
    k['loadouts'].append(dict(actor=owner,equipment='barrier_equipment',assemblies=['barrier_gear']))
    pools=[dict(id='barrier_power',owner=owner,kind='codex',unit='MP',capacity=7.5,discharge=3,recharge=7.5,colors=['white'],contents=[dict(color='white',amount=7.5)],provenance=deepcopy(SOURCE)),
        dict(id='barrier_waste',owner=owner,kind='hex_cell',unit='Hex',capacity=15,discharge=15,recharge=15,colors=['neutral'],contents=[],provenance=deepcopy(SOURCE))]
    k['engineering']['pools']+=pools;k['pool_roles']+=[dict(pool=p['id'],role='hardware') for p in pools]
    next(e for e in k['engineering']['entities'] if e['id']==owner)['pool_ids']+=[p['id'] for p in pools]
    foe=next(c for c in k['characters'] if c['build']['id']=='foe');foe['build']['profiles'][0]['inherent_damage']=80
    next(w for w in k['weapons'] if w['id']=='foe_attack')['inherent']=80
    next(r for c in k['engineering']['components'] if c['id']=='foe_weapon' for r in c['ratings'] if r['name']=='inherent')['value']=80
    attacker=deepcopy(next(s for s in spatial_scene(orders=False)['encounter']['strategies'] if s['body']=='foe'))
    attacker['targets']=['pilot'];a['spatial']['encounter']['strategies']=[attacker if s['body']=='foe' else s for s in a['spatial']['encounter']['strategies']]
    field=dict(id='ward',body=owner,component='barrier_emitter',mount='barrier_mount',assembly='barrier_gear',equipment='barrier_equipment',
        codex='barrier_power',hex_cell='barrier_waste',filter='barrier_filter',color='white',mode=mode,qualification_confirmed=True,provenance=deepcopy(SOURCE))
    return dict(config_version=1,launcher=l,barriers=[field],orders=[dict(body=owner,round=1,actions=[dict(kind='activate',barrier='ward',mode=mode)])] if orders else [],
        policy=dict(coverage='one_voxel_independent_self_body_test',scope='direct_weapon_hp_only_no_status_area_or_shields_test',
            upkeep='after_body_start_before_utilities_test',free_switch='once_before_paid_actions_test',supply='dedicated_barrier_codex_no_other_consumer_test',
            hex='existing_filter_fraction_environment_only_test',defeat='end_self_field_when_body_defeated_test'))


def plan(trials=2):
    return dict(config_version=1,base=scene(),cases=[dict(label='paid_kinetic',changes=[]),dict(label='inactive',changes=[dict(op='set',path=['orders'],value=[])])],
        trials=trials,seed=20261205,max_rounds=2,trace_trials=1,max_work=50000000)


def resume_plan():
    p=plan(32);p['cases']=p['cases'][:1];p['max_rounds']=1;p['trace_trials']=0;return p
