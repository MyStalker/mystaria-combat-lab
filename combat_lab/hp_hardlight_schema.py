"""Qualified Hardlight loadouts; open shield/geometry details are explicit tests."""
from copy import deepcopy
from .research_schema import obj, arr, enum, NAME
from .engineering_schema import PROVENANCE
from .hp_spatial_schema import SCENE as SPATIAL, PLAN as OLD_PLAN, LIMITS as OLD_LIMITS, I, N

ENGINE = 'hp-hardlight-1'
TYPE = 'hp_hardlight_job_v1'
MILESTONE = '4.2-M2i-coordinated-hardlight-loadouts'
LIMITS = dict(OLD_LIMITS, rigs=4, projectors=12, forms=36, controls=64)
FORM = obj(dict(id=NAME, kind=enum('armor', 'shield', 'weapon'), weight_class=enum('light', 'medium', 'heavy'),
    governing=enum('weight', 'handling', 'magic_handling'), minimum=N, hands=I(0,2),
    armor=N, profile={'oneOf':[NAME,enum(None)]}, reach_feet=N, provenance=PROVENANCE))
PROJECTOR = obj(dict(id=NAME, category=enum('armor','shield','weapon'), component=NAME, mount=NAME,
    focuser=NAME, weapon={'oneOf':[NAME,enum(None)]}, forms=arr(FORM,3,1), provenance=PROVENANCE))
RIG = obj(dict(id=NAME, body=NAME, assembly=NAME, equipment=NAME, codex=NAME, hex_cell=NAME, filter=NAME,
    shaper={'oneOf':[NAME,enum(None)]}, color=enum('red','blue','green','white','black'),
    available_hands=I(1,2), fabrication_mount_allowance=I(1,8), form_factor=enum('handheld','worn_suit'),
    projection_range_feet=N, generalist_hp=N, armor_equipment=arr(NAME,8),
    projectors=arr(PROJECTOR,3,1), qualification_confirmed=enum(True), provenance=PROVENANCE))
SELECTION = obj(dict(projector=NAME, form={'oneOf':[NAME,enum(None)]}))
CONTROL = obj(dict(rig=NAME, selections=arr(SELECTION,3,1)))
ORDER = obj(dict(body=NAME, round=I(1,100), controls=arr(CONTROL,2,1)))
POLICY = obj(dict(scope=enum('independent_humanoid_direct_weapon_hp_test'),
    anatomy=enum('explicit_available_hands_no_automatic_anatomy_certificate_test'),
    requirements=enum('one_profile_governing_requirement_no_blanket_int_gate'),
    armor=enum('stronger_equivalent_worn_or_projected_layer_plus_native_training'),
    shield=enum('physical_direct_post_armor_post_critical_before_native_hp_guard_test'),
    shield_hp=enum('floor_generalist_reference_hp_over_six_or_three_test'),
    refresh=enum('once_at_owner_start_after_paid_upkeep_no_midturn_refresh_test'),
    reconfiguration=enum('one_action_any_installed_projectors_pay_positive_rate_difference_no_refund_test'),
    upkeep=enum('after_native_body_start_and_movement_before_controls_utilities_test'),
    fuel_failure=enum('atomic_complete_active_loadout_or_all_projections_end_test'),
    geometry=enum('declared_fitted_armor_and_shield_coverage_direct_physical_only_test')))
SCENE = obj(dict(config_version=enum(1), spatial=SPATIAL, rigs=arr(RIG,4,1), orders=arr(ORDER,64), policy=POLICY))
PLAN = deepcopy(OLD_PLAN)
PLAN['properties']['base'] = SCENE
QUERY = obj(dict(kind=enum('loadout'), rig=NAME, selections=arr(SELECTION,3)))
EVENT = obj(dict(kind=enum('hardlight_control'), id=NAME, actor=NAME, round=I(1,1000000),
    rig=NAME, selections=arr(SELECTION,3,1)))

def schema(section='plan'):
    from .hp_spatial_schema import schema as old_schema
    if section not in ('scene','plan','query'):
        raise ValueError('section: scene/plan/query')
    out = deepcopy(dict(scene=SCENE,plan=PLAN,query=QUERY)[section])
    out.update({'$schema':'https://json-schema.org/draft/2020-12/schema', '$defs':old_schema()['$defs'],
        'description':'Real separate Hardlight armor/shield/weapon projectors, shared atomic fuel and one-action controls over native HP spatial combat. Shield sequencing, refresh/rounding, fitted coverage, recipes and form qualifications are explicit experiments. No barriers, areas, detached projectiles or final shield-rule certification.'})
    return out
