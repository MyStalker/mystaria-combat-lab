"""Source-qualified machine receipts. No implicit material/recipe conversion.

Numbers in the owning Orbcraft catalogue are working references, not a claim of
tested balance or complete manufacture legality. Unknown profiles reject.
"""
from copy import deepcopy
from math import floor, ceil
from fractions import Fraction
from hashlib import sha256

from .engine import canonical
from .expressions import fail
from .research_schema import obj, arr, enum, NAME, BOOL
from .spatial_schema import check

ENGINE = 'machines-1'
SOURCE = '40_Kobold_Technology_and_Orbcraft.md: November 26–27 approved working catalogues'
QUALITY = (.5, 1, 1.5, 2, 2.5, 3, 3.5)
SIZES = ('miniature', 'handheld', 'personal', 'vehicle', 'industrial')
STRUCTURE = dict(zip(SIZES, ((.1,1), (1,4), (4,16), (16,64), (64,256))))
FRAME_HP = (None,150,200,255,315,370,425)
HP_SIZE = dict(zip(SIZES, (.05,1/6,.5,1,4)))
MATERIAL = {'Boughsteel':(1,1,1,1), 'Springsteel':(1,2,.8,.8),
            'Adamantite':(2,2,2.5,2), 'Reprise Bronze':(.75,.75,1,.75)}
ACTUATOR = ((6,1.5,1.5,.5),(12,3,3,1),(30,5,5,1.5),(50,7,7,2),
            (70,9,9,3),(90,12,12,4),(110,15,15,5))
ARTICULATION = ((6,1,1,.5),(12,2,2,1),(25,3,3,1),(45,4,4,2),
                (60,6,6,2),(80,8,8,3),(95,10,10,4))
PLATING = {'Boughsteel':((10,20,35),(22,40,60),(40,75,110),(52,95,138),(65,115,165),(78,135,192)),
           'Adamantite':((12,27,42),(28,54,74),(53,100,139),(73,135,184),(93,169,244),(113,203,304)),
           'Nullporcelain':((45,65,90),(55,75,105),(65,90,120),(75,105,140),(85,120,170),(95,135,200))}
N = dict(type='number', minimum=0, maximum=1e7)
Q = dict(type='integer', minimum=0, maximum=6)
PART = obj(dict(id=NAME, family=enum('structure','frame','actuator','articulation','propulsion','plating','hardware'),
    quality=Q, material=NAME, size=enum(*SIZES), design=NAME, variant=NAME,
    task=NAME, weight=N, sustained=N, burst=N, mp=N, abstract_cost=N),
    ['id','family','quality','material','size','design','variant','task','weight','sustained','burst','mp','abstract_cost'])
CONTROL = obj(dict(mode=enum('occupied','remote','autonomous','hybrid','prismind'),
    capability=N, requirement=dict(type='number',minimum=.000001,maximum=1e7),
    active_integration=BOOL, active_piloting=BOOL, independent_combat=BOOL,
    computation_quality=Q))
CONFIG = obj(dict(config_version=enum(1), components=arr(PART,128,2), cargo_weight=N,
    fabrication_rank=dict(type='integer',minimum=1,maximum=5),
    mastercraft=obj(dict(orbcraft=dict(type='integer',minimum=0,maximum=5),
                        anvilcant=dict(type='integer',minimum=0,maximum=5))),
    control=CONTROL, demand_policy=enum('sum_declared_peak_test'),
    hardening=dict(type='number',minimum=1,maximum=2)))
LIMITS = dict(components=128, payload_bytes=240000, result_bytes=1048576)
UNSUPPORTED = [
    'Complete material recipes, stock consumption, cost conversion, anatomy and attachment geometry are not certified.',
    'Trufula/Glassweave/Skyvein/Serpent Steel have no universal Structure/Frame formula; missing family profiles reject.',
    'Nonvehicle actuator/propulsion Weight, Load and MP scaling is unresolved and rejects.',
    'Peak aggregation and Hardening amount are explicitly declared experimental inputs, not new canon.',
    'Unresolved Codex Stability, linked-target Shimmer routing, chronic implant Hex and catastrophic cascades are not approximated.'
]


