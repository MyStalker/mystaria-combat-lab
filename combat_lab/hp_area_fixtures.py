"""Small conditional blast/cover controls, never catalogue balance claims."""
from copy import deepcopy
from .hp_spatial_fixtures import scene as spatial_scene

SOURCE=dict(status='experimental',source='4.2-M2a physical grenade/Stonewall numerical control; not final item ratings')


def scene(held=False,orders=True):
    spatial=spatial_scene(orders=False)
    next(p for p in spatial['bodies'] if p['body']=='foe')['position']=[6,3,0]
    for st in spatial['encounter']['strategies']:
        actor=st['actor'];body=st['body'];st.clear();st.update(kind='hold',actor=actor,body=body)
    return dict(config_version=1,spatial=spatial,
        grenades=[dict(id='blast',body='pilot',quantity=2,held=held,printed_accuracy=8,power=80,ap=10,
            variant='anti_armor',radius_cells=2,range_feet=30,qualification_confirmed=True,provenance=deepcopy(SOURCE))],
        walls=[],orders=[dict(body='pilot',round=1,grenade='blast',center=[6,4,0],draw=not held)] if orders else [],
        policy=dict(shape='closed_voxel_center_sphere_test',propagation='solid_ray_snapshot_no_body_shielding_test',
            wall_damage='armor_then_coverage_half_then_floor_test',wall_destruction='remove_whole_nonbearing_wall_only_at_zero_test',
            cockpit='preblast_closed_intact_cover_breached_bonus_test',grenade_check='shared_roll_and_confirmation_current_hp_test',
            anti_armor_half='armor_then_half_then_floor_test',timing='after_paid_movement_before_utilities_test'))


def wall(cells=None,hp=60,armor=10):
    return dict(id='stonewall',cells=cells or [[7,y,0] for y in range(1,7)],hp=hp,armor=armor,provenance=deepcopy(SOURCE))


def plan(trials=2):
    return dict(config_version=1,base=scene(),cases=[dict(label='open',changes=[])],trials=trials,seed=42,max_rounds=2,trace_trials=1,max_work=50000000)
