"""Generate real M2 enhancement/equipment records from installed physical systems."""
from copy import deepcopy
from fractions import Fraction
from math import floor
from hashlib import sha256
from .engine import canonical
from .engineering import validate,construction,named
from .expressions import fail
from .character_rules import construct as character
from .character_schema import ATTRIBUTES
from .machine_construction import part_profile
from .machine_combat import bounded
from .implant_schema import CONSTRUCTION,RIG
from .spatial_schema import check

BONUS=(None,3,6,10,14,18,22)
SOURCE=dict(status='working_candidate',source='Orbcraft Nov26; declared anatomy/composite rounding tests')
UNSUPPORTED=[
    'Chronic interface Hex Rejection is unmodeled, not zero; no safe-duration, medical or implant-balance conclusion.',
    'Composite floor rounding, additive displacement/inoculation fractions and physical implant burden are explicit research inputs.',
    'Anatomy, paired-system eligibility, surgery, procurement, prices, organ recovery and learned Craft eligibility are not certified.',
    'Pain Editor, Auxiliary Heart, Synthetic Musculature and potion injectors reject until their missing qualification/cost/routing is supplied.'
]


def compile_rig(payload,rig,engineering,budget=None):
    check(rig,RIG,'$.rig');actor=payload['build']['id']
    if rig['actor']!=actor:fail('$.rig.actor','actual body identity')
    if any(e['kind']=='cybernetic' for e in payload['build']['enhancements']):fail('$.enhancements','generate every cybernetic enhancement from actual installed inventory')
    if sum(Fraction(str(rig['biology'][k])) for k in ('displacement_fraction','inoculation_fraction'))>=1:fail('$.biology','combined HP penalty strictly below 100%')
    entities,components,assemblies,pools=validate(engineering)
    if engineering['transactions']:fail('$.engineering.transactions','unspent initial inventory')
    if actor not in entities or entities[actor]['kind']=='mechanical':fail('$.rig.actor','real biological or hybrid body')
    if entities[actor]['hero']!=payload['build']['hero'] or entities[actor]['controller']!={'mode':'self','entity':actor}:fail('$.rig.actor','matching actual Hero identity and self-controlled biological body')
    physical=construction(engineering,entities,components,assemblies)
    if not physical['feasible']:fail('$.engineering','feasible actual component graph')
    if budget is not None:
        budget[0]-=physical['expression_steps']
        if budget[0]<0:fail('$.construction','shared expression budget')
    result=deepcopy(payload);b=result['build'];systems=named(rig['systems'],'$.systems');sites=set();used=set();receipts=[];links=[]
    for sid,s in systems.items():
        aid=s['assembly']
        if not s['installed'] or not s['qualification_confirmed']:fail('$.systems','confirmed installed anatomical/functional qualification; no automatic installation')
        if s['site'] in sites or aid in used:fail('$.systems','one declared installed system per physical assembly/site; paired parts stay in one system')
        sites.add(s['site']);used.add(aid)
        a=assemblies.get(aid)
        if a is None or a['owner']!=actor or a['governing']!='weight':fail('$.systems.assembly','actual owned implant inventory using explicit physical Weight burden test')
        if any(set(a['component_ids'])&set(assemblies[other]['component_ids']) for other in used if other!=aid):fail('$.systems','no physical component counted as two implants')
        qids=a['composite_component_ids']
        q=floor(sum(Fraction(components[c]['quality']) for c in qids)/len(qids))
        if q<1:fail('$.systems.quality','Junk implant passive ladder unresolved')
        if any(components[c]['quality']==6 for c in a['component_ids']) and min(s['mastercraft'].values())<5:fail('$.systems.mastercraft','matching Orbcraft V and Anvilcant V for actual VI parts')
        profile=s['profile'];attr=s['attribute'];expected=dict(wired_reflexes='dex',reinforced_skeleton='str',lightweight_skeleton='dex',cerebral_coprocessor='int',restorative=None)
        if profile in expected and attr!=expected[profile]:fail('$.systems.attribute','actual specialized profile attribute')
        if profile=='dermal_armor' and attr is None:fail('$.systems.attribute','explicit anatomically qualified dermal attribute choice; mapping is unresolved')
        identifier='implant_'+sid
        if identifier in {e['id'] for e in b['enhancements']}|{g['id'] for g in b['equipment']}:fail('$.systems.id','no generated enhancement/equipment collision')
        weight=sum(Fraction(str(components[c]['finished_weight'])) for c in a['component_ids'])
        gear=dict(id=identifier,governing='weight',burden=float(weight),armor=0,energy_resistance=0,
            accuracy_bonus=0,agility_bonus=0,defense_bonus=0,requirements=[],provenance=dict(SOURCE))
        special={};value=0 if attr is None else BONUS[q]
        if attr is not None:
            e=dict(id=identifier,kind='cybernetic',attributes={k:value if k==attr else 0 for k in ATTRIBUTES},
                qualification=dict.fromkeys((*ATTRIBUTES,'weight_capacity','handling'),0),initiative_bonus=0,reflex_bonus=0,provenance=dict(SOURCE))
            if profile=='reinforced_skeleton':e['qualification']['weight_capacity']=value
            if profile=='lightweight_skeleton':e['qualification']['handling']=value
            if profile=='wired_reflexes':e['initiative_bonus']=q;e['reflex_bonus']=0
            b['enhancements'].append(e)
        if profile=='cerebral_coprocessor':special['hacking_range']=(0,10,30,100,300,1000,3000)[q]
        if profile=='dermal_armor':
            p=s['plating']
            if p is None or p['family']!='plating' or p['id'] not in qids:fail('$.systems.plating','actual equivalent functional plating reference included in composite Quality')
            r=part_profile(p);c=components[p['id']]
            if c['quality']!=p['quality'] or c['material']!=p['material'] or c['size']!=p['size'] or Fraction(str(c['finished_weight']))!=Fraction(str(r['weight']))/4:fail('$.systems.plating','own material/Quality/size and quarter machine plating Weight')
            gear['armor']=r.get('armor',0)/4;gear['energy_resistance']=r.get('energy_resistance',0)/4
            special.update(armor=gear['armor'],energy_resistance=gear['energy_resistance'])
        elif s['plating'] is not None:fail('$.systems.plating','plating belongs only to dermal armor')
        b['equipment'].append(gear);links.append(dict(actor=actor,equipment=identifier,assemblies=[aid]))
        receipts.append(dict(id=sid,profile=profile,quality=q,quality_components=list(qids),attribute=attr,bonus=value,
            counts_as_enhancement=attr is not None,weight=float(weight),passive_mp=0,ordinary_soul_strain=0,
            special=special,chronic_rejection='unresolved_not_simulated' if attr is not None else 'interface_qualification_unresolved'))
    constructed=character(result,budget)
    return dict(character=result,constructed=constructed,loadouts=links,systems=receipts,biology=deepcopy(rig['biology']),unsupported=list(UNSUPPORTED),catalogue_legality_certified=False)


def biological_maximum(maximum,biology):
    fraction=sum(Fraction(str(biology[k])) for k in ('displacement_fraction','inoculation_fraction'))
    return max(1,floor(Fraction(maximum)*(1-fraction)))


def evaluate(payload):
    bounded(payload,CONSTRUCTION);budget=[2000000]
    result=compile_rig(payload['character'],payload['rig'],payload['engineering'],budget)
    stats=result['constructed']['stats'];before=stats['max_hp'];stats['max_hp']=biological_maximum(before,payload['rig']['biology'])
    stats['max_reserve']=stats['max_hp'] if result['constructed']['hero'] else 0
    result.update(engine='implants-1',hp_before_biological_penalties=before,biological_hp_policy='additive_hp_fraction_test')
    result.update(configuration=deepcopy(payload),configuration_sha256=sha256(canonical(payload).encode()).hexdigest())
    from .training_batch import source_provenance
    result['provenance']=source_provenance()
    if len(canonical(result).encode())>1048576:fail('$','implant construction report <=1 MiB')
    return result
