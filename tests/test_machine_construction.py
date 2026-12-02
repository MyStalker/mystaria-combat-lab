from copy import deepcopy
import unittest
from combat_lab.machine_construction import evaluate,example,part_profile,integration,structure_check,mobility


class MachineConstructionTests(unittest.TestCase):
    def test_independent_material_and_frame_profiles(self):
        p=example();r=evaluate(p)
        self.assertEqual((r['max_hp'],r['weight'],r['capacities']['sustained']),(370,40,192))
        p['components'][0]['material']='Adamantite';r=evaluate(p)
        self.assertEqual((r['max_hp'],r['weight'],r['capacities']['sustained']),(370,64,384))
        p['components'][1]['material']='Adamantite';p['components'][1]['design']='fortress';r=evaluate(p)
        self.assertEqual((r['max_hp'],r['weight']),(1850,280))
        self.assertFalse(r['canonical_legality_certified'])

    def test_quality_vi_requires_matching_mastercraft_and_uses_actual_parts(self):
        p=example();p['components'][1]['quality']=6
        with self.assertRaisesRegex(ValueError,'Mastercraft|matching'):evaluate(p)
        p['mastercraft']=dict(orbcraft=5,anvilcant=5);r=evaluate(p)
        self.assertEqual((r['max_hp'],r['weight'],r['composite_quality']),(425,44,5.5))
        p['components'][1]['size']='handheld';self.assertEqual(evaluate(p)['max_hp'],70)

    def test_unknown_material_never_receives_universal_bonus(self):
        for material in ('Trufula','Glassweave','Skyvein','Serpent Steel'):
            p=example();p['components'][0]['material']=material
            with self.assertRaisesRegex(ValueError,'unsupported material'):evaluate(p)

    def test_duplicate_inventory_and_equivalent_plating_rejected(self):
        p=example();p['components'].append(deepcopy(p['components'][0]))
        with self.assertRaisesRegex(ValueError,'unique'):evaluate(p)
        p=example();base=dict(p['components'][1],id='plate',family='plating',quality=1,design='heavy')
        p['components'].append(base);r=evaluate(p)
        self.assertEqual(r['armor'],35);self.assertEqual(r['weight'],48)
        p['components'].append(dict(base,id='plate2'))
        with self.assertRaisesRegex(ValueError,'duplicate'):evaluate(p)

    def test_actual_controller_efficiency_no_autonomous_discount(self):
        c=example()['control']
        for capability,performance,mp in ((25,.625,8),(50,.75,4),(75,.875,2),(100,1,1),(200,1,.75),(300,1,.5),(400,1,.25)):
            r=integration(dict(c,capability=capability))
            self.assertEqual((r['performance'],r['mana_multiplier']),(performance,mp))
            self.assertEqual(r['piloting_multiplier'],.5)
        self.assertIsNone(integration(dict(c,capability=24))['mana_multiplier'])
        auto=dict(c,mode='autonomous',active_integration=False,active_piloting=False,independent_combat=True)
        self.assertEqual(integration(auto)['computation_mp'],12)
        with self.assertRaisesRegex(ValueError,'discount'):integration(dict(auto,active_integration=True))

    def test_flat_structure_checks_and_no_fictitious_cascade(self):
        r=evaluate(example());r['demands']['burst']=r['capacities']['burst']*1.25
        self.assertFalse(structure_check(r,'burst',20)['allowed'])
        self.assertEqual(structure_check(r,'burst',9,True)['hp_loss'],92)
        self.assertTrue(structure_check(r,'burst',10,True)['allowed'])
        r['demands']['burst']=r['capacities']['burst']*1.75
        self.assertFalse(structure_check(r,'burst',14,True)['allowed'])
        self.assertTrue(structure_check(r,'burst',15,True)['allowed'])
        r['demands']['burst']=r['capacities']['burst']*2.01
        self.assertFalse(structure_check(r,'burst',20,True)['allowed'])

    def test_propulsion_brackets_and_flight_cutoff(self):
        prop=dict(torque=100,speed=60,flight=True)
        for weight,speed,flight in ((50,60,True),(125,48,True),(150,39,True),(175,33,False),(200,30,False),(201,0,False)):
            r=mobility(weight,prop);self.assertEqual((r['speed'],r['flight']),(speed,flight))
        self.assertEqual(mobility(10,prop)['mp_multiplier'],.5)

    def test_task_dex_does_not_become_whole_machine_defense(self):
        p=example();part=dict(p['components'][0],id='arm',family='articulation',design='task_specialized',task='welding')
        p['components'].append(part);r=evaluate(p)
        self.assertEqual(r['dexterity'],0)
        self.assertEqual(r['components'][-1]['dexterity'],160)

    def test_strict_schema_and_no_inferred_size_scaling(self):
        p=example();p['surprise']=1
        with self.assertRaises(ValueError):evaluate(p)
        p=example();p['components'].append(dict(p['components'][0],id='act',family='actuator',size='personal'))
        with self.assertRaisesRegex(ValueError,'only sourced'):evaluate(p)

    def test_vi_plating_uses_approved_table_and_reference_weight(self):
        for material,ar,er,weight in (('Boughsteel',192,0,28),('Adamantite',304,0,70),('Nullporcelain',0,200,21)):
            p=example();p['mastercraft']=dict(orbcraft=5,anvilcant=5)
            p['components'].append(dict(p['components'][0],id='plate',family='plating',quality=6,material=material,design='heavy'))
            r=evaluate(p)
            self.assertEqual((r['armor'],r['energy_resistance'],r['weight']),(ar,er,40+weight))

    def test_handheld_frame_floors_exact_rational_product_once(self):
        p=example();p['components'][1].update(quality=2,size='handheld',design='reinforced')
        self.assertEqual(evaluate(p)['max_hp'],50)
        p['components'][1]['material']='Adamantite'
        self.assertEqual(evaluate(p)['max_hp'],100)
        p['components'][1].update(material='Reprise Bronze',design='standard')
        self.assertEqual(evaluate(p)['max_hp'],25)

    def test_peak_demand_replaces_sustained_rather_than_adding(self):
        p=example();p['components'].append(dict(p['components'][0],id='actuator',family='actuator',variant='combat'))
        p['components'].append(dict(p['components'][0],id='articulation',family='articulation'))
        r=evaluate(p)
        self.assertEqual(r['demands']['sustained'],r['weight']+12+8)
        self.assertEqual(r['demands']['burst'],r['weight']+24+8)


if __name__=='__main__':unittest.main()
