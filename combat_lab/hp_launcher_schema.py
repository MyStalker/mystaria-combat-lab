"""Conditional QI consumable launchers over frozen hp-area-1."""
from copy import deepcopy
from .research_schema import obj,arr,enum,NAME,BOOL
from .engineering_schema import PROVENANCE
from .hp_area_schema import SCENE as AREA,PLAN as AREA_PLAN,THROW
from .hp_spatial_schema import I,POSITION

ENGINE='hp-launcher-1'
TYPE='hp_launcher_job_v1'
MILESTONE='4.2-M2b-consumable-launcher-delivery'
from .hp_area_schema import LIMITS as AREA_LIMITS
LIMITS=dict(AREA_LIMITS,launchers=8,launcher_orders=32,launcher_actions=64)
NULL_NAME={'oneOf':[NAME,enum(None)]}
LAUNCHER=obj(dict(id=NAME,body=NAME,model=enum('auxiliary','dedicated','repeating'),
    component=NAME,assembly=NAME,equipment=NAME,host_weapon=NULL_NAME,mount=NULL_NAME,
    compatible_host_confirmed=BOOL,slots=arr(NULL_NAME,4,1),
    qualification_confirmed=enum(True),provenance=PROVENANCE))
RELOAD_ORDER=obj(dict(kind=enum('reload'),launcher=NAME,slot=I(0,3),grenade=NAME))
FIRE_ORDER=obj(dict(kind=enum('fire'),launcher=NAME,slot=I(0,3),center=POSITION))
ORDER=obj(dict(body=NAME,round=I(1,100),actions=arr({'oneOf':[RELOAD_ORDER,FIRE_ORDER]},2,1)))
POLICY=obj(dict(supply=enum('quantity_includes_held_and_ready_reservations_test'),
    mechanism=enum('manual_mechanical_fixture_no_native_fuel_test'),
    hands=enum('no_held_hand_grenade_during_launcher_use_test'),
    timing=enum('after_paid_movement_before_utilities_test')))
SCENE=obj(dict(config_version=enum(1),area=AREA,launchers=arr(LAUNCHER,8),orders=arr(ORDER,32),policy=POLICY))
PLAN=deepcopy(AREA_PLAN);PLAN['properties']['base']=SCENE
QUERY=obj(dict(launcher=NAME,slot=I(0,3),center=POSITION))
RELOAD=obj(dict(kind=enum('launcher_reload'),id=NAME,round=I(1,1000000),actor=NAME,
    launcher=NAME,slot=I(0,3),grenade=NAME))
FIRE=deepcopy(THROW);FIRE['properties'].pop('grenade');FIRE['required'].remove('grenade')
FIRE['properties'].update(kind=enum('launcher_fire'),launcher=NAME,slot=I(0,3))
FIRE['required']+=['launcher','slot']


def schema(section='plan'):
    from .hp_area_schema import schema as area_schema
    if section not in ('scene','plan','query'):raise ValueError('section: scene/plan/query')
    value=deepcopy(dict(scene=SCENE,plan=PLAN,query=QUERY)[section])
    value.update({'$schema':'https://json-schema.org/draft/2020-12/schema',
        '$defs':area_schema()['$defs'],
        'description':'Conditional QI auxiliary/dedicated/repeating mechanical delivery fixtures. Actual equipment, component/mount and finite stock binding; no powered fuel, full recipe, anatomy or higher-Quality certification.'})
    return value
