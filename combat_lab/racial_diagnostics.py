"""Thirteen-race attribute fixtures. Skill mappings and all conversions are provisional."""
from copy import deepcopy
from .training_rules import ATTRIBUTES
from .training_generation import build_spec
from .foundation_fixtures import declaration,spec

# Current authoritative Hero bases INCLUDING the historical increase. SPD is kept
# separately for audit and is NEVER read as Skill by the simulation.
# Sources: Codex 01 consolidated table; 02 latest Kobold/Drider/Kharak; 07 Centaur.
CURRENT = {
 'Moontouched':((11,17,12,15,20),{}),
 'Bloomkin':((12,18,11,20,16),dict(str=.75,dex=1.25)),
 'Thornguard':((18,14,20,13,15),dict(str=1.25)),
 'Tidekin':((15,19,16,15,18),dict(dex=1.25)),
 'Duskpaws':((13,20,14,17,17),dict(int=1.25)),
 'Naga':((17,16,18,17,16),dict(end=1.25)),
 'Vren':((18,18,18,15,19),dict(str=1.25)),
 'Corvyn':((13,16,13,18,17),dict(str=.75,int=1.25)),
 'Drider':((18,18,16,15,15),dict(str=1.1,dex=1.1,end=1.1,int=1.1)),
 'Untouched Serpentari':((17,16,17,19,16),dict(int=1.25)),
 'Kobold':((12,18,13,20,17),dict(str=.75,dex=1.25,int=1.25)),
 'Kharak':((22,15,20,17,14),dict(str=1.25,int=1.25)),
 'Centaur':((21,13,18,16,20),dict(str=1.25))}
SPD_MULTIPLIERS=dict(Moontouched=1.25,Vren=1.25,Drider=1.1,Centaur=1.25)


def profile(race,skill_base,skill_multiplier,historical_excludes_increase=False):
    values,multipliers=CURRENT[race]
    start=dict(zip(('str','dex','end','int'),values[:4]))
    if historical_excludes_increase:start={k:v-10 for k,v in start.items()}
    start['skill']=skill_base
    return dict(starting_base=start,multipliers={k:multipliers.get(k,1) if k!='skill' else skill_multiplier for k in ATTRIBUTES},
        racial_rebase=dict(kind='reverse_historical_hero_10',starting_base_includes_increase=not historical_excludes_increase,
            applicable_attributes=['str','dex','end','int'],source_status='historical_example' if historical_excludes_increase else 'current_authoritative',
            provisional_skill_label='EXPERIMENTAL Skill mapping; independent of SPD; conversion unresolved'))


def racial_batches(levels,skill_mappings,p=None):
    if set(skill_mappings)!=set(CURRENT):raise ValueError('Comprehensive racial diagnostics require all thirteen explicit Skill mappings')
    for level in levels:
        items=[]
        for race in CURRENT:
            b=build_spec('generalist');b.update(profile(race,**skill_mappings[race]))
            items.append(declaration(race+'-L'+str(level),level,left=b))
        yield spec(items,p)


def source_tables():
    return [dict(race=r,current_authoritative_including_increase=dict(zip(('str','dex','end','int','spd'),v)),
        physical_int_multipliers=m,spd_multiplier=SPD_MULTIPLIERS.get(r,1),
        experimental_rebased_base={k:n-10 for k,n in zip(('str','dex','end','int','spd'),v)},
        skill='UNRESOLVED: caller must explicitly supply provisional base and multiplier') for r,(v,m) in CURRENT.items()]
