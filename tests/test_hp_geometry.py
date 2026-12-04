from copy import deepcopy
import unittest
from combat_lab.hp_geometry import Board,ray_cells
from combat_lab.hp_spatial_fixtures import column


def board(columns=(),width=6,height=4,levels=3,profile=None):
    p=dict(width=1,depth=1,height=1,travel='ground');p.update(profile or {})
    return Board(dict(width=width,height=height,levels=levels,tile_feet=5,columns=list(columns)),dict(a=p,b=dict(p)))


class GeometryTests(unittest.TestCase):
    def test_closed_supercover_keeps_corner_and_edge_contacts_in_both_directions(self):
        cells=set(ray_cells((0,0,0),(1,1,0)))
        self.assertEqual(cells,{(0,0,0),(1,0,0),(0,1,0),(1,1,0)})
        self.assertEqual(cells,set(ray_cells((1,1,0),(0,0,0))))
        self.assertEqual(len(set(ray_cells((0,0,0),(1,1,1)))),8)

    def test_real_obstacle_path_uses_longer_route_and_movement_cutoff(self):
        b=board([column(2,1,wall=3,opaque=True)])
        positions=dict(a=(0,1,0),b=(5,3,0))
        self.assertFalse(b.path('a',positions['a'],(4,1,0),positions,{'a'},20)['allowed'])
        route=b.path('a',positions['a'],(4,1,0),positions,{'a'},30)
        self.assertTrue(route['allowed']);self.assertEqual(route['distance_feet'],30)
        self.assertNotIn([2,1,0],route['path'])

    def test_difficult_ground_cost_prefers_real_cheaper_route(self):
        b=board([column(2,1,cost=4)]);p=dict(a=(0,1,0),b=(5,3,0))
        result=b.path('a',p['a'],(4,1,0),p,{'a'},40)
        self.assertEqual(result['distance_feet'],30);self.assertNotIn([2,1,0],result['path'])

    def test_wide_footprint_cannot_fit_narrow_gap_or_map_edge(self):
        b=board([column(2,y,wall=3,opaque=True) for y in (0,2,3)],profile=dict(width=2,depth=2))
        p=dict(a=(0,0,0),b=(4,2,0))
        self.assertFalse(b.path('a',p['a'],(3,0,0),p,{'a'},100)['allowed'])
        self.assertFalse(b.path('a',p['a'],(5,0,0),p,{'a'},100)['allowed'])

    def test_ground_step_climbs_one_level_and_pays_vertical_distance(self):
        b=board([column(1,0,floor=1),column(2,0,floor=1)],width=3,height=1)
        result=b.path('a',(0,0,0),(2,0,1),dict(a=(0,0,0)),{'a'},15)
        self.assertTrue(result['allowed']);self.assertEqual(result['distance_feet'],15)

    def test_flight_uses_actual_vertical_clearance_and_ceiling(self):
        b=board([column(1,0,floor=2)],width=3,height=1)
        p=dict(a=(0,0,0))
        self.assertFalse(b.path('a',p['a'],(2,0,0),p,{'a'},40)['allowed'])
        result=b.path('a',p['a'],(2,0,0),p,{'a'},30,'flight')
        self.assertTrue(result['allowed']);self.assertIn([1,0,2],result['path'])
        self.assertFalse(b.path('a',p['a'],(1,0,3),p,{'a'},40,'flight')['allowed'])

    def test_transparent_solids_allow_sight_but_block_delivery(self):
        b=board([column(2,1,wall=3,opaque=False)]);p=dict(a=(0,1,0),b=(4,1,0))
        profile=dict(range_feet=50,smoke_sense=False)
        self.assertFalse(b.delivery('a','b',profile,p,{'a','b'})['allowed'])
        self.assertTrue(b.delivery('a','b',profile,p,{'a','b'},True)['allowed'])

    def test_other_physical_bodies_block_rays(self):
        b=board();b.profiles['c']=dict(b.profiles['a']);p=dict(a=(0,1,0),b=(4,1,0),c=(2,1,0))
        self.assertFalse(b.delivery('a','b',dict(range_feet=50,smoke_sense=False),p,{'a','b'})['allowed'])

    def test_five_smoke_tiles_block_and_qualified_endpoint_exemption_is_exact(self):
        b=board([column(x,1,smoke=True) for x in range(5)]);p=dict(a=(0,1,0),b=(4,1,0))
        profile=dict(range_feet=50,smoke_sense=False)
        self.assertFalse(b.delivery('a','b',profile,p,{'a','b'})['allowed'])
        profile['smoke_sense']=True;r=b.delivery('a','b',profile,p,{'a','b'})
        self.assertTrue(r['allowed']);self.assertEqual(r['accuracy_modifier'],-6);self.assertEqual(r['smoke_tiles'],3)

    def test_range_boundary_uses_exact_squared_distance(self):
        b=board();p=dict(a=(0,0,0),b=(3,2,0))
        self.assertFalse(b.delivery('a','b',dict(range_feet=18,smoke_sense=False),p,{'a','b'})['allowed'])
        self.assertTrue(b.delivery('a','b',dict(range_feet=18.1,smoke_sense=False),p,{'a','b'})['allowed'])

    def test_duplicate_columns_and_work_exhaustion_reject(self):
        with self.assertRaises(ValueError):board([column(1,1),column(1,1)])
        b=board();b.steps=250000
        with self.assertRaisesRegex(ValueError,'budget'):b.path('a',(0,0,0),(1,0,0),dict(a=(0,0,0)),{'a'},5)


if __name__=='__main__':unittest.main()
