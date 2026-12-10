"""Approved Cipherlight transmission Range and Line of Light for sharing identity-free sensor contacts."""
from copy import deepcopy
from .research_schema import obj,arr,enum,NAME,BOOL
from .engineering_schema import PROVENANCE
from .hp_countersensors_schema import SCENE as COUNTER,PLAN as OLD_PLAN,OBSERVATION as SENSED,LIMITS as OLD_LIMITS,SIZES

ENGINE='hp-links-1'
TYPE='hp_links_job_v1'
MILESTONE='4.3-M1e-cipherlight-sensor-contact-links'
PRESETS=('linked_contact','blocked_link','out_of_range','concealed_source')
LIMITS=dict(OLD_LIMITS,link_devices=16,shares=8,share_recipients=7,link_records=96)
# Approved handheld broadcast working Range QI-V plus the approved QVI extension,
# and the approved module size factors miniature/handheld/personal/vehicle/industrial.
RANGES={1:100,2:300,3:1000,4:3000,5:10000,6:30000}
SIZE_FACTORS=dict(zip(SIZES,(0.25,1,3,10,30)))
CLASSES=dict(cipherlight_transmitter=('send',),cipherlight_receiver=('receive',),cipherlight_transceiver=('send','receive'))
DEVICE=obj(dict(id=NAME,actor=NAME,component=NAME,assembly=NAME,equipment=NAME,qualification_confirmed=BOOL,provenance=PROVENANCE))
SHARE=obj(dict(sender=NAME,recipients=arr(NAME,7,1),provenance=PROVENANCE))
POLICY=obj(dict(range=enum('approved_handheld_broadcast_100_300_1000_3000_10000_30000_by_quality_times_size_factor'),
    path=enum('line_of_light_closed_ray_any_wall_or_body_blocks_no_relay_test'),
    environment=enum('clear_air_full_range_smoke_transparent_test'),
    content=enum('sender_current_own_sensor_contacts_text_negligible_throughput_test'),
    timing=enum('every_recorded_sender_sample_current_round_only_no_storage_test'),
    tariff=enum('zero_action_zero_in_encounter_mp_automatic_data_link_test'),
    use=enum('relayed_contacts_select_one_investigation_step_never_attack_permission_test')))
OBSERVATION=deepcopy(SENSED)
SCENE=obj(dict(config_version=enum(1),countersensors=COUNTER,devices=arr(DEVICE,16),shares=arr(SHARE,8),investigate=arr(NAME,8),policy=POLICY))
PLAN=deepcopy(OLD_PLAN);PLAN['properties']['base']=SCENE
QUERY={'oneOf':[obj(dict(kind=enum('observation'),actor=NAME)),obj(dict(kind=enum('decision'),actor=NAME,phase=enum('movement','offense')))]}
TEMPLATE=obj(dict(name=enum(*PRESETS)),required=[])

def schema(section='plan'):
    from .hp_countersensors_schema import schema as parent
    if section not in ('scene','plan','query','template','observation'):raise ValueError('section: scene/plan/query/template/observation')
    out=deepcopy(dict(scene=SCENE,plan=PLAN,query=QUERY,template=TEMPLATE,observation=OBSERVATION)[section])
    out.update({'$schema':'https://json-schema.org/draft/2020-12/schema','$defs':parent()['$defs'],
        'description':'Actual Cipherlight Transmitter/Receiver/Transceiver modules sharing a sender\'s current identity-free sensor contacts with same-team recipients. Approved working broadcast Range, size factors and Line of Light apply; path blocking, timing, tariff and use are research policies. No relays, encryption, interception, Prismind transit, attack permission or new canon.'})
    return out
