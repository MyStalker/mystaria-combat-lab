"""Self-anchored handheld Barrier Projector contracts; earlier engines frozen."""
from copy import deepcopy
from .research_schema import obj,arr,enum,NAME,BOOL
from .engineering_schema import PROVENANCE,COLORS
from .hp_launcher_schema import SCENE as OLD_SCENE,PLAN as OLD_PLAN,LIMITS as OLD_LIMITS
from .hp_spatial_schema import I

ENGINE='hp-barrier-1'
TYPE='hp_barrier_job_v1'
MILESTONE='4.2-M2c-self-projector-direct-damage'
LIMITS=dict(OLD_LIMITS,barriers=8,barrier_orders=32)
MODE=enum('kinetic','energy')
BARRIER=obj(dict(id=NAME,body=NAME,component=NAME,mount=NAME,assembly=NAME,equipment=NAME,
    codex=NAME,hex_cell=NAME,filter=NAME,color=enum(*COLORS),mode=MODE,
    qualification_confirmed=enum(True),provenance=PROVENANCE))
ACTIVATE=obj(dict(kind=enum('activate'),barrier=NAME,mode=MODE))
DEACTIVATE=obj(dict(kind=enum('deactivate'),barrier=NAME))
SWITCH=obj(dict(kind=enum('mode'),barrier=NAME,mode=MODE,free=BOOL))
ORDER=obj(dict(body=NAME,round=I(1,100),actions=arr({'oneOf':[ACTIVATE,DEACTIVATE,SWITCH]},2,1)))
POLICY=obj(dict(coverage=enum('one_voxel_independent_self_body_test'),
    scope=enum('direct_weapon_hp_only_no_status_area_or_shields_test'),
    upkeep=enum('after_body_start_before_utilities_test'),
    free_switch=enum('once_before_paid_actions_test'),
    supply=enum('dedicated_barrier_codex_no_other_consumer_test'),
    hex=enum('existing_filter_fraction_environment_only_test'),
    defeat=enum('end_self_field_when_body_defeated_test')))
SCENE=obj(dict(config_version=enum(1),launcher=OLD_SCENE,barriers=arr(BARRIER,8),orders=arr(ORDER,32),policy=POLICY))
PLAN=deepcopy(OLD_PLAN);PLAN['properties']['base']=SCENE
QUERY=obj(dict(barrier=NAME))
EVENTS={}
for name,shape in (('barrier_activate',ACTIVATE),('barrier_deactivate',DEACTIVATE),('barrier_mode',SWITCH)):
    value=deepcopy(shape);value['properties'].update(kind=enum(name),id=NAME,actor=NAME,round=I(1,1000000))
    value['required']+=['id','actor','round'];EVENTS[name]=value


def schema(section='plan'):
    from .hp_launcher_schema import schema as old_schema
    if section not in ('scene','plan','query'):raise ValueError('section: scene/plan/query')
    value=deepcopy(dict(scene=SCENE,plan=PLAN,query=QUERY)[section])
    value.update({'$schema':'https://json-schema.org/draft/2020-12/schema','$defs':old_schema()['$defs'],
        'description':'Self-anchored handheld Kinetic/Energy Barrier Projectors, direct weapon HP only. Actual dedicated fuel, Hex, equipment and raw-before-armor interception; status/area/collimated/hostile/ally/shield interfaces reject by scope.'})
    return value
