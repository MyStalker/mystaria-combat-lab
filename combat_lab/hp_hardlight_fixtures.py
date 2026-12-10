"""Complete conditional Hardlight loadout, ordinary numerical reference profiles."""
from copy import deepcopy
from .hp_spatial_fixtures import scene as spatial_scene
from .character_fixtures import equipment
from .powered_fixtures import component, assembly
from .hp_hardlight_schema import POLICY
from .hp_hardlight import RATES

SOURCE=dict(status='experimental',source='Hardlight direct-combat hardware/form/coverage control; not a complete recipe')

def kernel(s):
    return s['spatial']['encounter']['scene']['shared']['body']['kernel']

def scene(orders=True,quality=5,size='personal'):
    data=dict(config_version=1,spatial=spatial_scene(orders=False),rigs=[],orders=[],
        policy={k:v['enum'][0] for k,v in POLICY['properties'].items()})
    k=kernel(data);owner='pilot';q=quality;capacity=float(RATES[size][q]*30)
    parts=[component('hl_power','codex',.5,dict(capacity=capacity,discharge=18,recharge=22.5),'Glassweave'),
        component('hl_waste','hex_cell',.5,dict(capacity=90,discharge=90,recharge=90),'Glassweave'),
        component('hl_filter','filter',.25,{},'Nullporcelain'),component('hl_shaper','field_shaper',.5)]
    projectors=[]
    for category in ('armor','shield','weapon'):
        pid='hl_'+category
        parts.extend([component(pid,'hardlight_'+category+'_projector',.5),
            component(pid+'_mount','gadget_mount',.25,dict(capacity=1)),component(pid+'_focus','focuser',.25)])
        def form(name,kind,weight,**kw):
            return dict(dict(id=name,kind=kind,weight_class=weight,governing='weight',minimum=0,
                hands=0 if kind=='armor' else 1,armor=0,profile=None,reach_feet=0,provenance=deepcopy(SOURCE)),**kw)
        forms=([form('medium','armor','medium',armor=40),form('heavy','armor','heavy',armor=80)] if category=='armor'
            else [form('medium','shield','medium'),form('heavy','shield','heavy')] if category=='shield'
            else [form('sword','weapon','medium',profile='main',reach_feet=5),
                  form('greatsword','weapon','heavy',profile='hl_heavy',reach_feet=10,hands=2),form('shield','shield','medium')])
        if size=='handheld':forms=[f for f in forms if f['hands']<2]
        projectors.append(dict(id=pid,category=category,component=pid,mount=pid+'_mount',focuser=pid+'_focus',
            weapon='pilot_attack' if category=='weapon' else None,forms=forms,provenance=deepcopy(SOURCE)))
    for p in parts:p.update(quality=q,size=size)
    rig=assembly('hl_assembly',owner,'weight',[p['id'] for p in parts])
    rig['modules']=[dict(id=p['id']+'_module',component_ids=[p['id']],children=[]) for p in parts]
    for p in projectors:
        for start,end,kind in [(p['mount'],p['component'],'structure'),('hl_power',p['component'],'power'),
            (p['component'],p['focuser'],'data'),(p['component'],'hl_filter','fluid')]:
            rig['connections'].append(dict(source=start+'_module',target=end+'_module',kind=kind))
    rig['connections'].append(dict(source='hl_filter_module',target='hl_waste_module',kind='fluid'))
    # Replace the actual reference weapon's component binding with the actual
    # Hardlight emitter. Its conventional profile stays in the frozen body kernel.
    w=next(w for w in k['weapons'] if w['id']=='pilot_attack')
    source=next(c for c in k['engineering']['components'] if c['id']==w['component'])
    next(c for c in parts if c['id']=='hl_weapon')['ratings']=deepcopy(source['ratings'])
    w['component']='hl_weapon'
    k['engineering']['components']+=parts;k['engineering']['assemblies'].append(rig)
    b=next(c['build'] for c in k['characters'] if c['build']['id']==owner)
    b['equipment'].append(equipment('hl_equipment','weight',sum(p['finished_weight'] for p in parts)))
    heavy=deepcopy(next(p for p in b['profiles'] if p['id']=='main'))
    heavy.update(id='hl_heavy',inherent_damage=70,fixed_ap=40);b['profiles'].append(heavy)
    k['loadouts'].append(dict(actor=owner,equipment='hl_equipment',assemblies=['hl_assembly']))
    pools=[dict(id='hl_power',owner=owner,kind='codex',unit='MP',capacity=capacity,discharge=18,recharge=22.5,
        colors=['white'],contents=[dict(color='white',amount=capacity)],provenance=deepcopy(SOURCE)),
        dict(id='hl_waste',owner=owner,kind='hex_cell',unit='Hex',capacity=90,discharge=90,recharge=90,
            colors=['neutral'],contents=[],provenance=deepcopy(SOURCE))]
    k['engineering']['pools']+=pools;k['pool_roles'] += [dict(pool=p['id'],role='hardware') for p in pools]
    next(e for e in k['engineering']['entities'] if e['id']==owner)['pool_ids'] += [p['id'] for p in pools]
    data['rigs']=[dict(id='loadout',body=owner,assembly=rig['id'],equipment='hl_equipment',codex='hl_power',hex_cell='hl_waste',
        filter='hl_filter',shaper='hl_shaper',color='white',available_hands=2,fabrication_mount_allowance=3,form_factor='worn_suit',
        projection_range_feet=10,generalist_hp=600,armor_equipment=[g['id'] for g in b['equipment'] if g['armor']>0],
        projectors=projectors,qualification_confirmed=True,provenance=deepcopy(SOURCE))]
    if orders:data['orders']=[dict(body=owner,round=1,controls=[dict(rig='loadout',selections=[
        dict(projector='hl_armor',form='medium'),dict(projector='hl_shield',form='medium'),dict(projector='hl_weapon',form='sword')])])]
    # One-voxel controls: melee adjacency, real foe aimed at the equipped body.
    positions=dict(pilot=[4,5,0],mech=[1,1,0],foe=[5,5,0],foe2=[7,5,0])
    for body in data['spatial']['bodies']:body['position']=positions[body['body']]
    for st in data['spatial']['encounter']['strategies']:
        if st['body']=='mech':
            actor=st['actor'];st.clear();st.update(kind='hold',actor=actor,body='mech')
        elif st['body']=='pilot':st.update(kind='physical',weapon='pilot_attack',targets=['foe'],target_state='capable',actions=1,access_confirmed=True)
        elif st['body']=='foe':st['targets']=['pilot']
    return data

def plan(trials=2):
    return dict(config_version=1,base=scene(),cases=[dict(label='hardlight',changes=[]),
        dict(label='inactive',changes=[dict(op='set',path=['orders'],value=[])])],
        trials=trials,seed=20261207,max_rounds=2,trace_trials=1,max_work=50000000)

def resume_plan():
    p=plan(32);p['cases']=p['cases'][:1];p['max_rounds']=1;p['trace_trials']=0;return p
