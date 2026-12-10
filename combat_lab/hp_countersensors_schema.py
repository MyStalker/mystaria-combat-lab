"""Approved effective-concealment comparison against actual handheld sensors; open checks are tests."""
from copy import deepcopy
from .research_schema import obj,arr,enum,NAME,BOOL
from .engineering_schema import PROVENANCE
from .hp_sensors_schema import SCENE as SENSORS,PLAN as OLD_PLAN,OBSERVATION as SENSED,LIMITS as OLD_LIMITS

ENGINE='hp-countersensors-1'
TYPE='hp_countersensors_job_v1'
MILESTONE='4.3-M1d-approved-countersensor-concealment-comparison'
PRESETS=('mana_concealed','mana_outmatched','equal_tier','wrong_modality','echo_concealed')
LIMITS=dict(OLD_LIMITS,countersensors=8,target_sizes=16)
# Approved ordered size categories, indexed 0-4.
SIZES=('miniature','handheld','personal','vehicle','industrial')
MODALITIES=dict(mana='mana',acoustic='echo')
COUNTERSENSOR=obj(dict(id=NAME,owner=NAME,modality=enum(*MODALITIES),component=NAME,assembly=NAME,equipment=NAME,
    qualification_confirmed=BOOL,provenance=PROVENANCE))
TARGET=obj(dict(body=NAME,size=enum(*SIZES),provenance=PROVENANCE))
POLICY=obj(dict(tier=enum('max_zero_countersensor_quality_plus_equipment_size_minus_target_size_approved'),
    comparison=enum('higher_tier_defeats_matching_sensor_lower_favors_detection_approved'),
    equal=enum('equal_tier_even_contest_unresolved_treated_as_detected_test','equal_tier_even_contest_unresolved_treated_as_concealed_test'),
    lower=enum('lower_tier_detected_without_check_test'),
    coverage=enum('owner_body_only_matching_modality_no_projected_field_test'),
    target_size=enum('explicit_declared_body_size_category_no_footprint_inference_test'),
    tariff=enum('zero_action_zero_in_encounter_mp_while_equipped_test'),
    natural=enum('normal_vision_and_unrelated_sensors_unaffected_approved')))
OBSERVATION=deepcopy(SENSED)
SCENE=obj(dict(config_version=enum(1),sensors=SENSORS,countersensors=arr(COUNTERSENSOR,8),target_sizes=arr(TARGET,16),policy=POLICY))
PLAN=deepcopy(OLD_PLAN);PLAN['properties']['base']=SCENE
QUERY={'oneOf':[obj(dict(kind=enum('observation'),actor=NAME)),obj(dict(kind=enum('decision'),actor=NAME,phase=enum('movement','offense')))]}
TEMPLATE=obj(dict(name=enum(*PRESETS)),required=[])

def schema(section='plan'):
    from .hp_sensors_schema import schema as parent
    if section not in ('scene','plan','query','template','observation'):raise ValueError('section: scene/plan/query/template/observation')
    out=deepcopy(dict(scene=SCENE,plan=PLAN,query=QUERY,template=TEMPLATE,observation=OBSERVATION)[section])
    out.update({'$schema':'https://json-schema.org/draft/2020-12/schema','$defs':parent()['$defs'],
        'description':'Actual owner-worn countersensor modules compared with handheld Mana Sensor and Echosounder Quality using the approved effective concealment tier max(0, Quality + equipment size - target size). Higher tier defeats the matching mode. Equal-tier contests, lower-tier checks, coverage, target size declarations and tariff are research policies. Natural perception is unaffected. No holograms, Counterwave Stealth bonuses, projected fields or new canon.'})
    return out
