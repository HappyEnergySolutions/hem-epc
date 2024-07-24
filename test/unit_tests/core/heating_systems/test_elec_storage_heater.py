#!/usr/bin/env python3

"""
This module contains unit tests for the Electric Storage Heater module
"""

# Standard library imports
import unittest
from unittest.mock import MagicMock
from types import FunctionType

# Set path to include modules to be tested (must be before local imports)
from unit_tests.common import test_setup
test_setup()

# Local imports
from core.simulation_time import SimulationTime
from core.energy_supply.energy_supply import EnergySupplyConnection, EnergySupply
from core.heating_systems.elec_storage_heater import ElecStorageHeater
from core.controls.time_control import ToUChargeControl, SetpointTimeControl

class TestElecStorageHeater(unittest.TestCase):
    """ Unit tests for ElecStorageHeater class """

    def setUp(self):
        """ Create ElecStorageHeater object to be tested """

        class Zone:
            def temp_internal_air(self):
                return 20.0

        self.zone = Zone()

        self.simtime     = SimulationTime(0, 24, 1)
        self.energysupply     = EnergySupply("electricity", self.simtime)
        self.energysupplyconn = self.energysupply.connection("main")
        self.control          = SetpointTimeControl([15.0, 15.0, 15.0, 15.0, 
                                                15.0, 15.0, 15.0, 21.0, 
                                                21.0, 21.0, 21.0, 21.0, 
                                                21.0, 21.0, 21.0, 21.0,
                                                21.0, 21.0, 21.0, 21.0, 
                                                15.0, 15.0, 15.0, 15.0], self.simtime, 0, 1)
        self.charge_control   = ToUChargeControl([True, True, True, True, 
                                             True, True, True, True, 
                                             False, False, False, False,
                                             False, False, False, False, 
                                             True, True, True, True, 
                                             False, False, False, False], self.simtime, 0, 1, [ 1.0, 0.8 ])

        self.data = {
                "rated_power": 4.0,
                "rated_power_instant": 0.75,
                "air_flow_type": "fan-assisted",
                "temp_dis_safe": 60.0,
                "thermal_mass": 0.01278,
                "frac_convective": 0.7,
                "U_ins": 0.3,
                "temp_charge_cut": 15.5,
                "mass_core": 130.0,
                "c_pcore": 920.0,
                "temp_core_target": 450.0,
                "A_core": 4.0,
                "c_wall": 8.0,
                "n_wall": 0.9,
                "thermal_mass_wall": 23.0,
                "fan_pwr": 11.0,
                "n_units": 2,
                "labs_tests_400" :[
                    [85.07, 1.6],
                    [91.65, 1.6],
                    [98.73, 1.6],
                    [106.36, 1.6],
                    [114.57, 2.6],
                    [123.42, 2.62],
                    [133.25, 2.68],
                    [144.29, 2.75],
                    [156.79, 2.83],
                    [171.03, 2.92],
                    [187.41, 3.02],
                    [206.41, 3.13],
                    [228.63, 3.25],
                    [254.93, 3.4],
                    [286.52, 3.58],
                    [324.91, 3.77]
                    ],
                "labs_tests_400_fan" :[
                    [0.0, 0.0],
                    [8.31, 3.1],
                    [21.1, 3.5],
                    [34.84, 3.8],
                    [49.84, 3.5],
                    [106.53, 4.53],
                    [235.47, 4.53],
                    [347.15, 3.53],
                    [463.39, 2.53],
                    [584.73, 2.53],
                    [713.24, 0.03]
                ],
                "labs_tests_400_no_fan" :[
                    [2.62, 4.02],
                    [3.49, 4.03],
                    [4.66, 4.02],
                    [6.22, 4.03],
                    [8.31, 4.03],
                    [11.1, 4.03],
                    [14.84, 4.03],
                    [19.84, 4.03],
                    [26.53, 4.03],
                    [35.47, 4.03],
                    [47.42, 4.03],
                    [63.39, 4.03],
                    [84.73, 4.03],
                    [113.24, 4.03],
                    [151.33, 4.03],
                    [202.2, 4.03],
                    [270.15, 6.03],
                    [470.15, 6.03],
                    [570.15, 6.03],
                    [670.15, 6.03]
                ],
            "temp_charge_cut_delta" : [ -1.2, 
                                        -0.6, 
                                         0.0, 
                                         0.6,
                                         1.2,
                                         1.2,
                                         1.2,
                                         1.2,
                                         0.6,
                                         0.0,
                                        -0.6,
                                        -1.2
                                     ]
            }

        self.elecstorageheater = ElecStorageHeater(self.data['rated_power'],
                                               self.data['rated_power_instant'],
                                               self.data['air_flow_type'],
                                               self.data['temp_dis_safe'],
                                               self.data['thermal_mass'],
                                               self.data['frac_convective'],
                                               self.data['U_ins'],
                                               self.data['temp_charge_cut'],
                                               self.data['mass_core'],
                                               self.data['c_pcore'],
                                               self.data['temp_core_target'],
                                               self.data['A_core'],
                                               self.data['c_wall'],
                                               self.data['n_wall'],
                                               self.data['thermal_mass_wall'],
                                               self.data['fan_pwr'],
                                               self.data['n_units'],
                                               self.zone,
                                               self.energysupplyconn,
                                               self.simtime,
                                               self.control,
                                               self.charge_control,
                                               self.data['labs_tests_400'],
                                               self.data['labs_tests_400_fan'],
                                               self.data['labs_tests_400_no_fan'],
                                               self.data['temp_charge_cut_delta']
                                               )

    def test_demand_energy(self):
        """ Test that ElecStorageHeater object returns correct energy supplied """
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(
                    round(self.elecstorageheater.demand_energy([4.69, 3.59, 4.26, 2.82, 
                                                                0.31, 3.72, 2.11, 6.55, 
                                                                7.59, 7.55, 4.52, 2.92, 
                                                                3.42, 5.83, 4.26, 3.63, 
                                                                4.38, 5.34, 4.65, 3.85, 
                                                                0, 1.86, 2.27, 2.62 ][t_idx]), 2),
                    [3.18, 2.93, 2.71, 2.49,
                     0.31, 2.26, 2.11, 2.03,
                     1.95, 1.9, 1.86, 1.81,
                     1.77, 1.73, 1.7, 1.67,
                     1.65, 1.63, 1.61, 1.6,
                     0.02, 1.58, 1.57, 1.56][t_idx],
                    "incorrect energy supplied returned",
                    )
                
    def test_convert_to_kwh(self):
        '''Check conversion of power value supplied to the correct energy unit'''

        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(self.elecstorageheater._ElecStorageHeater__convert_to_kwh(
                                            power = 100.0,
                                            timestep = 1),
                                 0.2)
    
    def test_temp_charge_cut_corr(self):
        ''' Check correction of nominal/json temp_charge_cut with monthly table.
            This function will most likely be superseded when the Electric Storage methodology 
            is upgraded to consider more realistic manufacturers' controls and corresponding
            unit_test will be deprecated.  '''
    
        self.assertAlmostEqual(self.elecstorageheater._ElecStorageHeater__temp_charge_cut_corr(),14.3)
    
    def test_electric_charge(self):                
        '''  Check calculated power required for unit with internal air temp > coreccted temp_charge_cut'''
    
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(self.elecstorageheater._ElecStorageHeater__electric_charge(
                                                time =[1,2,1,2,1,1,2,1,2,1,1,2,1,2,1,1,2,1,2,1,1,2,1,2][t_idx], 
                                                t_core = [50.0,60.0,30.0,20.0,50.0,60.0,30.0,20.0,50.0,60.0,30.0,
                                                          20.0,50.0,60.0,30.0,20.0,50.0,60.0,30.0,20.0,50.0,60.0,
                                                          30.0,20.0][t_idx]),
                                        [0.0,0.0,0.0,0.0,0.0,0.0,0,0.0,0.0,0.0,0.0,0.0,0.0,
                                         0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0][t_idx])
    
        # Check calculated power required for unit with increased temp_charge_cut
        self.data_temp_charge_cut = {
                            "rated_power": 4.0,
                            "rated_power_instant": 0.75,
                            "air_flow_type": "fan-assisted",
                            "temp_dis_safe": 60.0,
                            "thermal_mass": 0.01278,
                            "frac_convective": 0.7,
                            "U_ins": 0.3,
                            "temp_charge_cut": 25.5,
                            "mass_core": 130.0,
                            "c_pcore": 920.0,
                            "temp_core_target": 450.0,
                            "A_core": 4.0,
                            "c_wall": 8.0,
                            "n_wall": 0.9,
                            "thermal_mass_wall": 23.0,
                            "fan_pwr": 11.0,
                            "n_units": 2
                            }
    
        self.elecstorageheater_temp_cahrge_cut = ElecStorageHeater(self.data_temp_charge_cut['rated_power'],
                                               self.data_temp_charge_cut['rated_power_instant'],
                                               self.data_temp_charge_cut['air_flow_type'],
                                               self.data_temp_charge_cut['temp_dis_safe'],
                                               self.data_temp_charge_cut['thermal_mass'],
                                               self.data_temp_charge_cut['frac_convective'],
                                               self.data_temp_charge_cut['U_ins'],
                                               self.data_temp_charge_cut['temp_charge_cut'],
                                               self.data_temp_charge_cut['mass_core'],
                                               self.data_temp_charge_cut['c_pcore'],
                                               self.data_temp_charge_cut['temp_core_target'],
                                               self.data_temp_charge_cut['A_core'],
                                               self.data_temp_charge_cut['c_wall'],
                                               self.data_temp_charge_cut['n_wall'],
                                               self.data_temp_charge_cut['thermal_mass_wall'],
                                               self.data_temp_charge_cut['fan_pwr'],
                                               self.data_temp_charge_cut['n_units'],
                                               self.zone,
                                               self.energysupplyconn,
                                               self.simtime,
                                               self.control,
                                               self.charge_control,
                                               self.data['labs_tests_400'],
                                               self.data['labs_tests_400_fan'],
                                               self.data['labs_tests_400_no_fan'],
                                               self.data['temp_charge_cut_delta'])
    
    
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(self.elecstorageheater_temp_cahrge_cut._ElecStorageHeater__electric_charge(
                                                time =[1,2,1,2,1,1,2,1,2,1,1,2,1,2,1,1,2,1,2,1,1,2,1,2][t_idx], 
                                                t_core = [50.0,60.0,30.0,20.0,50.0,60.0,30.0,20.0,50.0,60.0,30.0,
                                                          20.0,50.0,60.0,30.0,20.0,50.0,60.0,30.0,20.0,50.0,60.0,
                                                          30.0,20.0][t_idx]),
                                        [4000.0,4000.0,4000.0,4000.0,4000.0,4000.0,4000.0,4000.0,0.0,0.0,0.0,0.0,0.0,
                                         0.0,0.0,0.0,4000.0,4000.0,4000.0,4000.0,0.0,0.0,0.0,0.0][t_idx])

    def test_energy_output_min(self):
        self.assertAlmostEqual(self.elecstorageheater.energy_output_min(), 0.3329103058249916)

    def test_lab_test_ha(self):
        '''This function to be deprecated with change in manufacturer data.Unit test also to change'''
        
        self.assertAlmostEqual(self.elecstorageheater.\
                                   _ElecStorageHeater__lab_test_ha(t_core_rm_diff =100.0),
                                   4.411356500264597)
    
    def test_calulate_q_dis(self):
    
        # Check with varing values of q_dis_modo
        self.assertAlmostEqual(self.elecstorageheater.\
                                   _ElecStorageHeater__calulate_q_dis(time = 1,
                                                                      t_core = 30.0,
                                                                      q_out_wall = 10.0, 
                                                                      q_dis_modo = 0),
                                0.0)
    
        self.assertAlmostEqual(self.elecstorageheater.\
                                   _ElecStorageHeater__calulate_q_dis(time = 1,
                                                                      t_core = 30.0,
                                                                      q_out_wall = 10.0, 
                                                                      q_dis_modo = 'max'),
                              31.528537920250198)
    
        self.assertAlmostEqual(self.elecstorageheater.\
                                   _ElecStorageHeater__calulate_q_dis(time = 1,
                                                                      t_core = 30.0,
                                                                      q_out_wall = 10.0, 
                                                                      q_dis_modo = 30.0),
                               20.0)
    
    def test_return_q_released(self):
    
        new_temp_core_and_wall =[150, 50] 
        q_released = 270.0
        q_dis = 150.0
        q_in = 0.0
        timestep = 1
        time = 3600
        q_instant = 0.0
        # When self.__air_flow_type == AirFlowType.FAN_ASSISTED and q_dis > 0:
        self.assertAlmostEqual(self.elecstorageheater.\
                                   _ElecStorageHeater__return_q_released(new_temp_core_and_wall,
                                                                         q_released,
                                                                         q_dis,
                                                                         q_in,
                                                                         timestep,
                                                                         time,
                                                                         q_instant),
                            0.54)
        #Assert the demand_energy function is called once
        self.energysupplyconn = MagicMock()
        
        self.elecstorageheater = ElecStorageHeater(self.data['rated_power'],
                                               self.data['rated_power_instant'],
                                               self.data['air_flow_type'],
                                               self.data['temp_dis_safe'],
                                               self.data['thermal_mass'],
                                               self.data['frac_convective'],
                                               self.data['U_ins'],
                                               self.data['temp_charge_cut'],
                                               self.data['mass_core'],
                                               self.data['c_pcore'],
                                               self.data['temp_core_target'],
                                               self.data['A_core'],
                                               self.data['c_wall'],
                                               self.data['n_wall'],
                                               self.data['thermal_mass_wall'],
                                               self.data['fan_pwr'],
                                               self.data['n_units'],
                                               self.zone,
                                               self.energysupplyconn,
                                               self.simtime,
                                               self.control,
                                               self.charge_control,
                                               self.data['labs_tests_400'],
                                               self.data['labs_tests_400_fan'],
                                               self.data['labs_tests_400_no_fan'],
                                               self.data['temp_charge_cut_delta'])
        self.elecstorageheater._ElecStorageHeater__return_q_released(new_temp_core_and_wall,
                                                                         q_released,
                                                                         q_dis,
                                                                         q_in,
                                                                         timestep,
                                                                         time,
                                                                         q_instant)
        self.elecstorageheater.\
                _ElecStorageHeater__energy_supply_conn.demand_energy.assert_called_once()
    
    def test_heat_balance(self):
        ''' Check the heat balance'''
        # Check when q_dis_modo = 0
        self.assertEqual(self.elecstorageheater.\
                _ElecStorageHeater__heat_balance(temp_core_and_wall = [50, 20],
                                                 time = 1,
                                                 q_dis_modo=0),
                ([-0.00028639709275128953, 1.4892648823067056], 0.0, 0, 0.0))
    
        # Check when q_dis_modo >0
        self.assertEqual(self.elecstorageheater.\
                _ElecStorageHeater__heat_balance(temp_core_and_wall = [50, 20],
                                                 time = 1,
                                                 q_dis_modo=10),
                ([-0.0003784243265996023, 1.5330238896222799], 10.0, 10.0, 0.0))
    
    def test_func_core_temperature_change_rate(self):
    
        func = self.elecstorageheater._ElecStorageHeater__func_core_temperature_change_rate(10.0)
    
        self.assertIsInstance(func, FunctionType)
        self.assertTrue(func.__name__ == "<lambda>")
    
        func = self.elecstorageheater._ElecStorageHeater__func_core_temperature_change_rate('max')
    
        self.assertIsInstance(func, FunctionType)
        self.assertTrue(func.__name__ == "<lambda>")
    
    def test_calculate_sol_and_q_released(self):
        # Check when q_dis_modo >0
        new_temp_core_and_wall, q_released, q_dis, q_in = self.elecstorageheater.\
                                        _ElecStorageHeater__calculate_sol_and_q_released(time_range =[0,1],
                                                                                        temp_core_and_wall = [30.0,20.0],
                                                                                        q_dis_modo = 5.0)
        self.assertEqual(new_temp_core_and_wall[0],29.999878878588923)
        self.assertEqual(new_temp_core_and_wall[1],20.412440033226634)
        self.assertEqual(q_released, 5.0)
        self.assertEqual(q_dis, 1.3949215581362227)
        self.assertEqual(q_in, 0.0)
    
        # Check when q_dis_modo = 0.0
        new_temp_core_and_wall, q_released, q_dis, q_in = self.elecstorageheater.\
                                        _ElecStorageHeater__calculate_sol_and_q_released(time_range =[0,1],
                                                                                        temp_core_and_wall = [30.0,20.0],
                                                                                        q_dis_modo = 0)
        self.assertEqual(new_temp_core_and_wall[0],29.999906574952163)
        self.assertEqual(new_temp_core_and_wall[1],20.400743694957278)
        self.assertEqual(q_released, 3.512934201230479)
        self.assertEqual(q_dis, 0.0)
        self.assertEqual(q_in, 0.0)
        
        # Check when q_dis_modo = max
        new_temp_core_and_wall, q_released, q_dis, q_in = self.elecstorageheater.\
                                        _ElecStorageHeater__calculate_sol_and_q_released(time_range =[0,1],
                                                                                        temp_core_and_wall = [30.0,20.0],
                                                                                        q_dis_modo = 'max')
        self.assertEqual(new_temp_core_and_wall[0],29.999640281569047)
        self.assertEqual(new_temp_core_and_wall[1],20.412434782888873 )
        self.assertEqual(q_released, 35.13232842341921)
        self.assertEqual(q_dis, 31.52729128477771)
        self.assertEqual(q_in, 0.0)
