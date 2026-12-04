"""Real distinct inventories and explicit stationary research strategies."""
from copy import deepcopy
from .shared_burning_fixtures import scene


def clone_foe(data,identifier,team):
    shared=data['shared'];body=shared['body'];k=body['kernel'];eng=k['engineering']
    assemblies=[a for a in eng['assemblies'] if a['owner']=='foe'];component_ids={c for a in assemblies for c in a['component_ids']}
    pools=[p for p in eng['pools'] if p['owner']=='foe'];weapons=[w for w in k['weapons'] if w['owner']=='foe']
    spells=[s for s in body['spells'] if s['actor']=='foe'];sources=[s for s in shared['sources'] if s.get('actor')=='foe'];fires=[s for s in data['sources'] if s.get('actor')=='foe']
    ids={'foe'}|component_ids|{x['id'] for x in assemblies+pools+weapons+spells+sources+fires}
    mapping={old:identifier if old=='foe' else identifier+'_'+old for old in ids}
    def rename(value,key=''):
        if isinstance(value,str):return value if key in ('kind','status','classification','family') else mapping.get(value,value)
        if isinstance(value,list):return [rename(x,key) for x in value]
        if isinstance(value,dict):return {key:rename(v,key) for key,v in value.items()}
        return value
    character=next(c for c in k['characters'] if c['build']['id']=='foe');k['characters'].append(rename(deepcopy(character)))
    entity=rename(deepcopy(next(e for e in eng['entities'] if e['id']=='foe')));entity['team']=team;eng['entities'].append(entity)
    eng['components'] += [rename(deepcopy(c)) for c in list(eng['components']) if c['id'] in component_ids]
    eng['assemblies'] += [rename(deepcopy(a)) for a in assemblies];eng['pools'] += [rename(deepcopy(p)) for p in pools]
    k['weapons'] += [rename(deepcopy(w)) for w in weapons]
    k['loadouts'] += [rename(deepcopy(x)) for x in list(k['loadouts']) if x['actor']=='foe']
    k['pool_roles'] += [rename(deepcopy(x)) for x in list(k['pool_roles']) if x['pool'] in {p['id'] for p in pools}]
    body['spells'] += [rename(deepcopy(x)) for x in spells];shared['sources'] += [rename(deepcopy(x)) for x in sources]
    data['sources'] += [rename(deepcopy(x)) for x in fires]
    shared['requirements'] += [rename(deepcopy(x)) for x in list(shared['requirements']) if x['id'] in ids]
    data['requirements'] += [rename(deepcopy(x)) for x in list(data['requirements']) if x['id'] in ids]
    if 'foe' in shared['sonic_qualified']:shared['sonic_qualified'].append(identifier)
    if 'foe' in data['burning_qualified']:data['burning_qualified'].append(identifier)
    return mapping


def physical(actor,body,weapon,targets):
    return dict(kind='physical',actor=actor,body=body,weapon=weapon,targets=targets,actions=2,allow_friendly=False,target_state='capable',access_confirmed=True)


def scenario(waves=False,outnumbered=False):
    s=scene(mode='remote',power=80);clone_foe(s,'foe2','red')
    phases=[dict(label='wave_one',combatants=['pilot','mech','foe']) ,dict(label='wave_two',combatants=['pilot','mech','foe2'])] if waves else [dict(label='asymmetric',combatants=['pilot','mech','foe','foe2'])]
    strategies=[physical('pilot','mech','mounted',['foe','foe2']),physical('pilot','pilot','pilot_attack',['foe','foe2']),physical('foe','foe','foe_attack',['mech','pilot']),physical('foe2','foe2','foe2_foe_attack',['mech','pilot'])]
    if outnumbered:
        clone_foe(s,'foe3','red');phases[0]['combatants'].append('foe3')
        for st in strategies[:2]:st['targets'].append('foe3')
        strategies.append(physical('foe3','foe3','foe3_foe_attack',['mech','pilot']))
    return dict(config_version=1,scene=s,teams=['blue','red'],phases=phases,strategies=strategies,utilities=[],intermission_rounds=1 if waves else 0,
        policy=dict(initiative='one_actual_controller_initiative_test',initiative_ties='paired_team_then_entity_id_test',idle_autonomy_clock='operator_owned_body_clock_test',objectives='round_end_roster_defeat_test',preparation='paid_autonomy_next_round_test',
            targeting='ordered_confirmed_targets_no_reroll_test',carryover='same_state_no_free_recovery_test',intermission='utility_only_proper_rounds_test'))


def plan(trials=4,waves=False,outnumbered=False):
    return dict(config_version=1,base=scenario(waves,outnumbered),cases=[dict(label='conditional_teams',changes=[])],trials=trials,seed=20261203,max_rounds=8,trace_trials=1,max_work=50000000)
