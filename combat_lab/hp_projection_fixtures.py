"""Conditional projected-ally and programmable cover controls; no new canon."""
from copy import deepcopy
from .hp_barrier_fixtures import scene as barrier_scene,SOURCE


def scene(orders=True,cover=True,target='foe2'):
    b=barrier_scene(orders=False);spatial=b['launcher']['area']['spatial'];k=spatial['encounter']['scene']['shared']['body']['kernel']
    next(e for e in k['engineering']['entities'] if e['id']=='foe2')['team']='blue'
    # Keep both independent biological targets and an allied unoccupied machine.
    positions={'pilot':[1,5,0],'foe2':[3,5,0],'foe':[7,5,0],'mech':[1,1,0]}
    for p in spatial['bodies']:p['position']=positions[p['body']]
    next(s for s in spatial['encounter']['strategies'] if s['body']=='foe')['targets']=[target]
    tiers=[dict(id='partial',bonus=2,provenance=deepcopy(SOURCE)),dict(id='substantial',bonus=4,provenance=deepcopy(SOURCE)),
        dict(id='narrow',bonus=dict(op='if',args=[dict(op='ge',args=[dict(ref='distance_feet'),20]),6,4]),provenance=deepcopy(SOURCE))]
    feature=dict(id='screen',tier='partial',cells=[[5,5,0]],axis=0,incoming_sign=-1,partial_obstacle_confirmed=True,provenance=deepcopy(SOURCE))
    return dict(config_version=1,barrier=b,orders=[dict(body='pilot',round=1,actions=[dict(kind='activate',barrier='ward',target=target,willing_confirmed=True,mode='kinetic')])] if orders else [],
        cover=dict(tiers=tiers,features=[feature] if cover else [],ranged=[dict(body='foe',weapon='foe_attack',qualification_confirmed=True,provenance=deepcopy(SOURCE))]),
        policy=dict(anchors='self_willing_ally_or_allied_unoccupied_one_voxel_object_test',light='closed_center_rays_smoke_transparent_solids_transmit_light_test',
            continuity='every_committed_movement_path_cell_and_event_no_reattach_test',cover='qualified_partial_overlay_selected_ray_best_bonus_test',
            cover_movement='partial_overlay_does_not_change_existing_movement_test',cover_roll='direct_ranged_hit_and_confirmation_only_no_armor_or_agility_stat_test'))


def plan(trials=2):
    return dict(config_version=1,base=scene(),cases=[dict(label='projected_cover',changes=[]),dict(label='inactive_uncovered',changes=[
        dict(op='set',path=['orders'],value=[]),dict(op='set',path=['cover','features'],value=[])])],
        trials=trials,seed=20261205,max_rounds=2,trace_trials=1,max_work=50000000)


def resume_plan():
    p=plan(32);p['cases']=p['cases'][:1];p['max_rounds']=1;p['trace_trials']=0;return p
