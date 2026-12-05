"""Qualified typed status/hybrid and physical-burst interception contracts."""
from copy import deepcopy
from .research_schema import obj,arr,enum,NAME,BOOL
from .engineering_schema import PROVENANCE
from .hp_projection_schema import SCENE as OLD_SCENE,PLAN as OLD_PLAN,QUERY as OLD_QUERY,LIMITS as OLD_LIMITS
from .hp_spatial_schema import POSITION

ENGINE='hp-interception-1'
TYPE='hp_interception_job_v1'
MILESTONE='4.2-M2e-typed-status-and-physical-burst-interception'
LIMITS=dict(OLD_LIMITS,packet_sources=32)
PACKET=obj(dict(source=NAME,status_type=enum('physical','energy'),cover_eligible=BOOL,
    crossing_qualified=enum(True),provenance=PROVENANCE))
POLICY=obj(dict(status_order=enum('native_delivery_and_critical_then_br_before_threshold_test'),
    hybrid=enum('one_charge_independent_damage_raw_and_status_buildup_test'),
    area_origin=enum('burst_center_outside_target_footprint_test'),
    area_miss=enum('frozen_half_damage_miss_passes_without_interception_test'),
    area_timing=enum('all_recipient_fields_and_payments_before_any_blast_damage_test'),
    area_cover=enum('no_inferred_partial_cover_or_spell_save_bonus_test'),
    controls=enum('after_movement_upkeep_controls_then_ordnance_test'),
    ongoing=enum('no_retroactive_tick_or_counter_interception_test')))
SCENE=obj(dict(config_version=enum(1),projection=OLD_SCENE,packets=arr(PACKET,32),policy=POLICY))
PLAN=deepcopy(OLD_PLAN);PLAN['properties']['base']=SCENE
QUERY=deepcopy(OLD_QUERY);QUERY['oneOf'] += [obj(dict(kind=enum('packet'),source=NAME)),obj(dict(kind=enum('area'),grenade=NAME,center=POSITION)),
    obj(dict(kind=enum('status_cover'),source=NAME,target=NAME))]


def schema(section='plan'):
    from .hp_projection_schema import schema as old_schema
    if section not in ('scene','plan','query'):raise ValueError('section: scene/plan/query')
    value=deepcopy(dict(scene=SCENE,plan=PLAN,query=QUERY)[section])
    value.update({'$schema':'https://json-schema.org/draft/2020-12/schema','$defs':old_schema()['$defs'],
        'description':'Qualified Freeze/Binding/Sonic/ordinary Burning, hybrid and frozen physical grenade/launcher burst interception. Independent matching components, one field charge per hit; explicit status-order/half-miss/blast-origin/timing tests. No general spell areas, hostile fields, Collimated walls or physical shield order.'})
    return value
