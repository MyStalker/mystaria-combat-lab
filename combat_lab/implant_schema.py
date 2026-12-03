"""Additive implant/interface contracts; existing engine inputs stay frozen."""
from copy import deepcopy
from .research_schema import obj,arr,enum,NAME,BOOL,schema as research_schema
from .character_schema import CONSTRUCT,ATTRIBUTES
from .engineering_schema import PAYLOAD,PROVENANCE,COLORS
from .machine_construction import PART
from .machine_combat_schema import SCENE as KERNEL,EVENT as OLD_EVENT,PLAN as OLD_PLAN,N,ROLL,CLOCK,NULL_NAME,LIMITS
from .powered_schema import SHARE

ENGINE='body-interface-1'
TYPE='interface_job_v1'
MILESTONE='4.1-M4-implants-and-occupied-sleep'
BIOLOGY=obj(dict(displacement_fraction=dict(type='number',minimum=0,maximum=.9),
    inoculation_fraction=dict(type='number',minimum=0,maximum=.9),
    rejection=enum('unresolved_not_simulated'),provenance=PROVENANCE))
SYSTEM=obj(dict(id=NAME,assembly=NAME,site=NAME,installed=BOOL,qualification_confirmed=BOOL,
    profile=enum('wired_reflexes','reinforced_skeleton','lightweight_skeleton','cerebral_coprocessor','dermal_armor','restorative'),
    attribute={'oneOf':[enum(*ATTRIBUTES),enum(None)]},mastercraft=obj(dict(orbcraft=enum(0,1,2,3,4,5),anvilcant=enum(0,1,2,3,4,5))),
    plating={'oneOf':[PART,enum(None)]}))
RIG=obj(dict(actor=NAME,systems=arr(SYSTEM,16),quality_rounding=enum('floor_composite_test'),biology=BIOLOGY))
CONSTRUCTION=obj(dict(config_version=enum(1),character=CONSTRUCT,engineering=PAYLOAD,rig=RIG))
FUNCTION=obj(dict(id=NAME,actor=NAME,system=NAME,component=NAME,kind=enum('perception','hacking'),
    mp=dict(type='number',minimum=.000001,maximum=100000),requirement=dict(type='number',minimum=.000001,maximum=100000),
    bandwidth=dict(type='integer',minimum=1,maximum=1000),draws=arr(SHARE,8,1),
    waste=obj(dict(pool=NAME,filter=NULL_NAME)),qualification_confirmed=BOOL))
SPELL=obj(dict(id=NAME,actor=NAME,profile=NAME,permission=NAME,pool=NAME,color=enum(*COLORS),
    mp=dict(type='number',minimum=.000001,maximum=100000),status=enum('sleep'),delivery=enum('pure','hybrid'),
    qualification_confirmed=BOOL))
POLICY=obj(dict(shared_sleep=enum('copy_shell_application_no_exit_cleanse_test'),
    sleep_clock=enum('ten_round_minute_test'),wake=enum('clear_linked_buildup_test'),
    simultaneous=enum('pre_damage_threshold_test'),displacement=enum('additive_hp_fraction_test'),
    controller_penalty=enum('worst_applicable_sleep_check_once_test'),
    active_function_clock=enum('one_action_paid_round_test')))
SCENE=obj(dict(config_version=enum(1),kernel=KERNEL,rigs=arr(RIG,12),functions=arr(FUNCTION,32),
    spells=arr(SPELL,32),policy=POLICY))
USE=obj(dict(kind=enum('implant_use'),id=NAME,round=CLOCK,actor=NAME,function=NAME,access_confirmed=BOOL))
CAST=obj(dict(kind=enum('status_cast'),id=NAME,round=CLOCK,actor=NAME,source=NAME,target=NAME,
    actions=enum(1,2),roll=ROLL,confirmation=ROLL,access_confirmed=BOOL,stability_rolls=arr(ROLL,2,2)))
WAKE=obj(dict(kind=enum('wake'),id=NAME,round=CLOCK,actor=NAME,target=NAME,access_confirmed=BOOL))
EVENT={'oneOf':deepcopy(OLD_EVENT['oneOf'])+[USE,CAST,WAKE]}
SCRIPT=obj(dict(config_version=enum(1),scene=SCENE,events=arr(EVENT,256)))
PLAN=deepcopy(OLD_PLAN)
PLAN['properties']['base']['properties']['scene']=SCENE
BASE=PLAN['properties']['base']


def schema(section='script'):
    if section not in ('construct','scene','script','plan'):raise ValueError('section: construct/scene/script/plan')
    result=deepcopy(dict(construct=CONSTRUCTION,scene=SCENE,script=SCRIPT,plan=PLAN)[section])
    result.update({'$schema':'https://json-schema.org/draft/2020-12/schema',
        '$defs':{'expression':research_schema('expression')['$defs']['expression']},
        'description':'Sourced implant profiles and occupied Sleep routing. Composite rounding, biological HP fractions, clock and linked wake routing are explicit tests. Chronic rejection, complete anatomy, medical qualification and full status catalogue are not certified.'})
    return result
