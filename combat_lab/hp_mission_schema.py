"""Mission sequences over hp-team-1 encounters; carryover and step rules are labeled."""
from copy import deepcopy
from .research_schema import obj,arr,enum,NAME,BOOL,PATCH
from .engineering_schema import PROVENANCE
from .hp_spatial_schema import I
from .hp_team_schema import SCENE as TEAM,LIMITS as OLD_LIMITS

ENGINE='hp-mission-1'
TYPE='hp_mission_job_v1'
MILESTONE='4.3-M3-mission-sequences'
PRESETS=('patrol','service_stop','hard_road','forced_march')
# Approved December 10, 2026: 24 miles per day on a default road, half under
# difficult conditions and a quarter under very difficult conditions.
TRAVEL_MILES_PER_DAY=24
CONDITIONS={'default_road':1,'difficult':.5,'very_difficult':.25}
# Approved November 24, 2026 gross cargo energy densities (MP per tonne).
FUEL_DENSITY={'beanstock_juice':1000,'frozen_vital_essence':10000,'industrial_codex_cargo':100000}
LIMITS=dict(OLD_LIMITS,party=8,steps=16,encounter_steps=4,repairs=8,service_pools=16,fuel_colors=6,
    mission_work=200000000,step_records=16)
N=lambda high:dict(type='number',minimum=0,maximum=high)
CHANGES=deepcopy(PATCH);CHANGES['maxItems']=64
ENCOUNTER=obj(dict(kind=enum('encounter'),label=NAME,changes=CHANGES))
TRAVEL=obj(dict(kind=enum('travel'),label=NAME,miles=dict(type='number',minimum=.5,maximum=2400),
    condition=enum(*CONDITIONS),direction=enum('outbound','return')))
REST=obj(dict(kind=enum('rest'),label=NAME,medical_attention=BOOL,provenance=PROVENANCE))
REPAIR=obj(dict(repairer=NAME,profile=NAME,machine=NAME,applications=I(1,20),mp_per_application=N(100),
    color=enum('red','blue','green','white','black'),provenance=PROVENANCE))
SERVICE=obj(dict(kind=enum('service'),label=NAME,refuel=arr(NAME,16),hex_collection=arr(NAME,16),repairs=arr(REPAIR,8)))
STEP={'oneOf':[ENCOUNTER,TRAVEL,REST,SERVICE]}
STORE=obj(dict(color=enum('red','blue','green','white','black','neutral'),amount=N(1000000)))
FUEL=obj(dict(medium=enum(*FUEL_DENSITY),stores=arr(STORE,6),provenance=PROVENANCE))
POLICY=obj(dict(carryover=enum('party_hp_shimmer_pool_stock_destroyed_hardware_and_knockout_count_only_test'),
    encounter_reset=enum('positions_statuses_conditions_fields_and_round_clocks_reset_between_encounters_test'),
    opponents=enum('encounter_local_opponent_bodies_ids_not_shared_across_encounters_test'),
    knockout=enum('hero_natural_awakening_party_waits_nonhero_defeat_unrecovered_test'),
    daytime_mp=enum('half_reservoir_per_travel_day_prorated_by_distance_start_colour_shares_test'),
    sleep=enum('declared_rest_is_one_qualifying_night_and_long_rest_test'),
    repair=enum('utility_spell_profile_power_per_application_no_maximum_change_declared_tariff_test'),
    refuel=enum('purchased_store_to_mission_start_contents_out_of_combat_no_personal_hex_test'),
    machine_travel=enum('party_machines_carried_unpowered_no_propulsion_cost_test'),
    outcome=enum('every_encounter_won_and_every_step_completed_test')))
SCENE=obj(dict(config_version=enum(1),base=TEAM,party=arr(NAME,8,1),steps=arr(STEP,16,1),fuel=FUEL,policy=POLICY))
PLAN=obj(dict(config_version=enum(1),base=SCENE,cases=arr(obj(dict(label=NAME,changes=PATCH)),4,1),
    trials=I(2,1000),seed=I(0,4294967295),max_rounds=I(1,100),trace_trials=I(0,1),max_work=I(1,LIMITS['mission_work'])))
QUERY=obj(dict(kind=enum('schedule')))
TEMPLATE=obj(dict(name=enum(*PRESETS)),required=[])

def schema(section='plan'):
    from .hp_team_schema import schema as parent
    if section not in ('scene','plan','query','template'):raise ValueError('section: scene/plan/query/template')
    out=deepcopy(dict(scene=SCENE,plan=PLAN,query=QUERY,template=TEMPLATE)[section])
    out.update({'$schema':'https://json-schema.org/draft/2020-12/schema','$defs':parent()['$defs'],
        'description':'Ordered mission steps over hp-team-1 encounters with carried party HP, Shimmer, pools, stock, destroyed hardware and knockout count. Approved travel pace, MP recovery, field repair Power, sleep recovery, knockout, fuel density and daily refuelling rules; carryover, proration, tariffs and outcome are labeled research policies. No new canon.'})
    return out
