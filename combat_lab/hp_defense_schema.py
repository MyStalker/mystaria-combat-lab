"""Combined defenses are explicit packet/ordering experiments over real hardware."""
from copy import deepcopy
from .research_schema import obj, arr, enum, NAME
from .engineering_schema import PROVENANCE
from .hp_spatial_schema import I, POSITION
from .hp_interception_schema import SCENE as INTERCEPTION, PLAN as OLD_PLAN, LIMITS as OLD_LIMITS
from .hp_hardlight_schema import SCENE as HARDLIGHT, SELECTION
from .hp_projector_schema import DEVICE

ENGINE='hp-defense-1'
TYPE='hp_defense_job_v1'
MILESTONE='4.2-M2j-combined-defenses-and-physical-areas'
LIMITS=dict(OLD_LIMITS,rigs=4,projectors=12,forms=36,controls=64,field_attachments=16)
LOADOUT=deepcopy(HARDLIGHT)
del LOADOUT['properties']['spatial']
LOADOUT['required'].remove('spatial')
ENHANCEMENT=obj(dict(barrier=NAME,devices=arr(DEVICE,3)))
GRIP=obj(dict(launcher=NAME,hands=I(1,2),provenance=PROVENANCE))
POLICY=obj(dict(order=enum('matching_raw_br_then_native_armor_critical_then_finite_hardlight_then_native_hp_guard_test'),
    hybrid=enum('independent_br_hp_buildup_one_charge_shield_hp_only_no_status_erasure_test'),
    burst=enum('physical_grenade_and_launcher_preblast_exposure_fields_then_per_body_shield_once_test'),
    origin=enum('actual_packet_origin_outside_receiver_voxels_for_crossing_test'),
    half_miss=enum('native_half_miss_no_br_charge_arriving_physical_hp_may_use_shield_test'),
    startup=enum('native_body_move_barrier_controls_hardlight_controls_then_ordnance_test'),
    grips=enum('remaining_grips_account_active_fields_forms_held_grenades_and_explicit_launcher_test'),
    supplies=enum('one_actual_ledger_distinct_native_field_and_hardlight_hardware_supplies_test'),
    enhancements=enum('one_actual_output_plus_optional_shaper_per_field_no_inferred_stacking_test','amplifier_times_economizer_multiplicative_author_approved_2026_12_10'),
    ongoing=enum('no_tick_counter_structural_or_internal_interception_test')))
SCENE=obj(dict(config_version=enum(1),interception=INTERCEPTION,hardlight=LOADOUT,
    enhancements=arr(ENHANCEMENT,8),launcher_grips=arr(GRIP,16),policy=POLICY))
PLAN=deepcopy(OLD_PLAN);PLAN['properties']['base']=SCENE
QUERY={'oneOf':[
    obj(dict(kind=enum('field'),barrier=NAME)),
    obj(dict(kind=enum('loadout'),rig=NAME,selections=arr(SELECTION,3))),
    obj(dict(kind=enum('area'),grenade=NAME,center=POSITION)),
    obj(dict(kind=enum('launcher'),launcher=NAME,slot=I(0,7),center=POSITION)),
    obj(dict(kind=enum('packet'),source=NAME))]}

def schema(section='plan'):
    from .hp_interception_schema import schema as old_schema
    if section not in ('scene','plan','query'):raise ValueError('section: scene/plan/query')
    value=deepcopy(dict(scene=SCENE,plan=PLAN,query=QUERY)[section])
    value.update({'$schema':'https://json-schema.org/draft/2020-12/schema','$defs':old_schema()['$defs'],
        'description':'Actual qualified projected fields/attachments and Hardlight in one native HP encounter: direct weapons, qualified hybrid HP/status and physical grenade/launcher bursts. Combined ordering, shield crossing/coverage and half-miss rules are explicit experiments. No general spell areas, Collimated/hostile combinations, conventional shields, collision or new canon.'})
    return value
