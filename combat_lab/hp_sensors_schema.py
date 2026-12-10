"""Sourced handheld Mana Sensor and Echosounder contacts; unresolved tariffs are tests."""
from copy import deepcopy
from .research_schema import obj,arr,enum,NAME,BOOL
from .engineering_schema import PROVENANCE
from .hp_spatial_schema import I,POSITION
from .hp_tactics_schema import PROFILE
from .hp_planning_schema import SCENE as PLANNING,PLAN as OLD_PLAN,OBSERVATION as PLANNED,LIMITS as OLD_LIMITS

ENGINE='hp-sensors-1'
TYPE='hp_sensors_job_v1'
MILESTONE='4.3-M1c-sourced-mana-and-echo-sensor-contacts'
PRESETS=('mana_contact','mana_wall','echo_contact','echo_low_quality')
LIMITS=dict(OLD_LIMITS,sensors=8,contacts_per_sample=15,contact_records=96)
# Approved handheld working references, Quality I-V plus the approved VI extension.
# Junk (0) has no sourced detection range and rejects.
RANGES=dict(mana={1:10,2:20,3:40,4:80,5:160,6:320},echo={1:30,2:60,3:120,4:240,5:480,6:960})
CLASSES=dict(mana=('mana_sensor',),echo=('acoustic_sensor','sonic_projector'))
CONTACT=obj(dict(position=POSITION,profile=PROFILE,family=enum('mana','echo'),sensor=NAME,observed_round=I(0,100)))
SENSOR=obj(dict(id=NAME,actor=NAME,family=enum('mana','echo'),assembly=NAME,equipment=NAME,sensor=NAME,
    projector={'oneOf':[NAME,enum(None)]},orb=NAME,qualification_confirmed=BOOL,provenance=PROVENANCE))
POLICY=obj(dict(ranges=enum('approved_handheld_mana_10_20_40_80_160_320_echo_30_60_120_240_480_960_by_matched_quality'),
    echo_detail=enum('echosounder_quality_iii_plus_reports_hidden_bodies_lower_quality_no_body_contacts'),
    mana_targets=enum('bodies_owning_actual_mp_pools_only_no_inferred_natural_mana_test'),
    obstruction=enum('closed_rays_any_wall_or_body_blocks_smoke_transparent_test'),
    tariff=enum('zero_action_zero_in_encounter_mp_own_phase_samples_pending_activation_interval_and_action_tariff_test'),
    hardware=enum('matched_quality_owned_equipped_handheld_sensor_orb_and_echo_projector_test'),
    identity=enum('position_and_footprint_only_no_identity_faction_or_targetable_test'),
    use=enum('unexplained_current_contact_one_step_investigation_no_attack_permission_test'),
    disruption=enum('sonic_acoustic_scramble_disables_echo_mana_unaffected')))
OBSERVATION=obj(dict(planning=PLANNED,contacts=arr(CONTACT,15)))
SCENE=obj(dict(config_version=enum(1),planning=PLANNING,sensors=arr(SENSOR,8),investigate=arr(NAME,8),policy=POLICY))
PLAN=deepcopy(OLD_PLAN);PLAN['properties']['base']=SCENE
QUERY={'oneOf':[obj(dict(kind=enum('observation'),actor=NAME)),obj(dict(kind=enum('decision'),actor=NAME,phase=enum('movement','offense')))]}
TEMPLATE=obj(dict(name=enum(*PRESETS)),required=[])

def schema(section='plan'):
    from .hp_planning_schema import schema as parent
    if section not in ('scene','plan','query','template','observation'):raise ValueError('section: scene/plan/query/template/observation')
    out=deepcopy(dict(scene=SCENE,plan=PLAN,query=QUERY,template=TEMPLATE,observation=OBSERVATION)[section])
    out.update({'$schema':'https://json-schema.org/draft/2020-12/schema','$defs':parent()['$defs'],
        'description':'Actual handheld Mana Sensor and Echosounder hardware producing identity-free position contacts for one-step investigation. Ranges, Echosounder detail tiers, the Mana Sensor wall limit and Sonic acoustic disruption follow approved canon; matched hardware, operating tariff, conservative Echosounder wall/body obstruction and contact use are research policies. No attack permission, countersensors, sensor fusion, machine feeds, racial INT or new canon.'})
    return out
