"""Actual projector attachments; unresolved multi-output stacking rejects."""
from copy import deepcopy
from .research_schema import obj, arr, enum, NAME
from .engineering_schema import PROVENANCE
from .hp_hostile_schema import SCENE as OLD_SCENE, PLAN as OLD_PLAN, QUERY, LIMITS as OLD_LIMITS
ENGINE = 'hp-projector-1'
TYPE = 'hp_projector_job_v1'
MILESTONE = '4.2-M2h-qualified-projector-enhancements'
LIMITS = dict(OLD_LIMITS, attachments=3)
DEVICE = obj(dict(kind=enum('amplifier', 'economizer', 'dual_field', 'field_shaper'), component=NAME, assembly=NAME, qualification_confirmed=enum(True), provenance=PROVENANCE))
POLICY = obj(dict(stacking=enum('one_output_attachment_plus_optional_shaper_no_inferred_stacking_test', 'amplifier_times_economizer_multiplicative_author_approved_2026_12_10'), hardware=enum('same_equipped_item_distinct_positive_weight_same_size_quality_attachment_test'), dual=enum('second_actual_emitter_both_types_one_double_cost_transaction'), free_switch=enum('actual_shaper_once_before_paid_actions_test'), rounding=enum('exact_fractional_br_mp_until_existing_native_damage_floor_test')))
SCENE = obj(dict(config_version=enum(1), hostile=OLD_SCENE, devices=arr(DEVICE, 3), policy=POLICY))
PLAN = deepcopy(OLD_PLAN)
PLAN['properties']['base'] = SCENE

def schema(section='plan'):
    from .hp_hostile_schema import schema as old_schema
    if section not in ('scene', 'plan', 'query'):
        raise ValueError('section: scene/plan/query')
    value = deepcopy(dict(scene=SCENE, plan=PLAN, query=QUERY)[section])
    value.update({'$schema': 'https://json-schema.org/draft/2020-12/schema', '$defs': old_schema()['$defs'], 'description': 'Actual Amplifier, Economizer, second dual Emitter and Field Shaper hardware over qualified willing/hostile direct packets. One output attachment plus optional shaper by default; the author-approved policy also admits one Amplifier with one Economizer, combined multiplicatively. No other stacking, areas, walls or physical shield order.'})
    return value
