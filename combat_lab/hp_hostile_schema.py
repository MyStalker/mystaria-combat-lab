"""Contested creature anchors and qualified outgoing suppression contracts."""
from copy import deepcopy
from .research_schema import obj,arr,enum,NAME,BOOL
from .engineering_schema import PROVENANCE
from .hp_spatial_schema import I
from .hp_barrier_schema import MODE
from .hp_interception_schema import SCENE as OLD_SCENE,PLAN as OLD_PLAN,LIMITS as OLD_LIMITS

ENGINE='hp-hostile-1'
TYPE='hp_hostile_job_v1'
MILESTONE='4.2-M2g-contested-anchors-outgoing-packets'
LIMITS=dict(OLD_LIMITS,projectors=1,anchor_orders=32)
OPERATOR=obj(dict(barrier=NAME,attack_basis=enum('physical_accuracy','magical_accuracy'),provenance=PROVENANCE))
ACTIVATE=obj(dict(kind=enum('activate'),barrier=NAME,target=NAME,willing_confirmed=enum(True),mode=MODE))
HOSTILE=obj(dict(kind=enum('hostile'),barrier=NAME,target=NAME,mode=MODE))
DEACTIVATE=obj(dict(kind=enum('deactivate'),barrier=NAME))
SWITCH=obj(dict(kind=enum('mode'),barrier=NAME,mode=MODE,free=BOOL))
ORDER=obj(dict(body=NAME,round=I(1,100),actions=arr({'oneOf':[ACTIVATE,HOSTILE,DEACTIVATE,SWITCH]},2,1)))
ROLLS=arr(I(1,20),2,2)
POLICY=obj(dict(targets=enum('single_projector_same_team_willing_opposing_independent_biological_hostile_test'),
    dc=enum('10_plus_actual_declared_operator_attack_with_quick_minus2_and_smoke_test'),
    save=enum('lower_two_raw_d20_plus_native_reflex_ge_dc_no_auto_extremes_test'),
    fuel=enum('full_first_upkeep_available_to_attempt_spent_only_if_anchored_test'),
    resisted_attempt=enum('legal_resisted_attempt_spends_one_action_and_offensive_commitment_test'),
    outgoing=enum('actual_anchored_source_body_only_independent_damage_status_one_charge_test'),
    continuity=enum('stable_anchor_every_committed_route_cell_no_reattach_test'),
    timing=enum('after_movement_upkeep_before_utilities_and_offense_test'),
    scope=enum('direct_packets_only_no_area_collimator_or_combined_shield_order_test')))
SCENE=obj(dict(config_version=enum(1),interception=OLD_SCENE,operators=arr(OPERATOR,1,1),orders=arr(ORDER,32),policy=POLICY))
PLAN=deepcopy(OLD_PLAN);PLAN['properties']['base']=SCENE
QUERY={'oneOf':[obj(dict(kind=enum('field'),barrier=NAME)),obj(dict(kind=enum('projection'),barrier=NAME,target=NAME)),
    obj(dict(kind=enum('hostile_check'),barrier=NAME,target=NAME,reflex_rolls=ROLLS)),
    obj(dict(kind=enum('cover'),body=NAME,weapon=NAME,target=NAME)),obj(dict(kind=enum('packet'),source=NAME)),
    obj(dict(kind=enum('status_cover'),source=NAME,target=NAME))]}
EVENTS={}
for name,shape in (('anchor_activate',ACTIVATE),('anchor_hostile',HOSTILE),('anchor_deactivate',DEACTIVATE),('anchor_mode',SWITCH)):
    value=deepcopy(shape);value['properties'].update(kind=enum(name),id=NAME,actor=NAME,round=I(1,1000000))
    value['required']+=['id','actor','round']
    if name=='anchor_hostile':value['properties']['reflex_rolls']=ROLLS;value['required'].append('reflex_rolls')
    EVENTS[name]=value


def schema(section='plan'):
    from .hp_interception_schema import schema as old_schema
    if section not in ('scene','plan','query'):raise ValueError('section: scene/plan/query')
    value=deepcopy(dict(scene=SCENE,plan=PLAN,query=QUERY)[section])
    value.update({'$schema':'https://json-schema.org/draft/2020-12/schema','$defs':old_schema()['$defs'],
        'description':'One actual handheld projector: willing incoming protection or opposed biological hostile anchor, disadvantaged native Reflex and qualified incoming/outgoing typed direct packets. Save extremes, resisted fuel, basis and timing are explicit tests. No area, Collimator, multiple fields or shield order.'})
    return value