def schema():
    return dict(deepcopy(CONFIG), **{'$schema':'https://json-schema.org/draft/2020-12/schema'})


def part_profile(p):
    """Keep each component's own material, size, design and Quality independent."""
    q=p['quality']; f=QUALITY[q]; family=p['family']; material=p['material']
    size=p['size']; design=p['design']; variant=p['variant']
    out=dict(id=p['id'], family=family, quality=q, material=material, weight=0,
             sustained=0, burst=0, mp=0, abstract_cost=p['abstract_cost'])
    def require(ok, message):
        if not ok: fail('$.components.'+p['id'], message)
    if family!='hardware':
        require(not any(p[k] for k in ('weight','sustained','burst','mp')),
                'catalogue values cannot be silently overridden; declared ratings belong to experimental hardware')
        require(variant=='general' or family in ('actuator','propulsion'),'no irrelevant variant')
        require(p['task']=='general' or family=='articulation','narrow tasks belong to task-specialized articulation')
    if family in ('structure','frame'):
        require(material in MATERIAL, 'unsupported material-specific Structure/Frame profile: '+material)
        s,b,w,h=MATERIAL[material]; base_weight,load=STRUCTURE[size]
        if family=='structure':
            designs={'standard':(1,1),'heavy_duty':(2,.5),'dynamic':(.5,2)}
            require(design in designs,'one approved Structure design')
            ds,db=designs[design]
            out.update(weight=base_weight*w,sustained_capacity=load*f*s*ds,burst_capacity=load*f*b*db)
        else:
            require(q>0,'Junk Frame HP unresolved')
            designs={'standard':(1,1),'reinforced':(1.5,2),'fortress':(2.5,4)}
            require(design in designs,'one approved Frame design')
            dh,dw=designs[design]
            hp_size=Fraction(1,6) if size=='handheld' else Fraction(str(HP_SIZE[size]))
            hp=floor(FRAME_HP[q]*hp_size*Fraction(str(h))*Fraction(str(dh)))
            out.update(weight=.5*base_weight*f*w*dw, hp=hp)
    elif family=='plating':
        require(material in PLATING and 1<=q<=6,'sourced plating material/Quality; Junk unresolved')
        require(design in ('light','medium','heavy'),'one plating class')
        cls=('light','medium','heavy').index(design)
        out.update(weight=.5*STRUCTURE[size][0]*f*(.25,.5,1)[cls]*{'Boughsteel':1,'Adamantite':2.5,'Nullporcelain':.75}[material])
        out['energy_resistance' if material=='Nullporcelain' else 'armor']=PLATING[material][q-1][cls]
    elif family in ('actuator','articulation'):
        require(size=='vehicle' and material=='Boughsteel','only sourced vehicle mechanical module costs; no inferred size/material curve')
        table=ACTUATOR if family=='actuator' else ARTICULATION
        attribute,weight,load,mp=table[q]
        designs={'standard':(1,1,1,1),'lightweight':(.75,.5,.75,1),'economical':(.75,1.5,1,.5)}
        designs['high_force' if family=='actuator' else 'hyperarticulated']=(2,3,3,3)
        if family=='articulation': designs['task_specialized']=(2,2,2,2)
        require(design in designs,'one compatible mechanical design')
        a,w,l,m=designs[design]
        grades={'general':(1,1),'industrial':(2,0),'combat':(1,2)} if family=='actuator' else {'general':(1,0)}
        require(variant in grades,'actual module-specific demand grade')
        if design=='task_specialized': require(p['task']!='general','explicit narrow task, never whole-machine DEX')
        sg,bg=grades[variant]
        out.update(weight=weight*w,sustained=load*l*sg,burst=load*l*bg,mp=mp*m)
        out['strength' if family=='actuator' else 'dexterity']=attribute*a
        out['task']=p['task']
    elif family=='propulsion':
        require(size=='vehicle' and material=='Boughsteel','only sourced vehicle Boughsteel propulsion base')
        families={'rotary':(1,1,1,1,0),'articulated':(.75,.75,1.5,1,1),
                  'aquatic':(1.5,.75,1.25,1,0),'rotor':(.5,1.5,2,2,0),
                  'thrust':(.5,2.5,3,1,2),'arcane_field':(.75,2,2.5,1,2)}
        designs={'standard':(1,1,1,1,1),'racing':(1,2,2,2,2),
                 'hauling':(2,.75,2,2,1.5),'endurance':(.75,.75,1.5,1,.5)}
        require(variant in families and design in designs,'approved propulsion family/design')
        t,s,m,sg,bg=families[variant];dt,ds,dw,dl,dm=designs[design]
        out.update(weight=12*f*dw,torque=64*f*t*dt,speed=20*f*s*ds,
                   sustained=16*f*dl*sg,burst=16*f*dl*bg,mp=2*f*m*dm,
                   flight=variant in ('rotor','thrust','arcane_field'))
    else:
        # Unknown materials may exist as actual declared hardware, never inherit
        # a generic material benefit. Caller numerical data remains experimental.
        require(design=='declared_experimental','explicit hardware profile status')
        out.update(weight=p['weight'],sustained=p['sustained'],burst=p['burst'],mp=p['mp'],
                   qualification='experimental caller rating; not catalogue-certified')
    return out


