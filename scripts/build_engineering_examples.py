"""Export numerical milestone schema/examples without touching historical files."""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from combat_lab.engineering_schema import schema


def examples():
    experimental = dict(status='experimental', source='numerical interface fixture; not a catalogue build')
    working = dict(status='working_candidate', source='Orbcraft November 26 QV fuel benchmark')
    pilot = dict(id='pilot', team='allies', kind='biological', hero=True,
                 controller=dict(mode='self', entity='pilot'), pool_ids=[])
    payload = dict(config_version=1, mode='numerical', entities=[pilot], components=[], assemblies=[], pools=[], transactions=[])
    from copy import deepcopy
    construction = deepcopy(payload)
    for cid, weight, quality in (('blade', 5, 1), ('controller', 1, 3)):
        construction['components'].append(dict(id=cid, material='Boughsteel', quality=quality,
            size='handheld', classification='diagnostic_component', finished_weight=weight,
            stock_consumed=weight * 3, abstract_cost=weight * 10, ratings=[], provenance=experimental))
    construction['assemblies'] = [dict(id='diagnostic_weapon', owner='pilot', governing='handling',
        component_ids=['blade', 'controller'], composite_component_ids=['blade', 'controller'],
        modules=[dict(id='drive', component_ids=['blade', 'controller'], children=['sensor']),
                 dict(id='sensor', component_ids=['controller'], children=[])],
        connections=[dict(source='drive', target='sensor', kind='data')], context=[dict(name='dex', value=6)],
        requirements=[dict(name='dex_handling', provenance=experimental,
            expression=dict(op='ge', args=[dict(ref='owner.dex'), dict(ref='assembly.finished_weight')]))])]
    day = deepcopy(payload); day['entities'][0]['pool_ids'] = ['codex']
    day['pools'] = [dict(id='codex', owner='pilot', kind='codex', unit='MP', capacity=90,
        discharge=36, recharge=45, colors=['red'], contents=[dict(color='red', amount=90)], provenance=working)]
    def spend(name, amount, step):
        return dict(id=name, actor='pilot', reason='illustrative fuel only', step=step,
                    operations=[dict(kind='consume', pool='codex', color='red', amount=amount, waste=[])])
    day['transactions'] = [spend('travel_interval' + str(i), 3, i) for i in range(16)]
    day['transactions'] += [spend('first_battle_round' + str(i), 9, 16 + i) for i in range(4)]
    for i, amount in enumerate((45, 21)):
        day['transactions'].append(dict(id='refuel' + str(i), actor='pilot', reason='real supplied fuel', step=20 + i,
            operations=[dict(kind='refuel', pool='codex', color='red', amount=amount, supply_label='carried_fuel')]))
    day['transactions'] += [spend('later_battle_round' + str(i), 9, 22 + i) for i in range(8)]
    return {'construction': construction, 'qv-fuel-day': day}


def exports():
    result = {'schemas/engineering-v1.schema.json': schema()}
    for i, (name, value) in enumerate(examples().items(), 1):
        result['examples/engineering-4.1-m1/' + name + '.json'] = dict(
            experiment_id=f'00000000-0000-4000-8100-{i:012d}', experiment_type='hp_d20_duel_v1', seed=0, trials=1,
            configuration=dict(schema_version=4, ruleset='research-1',
                request=dict(api_version=1, action='engineering.evaluate', payload=value)))
    return {name: json.dumps(value, indent=2) + '\n' for name, value in result.items()}


if __name__ == '__main__':
    for name, text in exports().items():
        path = ROOT / name; path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
