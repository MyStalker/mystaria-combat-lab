"""Real, conditional attachment inventory; no free module Weight or fuel."""
from copy import deepcopy
from .hp_hostile_fixtures import scene as hostile_scene
from .hp_projector_schema import POLICY
from .hp_projector import RATINGS, CLASSES
from .hp_barrier import BR, COST
from .hp_barrier_fixtures import SOURCE
from .powered_fixtures import component, assembly

def scene(output='amplifier', shaper=False, orders=True, status=True, source='fire', delivery='hybrid', cover=True):
    inner = hostile_scene(orders=orders, status=status, source=source, delivery=delivery, cover=cover)
    k = inner['interception']['projection']['barrier']['launcher']['area']['spatial']['encounter']['scene']['shared']['body']['kernel']
    devices = []
    for kind in ([output] if output else []) + (['field_shaper'] if shaper else []):
        cid = 'ward_' + kind
        aid = cid + '_attachment'
        ratings = {'br': BR[1], 'mp': COST[1]} if kind == 'dual_field' else RATINGS[kind]
        c = component(cid, CLASSES[kind], 0.75 if kind == 'dual_field' else 0.25 if kind == 'economizer' else 0.5, ratings)
        k['engineering']['components'].append(c)
        a = assembly(aid, 'pilot', 'weight', [cid])
        a['modules'] = [dict(id=cid + '_module', component_ids=[cid], children=[])]
        k['engineering']['assemblies'].append(a)
        next((x for x in k['loadouts'] if x['equipment'] == 'barrier_equipment'))['assemblies'].append(aid)
        next((x for b in k['characters'] if b['build']['id'] == 'pilot' for x in b['build']['equipment'] if x['id'] == 'barrier_equipment'))['burden'] += c['finished_weight']
        devices.append(dict(kind=kind, component=cid, assembly=aid, qualification_confirmed=True, provenance=deepcopy(SOURCE)))
    return dict(config_version=1, hostile=inner, devices=devices, policy={k: v['enum'][0] for k, v in POLICY['properties'].items()})

def plan(trials=2, output='amplifier', status=True):
    return dict(config_version=1, base=scene(output=output, status=status), cases=[dict(label=output or 'baseline', changes=[]), dict(label='inactive', changes=[dict(op='set', path=['hostile', 'orders'], value=[])])], trials=trials, seed=20261206, max_rounds=2, trace_trials=1, max_work=50000000)

def resume_plan():
    p = plan(32)
    p['cases'] = p['cases'][:1]
    p['max_rounds'] = 1
    p['trace_trials'] = 0
    return p