def integration(c):
    if c['active_piloting'] and (c['mode'] not in ('occupied','remote','hybrid') or not c['active_integration']):
        fail('$.control','half-cost piloting requires actual occupied/remote/hybrid active Integration')
    if c['active_integration'] and c['mode'] in ('autonomous','prismind'):
        fail('$.control','autonomous operation receives no operator Integration discount')
    if c['independent_combat'] and c['active_piloting']:
        fail('$.control','allocate active pilot and autonomous computation per function; do not charge both')
    ratio=c['capability']/c['requirement']
    performance=1; multiplier=1
    if c['active_integration']:
        if ratio<.25: performance=0; multiplier=None
        elif ratio<=1: performance=.5+.5*ratio; multiplier=2**(4*(1-ratio))
        else: multiplier=max(.25,1-.25*(ratio-1))
    overhead=(2,4,6,8,10,12,13)[c['computation_quality']] if c['independent_combat'] else 0
    return dict(ratio=ratio, performance=performance, mana_multiplier=multiplier,
                piloting_multiplier=.5 if c['active_piloting'] else 1, computation_mp=overhead)


def mobility(weight,p):
    ratio=weight/p['torque'] if p['torque'] else float('inf')
    if ratio<=1: speed,mp,ev,acc=1,max(.5,ratio),0,0
    elif ratio<=1.25: speed,mp,ev,acc=.8,1.25,-2,0
    elif ratio<=1.5: speed,mp,ev,acc=.65,1.5,-3,0
    elif ratio<=1.75: speed,mp,ev,acc=.55,1.75,-4,-2
    elif ratio<=2: speed,mp,ev,acc=.5,2,-6,-3
    else: speed,mp,ev,acc=0,0,-8,-4
    return dict(burden=ratio, speed=p['speed']*speed, designed_speed=p['speed'],
                mp_multiplier=mp, evasion_penalty=ev, accuracy_penalty=acc,
                flight=p['flight'] and ratio<=1.5)


