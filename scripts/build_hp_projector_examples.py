"""Exact enhanced-projector contracts and complete four-tool envelopes."""
from pathlib import Path
import json, sys
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from combat_lab.hp_projector_schema import schema
from combat_lab.hp_projector_fixtures import scene, plan

def dual_plan():
    p = plan(output='dual_field')
    p['base'] = scene(output='dual_field', source='freeze')
    e = p['base']['hostile']['interception']['projection']['barrier']['launcher']['area']['spatial']['encounter']
    next((s for s in e['scene']['shared']['sources'] if s['id'] == 'freeze'))['damage_type'] = 'physical'
    return p

def shaper_plan():
    p = plan(output=None)
    p['base'] = scene(output=None, shaper=True)
    p['base']['hostile']['orders'].append(dict(body='pilot', round=2, actions=[dict(kind='mode', barrier='ward', mode='kinetic', free=True)]))
    return p

def resistance_plan():
    p = plan(8, output='economizer')
    p['cases'] = p['cases'][:1]
    p['max_rounds'] = 1
    return p

def controls():
    return dict(amplifier=plan(), economizer=plan(output='economizer', status=False), dual_field=dual_plan(), field_shaper=shaper_plan(), resistance=resistance_plan())

def exports():

    def encode(v):
        return json.dumps(v, sort_keys=True, indent=2) + '\n'
    out = {'schemas/hp-projector-v1-' + s + '.schema.json': encode(schema(s)) for s in ('scene', 'plan', 'query')}
    rows = [('prepare', 'hp.projector.prepare', dict(plan=plan()))]
    for kind in ('amplifier', 'economizer', 'dual_field'):
        rows.append((kind + '_preview', 'hp.projector.query', dict(scene=scene(output=kind), query=dict(kind='field', barrier='ward'))))
    rows.append(('shaper_preview', 'hp.projector.query', dict(scene=scene(output=None, shaper=True), query=dict(kind='field', barrier='ward'))))
    for name, p in controls().items():
        rows.append((name + '_control', 'hp.projector.job.submit', dict(plan=p)))
    for i, (name, action, payload) in enumerate(rows):
        out['examples/hp-projector-4.2/' + name + '.json'] = encode(dict(experiment_id=f'b4000000-0000-4000-8000-{i + 1:012d}', experiment_type='hp_d20_duel_v1', seed=0, trials=1, configuration=dict(schema_version=4, ruleset='research-1', request=dict(api_version=1, action=action, payload=payload))))
    return out
if __name__ == '__main__':
    for name, text in exports().items():
        p = ROOT / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding='utf-8')
