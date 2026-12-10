"""One complete inventory for combined direct, hybrid and physical burst controls."""
from copy import deepcopy
from .hp_interception_fixtures import scene as direct_scene, area_scene_control, launcher_scene_control
from .hp_hardlight_fixtures import scene as light_scene, kernel as light_kernel
from .hp_defense_schema import POLICY
from .hp_projector import CLASSES,RATINGS,HANDHELD_WEIGHT
from .hp_barrier import BR,COST
from .powered_fixtures import component,assembly

SOURCE=dict(status='experimental',source='M2j combined-defense control; conditional geometry, hardware and ordering')

def spatial(d):return d['interception']['projection']['barrier']['launcher']['area']['spatial']
def kernel(d):return spatial(d)['encounter']['scene']['shared']['body']['kernel']

def scene(kind='burst',output=None,orders=True,variant='anti_armor',shaper=False):
    if kind=='launcher':inner=launcher_scene_control(orders=orders)
    elif kind=='burst':inner=area_scene_control(orders=orders,variant=variant)
    else:inner=direct_scene(source='freeze',orders=orders,cover=False)
    d=dict(config_version=1,interception=inner,hardlight={},enhancements=[],launcher_grips=[],policy={k:v['enum'][0] for k,v in POLICY['properties'].items()})
    p=inner['projection'];p['cover']['features']=[]
    p['barrier']['barriers'][0]['mode']='kinetic'
    if p['orders']:p['orders'][0]['actions'][0].update(target='pilot',mode='kinetic')
    a=p['barrier']['launcher']['area'];sp=spatial(d);k=kernel(d)
    positions=dict(pilot=[1,5,0],foe=[6,5,0],foe2=[2,6,0],mech=[1,1,0])
    for b in sp['bodies']:b['position']=positions[b['body']]
    if kind in ('burst','launcher'):
        a['grenades'][0].update(power=300,printed_accuracy=40)
        for o in a['orders']:o.update(center=[2,5,0],round=2)
        for o in p['barrier']['launcher']['orders']:
            o['round']=2
            for act in o['actions']:
                if act['kind']=='fire':act['center']=[2,5,0]
    else:
        if kind=='weapon':
            inner['packets']=[]
            st=next(st for st in sp['encounter']['strategies'] if st['body']=='foe')
            st.pop('source');st.pop('binding_part');st.update(kind='physical',weapon='foe_attack')
        else:
            for src in sp['encounter']['scene']['shared']['sources']:
                if src['id']=='freeze':src['damage_type']='physical' if kind=='hybrid' else 'energy'
        next(st for st in sp['encounter']['strategies'] if st['body']=='foe')['targets']=['pilot']
    if kind not in ('burst','launcher'):
        foe=next(c['build'] for c in k['characters'] if c['build']['id']=='foe')
        foe['profiles'][0]['inherent_damage']=300
        if kind!='weapon':next(p for p in foe['profiles'] if p['id']=='freeze_power')['inherent_damage']=300
        next(w for w in k['weapons'] if w['id']=='foe_attack')['inherent']=300
        next(r for c in k['engineering']['components'] if c['id']=='foe_weapon' for r in c['ratings'] if r['name']=='inherent')['value']=300
    for st in sp['encounter']['strategies']:
        if st['body']!='foe':
            actor=st['actor'];body=st['body'];st.clear();st.update(kind='hold',actor=actor,body=body)
    light=light_scene(orders=False);lk=light_kernel(light)
    part_ids={c['id'] for c in lk['engineering']['components'] if c['id'].startswith('hl_')}
    k['engineering']['components'] += [deepcopy(c) for c in lk['engineering']['components'] if c['id'] in part_ids]
    k['engineering']['assemblies'] += [deepcopy(a) for a in lk['engineering']['assemblies'] if a['id']=='hl_assembly']
    pools=[deepcopy(pool) for pool in lk['engineering']['pools'] if pool['id'] in ('hl_power','hl_waste')]
    k['engineering']['pools']+=pools;k['pool_roles'] += [dict(pool=pool['id'],role='hardware') for pool in pools]
    next(e for e in k['engineering']['entities'] if e['id']=='pilot')['pool_ids'] += [pool['id'] for pool in pools]
    b=next(c['build'] for c in k['characters'] if c['build']['id']=='pilot')
    lb=next(c['build'] for c in lk['characters'] if c['build']['id']=='pilot')
    b['equipment'] += [deepcopy(g) for g in lb['equipment'] if g['id']=='hl_equipment']
    b['profiles'] += [deepcopy(profile) for profile in lb['profiles'] if profile['id']=='hl_heavy']
    k['loadouts'] += [deepcopy(l) for l in lk['loadouts'] if l['equipment']=='hl_equipment']
    next(w for w in k['weapons'] if w['id']=='pilot_attack')['component']='hl_weapon'
    light.pop('spatial');light['orders']=[dict(body='pilot',round=1,controls=[dict(rig='loadout',selections=[dict(projector='hl_armor',form='medium'),dict(projector='hl_shield',form='medium')])])] if orders else []
    d['hardlight']=light
    devices=[]
    for name in (list(output) if isinstance(output,(list,tuple)) else [output] if output else [])+(['field_shaper'] if shaper else []):
        cid='ward_'+name;aid=cid+'_attachment'
        ratings={'br':BR[1],'mp':COST[1]} if name=='dual_field' else RATINGS[name]
        c=component(cid,CLASSES[name],.75 if name=='dual_field' else float(HANDHELD_WEIGHT[name]),ratings)
        k['engineering']['components'].append(c)
        attach=assembly(aid,'pilot','weight',[cid]);attach['modules']=[dict(id=cid+'_module',component_ids=[cid],children=[])]
        k['engineering']['assemblies'].append(attach)
        next(l for l in k['loadouts'] if l['equipment']=='barrier_equipment')['assemblies'].append(aid)
        next(g for g in b['equipment'] if g['id']=='barrier_equipment')['burden']+=c['finished_weight']
        devices.append(dict(kind=name,component=cid,assembly=aid,qualification_confirmed=True,provenance=deepcopy(SOURCE)))
    d['enhancements']=[dict(barrier='ward',devices=devices)]
    d['launcher_grips']=[dict(launcher=l['id'],hands=2,provenance=deepcopy(SOURCE)) for l in p['barrier']['launcher']['launchers']]
    return d

def plan(trials=2,kind='burst',output=None):
    base=scene(kind=kind,output=output)
    fields_off=dict(op='set',path=['interception','projection','orders'],value=[])
    light_off=dict(op='set',path=['hardlight','orders'],value=[])
    return dict(config_version=1,base=base,cases=[dict(label='combined',changes=[]),dict(label='field_only',changes=[light_off]),
        dict(label='hardlight_only',changes=[fields_off]),dict(label='inactive',changes=[fields_off,light_off])],
        trials=trials,seed=20261207,max_rounds=2,trace_trials=1,max_work=50000000)

def resume_plan():
    p=plan(32,kind='hybrid');p['cases']=p['cases'][:1];p['max_rounds']=1;p['trace_trials']=0;return p
