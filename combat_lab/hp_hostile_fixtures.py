"""Conditional contested biological anchors with native direct weapon/status sources."""
from copy import deepcopy
from .hp_interception_fixtures import scene as status_scene
from .hp_projection_fixtures import scene as weapon_scene
from .hp_barrier_fixtures import SOURCE


def scene(orders=True,status=True,source='fire',delivery='hybrid',cover=True):
    inner=status_scene(source=source,delivery=delivery,orders=False,cover=cover);p=inner['projection'];spatial=p['barrier']['launcher']['area']['spatial'];e=spatial['encounter']
    # The source/target link must be independent of the protected ally's solid body.
    next(b for b in spatial['bodies'] if b['body']=='pilot')['position']=[2,2,0]
    if not status:
        template=weapon_scene(orders=False)['barrier']['launcher']['area']['spatial']['encounter']
        e['strategies']=[deepcopy(next(t for t in template['strategies'] if t['body']==s['body'])) if s['body']=='foe' else s for s in e['strategies']]
        inner['packets']=[];p['barrier']['barriers'][0]['mode']='kinetic'
    return dict(config_version=1,interception=inner,operators=[dict(barrier='ward',attack_basis='magical_accuracy',provenance=deepcopy(SOURCE))],
        orders=[dict(body='pilot',round=1,actions=[dict(kind='hostile',barrier='ward',target='foe',mode=p['barrier']['barriers'][0]['mode'])])] if orders else [],
        policy=dict(targets='single_projector_same_team_willing_opposing_independent_biological_hostile_test',
            dc='10_plus_actual_declared_operator_attack_with_quick_minus2_and_smoke_test',save='lower_two_raw_d20_plus_native_reflex_ge_dc_no_auto_extremes_test',
            fuel='full_first_upkeep_available_to_attempt_spent_only_if_anchored_test',resisted_attempt='legal_resisted_attempt_spends_one_action_and_offensive_commitment_test',
            outgoing='actual_anchored_source_body_only_independent_damage_status_one_charge_test',continuity='stable_anchor_every_committed_route_cell_no_reattach_test',
            timing='after_movement_upkeep_before_utilities_and_offense_test',scope='direct_packets_only_no_area_collimator_or_combined_shield_order_test'))


def plan(trials=2,status=True):
    return dict(config_version=1,base=scene(status=status),cases=[dict(label='hostile',changes=[]),dict(label='inactive',changes=[dict(op='set',path=['orders'],value=[])])],
        trials=trials,seed=20261205,max_rounds=2,trace_trials=1,max_work=50000000)


def resume_plan():
    p=plan(32);p['cases']=p['cases'][:1];p['max_rounds']=1;p['trace_trials']=0;return p