def evaluate(payload):
    if len(canonical(payload).encode())>LIMITS['payload_bytes']:fail('$','bounded machine request')
    check(payload,CONFIG,'$'); parts=payload['components']
    if len({p['id'] for p in parts})!=len(parts):fail('$.components','unique physical component IDs')
    if any(p['quality']==6 for p in parts) and payload['mastercraft']!={'orbcraft':5,'anvilcant':5}:
        fail('$.mastercraft','matching relevant Orbcraft V and Anvilcant V for VI')
    profiles=[part_profile(p) for p in parts]
    def one(family,required=False):
        matches=[p for p in profiles if p['family']==family]
        if len(matches)>1 or required and not matches:fail('$.components','one '+family+'; shared components never duplicated')
        return matches[0] if matches else None
    structure=one('structure',True); frame=one('frame',True); propulsion=one('propulsion')
    actuator=one('actuator'); articulation=one('articulation')
    ar=er=0
    for p in profiles:
        if 'armor' in p:
            if ar:fail('$.components','no duplicate equivalent physical plating')
            ar=p['armor']
        if 'energy_resistance' in p:
            if er:fail('$.components','no duplicate equivalent magical plating')
            er=p['energy_resistance']
    weight=sum(p['weight'] for p in profiles)+payload['cargo_weight']
    movement=mobility(weight,propulsion) if propulsion else dict(speed=0,designed_speed=0,mp_multiplier=0,evasion_penalty=0,accuracy_penalty=0,flight=False)
    operation=integration(payload['control'])
    raw_mp=sum(p['mp']*(movement['mp_multiplier'] if p['family']=='propulsion' else 1) for p in profiles)
    mp=None if operation['mana_multiplier'] is None else raw_mp*operation['mana_multiplier']*operation['piloting_multiplier']+operation['computation_mp']
    strength=actuator.get('strength',0) if actuator else 0
    dex=articulation.get('dexterity',0) if articulation and articulation['task']=='general' else 0
    demands=dict(sustained=weight+sum(p['sustained'] for p in profiles),
                 burst=weight+sum(max(p['sustained'],p['burst']) for p in profiles))
    capacities={k:structure[k+'_capacity']*payload['hardening'] for k in demands}
    result=dict(engine=ENGINE,source=SOURCE,configuration=deepcopy(payload),configuration_sha256=sha256(canonical(payload).encode()).hexdigest(),
        components=profiles,weight=weight,composite_quality=sum(p['quality'] for p in profiles)/len(profiles),
        composite_rounding='unrounded; functional membership explicit in this recipe',
        max_hp=frame['hp'],armor=ar,energy_resistance=er,strength=strength,dexterity=dex,
        physical_accuracy=floor((strength+dex)/20),technique=max(strength,dex),
        hardware_evasion=min(10,floor(dex/20)+min(5,floor(movement['designed_speed']/20)))+movement['evasion_penalty'],
        movement=movement,operating=operation,operating_mp=mp,raw_operating_mp=raw_mp,
        demands=demands,capacities=capacities,limiter_allows=all(demands[k]<=capacities[k] for k in demands),
        fabrication_gadget_cap=(1,2,4,8,16)[payload['fabrication_rank']-1],
        abstract_cost=sum(p['abstract_cost'] for p in profiles),canonical_legality_certified=False,
        unsupported=list(UNSUPPORTED))
    return result


def structure_check(receipt,kind,roll,override=False,rounding='floor_test'):
    if kind not in ('sustained','burst') or type(roll) is not int or not 1<=roll<=20:
        fail('$.structure_check','actual Load category and unmodified d20')
    if rounding not in ('floor_test','ceil_test'):fail('$.rounding','explicit rounding control')
    demand=receipt['demands'][kind]; capacity=receipt['capacities'][kind]
    if demand<=capacity:return dict(allowed=True,checked=False,hp_loss=0,hardening_lost=False)
    if not override:return dict(allowed=False,checked=False,hp_loss=0,hardening_lost=False,reason='safety limiter')
    threshold=10 if demand<=1.5*capacity else 15 if demand<=2*capacity else 21
    success=roll>=threshold
    return dict(allowed=success,checked=True,threshold=threshold,roll=roll,
        hp_loss=0 if success else (floor if rounding=='floor_test' else ceil)(receipt['max_hp']/4),
        action_and_mp_consumed=True,hardening_lost=not success and receipt['configuration']['hardening']>1,
        bypasses_shimmer=True,catastrophic_cascade='unsupported; no invented additional damage')


def example():
    def part(id,family,**kw):
        result=dict(id=id,family=family,quality=5,material='Boughsteel',size='vehicle',design='standard',
                    variant='general',task='general',weight=0,sustained=0,burst=0,mp=0,abstract_cost=0)
        result.update(kw);return result
    return dict(config_version=1,components=[part('chassis','structure'),part('body','frame')],cargo_weight=0,
        fabrication_rank=5,mastercraft=dict(orbcraft=0,anvilcant=0),
        control=dict(mode='occupied',capability=100,requirement=100,active_integration=True,
                     active_piloting=True,independent_combat=False,computation_quality=5),
        demand_policy='sum_declared_peak_test',hardening=1)
