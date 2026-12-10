"""Explicit source-qualified incidents, never claims of structural collapse legality."""
from copy import deepcopy
from .hp_defense_fixtures import scene as defense_scene,spatial
from .hp_environment_schema import POLICY

SOURCE=dict(status='experimental',source='M2k source-qualified incident, timing, cover and material-access control')

def scene(kind='collapse',clearing=True):
    defense=defense_scene(kind='weapon',orders=False)
    for st in spatial(defense)['encounter']['strategies']:
        actor=st['actor'];body=st['body'];st.clear();st.update(kind='hold',actor=actor,body=body)
    h=dict(id='ceiling',kind='collapse',round=1,cells=[[1,5,0]],raw_impact=0,hazard_dc=100,
        debris='room',density='medium',cover_cells=[],responses=[],provenance=deepcopy(SOURCE))
    if kind=='fall':h=dict(id='fall',kind='fall',round=1,body='pilot',distance_feet=510,deep_water=False,provenance=deepcopy(SOURCE))
    policy={k:v['enum'][0] for k,v in POLICY['properties'].items()}
    orders=[dict(round=r,actor='pilot',target='pilot',kind='struggle',actions=2,material_access_confirmed=True,provenance=deepcopy(SOURCE)) for r in (1,2)] if clearing and kind=='collapse' else []
    return dict(config_version=1,defense=defense,hazards=[h],clearing=orders,policy=policy)

def plan(trials=2,kind='collapse'):
    base=scene(kind)
    return dict(config_version=1,base=base,cases=[dict(label='incident',changes=[]),dict(label='control',changes=[dict(op='set',path=['hazards'],value=[])])],
        trials=trials,seed=20261207,max_rounds=2,trace_trials=1,max_work=50000000)

def resume_plan():
    p=plan(32);p['cases']=p['cases'][:1];p['max_rounds']=1;p['trace_trials']=0;return p
