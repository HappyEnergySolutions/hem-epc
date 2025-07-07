#!/usr/bin/env python3

"""
This module contains unit tests for the heat_pump module
"""

# Standard library imports
import copy
import unittest
from unittest.mock import patch,MagicMock, ANY

# Set path to include modules to be tested (must be before local imports)
from unit_tests.common import test_setup
import io
test_setup()

# Local imports
from hem_core.heating_systems.heat_pump import \
    HeatPumpTestData, SourceType, SinkType,\
    interpolate_exhaust_air_heat_pump_test_data, \
    HeatPump, HeatPumpServiceWater, HeatPumpServiceSpace, \
    HeatPumpServiceSpaceWarmAir, BackupCtrlType, HeatPump_HWOnly,\
    HeatPumpService
from hem_core.units import Celcius2Kelvin
from hem_core.water_heat_demand.cold_water_source import ColdWaterSource
from hem_core.simulation_time import SimulationTime
from hem_core.external_conditions import ExternalConditions
from hem_core.energy_supply.energy_supply import EnergySupply, EnergySupplyConnection
from hem_core.heating_systems.boiler import Boiler, \
    BoilerServiceWaterCombi,BoilerServiceSpace
from hem_core.controls.time_control import SetpointTimeControl, OnOffTimeControl
from hem_core.simulation_time import SimulationTime
from hem_core.material_properties import WATER, MaterialProperties
from hem_core.heating_systems.heat_pump import BufferTank
from hem_core.heating_systems import ServiceType

from hem_core.input_output.enums import (
    HeatSourceLocation,
)

from hem_core.input_output.enums import (
    FuelType
)

class Test_BufferTank(unittest.TestCase):
    """ Unit tests for BufferTank class """

    def setUp(self):
        """ Create BufferTank object to be tested """
        self.simtime     = SimulationTime(0, 8, 1)
        self.buffertank = BufferTank(1.68, 50, 15, 0.040, 2, self.simtime, WATER, True)
        # emitters data needed to run buffer tank calculations
        self.emitters_data_for_buffer_tank = [
                {'temp_emitter_req': 43.32561228292832, 'power_req_from_buffer_tank': 6.325422354229758, 'design_flow_temp': 55, 'target_flow_temp': 48.54166666666667, 'temp_rm_prev': 22.488371468978006, 'variable_flow': True, 'min_flow_rate': 0.05, 'max_flow_rate': 0.3, 'temp_diff_emit_dsgn': 10.0},
                {'temp_emitter_req': 30.778566169260767, 'power_req_from_buffer_tank': 4.036801431329545, 'design_flow_temp': 55, 'target_flow_temp': 48.54166666666667, 'temp_rm_prev': 22.61181775388348, 'variable_flow': True, 'min_flow_rate': 0.05, 'max_flow_rate': 0.3, 'temp_diff_emit_dsgn': 10.0},
                {'temp_emitter_req': 50.248361664005266, 'power_req_from_buffer_tank': 8.808940459526795, 'design_flow_temp': 55, 'target_flow_temp': 49.375, 'temp_rm_prev': 17.736483875769345, 'variable_flow': True, 'min_flow_rate': 0.05, 'max_flow_rate': 0.3, 'temp_diff_emit_dsgn': 10.0},
                {'temp_emitter_req': 30.723032018863076, 'power_req_from_buffer_tank': 6.444185473658857, 'design_flow_temp': 55, 'target_flow_temp': 49.375, 'temp_rm_prev': 16.85636993835381, 'variable_flow': True, 'min_flow_rate': 0.05, 'max_flow_rate': 0.3, 'temp_diff_emit_dsgn': 10.0},
                {'temp_emitter_req': 29.646908204800425, 'power_req_from_buffer_tank': 5.00550934831923, 'design_flow_temp': 55, 'target_flow_temp': 48.75, 'temp_rm_prev': 17.22290169647781, 'variable_flow': True, 'min_flow_rate': 0.05, 'max_flow_rate': 0.3, 'temp_diff_emit_dsgn': 10.0},
                {'temp_emitter_req': 30.42417311801241, 'power_req_from_buffer_tank': 2.5923631086027457, 'design_flow_temp': 55, 'target_flow_temp': 48.22916666666667, 'temp_rm_prev': 21.897823675853978, 'variable_flow': True, 'min_flow_rate': 0.05, 'max_flow_rate': 0.3, 'temp_diff_emit_dsgn': 10.0},
                {'temp_emitter_req': 39.38823309970535, 'power_req_from_buffer_tank': 1.9107311055974638, 'design_flow_temp': 55, 'target_flow_temp': 48.4375, 'temp_rm_prev': 22.36470513987037, 'variable_flow': True, 'min_flow_rate': 0.05, 'max_flow_rate': 0.3, 'temp_diff_emit_dsgn': 10.0},
                {'temp_emitter_req': 28.934946810199524, 'power_req_from_buffer_tank': 1.711635686322881, 'design_flow_temp': 55, 'target_flow_temp': 48.4375, 'temp_rm_prev': 22.425363294403255, 'variable_flow': True, 'min_flow_rate': 0.05, 'max_flow_rate': 0.3, 'temp_diff_emit_dsgn': 10.0}
        ]

    def test_buffer_loss(self):
        """ Test the buffer loss over the simulation time """
        # temperatures required to calculate buffer tank thermal losses
        temp_ave_buffer = [
                            42.13174056962889,
                            39.15850036184071,
                            47.90592627854362,
                            46.396261107092855,
                            44.393784168519964,
                            41.113688636784985,
                            38.05323632350841,
                            34.94802876725388,
                            37.658992822855524,
                            34.3155583742916,
                            ]       
        temp_rm_prev = [
                            22.503414923272768,
                            22.629952417028925,
                            18.606533490587633,
                            17.3014761483025,
                            16.89603650204302,
                            22.631060393299737,
                            22.434635318905773,
                            22.736995736582873,
                            22.603763288379653,
                            22.89241467168529
                            ]       
        # Expected results
        heat_loss_buffer_kWh = [
                            0.01620674285529469,
                            0.0063519154341823356,
                            0.025287016057516827,
                            0.010785181618173873,
                            0.009663116173139813,
                            0.0066316051216787795,
                            0.01324052174653832,
                            0.005063009401174876
                            ]
        flow_temp_increase_due_to_buffer = [
                            3.952751095382638,
                            6.140725209053976,
                            1.5784508035116716,
                            3.8392108282420097,
                            5.2146182138439485,
                            7.521641387569073,
                            7.370102324208936,
                            6.569653721125626
                            ]
        expected_thermal_losses = [
                            0.015266475502721427,
                            0.012855537290409166,
                            0.022788416612854655,
                            0.02262927719017028,
                            0.02138713707392651,
                            0.014375377522710748,
                            0.012147800781357604,
                            0.00949747013496634        
                            ]       
        expected_internal_gains = [
                            24.31011428294203,
                            9.527873151273504,
                            37.93052408627524,
                            16.17777242726081,
                            14.494674259709718,
                            9.947407682518168,
                            19.86078261980748,
                            7.594514101762314
                            ]
        
        # Simulate updating buffer loss over time
        for t_idx, _, _ in self.simtime:
            buffer_results = self.buffertank.calc_buffer_tank("test service",self.emitters_data_for_buffer_tank[t_idx])
            internal_gains = self.buffertank.internal_gains()
            thermal_losses = self.buffertank.thermal_losses(temp_ave_buffer[t_idx],temp_rm_prev[t_idx])

            with self.subTest(i=t_idx):
                self.assertAlmostEqual(
                    buffer_results[t_idx]['heat_loss_buffer_kWh'],
                    heat_loss_buffer_kWh[t_idx],
                    msg=f"Incorrect buffer loss at timestep {t_idx}"
                )

            with self.subTest(i=t_idx):
                self.assertAlmostEqual(
                    buffer_results[t_idx]['flow_temp_increase_due_to_buffer'],
                    flow_temp_increase_due_to_buffer[t_idx],
                    msg=f"Incorrect flow temperature increase due to buffer at timestep {t_idx}"
                )

            with self.subTest(i=t_idx):
                self.assertAlmostEqual(
                    thermal_losses,
                    expected_thermal_losses[t_idx],
                    msg=f"Incorrect buffer tank thermal losses at timestep {t_idx}"
                )

            with self.subTest(i=t_idx):
                self.assertAlmostEqual(
                    internal_gains,
                    expected_internal_gains[t_idx],
                    msg=f"Incorrect buffer tank internal gains at timestep {t_idx}"
                )
                
    def test_update_buffer_loss(self):
        self.buffertank.update_buffer_loss(5)
        self.assertEqual(self.buffertank.get_buffer_loss(), 5)
        
    def test_calc_buffer_tank_over_max_flow(self):
        """ Test calc_buffer_tank returns the correct values with hp_flow above max_flow_rate """
        data = self.emitters_data_for_buffer_tank[0]
        
        data["max_flow_rate"] = 0.1
        
        results = self.buffertank.calc_buffer_tank("new_service", data)[0]
        
        self.assertEqual(results['service_name'], 'new_service_buffer_tank')
        self.assertAlmostEqual(results['power_req_from_buffer_tank'], 6.325422354229758)
        self.assertAlmostEqual(results['temp_emitter_req'], 43.32561228292832)
        self.assertAlmostEqual(results['buffer_emitter_circ_flow_rate'], 15)
        self.assertAlmostEqual(results['flow_temp_increase_due_to_buffer'], 9.109608401991274)
        self.assertAlmostEqual(results['pump_power_at_flow_rate'], 0.04)
        self.assertAlmostEqual(results['heat_loss_buffer_kWh'], 0.01620674285529469)
        
    def test_calc_buffer_tank_over_variable_flow(self):
        """ Test calc_buffer_tank returns the correct values with variable flow """
        data = self.emitters_data_for_buffer_tank[0]
        
        data["variable_flow"] = False
        
        results = self.buffertank.calc_buffer_tank("new_service", data)[0]
        
        self.assertEqual(results['service_name'], 'new_service_buffer_tank')
        self.assertAlmostEqual(results['power_req_from_buffer_tank'], 6.325422354229758)
        self.assertAlmostEqual(results['temp_emitter_req'], 43.32561228292832)
        self.assertAlmostEqual(results['buffer_emitter_circ_flow_rate'], 15)
        self.assertAlmostEqual(results['flow_temp_increase_due_to_buffer'], 24.26646570859991)
        self.assertAlmostEqual(results['pump_power_at_flow_rate'], 0.04)
        self.assertAlmostEqual(results['heat_loss_buffer_kWh'], 0.01620674285529469)

    def test_calc_buffer_tank_no_power_req(self):
        """ Test calc_buffer_tank returns the correct values with 0 req from buffer tank """
        data = self.emitters_data_for_buffer_tank[0]
        
        data["power_req_from_buffer_tank"] = 0
        
        results = self.buffertank.calc_buffer_tank("new_service", data)[0]
        
        self.assertEqual(results['service_name'], 'new_service_buffer_tank')
        self.assertAlmostEqual(results['power_req_from_buffer_tank'], 0)
        self.assertAlmostEqual(results['temp_emitter_req'], 43.32561228292832)
        self.assertAlmostEqual(results['buffer_emitter_circ_flow_rate'], 15)
        self.assertAlmostEqual(results['flow_temp_increase_due_to_buffer'], 0)
        self.assertAlmostEqual(results['pump_power_at_flow_rate'], 0)
        self.assertAlmostEqual(results['heat_loss_buffer_kWh'], -0.0034909555869828933)
        
    def test_calc_buffer_tank_over_emitter_flow(self):
        """ Test calc_buffer_tank throws when over the emitter flow """
        data = self.emitters_data_for_buffer_tank[0]
        
        data["variable_flow"] = False
        data["max_flow_rate"] = 5
        data["min_flow_rate"] = 10
        
        with self.assertRaises(SystemExit):
            self.buffertank.calc_buffer_tank("new_service", data)[0]
            
    def test_calc_buffer_tank_detailed_results(self):
        """ Test that calc_buffer_tank updates detailed_results with the results """
        data = self.emitters_data_for_buffer_tank[0]
        
        self.buffertank.calc_buffer_tank("new_service", data)[0]
        
        results = self.buffertank._BufferTank__detailed_results
        
        self.assertEqual(len(results), 1)
        self.assertEqual(len(results[0]), 1)
        
        self.assertEqual(results[0][0]['service_name'], 'new_service_buffer_tank')
        self.assertAlmostEqual(results[0][0]['power_req_from_buffer_tank'], 6.325422354229758)
        self.assertAlmostEqual(results[0][0]['temp_emitter_req'], 43.32561228292832)
        self.assertAlmostEqual(results[0][0]['buffer_emitter_circ_flow_rate'], 15)
        self.assertAlmostEqual(results[0][0]['flow_temp_increase_due_to_buffer'], 3.952751095382638)
        self.assertAlmostEqual(results[0][0]['pump_power_at_flow_rate'], 0.04)
        self.assertAlmostEqual(results[0][0]['heat_loss_buffer_kWh'], 0.01620674285529469)
            
class TestHeatPumpFreeFunctions(unittest.TestCase):
    """ Unit tests for free functions in heat_pump module """

    def test_interpolate_exhaust_air_heat_pump_test_data(self):
        """ Test interpolation of exhaust air heat pump test data """
        data_eahp = [
            {
                "air_flow_rate": 100.0,
                "test_letter": "A",
                "capacity": 5.0,
                "cop": 2.0,
                "degradation_coeff": 0.9,
                "design_flow_temp": 55,
                "temp_outlet": 55,
                "temp_source": 20,
                "temp_test": -7,
                "eahp_mixed_ext_air_ratio": 0.25
            },
            {
                "air_flow_rate": 200.0,
                "test_letter": "A",
                "capacity": 6.0,
                "cop": 2.5,
                "degradation_coeff": 0.95,
                "design_flow_temp": 55,
                "temp_outlet": 55,
                "temp_source": 20,
                "temp_test": -7,
                "eahp_mixed_ext_air_ratio": 0.75
            },
            {
                "air_flow_rate":100.0,
                "test_letter": "B",
                "capacity": 5.5,
                "cop": 2.4,
                "degradation_coeff": 0.92,
                "design_flow_temp": 35,
                "temp_outlet": 34,
                "temp_source": 20,
                "temp_test": 2,
                "eahp_mixed_ext_air_ratio": 0.25
            },
            {
                "air_flow_rate": 200.0,
                "test_letter": "B",
                "capacity": 6.0,
                "cop": 3.0,
                "degradation_coeff": 0.98,
                "design_flow_temp": 35,
                "temp_outlet": 34,
                "temp_source": 20,
                "temp_test": 2,
                "eahp_mixed_ext_air_ratio": 0.75
            },
        ]
        data_eahp_interpolated = [
            {
                "test_letter": "A",
                "capacity": 5.4,
                "cop": 2.2,
                "degradation_coeff": 0.92,
                "design_flow_temp": 55,
                "temp_outlet": 55,
                "temp_source": 20,
                "temp_test": -7,
                "ext_air_ratio": 0.45
            },
            {
                "test_letter": "B",
                "capacity": 5.7,
                "cop": 2.64,
                "degradation_coeff": 0.9440000000000001,
                "design_flow_temp": 35,
                "temp_outlet": 34,
                "temp_source": 20,
                "temp_test": 2,
                "ext_air_ratio": 0.45
            },
        ]
        source_type = SourceType.from_string('ExhaustAirMixed')
        lowest_air_flow_rate_in_test_data, data_eahp_func_result \
            = interpolate_exhaust_air_heat_pump_test_data(140.0, data_eahp, source_type)

        self.assertEqual(
            lowest_air_flow_rate_in_test_data,
            100.0,
            "incorrect lowest air flow rate identified",
            )

        self.maxDiff = None
        self.assertEqual(
            data_eahp_func_result,
            data_eahp_interpolated,
            "incorrect interpolation of exhaust air heat pump test data",
            )
        
        # Test for warning when different test points provided for different air flow rates
        with patch('builtins.print') as mock_print:
            data_eahp[1]["temp_source"] = 21
            interpolate_exhaust_air_heat_pump_test_data(140.0, data_eahp, source_type)
            mock_print.assert_called_once_with("Warning: Different test points have been provided for different air flow rates")


# Before defining the code to run the tests, we define the data to be parsed
# and the sorted/processed data structure it should be transformed into. Note
# that the data for design flow temp of 55 has an extra record (test letter F2)
# to test that the code can handle more than 2 records with the same temp_test
# value properly. This probably won't occur in practice.
data_unsorted = [
    {
        "test_letter": "A",
        "capacity": 8.4,
        "cop": 4.6,
        "degradation_coeff": 0.90,
        "design_flow_temp": 35,
        "temp_outlet": 34,
        "temp_source": 0,
        "temp_test": -7
    },
    {
        "test_letter": "B",
        "capacity": 8.3,
        "cop": 4.9,
        "degradation_coeff": 0.90,
        "design_flow_temp": 35,
        "temp_outlet": 30,
        "temp_source": 0,
        "temp_test": 2
    },
    {
        "test_letter": "C",
        "capacity": 8.3,
        "cop": 5.1,
        "degradation_coeff": 0.90,
        "design_flow_temp": 35,
        "temp_outlet": 27,
        "temp_source": 0,
        "temp_test": 7
    },
    {
        "test_letter": "D",
        "capacity": 8.2,
        "cop": 5.4,
        "degradation_coeff": 0.95,
        "design_flow_temp": 35,
        "temp_outlet": 24,
        "temp_source": 0,
        "temp_test": 12
    },
    {
        "test_letter": "F",
        "capacity": 8.4,
        "cop": 4.6,
        "degradation_coeff": 0.90,
        "design_flow_temp": 35,
        "temp_outlet": 34,
        "temp_source": 0,
        "temp_test": -7
    },
    {
        "test_letter": "A",
        "capacity": 8.8,
        "cop": 3.2,
        "degradation_coeff": 0.90,
        "design_flow_temp": 55,
        "temp_outlet": 52,
        "temp_source": 0,
        "temp_test": -7
    },
    {
        "test_letter": "B",
        "capacity": 8.6,
        "cop": 3.6,
        "degradation_coeff": 0.90,
        "design_flow_temp": 55,
        "temp_outlet": 42,
        "temp_source": 0,
        "temp_test": 2
    },
    {
        "test_letter": "C",
        "capacity": 8.5,
        "cop": 3.9,
        "degradation_coeff": 0.98,
        "design_flow_temp": 55,
        "temp_outlet": 36,
        "temp_source": 0,
        "temp_test": 7
    },
    {
        "test_letter": "D",
        "capacity": 8.5,
        "cop": 4.3,
        "degradation_coeff": 0.98,
        "design_flow_temp": 55,
        "temp_outlet": 30,
        "temp_source": 0,
        "temp_test": 12
    },
    {
        "test_letter": "F",
        "capacity": 8.8,
        "cop": 3.2,
        "degradation_coeff": 0.90,
        "design_flow_temp": 55,
        "temp_outlet": 52,
        "temp_source": 0,
        "temp_test": -7
    },
    {
        "test_letter": "F2",
        "capacity": 8.8,
        "cop": 3.2,
        "degradation_coeff": 0.90,
        "design_flow_temp": 55,
        "temp_outlet": 52,
        "temp_source": 0,
        "temp_test": -7
    }
]
data_sorted = {
    35: [
        {
            "test_letter": "A",
            "capacity": 8.4,
            "carnot_cop": 9.033823529411764,
            "cop": 4.6,
            "degradation_coeff": 0.90,
            "design_flow_temp": 35,
            "exergetic_eff": 0.5091974605241738,
            "temp_outlet": 34,
            "temp_source": 0,
            "temp_test": -7,
            "theoretical_load_ratio": 1.0,
        },
        {
            "test_letter": "F",
            "capacity": 8.4,
            "carnot_cop": 9.033823529438331,
            "cop": 4.6,
            "degradation_coeff": 0.90,
            "design_flow_temp": 35,
            "exergetic_eff": 0.5091974605226763,
            "temp_outlet": 34,
            "temp_source": 0.0000000001,
            "temp_test": -6.9999999999,
            "theoretical_load_ratio": 1.0000000000040385,
        },
        {
            "test_letter": "B",
            "capacity": 8.3,
            "carnot_cop": 10.104999999999999,
            "cop": 4.9,
            "degradation_coeff": 0.90,
            "design_flow_temp": 35,
            "exergetic_eff": 0.48490846115784275,
            "temp_outlet": 30,
            "temp_source": 0,
            "temp_test": 2,
            "theoretical_load_ratio": 1.1634388356892613,
        },
        {
            "test_letter": "C",
            "capacity": 8.3,
            "carnot_cop": 11.116666666666665,
            "cop": 5.1,
            "degradation_coeff": 0.90,
            "design_flow_temp": 35,
            "exergetic_eff": 0.4587706146926537,
            "temp_outlet": 27,
            "temp_source": 0,
            "temp_test": 7,
            "theoretical_load_ratio": 1.3186802349509577,
        },
        {
            "test_letter": "D",
            "capacity": 8.2,
            "carnot_cop": 12.38125,
            "cop": 5.4,
            "degradation_coeff": 0.95,
            "design_flow_temp": 35,
            "exergetic_eff": 0.43614336193841496,
            "temp_outlet": 24,
            "temp_source": 0,
            "temp_test": 12,
            "theoretical_load_ratio": 1.513621351820552,
        }
    ],
    55: [
        {
            "test_letter": "A",
            "capacity": 8.8,
            "carnot_cop": 6.252884615384615,
            "cop": 3.2,
            "degradation_coeff": 0.90,
            "design_flow_temp": 55,
            "exergetic_eff": 0.5117638013224666,
            "temp_outlet": 52,
            "temp_source": 0,
            "temp_test": -7,
            "theoretical_load_ratio": 1.0,
        },
        {
            "test_letter": "F",
            "capacity": 8.8,
            "carnot_cop": 6.252884615396638,
            "cop": 3.2,
            "degradation_coeff": 0.90,
            "design_flow_temp": 55,
            "exergetic_eff": 0.5117638013214826,
            "temp_outlet": 52,
            "temp_source": 0.0000000001,
            "temp_test": -6.9999999999,
            "theoretical_load_ratio": 1.0000000000030207,
        },
        {
            "test_letter": "F2",
            "capacity": 8.8,
            "carnot_cop": 6.252884615408662,
            "cop": 3.2,
            "degradation_coeff": 0.90,
            "design_flow_temp": 55,
            "exergetic_eff": 0.5117638013204985,
            "temp_outlet": 52,
            "temp_source": 0.0000000002,
            "temp_test": -6.9999999998,
            "theoretical_load_ratio": 1.0000000000060418,
        },
        {
            "test_letter": "B",
            "capacity": 8.6,
            "carnot_cop": 7.503571428571428,
            "cop": 3.6,
            "degradation_coeff": 0.90,
            "design_flow_temp": 55,
            "exergetic_eff": 0.4797715373631604,
            "temp_outlet": 42,
            "temp_source": 0,
            "temp_test": 2,
            "theoretical_load_ratio": 1.3179136223360988,
        },
        {
            "test_letter": "C",
            "capacity": 8.5,
            "carnot_cop": 8.587499999999999,
            "cop": 3.9,
            "degradation_coeff": 0.98,
            "design_flow_temp": 55,
            "exergetic_eff": 0.4541484716157206,
            "temp_outlet": 36,
            "temp_source": 0,
            "temp_test": 7,
            "theoretical_load_ratio": 1.5978273764295179,
        },
        {
            "test_letter": "D",
            "capacity": 8.5,
            "carnot_cop": 10.104999999999999,
            "cop": 4.3,
            "degradation_coeff": 0.98,
            "design_flow_temp": 55,
            "exergetic_eff": 0.4255319148936171,
            "temp_outlet": 30,
            "temp_source": 0,
            "temp_test": 12,
            "theoretical_load_ratio": 1.9940427298329144,
        }
    ]
}

class TestHeatPumpTestData(unittest.TestCase):
    """ Unit tests for HeatPumpTestData class """
    # TODO Test handling of case where test data for only 1 design flow temp has been provided

    def setUp(self):
        """ Create HeatPumpTestData object to be tested """
        self.hp_testdata = HeatPumpTestData(data_unsorted)

    def test_init(self):
        """ Test that internal data structures have been populated correctly.

        This includes parsing and sorting the test data records, and producing
        sorted list of the design flow temperatures for which the data records
        apply.
        """
        self.maxDiff = None
        self.assertEqual(
            self.hp_testdata._HeatPumpTestData__dsgn_flow_temps,
            [35, 55],
            "list of design flow temps populated incorrectly"
            )
        self.assertEqual(
            self.hp_testdata._HeatPumpTestData__testdata,
            data_sorted,
            "list of test data records populated incorrectly"
            )
        
    def test_init_no_temps(self):
        """ Test that init throws if there is no data """
        with self.assertRaises(SystemExit):
            HeatPumpTestData([])
            
    def test_init_expected_five_letters(self):
        """ Test that init throws if there aren't 5 records for each design flow temperature """
        data = [
            {"test_letter": "A","capacity": 8.4,"cop": 4.6,"degradation_coeff": 0.90,"design_flow_temp": 35,"temp_outlet": 34,"temp_source": 0,"temp_test": -7},
            {"test_letter": "B","capacity": 8.3,"cop": 4.9,"degradation_coeff": 0.90,"design_flow_temp": 35,"temp_outlet": 30,"temp_source": 0,"temp_test": 2},
            {"test_letter": "C","capacity": 8.3,"cop": 5.1,"degradation_coeff": 0.90,"design_flow_temp": 35,"temp_outlet": 27,"temp_source": 0,"temp_test": 7},
            {"test_letter": "D","capacity": 8.2,"cop": 5.4,"degradation_coeff": 0.95,"design_flow_temp": 35,"temp_outlet": 24,"temp_source": 0,"temp_test": 12},
            {"test_letter": "F","capacity": 8.4,"cop": 4.6,"degradation_coeff": 0.90,"design_flow_temp": 35,"temp_outlet": 34,"temp_source": 0,"temp_test": -7},
            {"test_letter": "A","capacity": 8.8,"cop": 3.2,"degradation_coeff": 0.90,"design_flow_temp": 55,"temp_outlet": 52,"temp_source": 0,"temp_test": -7},
            {"test_letter": "B","capacity": 8.6,"cop": 3.6,"degradation_coeff": 0.90,"design_flow_temp": 55,"temp_outlet": 42,"temp_source": 0,"temp_test": 2},
            {"test_letter": "C","capacity": 8.5,"cop": 3.9,"degradation_coeff": 0.98,"design_flow_temp": 55,"temp_outlet": 36,"temp_source": 0,"temp_test": 7},
            {"test_letter": "D","capacity": 8.5,"cop": 4.3,"degradation_coeff": 0.98,"design_flow_temp": 55,"temp_outlet": 30,"temp_source": 0,"temp_test": 12},
        ]
        
        with self.assertRaises(SystemExit):
            HeatPumpTestData(data)
    
    def test_init_maximum_design_flow(self):
        """ Test that init prints a warning with more than 4 design flow temperatures """
        data = [
            {"test_letter": "A","capacity": 8.4,"cop": 4.6,"degradation_coeff": 0.90,"design_flow_temp": 35,"temp_outlet": 34,"temp_source": 0,"temp_test": -7},
            {"test_letter": "B","capacity": 8.3,"cop": 4.9,"degradation_coeff": 0.90,"design_flow_temp": 35,"temp_outlet": 30,"temp_source": 0,"temp_test": 2},
            {"test_letter": "C","capacity": 8.3,"cop": 5.1,"degradation_coeff": 0.90,"design_flow_temp": 35,"temp_outlet": 27,"temp_source": 0,"temp_test": 7},
            {"test_letter": "D","capacity": 8.2,"cop": 5.4,"degradation_coeff": 0.95,"design_flow_temp": 35,"temp_outlet": 24,"temp_source": 0,"temp_test": 12},
            {"test_letter": "F","capacity": 8.4,"cop": 4.6,"degradation_coeff": 0.90,"design_flow_temp": 35,"temp_outlet": 34,"temp_source": 0,"temp_test": -7},
            {"test_letter": "A","capacity": 8.4,"cop": 4.6,"degradation_coeff": 0.90,"design_flow_temp": 45,"temp_outlet": 34,"temp_source": 0,"temp_test": -7},
            {"test_letter": "B","capacity": 8.3,"cop": 4.9,"degradation_coeff": 0.90,"design_flow_temp": 45,"temp_outlet": 30,"temp_source": 0,"temp_test": 2},
            {"test_letter": "C","capacity": 8.3,"cop": 5.1,"degradation_coeff": 0.90,"design_flow_temp": 45,"temp_outlet": 27,"temp_source": 0,"temp_test": 7},
            {"test_letter": "D","capacity": 8.2,"cop": 5.4,"degradation_coeff": 0.95,"design_flow_temp": 45,"temp_outlet": 24,"temp_source": 0,"temp_test": 12},
            {"test_letter": "F","capacity": 8.4,"cop": 4.6,"degradation_coeff": 0.90,"design_flow_temp": 45,"temp_outlet": 34,"temp_source": 0,"temp_test": -7},
            {"test_letter": "A","capacity": 8.4,"cop": 4.6,"degradation_coeff": 0.90,"design_flow_temp": 55,"temp_outlet": 34,"temp_source": 0,"temp_test": -7},
            {"test_letter": "B","capacity": 8.3,"cop": 4.9,"degradation_coeff": 0.90,"design_flow_temp": 55,"temp_outlet": 30,"temp_source": 0,"temp_test": 2},
            {"test_letter": "C","capacity": 8.3,"cop": 5.1,"degradation_coeff": 0.90,"design_flow_temp": 55,"temp_outlet": 27,"temp_source": 0,"temp_test": 7},
            {"test_letter": "D","capacity": 8.2,"cop": 5.4,"degradation_coeff": 0.95,"design_flow_temp": 55,"temp_outlet": 24,"temp_source": 0,"temp_test": 12},
            {"test_letter": "F","capacity": 8.4,"cop": 4.6,"degradation_coeff": 0.90,"design_flow_temp": 55,"temp_outlet": 34,"temp_source": 0,"temp_test": -7},
            {"test_letter": "A","capacity": 8.4,"cop": 4.6,"degradation_coeff": 0.90,"design_flow_temp": 20,"temp_outlet": 34,"temp_source": 0,"temp_test": -7},
            {"test_letter": "B","capacity": 8.3,"cop": 4.9,"degradation_coeff": 0.90,"design_flow_temp": 20,"temp_outlet": 30,"temp_source": 0,"temp_test": 2},
            {"test_letter": "C","capacity": 8.3,"cop": 5.1,"degradation_coeff": 0.90,"design_flow_temp": 20,"temp_outlet": 27,"temp_source": 0,"temp_test": 7},
            {"test_letter": "D","capacity": 8.2,"cop": 5.4,"degradation_coeff": 0.95,"design_flow_temp": 20,"temp_outlet": 24,"temp_source": 0,"temp_test": 12},
            {"test_letter": "F","capacity": 8.4,"cop": 4.6,"degradation_coeff": 0.90,"design_flow_temp": 20,"temp_outlet": 34,"temp_source": 0,"temp_test": -7},
            {"test_letter": "A","capacity": 8.4,"cop": 4.6,"degradation_coeff": 0.90,"design_flow_temp": 65,"temp_outlet": 34,"temp_source": 0,"temp_test": -7},
            {"test_letter": "B","capacity": 8.3,"cop": 4.9,"degradation_coeff": 0.90,"design_flow_temp": 65,"temp_outlet": 30,"temp_source": 0,"temp_test": 2},
            {"test_letter": "C","capacity": 8.3,"cop": 5.1,"degradation_coeff": 0.90,"design_flow_temp": 65,"temp_outlet": 27,"temp_source": 0,"temp_test": 7},
            {"test_letter": "D","capacity": 8.2,"cop": 5.4,"degradation_coeff": 0.95,"design_flow_temp": 65,"temp_outlet": 24,"temp_source": 0,"temp_test": 12},
            {"test_letter": "F","capacity": 8.4,"cop": 4.6,"degradation_coeff": 0.90,"design_flow_temp": 65,"temp_outlet": 34,"temp_source": 0,"temp_test": -7},
        ]
        
        with patch('builtins.print') as mock_print:
            HeatPumpTestData(data)
            mock_print.assert_called_once_with("Warning: Test data for a maximum of 4 design flow temperatures is expected. 5 have been provided.")
    
    def test_init_expected_letter(self):
        """ Test that init throws when test letter F missing """
        data = [
            {"test_letter": "A","capacity": 8.4,"cop": 4.6,"degradation_coeff": 0.90,"design_flow_temp": 35,"temp_outlet": 34,"temp_source": 0,"temp_test": -7},
            {"test_letter": "B","capacity": 8.3,"cop": 4.9,"degradation_coeff": 0.90,"design_flow_temp": 35,"temp_outlet": 30,"temp_source": 0,"temp_test": 2},
            {"test_letter": "C","capacity": 8.3,"cop": 5.1,"degradation_coeff": 0.90,"design_flow_temp": 35,"temp_outlet": 27,"temp_source": 0,"temp_test": 7},
            {"test_letter": "D","capacity": 8.2,"cop": 5.4,"degradation_coeff": 0.95,"design_flow_temp": 35,"temp_outlet": 24,"temp_source": 0,"temp_test": 12},
            {"test_letter": "F","capacity": 8.4,"cop": 4.6,"degradation_coeff": 0.90,"design_flow_temp": 35,"temp_outlet": 34,"temp_source": 0,"temp_test": -7},
            {"test_letter": "A","capacity": 8.8,"cop": 3.2,"degradation_coeff": 0.90,"design_flow_temp": 55,"temp_outlet": 52,"temp_source": 0,"temp_test": -7},
            {"test_letter": "B","capacity": 8.6,"cop": 3.6,"degradation_coeff": 0.90,"design_flow_temp": 55,"temp_outlet": 42,"temp_source": 0,"temp_test": 2},
            {"test_letter": "C","capacity": 8.5,"cop": 3.9,"degradation_coeff": 0.98,"design_flow_temp": 55,"temp_outlet": 36,"temp_source": 0,"temp_test": 7},
            {"test_letter": "D","capacity": 8.5,"cop": 4.3,"degradation_coeff": 0.98,"design_flow_temp": 55,"temp_outlet": 30,"temp_source": 0,"temp_test": 12},
            {"test_letter": "E","capacity": 8.5,"cop": 4.3,"degradation_coeff": 0.98,"design_flow_temp": 55,"temp_outlet": 30,"temp_source": 0,"temp_test": 12}
        ]
        
        with self.assertRaises(SystemExit):
            HeatPumpTestData(data)
        
    def test_init_four_distinct_records(self):
        """ Test that init throws if there aren't four distinct records for each design flow temperature """
        data = [
            {"test_letter": "A","capacity": 8.4,"cop": 4.6,"degradation_coeff": 0.90,"design_flow_temp": 35,"temp_outlet": 34,"temp_source": 0,"temp_test": 1},
            {"test_letter": "B","capacity": 8.3,"cop": 4.9,"degradation_coeff": 0.90,"design_flow_temp": 35,"temp_outlet": 30,"temp_source": 0,"temp_test": 1},
            {"test_letter": "C","capacity": 8.3,"cop": 5.1,"degradation_coeff": 0.90,"design_flow_temp": 35,"temp_outlet": 27,"temp_source": 0,"temp_test": 1},
            {"test_letter": "D","capacity": 8.2,"cop": 5.4,"degradation_coeff": 0.95,"design_flow_temp": 35,"temp_outlet": 24,"temp_source": 0,"temp_test": 1},
            {"test_letter": "F","capacity": 8.4,"cop": 4.6,"degradation_coeff": 0.90,"design_flow_temp": 35,"temp_outlet": 34,"temp_source": 0,"temp_test": 1}
        ]
        
        with self.assertRaises(SystemExit):
            HeatPumpTestData(data)
            
    def test_init_regression_coeffs(self):
        """ Test that regression coefficients have been populated correctly """
        results_expected = {
            35: [4.810017281274474, 0.03677543129969712, 0.0009914765238219557],
            55: [3.4857982546529747, 0.050636568790103545, 0.0014104955583514216]
            }
        for flow_temp, reg_coeffs in self.hp_testdata._HeatPumpTestData__regression_coeffs.items():
            for i, coeff in enumerate(reg_coeffs):
                with self.subTest(msg="flow temp = " + str(flow_temp) + ", i = " + str(i)):
                    self.assertAlmostEqual(
                        coeff,
                        results_expected[flow_temp][i],
                        msg="list of regression coefficients populated incorrectly"
                        )

    def test_average_degradation_coeff(self):
        """ Test that correct average degradation coeff is returned for the flow temp """
        results = [0.9125, 0.919375, 0.92625, 0.933125, 0.94]

        for i, flow_temp in enumerate([35, 40, 45, 50, 55]):
            with self.subTest(i=i):
                self.assertAlmostEqual(
                    self.hp_testdata.average_degradation_coeff(Celcius2Kelvin(flow_temp)),
                    results[i],
                    msg="incorrect average degradation coefficient returned"
                    )

    def test_average_capacity(self):
        """ Test that correct average capacity is returned for the flow temp """
        results = [8.3, 8.375, 8.45, 8.525, 8.6]

        for i, flow_temp in enumerate([35, 40, 45, 50, 55]):
            with self.subTest(i=i):
                self.assertAlmostEqual(
                    self.hp_testdata.average_capacity(Celcius2Kelvin(flow_temp)),
                    results[i],
                    msg="incorrect average capacity returned"
                    )

    def test_temp_spread_test_conditions(self):
        """ Test that correct temp spread at test conditions is returned for the flow temp """ 
        results = [5.0, 5.75, 6.5, 7.25, 8.0]
        
        for i, flow_temp in enumerate([35, 40, 45, 50, 55]):
            with self.subTest(i=i):
                self.assertEqual(
                    self.hp_testdata.temp_spread_test_conditions(Celcius2Kelvin(flow_temp)),
                    results[i],
                    msg="incorrect temp spread at test conditions returned"
                    )

    def test_carnot_cop_at_test_condition(self):
        """ Test that correct Carnot CoP is returned for the flow temp and test condition """
        # TODO Test conditions other than just coldest
        i = -1
        for flow_temp, test_condition, result in [
            [35, 'cld', 9.033823529411764],
            [40, 'cld', 8.338588800904978],
            [45, 'cld', 7.643354072398189],
            [50, 'cld', 6.948119343891403],
            [55, 'cld', 6.252884615384615],
            [45, 'A', 7.643354072398189],
            [45, 'B', 8.804285714285713],
            [45, 'C', 9.852083333333333],
            [45, 'D', 11.243125],
            [45, 'F', 7.643354072417485],
            ]:
            # TODO Note that the result above for condition F is different to
            #      that for condition A, despite the source and outlet temps in
            #      the inputs being the same for both, because of the adjustment
            #      to the source temp applied in the HeatPumpTestData __init__
            #      function when duplicate records are found. This may not be
            #      the desired behaviour (see the TODO comment in that function)
            #      but in that case the problem is not with the function that
            #      is being tested here, so for now we set the result so that
            #      the test passes.
            i += 1
            flow_temp = Celcius2Kelvin(flow_temp)
            with self.subTest(i=i):
                self.assertEqual(
                    self.hp_testdata.carnot_cop_at_test_condition(test_condition, flow_temp),
                    result,
                    "incorrect Carnot CoP at condition "+test_condition+" returned"
                    )

    def test_outlet_temp_at_test_condition(self):
        """ Test that correct outlet temp is returned for the flow temp and test condition """
        # TODO Test conditions other than just coldest
        i = -1
        for flow_temp, test_condition, result in [
            [35, 'cld', 307.15],
            [40, 'cld', 311.65],
            [45, 'cld', 316.15],
            [50, 'cld', 320.65],
            [55, 'cld', 325.15],
            [45, 'A', 316.15],
            [45, 'B', 309.15],
            [45, 'C', 304.65],
            [45, 'D', 300.15],
            [45, 'F', 316.15],
            ]:
            i += 1
            flow_temp = Celcius2Kelvin(flow_temp)
            with self.subTest(i=i):
                self.assertEqual(
                    self.hp_testdata.outlet_temp_at_test_condition(test_condition, flow_temp),
                    result,
                    "incorrect outlet temp at condition "+test_condition+" returned"
                    )

    def test_source_temp_at_test_condition(self):
        """ Test that correct source temp is returned for the flow temp and test condition """
        # TODO Test conditions other than just coldest
        i = -1
        for flow_temp, test_condition, result in [
            [35, 'cld', 273.15],
            [40, 'cld', 273.15],
            [45, 'cld', 273.15],
            [50, 'cld', 273.15],
            [55, 'cld', 273.15],
            [45, 'A', 273.15],
            [45, 'B', 273.15],
            [45, 'C', 273.15],
            [45, 'D', 273.15],
            [45, 'F', 273.15000000009996],
            ]:
            # TODO Note that the result above for condition F is different to
            #      that for condition A, despite the source and outlet temps in
            #      the inputs being the same for both, because of the adjustment
            #      to the source temp applied in the HeatPumpTestData __init__
            #      function when duplicate records are found. This may not be
            #      the desired behaviour (see the TODO comment in that function)
            #      but in that case the problem is not with the function that
            #      is being tested here, so for now we set the result so that
            #      the test passes.
            i += 1
            flow_temp = Celcius2Kelvin(flow_temp)
            with self.subTest(i=i):
                self.assertEqual(
                    self.hp_testdata.source_temp_at_test_condition(test_condition, flow_temp),
                    result,
                    "incorrect source temp at condition "+test_condition+" returned"
                    )

    def test_capacity_at_test_condition(self):
        """ Test that correct capacity is returned for the flow temp and test condition """
        i = -1
        for flow_temp, test_condition, result in [
            [35, 'cld', 8.4],
            [40, 'cld', 8.5],
            [45, 'cld', 8.6],
            [50, 'cld', 8.7],
            [55, 'cld', 8.8],
            [45, 'A', 8.6],
            [45, 'B', 8.45],
            [45, 'C', 8.4],
            [45, 'D', 8.35],
            [45, 'F', 8.6],
            ]:
            i += 1
            flow_temp = Celcius2Kelvin(flow_temp)
            with self.subTest(i=i):
                self.assertAlmostEqual(
                    self.hp_testdata.capacity_at_test_condition(test_condition, flow_temp),
                    result,
                    msg="incorrect capacity at condition "+test_condition+" returned"
                    )

    def test_lr_op_cond(self):
        """ Test that correct load ratio at operating conditions is returned """
        i = -1
        for flow_temp, temp_source, carnot_cop_op_cond, result in [
            [35.0, 283.15, 12.326, 1.50508728516368],
            [40.0, 293.15, 15.6575, 2.38250354792371],
            [45.0, 278.15, 7.95375, 1.21688682087694],
            [50.0, 288.15, 9.23285714285714, 1.58193632324929],
            [55.0, 273.15, 5.96636363636364, 1.0],
            ]:
            i += 1
            flow_temp = Celcius2Kelvin(flow_temp)
            with self.subTest(i=i):
                self.assertAlmostEqual(
                    self.hp_testdata.lr_op_cond(flow_temp, temp_source, carnot_cop_op_cond),
                    result, 
                    msg="incorrect load ratio at operating conditions returned"
                    )

    def test_lr_eff_degcoeff_either_side_of_op_cond(self):
        """ Test that correct test results either side of operating conditions are returned """
        results_lr_below = [
            1.1634388356892613, 1.1225791267684564, 1.0817194178476517, 1.0408597089268468, 1.0000000000060418,
            1.3186802349509577, 1.318488581797243, 1.3182969286435282, 1.3181052754898135, 1.3179136223360988,
            1.3186802349509577, 1.3884670203205978, 1.4582538056902377, 1.5280405910598778, 1.5978273764295179
            ]
        results_lr_above = [
            1.3186802349509577, 1.318488581797243, 1.3182969286435282, 1.3181052754898135, 1.3179136223360988,
            1.513621351820552, 1.5346728579727933, 1.555724364125035, 1.5767758702772765, 1.5978273764295179,
            1.513621351820552, 1.6337266963236425, 1.7538320408267332, 1.8739373853298238, 1.9940427298329144
            ]
        results_eff_below = [
            0.48490846115784275, 0.49162229619850667, 0.49833613123917064, 0.5050499662798346, 0.5117638013204985,
            0.4587706146926537, 0.4640208453602804, 0.4692710760279071, 0.4745213066955337, 0.4797715373631604,
            0.4587706146926537, 0.4576150789234204, 0.45645954315418713, 0.45530400738495386, 0.4541484716157206
            ]
        results_eff_above = [
            0.4587706146926537, 0.4640208453602804, 0.4692710760279071, 0.4745213066955337, 0.4797715373631604,
            0.43614336193841496, 0.44064463935774134, 0.4451459167770678, 0.4496471941963942, 0.4541484716157206,
            0.43614336193841496, 0.43349050017721547, 0.430837638416016, 0.4281847766548166, 0.4255319148936171
            ]
        results_deg_below = [0.9] * 10 + [0.9, 0.92, 0.94, 0.96, 0.98]
        results_deg_above = \
            [0.9, 0.9, 0.9, 0.9, 0.9, 0.95, 0.9575, 0.965, 0.9724999999999999, 0.98, 0.95, 0.9575, 0.965, 0.9724999999999999, 0.98]

        i = -1
        for exergy_lr_op_cond in [1.2, 1.4, 1.6]:
            for flow_temp in [35, 40, 45, 50, 55]:
                i += 1
                flow_temp = Celcius2Kelvin(flow_temp)
                with self.subTest(i=i):
                    lr_below, lr_above, eff_below, eff_above, deg_below, deg_above = \
                        self.hp_testdata.lr_eff_degcoeff_either_side_of_op_cond(
                            flow_temp,
                            exergy_lr_op_cond,
                            )
                    self.assertEqual(
                        lr_below,
                        results_lr_below[i],
                        "incorrect load ratio below operating conditions returned",
                        )
                    self.assertEqual(
                        lr_above,
                        results_lr_above[i],
                        "incorrect load ratio above operating conditions returned",
                        )
                    self.assertEqual(
                        eff_below,
                        results_eff_below[i],
                        "incorrect efficiency below operating conditions returned",
                        )
                    self.assertEqual(
                        eff_above,
                        results_eff_above[i],
                        "incorrect efficiency above operating conditions returned",
                        )
                    self.assertEqual(
                        deg_below,
                        results_deg_below[i],
                        "incorrect degradation coeff below operating conditions returned",
                        )
                    self.assertEqual(
                        deg_above,
                        results_deg_above[i],
                        "incorrect degradation coeff above operating conditions returned",
                        )

    def test_cop_op_cond_if_not_air_source(self):
        """ Test that correct CoP at operating conditions (not air source) is returned """
        results = [
            6.5629213163133,
            8.09149749487405,
            4.60977003063163,
            5.92554693808559,
            3.76414827675397,
            ]

        i = -1
        for temp_diff_limit_low, temp_ext, temp_source, temp_output in [
            [8.0, 0.00, 283.15, 308.15],
            [7.0, -5.0, 293.15, 313.15],
            [6.0, 5.00, 278.15, 318.15],
            [5.0, 10.0, 288.15, 323.15],
            [4.0, 7.50, 273.15, 328.15],
            ]:
            i += 1
            with self.subTest(i=i):
                self.assertAlmostEqual(
                    self.hp_testdata.cop_op_cond_if_not_air_source(
                        temp_diff_limit_low,
                        temp_ext,
                        temp_source,
                        temp_output,
                        ),
                    results[i],
                    msg="incorrect CoP at operating conditions (not air source) returned",
                    )

    def test_capacity_op_cond_var_flow_or_source_temp(self):
        """ Test that correct capacity at operating conditions is returned """
        results = [
            9.26595980986965,
            8.18090909090909,
            8.95014809894768,
            10.0098208201822,
            8.84090909090909,
            ]

        i = -1
        for mod_ctrl, temp_source, temp_output in [
            [True, 283.15, 308.15],
            [False, 293.15, 313.15],
            [True, 278.15, 318.15],
            [True, 288.15, 323.15],
            [False, 273.15, 328.15],
            ]:
            i += 1
            with self.subTest(i=i):
                self.assertAlmostEqual(
                    self.hp_testdata.capacity_op_cond_var_flow_or_source_temp(
                        temp_output,
                        temp_source,
                        mod_ctrl,
                        ),
                    results[i],
                    msg="incorrect capacity at operating conditions returned",
                    )

    def test_temp_spread_correction(self):
        """ Test that correct temperature spread correction factor is returned """
        results = [
            1.1219512195122,
            1.08394607843137,
            1.05822498586772,
            1.03966445733223,
            1.02564102564103,
            ]
        temp_source = 275.15
        temp_diff_evaporator = - 15.0
        temp_diff_condenser = 5.0
        temp_spread_emitter = 10.0

        for i, temp_output in enumerate([308.15, 313.15, 318.15, 323.15, 328.15]):
            with self.subTest(i=i):
                self.assertAlmostEqual(
                    self.hp_testdata.temp_spread_correction(
                        temp_source,
                        temp_output,
                        temp_diff_evaporator,
                        temp_diff_condenser,
                        temp_spread_emitter,
                        ),
                    results[i],
                    msg="incorrect temperature spread correction factor returned",
                    )

class TestHeatPumpService(unittest.TestCase):
    """ Unit tests for HeatPumpService """
    
    def setUp(self):
        simtime = SimulationTime(0, 1, 1)
        
        self.heat_pump = MagicMock()
        self.service_name = "new_service"
        self.control_on = OnOffTimeControl([True], simtime, 0, 1)
        self.control_off = OnOffTimeControl([False], simtime, 0, 1)
    
    def test_is_on(self):
        """ Test that is_on returns the correct values """
        self.assertTrue(HeatPumpService(self.heat_pump, self.service_name, self.control_on).is_on())
        self.assertTrue(HeatPumpService(self.heat_pump, self.service_name, None).is_on())
        self.assertFalse(HeatPumpService(self.heat_pump, self.service_name, self.control_off).is_on())
        
class TestHeatPumpServiceWater(unittest.TestCase):
    """ Unit tests for HeatPumpServiceWater """
    
    def setUp(self):
        simtime = SimulationTime(0, 1, 1)
        
        self.heat_pump = MagicMock()
        self.service_name = "new_service"
        self.control_min = SetpointTimeControl([10], simtime, 0, 1)
        self.control_max = SetpointTimeControl([20], simtime, 0, 1)
        self.cold_feed = MagicMock()
        
        self.heatPumpServiceWater = HeatPumpServiceWater(self.heat_pump, self.service_name, 30, self.cold_feed, self.control_min, self.control_max)
        
    def test_setpnt(self):
        """ Test that setpnt returns the control setpoints """
        setpnt_min, setpnt_max = self.heatPumpServiceWater.setpnt()
        self.assertEqual(setpnt_min, 10)
        self.assertEqual(setpnt_max, 20)
        
    def test_energy_output_max(self):
        """ Test that energy_output_max returns the correct values from the heat pump service """
        self.heat_pump._HeatPump__energy_output_max.return_value = 5
        
        self.assertEqual(self.heatPumpServiceWater.energy_output_max(50, 40), 5)
        self.heat_pump._HeatPump__energy_output_max.assert_called_once_with(323.15, 313.15, None, ServiceType.WATER_REGULAR)
        
    def test_energy_output_max_no_temp_return(self):
        """ Test that energy_output_max returns 0 with no temp_return """
        self.heat_pump._HeatPump__energy_output_max.return_value = 5
        
        self.assertEqual(self.heatPumpServiceWater.energy_output_max(50, None), 0)
    
    def test_demand_energy(self):
        """ Test that demand_energy returns the correct values from the heat pump service """
        self.heat_pump._HeatPump__demand_energy.return_value = 5
        self.cold_feed.temperature.return_value = 10
        
        self.assertEqual(self.heatPumpServiceWater.demand_energy(5, 50, 40), 5)
        
        self.heat_pump._HeatPump__demand_energy.assert_called_once_with(
            'new_service', ServiceType.WATER_REGULAR, 5, 323.15, 313.15, 303.15, 1560, True, temp_used_for_scaling=283.15, hybrid_boiler_service=None)
        
    def test_demand_energy_no_temp_return(self):
        """ Test that demand_energy returns the correct values from the heat pump service with no temp_return """
        self.heat_pump._HeatPump__demand_energy.return_value = 2
        self.cold_feed.temperature.return_value = 10
        
        self.assertEqual(self.heatPumpServiceWater.demand_energy(5, 50, None), 2)
        
        self.heat_pump._HeatPump__demand_energy.assert_called_once_with(
            'new_service', ServiceType.WATER_REGULAR, 0.0, 323.15, None, 303.15, 1560, True, temp_used_for_scaling=283.15, hybrid_boiler_service=None)
        
    def test_demand_energy_no_temp_flow(self):
        """ Test that demand_energy throws when temp_flow is None """
        self.cold_feed.temperature.return_value = 10
        
        with self.assertRaises(ValueError):
            self.heatPumpServiceWater.demand_energy(5, None, 30)

class TestHeatPumpServiceSpace(unittest.TestCase):
    """ Unit tests for HeatPumpServiceSpace """
    
    def setUp(self):
        self.simtime = SimulationTime(0, 2, 1)
        self.heat_pump = MagicMock()
        self.service_name = "new_service"
        self.control = SetpointTimeControl([20, None], self.simtime, 0, 1)
        
        self.heatPumpServiceSpace = HeatPumpServiceSpace(self.heat_pump, self.service_name, 50, MagicMock(), self.control, 100)
        
    def test_setpnt(self):
        """ Test that temp_setpnt returns the setpoint from the control """
        self.assertEqual(self.heatPumpServiceSpace.temp_setpnt(), 20)
        
    def test_in_required_period(self):
        """ Test that in_required_period returns the correct values based on the control """
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(self.heatPumpServiceSpace.in_required_period(), [True, False][t_idx])
    
    def test_energy_output_max(self):
        """ Test that energy_output_max returns the correct values from the heat pump service """
        self.heat_pump._HeatPump__energy_output_max.return_value = 10
        
        self.assertEqual(self.heatPumpServiceSpace.energy_output_max(50, 40), 10)
        
        self.heat_pump._HeatPump__energy_output_max.assert_called_with(
            323.15, 40, None, ServiceType.SPACE, temp_spread_correction=ANY, time_start=0.0, emitters_data_for_buffer_tank=None, service_name='new_service')
    
    def test_energy_output_max_off(self):
        """ Test that energy_output_max returns 0 if the service if off """
        self.control = SetpointTimeControl([None], self.simtime, 0, 1)
        self.heatPumpServiceSpace = HeatPumpServiceSpace(self.heat_pump, self.service_name, 50, MagicMock(), self.control, 100)
        
        self.assertEqual(self.heatPumpServiceSpace.energy_output_max(50, 40), 0)
    
    def test_demand_energy(self):
        """ Test that demand_energy returns the correct values """
        self.heat_pump._HeatPump__sink_type = SinkType.WATER
        self.heat_pump._HeatPump__demand_energy.return_value = 10
        
        self.assertEqual(self.heatPumpServiceSpace.demand_energy(100, 50, 40), 10)
        
        self.heat_pump._HeatPump__demand_energy.assert_called_with(
            'new_service', ServiceType.SPACE, 100, 323.15, 313.15, 323.15, 1370, True, temp_spread_correction=ANY, time_start=0.0,
            hybrid_boiler_service=None, emitters_data_for_buffer_tank=None, update_heat_source_state=True)
        
    def test_demand_energy_off(self):
        """ Test that demand_energy passes 0 energy demand if the service is off """
        self.heat_pump._HeatPump__sink_type = SinkType.WATER
        self.heat_pump._HeatPump__demand_energy.return_value = 0
        self.control = SetpointTimeControl([None], self.simtime, 0, 1)
        self.heatPumpServiceSpace = HeatPumpServiceSpace(self.heat_pump, self.service_name, 50, MagicMock(), self.control, 100)
        
        self.assertEqual(self.heatPumpServiceSpace.demand_energy(100, 50, 40), 0)
        
        self.assertEqual(self.heat_pump._HeatPump__demand_energy.call_args[0][2], 0)
        
    def test_running_time_throughput_factor(self):
        """ Test that running_time_throughput_factor returns the correct values """
        self.heat_pump._HeatPump__sink_type = SinkType.WATER
        self.heat_pump._HeatPump__running_time_throughput_factor.return_value = 10
        
        self.assertEqual(self.heatPumpServiceSpace.running_time_throughput_factor(5, 10, 50, 40), 10)
        
        self.heat_pump._HeatPump__running_time_throughput_factor.assert_called_with(
            5, 'new_service', ServiceType.SPACE, 10, 323.15, 313.15, 323.15, 1370, True, 100, temp_spread_correction=ANY,time_start=0.0)
        
    def test_running_time_throughput_factor_off(self):
        """ Test that running_time_throughput_factor passes 0 energy demand if the service is off """
        self.heat_pump._HeatPump__sink_type = SinkType.WATER
        self.heat_pump._HeatPump__running_time_throughput_factor.return_value = 10
        self.control = SetpointTimeControl([None], self.simtime, 0, 1)
        self.heatPumpServiceSpace = HeatPumpServiceSpace(self.heat_pump, self.service_name, 50, MagicMock(), self.control, 100)
        
        self.assertEqual(self.heatPumpServiceSpace.running_time_throughput_factor(5, 10, 50, 40), 10)
        
        self.assertEqual(self.heat_pump._HeatPump__running_time_throughput_factor.call_args[0][3], 0)
    
    def test_temp_spread_correction_air(self):
        """ Test that temp_spread_correction returns the correct values with an air source """
        self.heat_pump._HeatPump__source_type = SourceType.EXHAUST_AIR_MIXED
        self.heatPumpServiceSpace._HeatPumpService__hp._HeatPump__test_data.temp_spread_correction.return_value = 10
        
        self.assertEqual(self.heatPumpServiceSpace.temp_spread_correction(40, 50), 10)
        
        self.heatPumpServiceSpace._HeatPumpService__hp._HeatPump__test_data.temp_spread_correction.assert_called_with(
            50, 40, 15.0, 5.0, ANY)
        
    def test_temp_spread_correction_water(self):
        """ Test that temp_spread_correction returns the correct values with a water source """
        self.heat_pump._HeatPump__source_type = SourceType.WATER_GROUND
        self.heatPumpServiceSpace._HeatPumpService__hp._HeatPump__test_data.temp_spread_correction.return_value = 10
        
        self.assertEqual(self.heatPumpServiceSpace.temp_spread_correction(40, 50), 10)
        
        self.heatPumpServiceSpace._HeatPumpService__hp._HeatPump__test_data.temp_spread_correction.assert_called_with(
            50, 40, 10.0, 5.0, ANY)
        
    def test_temp_spread_correction_invalid(self):
        """ Test that temp_spread_correction raises on an invalid source """
        self.heat_pump._HeatPump__source_type = SourceType.OUTSIDE_AIR
        
        with self.assertRaises(SystemExit):
            with patch('hem_core.heating_systems.heat_pump.SourceType.source_fluid_is_air', return_value=False):
                self.heatPumpServiceSpace.temp_spread_correction(40, 50)


class TestHeatPumpServiceSpaceWarmAir(unittest.TestCase):
    """ Unit tests for HeatPumpServiceSpaceWarmAir """
    
    def setUp(self):
        self.heatPumpServiceSpaceWarmAir = HeatPumpServiceSpaceWarmAir(MagicMock(), "new_service", 10, MagicMock(), 10, 0.7, 12)
        
    def test_energy_output_min(self):
        """ Test that energy_output_min returns 0 """
        self.assertEqual(self.heatPumpServiceSpaceWarmAir.energy_output_min(), 0)
        
    def test_demand_energy(self):
        """ Test that demand_energy returns the correct values using HeatPumpServiceSpace """
        with patch('hem_core.heating_systems.heat_pump.HeatPumpServiceSpace.demand_energy') as mock_demand_energy:
            mock_demand_energy.return_value = 4
            self.assertEqual(self.heatPumpServiceSpaceWarmAir.demand_energy(100), 4)
            mock_demand_energy.assert_called_once_with(self.heatPumpServiceSpaceWarmAir, 100, 10, 10)
        
    def test_running_time_throughput_factor(self):
        """ Test that running_time_throughput_factor returns the correct values using HeatPumpServiceSpace """
        with patch('hem_core.heating_systems.heat_pump.HeatPumpServiceSpace.running_time_throughput_factor') as mock_running_time_throughput_factor:
            mock_running_time_throughput_factor.return_value = 4
            self.assertEqual(self.heatPumpServiceSpaceWarmAir.running_time_throughput_factor(100, 10), 4)
            mock_running_time_throughput_factor.assert_called_once_with(self.heatPumpServiceSpaceWarmAir, 10, 100, 10, 10)
        
    def test_frac_convective(self):
        """ Test that frac_convective returns the correct value """
        self.assertEqual(self.heatPumpServiceSpaceWarmAir.frac_convective(), 0.7)

class TestSourceType(unittest.TestCase):
    """ Unit tests for SourceType """

    def test_from_string(self):
        """ Test that from_string function returns correct Enum values """
        for strval, result in [
            ['Ground', SourceType.GROUND],
            ['OutsideAir', SourceType.OUTSIDE_AIR],
            ['ExhaustAirMEV', SourceType.EXHAUST_AIR_MEV],
            ['ExhaustAirMVHR', SourceType.EXHAUST_AIR_MVHR],
            ['ExhaustAirMixed', SourceType.EXHAUST_AIR_MIXED],
            ['WaterGround', SourceType.WATER_GROUND],
            ['WaterSurface', SourceType.WATER_SURFACE],
            ['HeatNetwork', SourceType.HEAT_NETWORK],
            ]:
            self.assertEqual(
                SourceType.from_string(strval),
                result,
                "incorrect SourceType returned",
                )
            
    def test_from_string_invalid(self):
        """ Test that from_string throws on an invalid value """
        with self.assertRaises(SystemExit):
            SourceType.from_string(None)

    def test_is_exhaust_air(self):
        """ Test that is_exhaust_air function returns correct results """
        for source_type, result in [
            [SourceType.GROUND, False],
            [SourceType.OUTSIDE_AIR, False],
            [SourceType.EXHAUST_AIR_MEV, True],
            [SourceType.EXHAUST_AIR_MVHR, True],
            [SourceType.EXHAUST_AIR_MIXED, True],
            [SourceType.WATER_GROUND, False],
            [SourceType.WATER_SURFACE, False],
            [SourceType.HEAT_NETWORK, False],
            ["Ground", False],
            ["OutsideAir", False],
            ["ExhaustAirMEV", True],
            ["ExhaustAirMVHR", True],
            ["ExhaustAirMixed", True],
            ["WaterGround", False],
            ["WaterSurface", False],
            ["HeatNetwork", False],
            ]:
            self.assertEqual(
                SourceType.is_exhaust_air(source_type),
                result,
                "incorrectly identified whether or not source type is exhaust air",
                )
            
    def test_is_exhaust_air_invalid(self):
        """ Test that is_exhaust_air throws on an invalid value """
        with self.assertRaises(SystemExit):
            SourceType.is_exhaust_air(None)

    def test_source_fluid_is_air(self):
        """ Test that source_fluid_is_air function returns correct results """
        for source_type, result in [
            [SourceType.GROUND, False],
            [SourceType.OUTSIDE_AIR, True],
            [SourceType.EXHAUST_AIR_MEV, True],
            [SourceType.EXHAUST_AIR_MVHR, True],
            [SourceType.EXHAUST_AIR_MIXED, True],
            [SourceType.WATER_GROUND, False],
            [SourceType.WATER_SURFACE, False],
            [SourceType.HEAT_NETWORK, False],
            ["Ground", False],
            ["OutsideAir", True],
            ["ExhaustAirMEV", True],
            ["ExhaustAirMVHR", True],
            ["ExhaustAirMixed", True],
            ["WaterGround", False],
            ["WaterSurface", False],
            ["HeatNetwork", False],
            ]:
            self.assertEqual(
                SourceType.source_fluid_is_air(source_type),
                result,
                "incorrectly identified whether or not source fluid is air",
                )

    def test_source_fluid_is_air_invalid(self):
        """ Test that source_fluid_is_air throws on an invalid value """
        with self.assertRaises(SystemExit):
            SourceType.source_fluid_is_air(None)

    def test_source_fluid_is_water(self):
        """ Test that source_fluid_is_water function returns correct results """
        for source_type, result in [
            [SourceType.GROUND, True],
            [SourceType.OUTSIDE_AIR, False],
            [SourceType.EXHAUST_AIR_MEV, False],
            [SourceType.EXHAUST_AIR_MVHR, False],
            [SourceType.EXHAUST_AIR_MIXED, False],
            [SourceType.WATER_GROUND, True],
            [SourceType.WATER_SURFACE, True],
            [SourceType.HEAT_NETWORK, True],
            ["Ground", True],
            ["OutsideAir", False],
            ["ExhaustAirMEV", False],
            ["ExhaustAirMVHR", False],
            ["ExhaustAirMixed", False],
            ["WaterGround", True],
            ["WaterSurface", True],
            ["HeatNetwork", True],
            ]:
            self.assertEqual(
                SourceType.source_fluid_is_water(source_type),
                result,
                "incorrectly identified whether or not source fluid is air",
                )
            
    def test_source_fluid_is_water_invalid(self):
        """ Test that source_fluid_is_water throws on an invalid value """
        with self.assertRaises(SystemExit):
            SourceType.source_fluid_is_water(None)


class TestSinkType(unittest.TestCase):
    """ Unit tests for SinkType """

    def test_from_string(self):
        """ Test that from_string function returns correct Enum values """
        for strval, result in [
            ['Air', SinkType.AIR],
            ['Water', SinkType.WATER],
            ['Glycol25', SinkType.GLYCOL25]
            ]:
            self.assertEqual(
                SinkType.from_string(strval),
                result,
                "incorrect SourceType returned",
                )
            
    def test_from_string_invalid(self):
        """ Test that from_string throws on an invalid value """
        with self.assertRaises(SystemExit):
            SinkType.from_string(None)

class TestBackupCtrlType(unittest.TestCase):
    def test_backup_ctrl_type_from_string(self):
        """ Test that BackupCtrlType.from_string returns correct enum values """
        for strval, expected in [
            ['None', BackupCtrlType.NONE],
            ['TopUp', BackupCtrlType.TOPUP],
            ['Substitute', BackupCtrlType.SUBSTITUTE],
            ]:
            self.assertEqual(
                BackupCtrlType.from_string(strval),
                expected,
                "incorrect BackupCtrlType returned"
            )
    
    def test_backup_ctrl_type_from_string_invalid(self):
        """ Test that from_string throws on an invalid value """
        with self.assertRaises(SystemExit):
            BackupCtrlType.from_string(None)

class TestHeatPump(unittest.TestCase):
    def setUp(self):
        self.heat_dict      =  {
                                    'type': 'HeatPump',
                                   'EnergySupply': 'mains_gas',
                                   'source_type': 'OutsideAir',
                                   'sink_type': 'Water',
                                   'backup_ctrl_type': 'TopUp',
                                   'time_delay_backup': 1.0,
                                   'modulating_control': True,
                                   'min_modulation_rate_35': 0.35,
                                   'min_modulation_rate_55': 0.4,
                                   'time_constant_onoff_operation': 140,
                                   'temp_return_feed_max': 70,
                                   'temp_lower_operating_limit': -5.0,
                                   'min_temp_diff_flow_return_for_hp_to_operate': 0.0,
                                   'var_flow_temp_ctrl_during_test': False,
                                   'power_heating_circ_pump': 0.015,
                                   'power_source_circ_pump': 0.01,
                                   'power_standby': 0.015,
                                   'power_crankcase_heater': 0.01,
                                   'power_off': 0.015,
                                   'power_max_backup': 3.0,
                                   'test_data_EN14825': [{'test_letter': 'A', 
                                                  'capacity': 8.4, 
                                                  'cop': 4.6,
                                                  'degradation_coeff': 0.9, 
                                                  'design_flow_temp': 35,
                                                  'temp_outlet': 34,
                                                  'temp_source': 0, 
                                                  'temp_test': -7}, 
                                                  {'test_letter': 'B',
                                                    'capacity': 8.3, 
                                                    'cop': 4.9, 
                                                    'degradation_coeff': 0.9, 
                                                    'design_flow_temp': 35, 
                                                    'temp_outlet': 30, 
                                                    'temp_source': 0, 
                                                    'temp_test': 2},
                                                  {'test_letter': 'C',
                                                   'capacity': 8.3,
                                                   'cop': 5.1,
                                                   'degradation_coeff': 0.9, 
                                                   'design_flow_temp': 35, 
                                                   'temp_outlet': 27, 
                                                   'temp_source': 0, 
                                                   'temp_test': 7},
                                                  {'test_letter': 'D', 
                                                   'capacity': 8.2, 
                                                   'cop': 5.4, 
                                                   'degradation_coeff': 0.95, 
                                                   'design_flow_temp': 35, 
                                                   'temp_outlet': 24, 
                                                   'temp_source': 0, 
                                                   'temp_test': 12},
                                                   {'test_letter': 'F', 
                                                    'capacity': 8.4, 
                                                    'cop': 4.6, 
                                                    'degradation_coeff': 0.9, 
                                                    'design_flow_temp': 35, 
                                                    'temp_outlet': 34, 
                                                    'temp_source': 0, 
                                                    'temp_test': -7},
                                                   {"test_letter": "A",
                                                    "capacity": 8.8,
                                                    "cop": 3.2,
                                                    "degradation_coeff": 0.90,
                                                    "design_flow_temp": 55,
                                                    "temp_outlet": 52,
                                                    "temp_source": 0,
                                                    "temp_test": -7
                                                   },
                                                   {
                                                    "test_letter": "B",
                                                    "capacity": 8.6,
                                                    "cop": 3.6,
                                                    "degradation_coeff": 0.90,
                                                    "design_flow_temp": 55,
                                                    "temp_outlet": 42,
                                                    "temp_source": 0,
                                                    "temp_test": 2
                                                   },
                                                   {
                                                    "test_letter": "C",
                                                    "capacity": 8.5,
                                                    "cop": 3.9,
                                                    "degradation_coeff": 0.98,
                                                    "design_flow_temp": 55,
                                                    "temp_outlet": 36,
                                                    "temp_source": 0,
                                                    "temp_test": 7
                                                   },
                                                   {
                                                    "test_letter": "D",
                                                    "capacity": 8.5,
                                                    "cop": 4.3,
                                                    "degradation_coeff": 0.98,
                                                    "design_flow_temp": 55,
                                                    "temp_outlet": 30,
                                                    "temp_source": 0,
                                                    "temp_test": 12
                                                   },
                                                   {
                                                    "test_letter": "F",
                                                    "capacity": 8.8,
                                                    "cop": 3.2,
                                                    "degradation_coeff": 0.90,
                                                    "design_flow_temp": 55,
                                                    "temp_outlet": 52,
                                                    "temp_source": 0,
                                                    "temp_test": -7
                                                   }
                                                  ]
                                   }
        self.simtime        = SimulationTime(0, 2, 1)
        self.energysupply   = EnergySupply(FuelType.MAINS_GAS, self.simtime)
        self.energy_supply_conn_name_auxiliary = 'HeatPump_auxiliary: hp'
        self.windspeed      = [3.7, 3.8]
        self.wind_direction = [200, 220]
        self.airtemp        = [0.0, 2.5]
        self.diffuse_horizontal_radiation = [333, 610]
        self.direct_beam_radiation = [420, 750]
        self.solar_reflectivity_of_ground = [0.2] * 8760
        self.latitude = 51.42
        self.longitude = -0.75
        self.timezone = 0
        self.start_day = 0
        self.end_day = 0
        self.time_series_step = 1
        self.january_first = 1
        self.daylight_savings = "not applicable"
        self.leap_day_included = False
        self.direct_beam_conversion_needed = False
        self.shading_segments = [
            {"number": 1, "start": 180, "end": 135},
            {"number": 2, "start": 135, "end": 90},
        ]
        self.extcond = ExternalConditions(
            self.simtime,
            self.airtemp,
            self.windspeed,
            self.wind_direction,
            self.diffuse_horizontal_radiation,
            self.direct_beam_radiation,
            self.solar_reflectivity_of_ground,
            self.latitude,
            self.longitude,
            self.timezone,
            self.start_day,
            self.end_day,
            self.time_series_step,
            self.january_first,
            self.daylight_savings,
            self.leap_day_included,
            self.direct_beam_conversion_needed,
            self.shading_segments
        )
        self.number_of_zones = 2

        self.heat_pump = HeatPump(self.heat_dict,
                                 self.energysupply,
                                 self.energy_supply_conn_name_auxiliary,
                                 self.simtime,
                                 self.extcond,
                                 self.number_of_zones)
        
        # Test data for heat_neatwork
        self.heat_dict_heat_nw =  {
                                    'type': 'HeatPump',
                                   'EnergySupply': 'mains_gas',
                                   'source_type': 'HeatNetwork',
                                   'sink_type': 'Water',
                                   'backup_ctrl_type': 'TopUp',
                                   "temp_distribution_heat_network": 20.0,
                                   'time_delay_backup': 2.0,
                                   'modulating_control': True,
                                   'min_modulation_rate_35': 0.35,
                                   'min_modulation_rate_55': 0.4,
                                   'time_constant_onoff_operation': 140,
                                   'temp_return_feed_max': 70.0,
                                   'temp_lower_operating_limit': -5.0,
                                   'min_temp_diff_flow_return_for_hp_to_operate': 0.0,
                                   'var_flow_temp_ctrl_during_test': False,
                                   'power_heating_circ_pump': 0.015,
                                   'power_source_circ_pump': 0.01,
                                   'power_standby': 0.015,
                                   'power_crankcase_heater': 0.01,
                                   'power_off': 0.015,
                                   'power_max_backup': 3.0,
                                   'test_data_EN14825': [{'test_letter': 'A', 
                                                  'capacity': 8.4, 
                                                  'cop': 4.6,
                                                  'degradation_coeff': 0.9, 
                                                  'design_flow_temp': 35,
                                                  'temp_outlet': 34,
                                                  'temp_source': 0, 
                                                  'temp_test': -7}, 
                                                  {'test_letter': 'B',
                                                    'capacity': 8.3, 
                                                    'cop': 4.9, 
                                                    'degradation_coeff': 0.9, 
                                                    'design_flow_temp': 35, 
                                                    'temp_outlet': 30, 
                                                    'temp_source': 0, 
                                                    'temp_test': 2},
                                                  {'test_letter': 'C',
                                                   'capacity': 8.3,
                                                   'cop': 5.1,
                                                   'degradation_coeff': 0.9, 
                                                   'design_flow_temp': 35, 
                                                   'temp_outlet': 27, 
                                                   'temp_source': 0, 
                                                   'temp_test': 7},
                                                  {'test_letter': 'D', 
                                                   'capacity': 8.2, 
                                                   'cop': 5.4, 
                                                   'degradation_coeff': 0.95, 
                                                   'design_flow_temp': 35, 
                                                   'temp_outlet': 24, 
                                                   'temp_source': 0, 
                                                   'temp_test': 12},
                                                   {'test_letter': 'F', 
                                                    'capacity': 8.4, 
                                                    'cop': 4.6, 
                                                    'degradation_coeff': 0.9, 
                                                    'design_flow_temp': 35, 
                                                    'temp_outlet': 34, 
                                                    'temp_source': 0, 
                                                    'temp_test': -7}]
                                   }
        # Test data for exhaust heat pump
        self.heat_dict_exhaust  =  {
                                    'type': 'HeatPump',
                                   'EnergySupply': 'mains_gas',
                                   'source_type': 'ExhaustAirMixed',
                                   'sink_type': 'Water',
                                   'backup_ctrl_type': 'Substitute',
                                   'time_delay_backup': 2.0,
                                   'modulating_control': True,
                                   'min_modulation_rate_35': 0.35,
                                   'min_modulation_rate_55': 0.4,
                                   'time_constant_onoff_operation': 140,
                                   'temp_return_feed_max': 70,
                                   'temp_lower_operating_limit': -5.0,
                                   'min_temp_diff_flow_return_for_hp_to_operate': 0.0,
                                   'var_flow_temp_ctrl_during_test': True,
                                   'power_heating_circ_pump': 0.015,
                                   'power_source_circ_pump': 0.01,
                                   'power_standby': 0.015,
                                   'power_crankcase_heater': 0.01,
                                   'power_off': 0.015,
                                   'power_max_backup': 3.0,
                                   "eahp_mixed_max_temp": 10,
                                   "eahp_mixed_min_temp": 0,
                                   'test_data_EN14825': [{"air_flow_rate": 100.0,
                                                  'test_letter': 'A', 
                                                  'capacity': 8.4, 
                                                  'cop': 4.6,
                                                  'degradation_coeff': 0.9, 
                                                  'design_flow_temp': 35,
                                                  'temp_outlet': 34,
                                                  'temp_source': 0, 
                                                  'temp_test': -7,
                                                  "eahp_mixed_ext_air_ratio": 0.62}, 
                                                  {"air_flow_rate": 100.0,
                                                   'test_letter': 'B',
                                                    'capacity': 8.3, 
                                                    'cop': 4.9, 
                                                    'degradation_coeff': 0.9, 
                                                    'design_flow_temp': 35, 
                                                    'temp_outlet': 30, 
                                                    'temp_source': 0, 
                                                    'temp_test': 2,
                                                    "eahp_mixed_ext_air_ratio": 0.62},
                                                  {"air_flow_rate": 100.0,
                                                   'test_letter': 'C',
                                                   'capacity': 8.3,
                                                   'cop': 5.1,
                                                   'degradation_coeff': 0.9, 
                                                   'design_flow_temp': 35, 
                                                   'temp_outlet': 27, 
                                                   'temp_source': 0, 
                                                   'temp_test': 7,
                                                   "eahp_mixed_ext_air_ratio": 0.62},
                                                  {"air_flow_rate": 100.0,
                                                   'test_letter': 'D', 
                                                   'capacity': 8.2, 
                                                   'cop': 5.4, 
                                                   'degradation_coeff': 0.95, 
                                                   'design_flow_temp': 35, 
                                                   'temp_outlet': 24, 
                                                   'temp_source': 0, 
                                                   'temp_test': 12,
                                                   "eahp_mixed_ext_air_ratio": 0.62},
                                                   {"air_flow_rate": 100.0,
                                                    'test_letter': 'F', 
                                                    'capacity': 8.4, 
                                                    'cop': 4.6, 
                                                    'degradation_coeff': 0.9, 
                                                    'design_flow_temp': 35, 
                                                    'temp_outlet': 34, 
                                                    'temp_source': 0, 
                                                    'temp_test': -7,
                                                    "eahp_mixed_ext_air_ratio": 0.62}                                                ]
                                   }
        self.heat_dict_sinktype_air = {
                                   'type': 'HeatPump',
                                   'EnergySupply': 'mains_gas',
                                   'source_type': 'OutsideAir',
                                   'sink_type': 'Air',
                                   'backup_ctrl_type': 'TopUp',
                                   'time_delay_backup': 2.0,
                                   'modulating_control': True,
                                   'min_modulation_rate_35': 0.35,
                                   'min_modulation_rate_55': 0.4,
                                   'time_constant_onoff_operation': 140,
                                   'temp_return_feed_max': 70.0,
                                   'temp_lower_operating_limit': -5.0,
                                   'min_temp_diff_flow_return_for_hp_to_operate': 0.0,
                                   'var_flow_temp_ctrl_during_test': True,
                                   'power_heating_circ_pump': 0.015,
                                   'power_source_circ_pump': 0.01,
                                   'power_standby': 0.015,
                                   'power_crankcase_heater': 0.01,
                                   'power_off': 0.015,
                                   'power_max_backup': 3.0,
                                   'min_modulation_rate_20' : 20.0,
                                   'test_data_EN14825': [{'test_letter': 'A', 
                                                  'capacity': 8.4, 
                                                  'cop': 4.6,
                                                  'degradation_coeff': 0.9, 
                                                  'design_flow_temp': 35,
                                                  'temp_outlet': 34,
                                                  'temp_source': 0, 
                                                  'temp_test': -7}, 
                                                  {'test_letter': 'B',
                                                    'capacity': 8.3, 
                                                    'cop': 4.9, 
                                                    'degradation_coeff': 0.9, 
                                                    'design_flow_temp': 35, 
                                                    'temp_outlet': 30, 
                                                    'temp_source': 0, 
                                                    'temp_test': 2},
                                                  {'test_letter': 'C',
                                                   'capacity': 8.3,
                                                   'cop': 5.1,
                                                   'degradation_coeff': 0.9, 
                                                   'design_flow_temp': 35, 
                                                   'temp_outlet': 27, 
                                                   'temp_source': 0, 
                                                   'temp_test': 7},
                                                  {'test_letter': 'D', 
                                                   'capacity': 8.2, 
                                                   'cop': 5.4, 
                                                   'degradation_coeff': 0.95, 
                                                   'design_flow_temp': 35, 
                                                   'temp_outlet': 24, 
                                                   'temp_source': 0, 
                                                   'temp_test': 12},
                                                   {'test_letter': 'F', 
                                                    'capacity': 8.4, 
                                                    'cop': 4.6, 
                                                    'degradation_coeff': 0.9, 
                                                    'design_flow_temp': 35, 
                                                    'temp_outlet': 34, 
                                                    'temp_source': 0, 
                                                    'temp_test': -7}
                                                  ]
                                   }
        
        self.boiler_dict =  {'EnergySupply': 'mains gas',
                             'EnergySupply_aux': 'mains elec', 
                             'rated_power': 24.0, 
                             'efficiency_full_load': 0.891, 
                             'efficiency_part_load': 0.991, 
                             'boiler_location': HeatSourceLocation.INTERNAL,
                             'modulation_load': 0.3, 
                             'electricity_circ_pump': 0.06, 
                             'electricity_part_load': 0.0131, 
                             'electricity_full_load': 0.0388, 
                             'electricity_standby': 0.0244}

    def test_init_no_backup_ctrl_type(self):
        """ Test that power_max_backup is 0 if there if BackupCtrlType is None """
        
        self.heat_dict['backup_ctrl_type'] = 'None'
        self.energysupply = EnergySupply(FuelType.MAINS_GAS, self.simtime)
        
        self.heat_pump = HeatPump(self.heat_dict, self.energysupply, self.energy_supply_conn_name_auxiliary,
                                  self.simtime, self.extcond, self.number_of_zones)
        
        self.assertEqual(self.heat_pump._HeatPump__power_max_backup, 0)
        
    def test_init_missing_heat_network(self):
        """ Test that the constructor throws if the heat network isn't specified """
        self.heat_dict['source_type'] = 'HeatNetwork'
        self.energysupply = EnergySupply(FuelType.MAINS_GAS, self.simtime)
        
        with self.assertRaises(SystemExit):
            self.heat_pump = HeatPump(self.heat_dict, self.energysupply, self.energy_supply_conn_name_auxiliary,
                                      self.simtime, self.extcond, self.number_of_zones)
    
    def test_init_overvent_ratio_too_high(self):
        """ Test that the constructor throws if the overvent ratio is above 1 """
        self.heat_dict['source_type'] = 'ExhaustAirMVHR'
        self.heat_dict['test_data_EN14825'] = [
            {'test_letter': 'A', 'air_flow_rate': 1050, 'design_flow_temp': 45, 'temp_outlet': 35, 'temp_source': 40, 'temp_test': 40, 'capacity': 10, 'cop': 1, 'degradation_coeff': 0.6},
            {'test_letter': 'B', 'air_flow_rate': 1050, 'design_flow_temp': 45, 'temp_outlet': 35, 'temp_source': 41, 'temp_test': 41, 'capacity': 11, 'cop': 1, 'degradation_coeff': 0.7},
            {'test_letter': 'C', 'air_flow_rate': 1050, 'design_flow_temp': 45, 'temp_outlet': 35, 'temp_source': 42, 'temp_test': 42, 'capacity': 12, 'cop': 1, 'degradation_coeff': 0.8},
            {'test_letter': 'D', 'air_flow_rate': 1050, 'design_flow_temp': 45, 'temp_outlet': 35, 'temp_source': 43, 'temp_test': 43, 'capacity': 13, 'cop': 1, 'degradation_coeff': 0.9},
            {'test_letter': 'F', 'air_flow_rate': 1050, 'design_flow_temp': 45, 'temp_outlet': 35, 'temp_source': 44, 'temp_test': 44, 'capacity': 14, 'cop': 1, 'degradation_coeff': 1.0}
        ]
        self.energysupply = EnergySupply(FuelType.MAINS_GAS, self.simtime)
        
        with self.assertRaises(SystemExit):
            self.heat_pump = HeatPump(self.heat_dict, self.energysupply, self.energy_supply_conn_name_auxiliary,
                                      self.simtime, self.extcond, self.number_of_zones, throughput_exhaust_air=1000)
    
    def test_init_air_flow_rate(self):
        """ Test that the constructor throws there is unexpected air flow rate test data """
        self.heat_dict['source_type'] = 'Ground'
        self.heat_dict['test_data_EN14825'] = [
            {'test_letter': 'A', 'air_flow_rate': 50},
            {'test_letter': 'B', 'air_flow_rate': 50},
            {'test_letter': 'C', 'air_flow_rate': 50},
            {'test_letter': 'D', 'air_flow_rate': 50},
            {'test_letter': 'F', 'air_flow_rate': 50}
        ]
        self.energysupply = EnergySupply(FuelType.MAINS_GAS, self.simtime)
        
        with self.assertRaises(SystemExit):
            self.heat_pump = HeatPump(self.heat_dict, self.energysupply, self.energy_supply_conn_name_auxiliary,
                                      self.simtime, self.extcond, self.number_of_zones, throughput_exhaust_air=1000)
    
    def test_init_unique_air_ratio(self):
        """ Test that the constructor throws there is unique air_flow_rate test data """
        self.heat_dict['source_type'] = 'ExhaustAirMixed'
        self.heat_dict['eahp_mixed_min_temp'] = 20
        self.heat_dict['eahp_mixed_max_temp'] = 30
        self.heat_dict['test_data_EN14825'] = [
            {'test_letter': 'A', 'eahp_mixed_ext_air_ratio': 0.5, 'air_flow_rate': 50, 'design_flow_temp': 45, 'temp_outlet': 35, 'temp_source': 40, 'temp_test': 40, 'capacity': 10, 'cop': 1, 'degradation_coeff': 0.6},
            {'test_letter': 'B', 'eahp_mixed_ext_air_ratio': 0.5, 'air_flow_rate': 50, 'design_flow_temp': 45, 'temp_outlet': 35, 'temp_source': 41, 'temp_test': 41, 'capacity': 11, 'cop': 1, 'degradation_coeff': 0.7},
            {'test_letter': 'C', 'eahp_mixed_ext_air_ratio': 0.5, 'air_flow_rate': 50, 'design_flow_temp': 45, 'temp_outlet': 35, 'temp_source': 42, 'temp_test': 42, 'capacity': 12, 'cop': 1, 'degradation_coeff': 0.8},
            {'test_letter': 'D', 'eahp_mixed_ext_air_ratio': 0.5, 'air_flow_rate': 50, 'design_flow_temp': 45, 'temp_outlet': 35, 'temp_source': 43, 'temp_test': 43, 'capacity': 13, 'cop': 1, 'degradation_coeff': 0.9},
            {'test_letter': 'F', 'eahp_mixed_ext_air_ratio': 0.6, 'air_flow_rate': 50, 'design_flow_temp': 45, 'temp_outlet': 35, 'temp_source': 44, 'temp_test': 44, 'capacity': 14, 'cop': 1, 'degradation_coeff': 1.0}
        ]
        self.energysupply = EnergySupply(FuelType.MAINS_GAS, self.simtime)
        
        with self.assertRaises(SystemExit):
            self.heat_pump = HeatPump(self.heat_dict, self.energysupply, self.energy_supply_conn_name_auxiliary,
                                      self.simtime, self.extcond, self.number_of_zones, throughput_exhaust_air=1000)

    def test_init_buffer_tank(self):
        """ Test that the buffer tank is initialised if given """
        self.heat_dict['BufferTank'] = {'daily_losses': 10, 'volume': 100, 'pump_fixed_flow_rate': 5, 'pump_power_at_flow_rate': 10}
        self.energysupply = EnergySupply(FuelType.MAINS_GAS, self.simtime)
        self.heat_pump = HeatPump(self.heat_dict, self.energysupply, self.energy_supply_conn_name_auxiliary,
                                  self.simtime, self.extcond, self.number_of_zones, throughput_exhaust_air=1000)
        
        self.assertEqual(self.heat_pump._HeatPump__buffer_tank._BufferTank__volume, 100)
    
    def test_buffer_int_gains(self):
        """ Test that buffer_int_gains returns the gains from the buffer tank """
        self.heat_dict['BufferTank'] = {'daily_losses': 10, 'volume': 100, 'pump_fixed_flow_rate': 5, 'pump_power_at_flow_rate': 10}
        self.energysupply = EnergySupply(FuelType.MAINS_GAS, self.simtime)
        self.heat_pump = HeatPump(self.heat_dict, self.energysupply, self.energy_supply_conn_name_auxiliary,
                                  self.simtime, self.extcond, self.number_of_zones, throughput_exhaust_air=1000)
        self.heat_pump._HeatPump__buffer_tank = MagicMock()
        self.heat_pump._HeatPump__buffer_tank.internal_gains.return_value = 3
        
        self.assertEqual(self.heat_pump.buffer_int_gains(), 3)
        
    def test_buffer_int_gains_no_buffer_tank(self):
        """ Test that buffer_int_gains returns 0 if there is no buffer tank """
        self.energysupply = EnergySupply(FuelType.MAINS_GAS, self.simtime)
        self.heat_pump = HeatPump(self.heat_dict, self.energysupply, self.energy_supply_conn_name_auxiliary,
                                  self.simtime, self.extcond, self.number_of_zones, throughput_exhaust_air=1000)
        
        self.assertEqual(self.heat_pump.buffer_int_gains(), 0)
    
    def test_create_service_connection(self):
        ''' Test creation of EnergySupplyConnection for the service name given''' 
        self.service_name = 'new_service'
        # Ensure the service name does not exist in __energy_supply_connections
        self.assertNotIn(self.service_name, 
                         self.heat_pump._HeatPump__energy_supply_connections)
        # Call the method under test
        self.heat_pump._HeatPump__create_service_connection(self.service_name)
        # Check that the service name was added to __energy_supply_connections
        self.assertIn(self.service_name,
                      self.heat_pump._HeatPump__energy_supply_connections)
        # Check system exit when connection is created with exiting service name
        with self.assertRaises(SystemExit):
            self.heat_pump._HeatPump__create_service_connection(self.service_name)
    
        # Check with heat_network
        self.energy_supply_conn_name_auxiliary = 'HeatPump_auxiliary: hp1'
        self.energy_supply_heat_source = EnergySupply(simulation_time = self.simtime ,
                                                      fuel_type = FuelType.CUSTOM)
        self.heat_pump_nw = HeatPump(self.heat_dict_heat_nw,
                                 self.energysupply,
                                 self.energy_supply_conn_name_auxiliary,
                                 self.simtime,
                                 self.extcond,
                                 self.number_of_zones,
                                 energy_supply_heat_source = self.energy_supply_heat_source)
        # Call the method under test
        self.heat_pump_nw._HeatPump__create_service_connection('new_service_nw')
        self.assertIn('new_service_nw',
                      self.heat_pump_nw._HeatPump__energy_supply_connections) 
    
    
    def test_create_service_hot_water_combi(self):
        ''' Check BoilerServiceWaterCombi object is created correctly'''
    
        self.energy_supply_conn_name_auxiliary = 'HeatPump_auxiliary: boiler'
        self.boiler = Boiler(self.boiler_dict,
                             self.energysupply,
                             self.energy_supply_conn_name_auxiliary,
                             self.simtime,
                             self.extcond, 
                             )
        self.heat_pump_with_boiler = HeatPump(self.heat_dict,
                                 self.energysupply,
                                 self.energy_supply_conn_name_auxiliary,
                                 self.simtime,
                                 self.extcond,
                                 self.number_of_zones,
                                 boiler = self.boiler)
    
        self.service_name = 'service_hot_water_combi'
        self.coldfeed = ColdWaterSource([1.0, 1.2], self.simtime, 0, 1)
        self.temp_hot_water = 50
        self.boiler_data = {'type': 'CombiBoiler',
                             'ColdWaterSource': 'mains water', 
                             'HeatSourceWet': 'hp', 
                             'Control': 'hw timer', 
                             'separate_DHW_tests': 'M&L', 
                             'rejected_energy_1': 0.0004, 
                             'fuel_energy_2': 13.078, 
                             'rejected_energy_2': 0.0004, 
                             'storage_loss_factor_2': 0.91574, 
                             'rejected_factor_3': 0, 
                             'daily_HW_usage': 120, 
                             'setpoint_temp': 60.0}
        boiler_service_WaterCombi_obj = self.heat_pump_with_boiler.create_service_hot_water_combi( 
                                                       self.boiler_data,
                                                       self.service_name,
                                                       self.temp_hot_water,
                                                       self.coldfeed)
    
        self.assertTrue(isinstance(boiler_service_WaterCombi_obj,BoilerServiceWaterCombi))
    
        # Check function does system exit if boiler object is not defined
        self.energy_supply_conn_name_auxiliary = 'HeatPump_auxiliary: boiler1'
        self.heat_pump = HeatPump(self.heat_dict,
                                 self.energysupply,
                                 self.energy_supply_conn_name_auxiliary,
                                 self.simtime,
                                 self.extcond,
                                 self.number_of_zones)
        with self.assertRaises(SystemExit):          
            self.heat_pump.create_service_hot_water_combi( self.boiler_data,
                                                           self.service_name,
                                                           self.temp_hot_water,
                                                           self.coldfeed)            
    
    
    def test_create_service_hot_water(self):
        ''' Check the function returns HeatPumpServiceWater object'''
    
        self.energy_supply_conn_name_auxiliary = 'HeatPump_auxiliary: HotWater'
        self.heat_pump = HeatPump(self.heat_dict,
                                 self.energysupply,
                                 self.energy_supply_conn_name_auxiliary,
                                 self.simtime,
                                 self.extcond,
                                 self.number_of_zones)
        self.service_name = 'service_hot_water'
        self.temp_limit_upper = 60.0
        self.coldfeed = ColdWaterSource([1.0, 1.2], self.simtime, 0, 1)
        self.temp_hot_water = 50

        controlmin = SetpointTimeControl([52, 52, None, 52], self.simtime, 0, 1)
        controlmax = SetpointTimeControl([60, 60, 60, 60], self.simtime, 0, 1)

        heatpump_servicewater_obj = self.heat_pump.create_service_hot_water(self.service_name,
                                                self.temp_limit_upper,
                                                self.coldfeed,
                                                controlmin = controlmin,
                                                controlmax = controlmax,
                                                )
    
        self.assertTrue(isinstance(heatpump_servicewater_obj, HeatPumpServiceWater))
    
        self.assertIn(self.service_name,
                      self.heat_pump._HeatPump__energy_supply_connections)
    
        # Check the with boiler data in heat pump
        self.energy_supply_conn_name_auxiliary = 'HeatPump_auxiliary: HotWater_boiler'
    
        self.heat_pump_with_boiler = HeatPump(self.heat_dict,
                                 self.energysupply,
                                 self.energy_supply_conn_name_auxiliary,
                                 self.simtime,
                                 self.extcond,
                                 self.number_of_zones,
                                 boiler = MagicMock()
                                 )
        self.service_name = 'service_hot_water_boiler'
        self.heat_pump_with_boiler.create_service_hot_water(self.service_name,
                                                self.temp_limit_upper,
                                                self.coldfeed,
                                                controlmin = controlmin,
                                                controlmax = controlmax,
                                                )
        self.heat_pump_with_boiler._HeatPump__boiler. \
            create_service_hot_water_regular.assert_called_once_with(
                                self.service_name,
                                self.coldfeed,
                                controlmin,
                                controlmax,
                                )
    
    def test_create_service_space_heating(self):
        ''' Check the function returns HeatPumpServiceSpace object'''        
    
        self.service_name = 'service_space'
        self.temp_limit_upper = 50.0
        self.temp_diff_emit_dsgn = 50.0
        self.control  = None
        self.volume_heated = 250.0
    
        heatpump_servicespace_obj = self.heat_pump.create_service_space_heating(
                                                    self.service_name,
                                                    self.temp_limit_upper,
                                                    self.temp_diff_emit_dsgn,
                                                    self.control,
                                                    self.volume_heated
                                                    )
    
        self.assertTrue(isinstance(heatpump_servicespace_obj, HeatPumpServiceSpace))
    
        self.assertIn(self.service_name,
                      self.heat_pump._HeatPump__energy_supply_connections)
    
        # Check the with boiler data in heat pump
        self.energy_supply_conn_name_auxiliary = 'HeatPump_auxiliary: SpaceHeating_boiler'
    
        self.heat_pump_with_boiler = HeatPump(self.heat_dict,
                                 self.energysupply,
                                 self.energy_supply_conn_name_auxiliary,
                                 self.simtime,
                                 self.extcond,
                                 self.number_of_zones,
                                 boiler = MagicMock()
                                 )
        self.service_name = 'service_space_boiler'
        self.heat_pump_with_boiler.create_service_space_heating(
                                                    self.service_name,
                                                    self.temp_limit_upper,
                                                    self.temp_diff_emit_dsgn,
                                                    self.control,
                                                    self.volume_heated
                                                    )
        self.heat_pump_with_boiler._HeatPump__boiler. \
            create_service_space_heating.assert_called_once_with(
                                self.service_name,
                                self.control) 
        self.assertIn(self.service_name,
                      self.heat_pump_with_boiler._HeatPump__energy_supply_connections)
    
        # Check with exhaust air heat pump
        self.energy_supply_conn_name_auxiliary = 'HeatPump_auxiliary: exhaust_service_space' 
        self.heat_pump_exhaust = HeatPump(self.heat_dict_exhaust,
                                 self.energysupply,
                                 self.energy_supply_conn_name_auxiliary,
                                 self.simtime,
                                 self.extcond,
                                 self.number_of_zones,
                                 throughput_exhaust_air = 101)
    
        self.service_name = 'service_space_exhaust'        
        self.heat_pump_exhaust.create_service_space_heating(
                                                    self.service_name,
                                                    self.temp_limit_upper,
                                                    self.temp_diff_emit_dsgn,
                                                    self.control,
                                                    self.volume_heated
                                                    )        
        self.assertAlmostEqual(self.heat_pump_exhaust._HeatPump__volume_heated_all_services,
                               250.0)        
    
    
    def test_create_service_space_heating_warm_air(self):
        ''' Check HeatPumpServiceSpaceWarmAir object is returned'''
        self.service_name = 'service_space_warmair'
        self.control  = None
        self.volume_heated = 250.0
        self.frac_convective = 0.9
        # Check the system exit is raised when Sink type is not air
        with self.assertRaises(SystemExit): 
            self.heat_pump.create_service_space_heating_warm_air(
                                                        self.service_name,
                                                        self.control,
                                                        self.frac_convective,
                                                        self.volume_heated
                                                        )
    
        # Check without boiler object and sink type 'AIR'    
        self.energy_supply_conn_name_auxiliary = 'HeatPump_auxiliary: sink_air'
        self.heat_pump_sink_air = HeatPump(self.heat_dict_sinktype_air,
                                 self.energysupply,
                                 self.energy_supply_conn_name_auxiliary,
                                 self.simtime,
                                 self.extcond,
                                 self.number_of_zones,
                                )
        heatpump_servicespace_warmair_obj = self.heat_pump_sink_air.create_service_space_heating_warm_air(
                                                        self.service_name,
                                                        self.control,
                                                        self.frac_convective,
                                                        self.volume_heated
                                                        )
    
    
        self.assertTrue(isinstance(heatpump_servicespace_warmair_obj, HeatPumpServiceSpaceWarmAir))
    
        self.assertIn(self.service_name,
                      self.heat_pump_sink_air._HeatPump__energy_supply_connections)        
    
        # Check that warm air hybrid heat pump service cannot be created
        boiler = Boiler(
            self.boiler_dict,
            self.energysupply,
            self.energy_supply_conn_name_auxiliary,
            self.simtime,
            self.extcond, 
            )
        hybrid_warm_air_hp = HeatPump(
            self.heat_dict_sinktype_air,
            self.energysupply,
            "Aux EnergySupply connection name",
            self.simtime,
            self.extcond,
            self.number_of_zones,
            boiler=boiler,
            )
        self.assertRaises(
            ValueError,
            hybrid_warm_air_hp.create_service_space_heating_warm_air,
            "Hybrid HP warm air service",
            self.control,
            self.frac_convective,
            self.volume_heated,
            )
    
    def test_create_service_space_heating_warm_air_exhaust_air(self):
        """ Test that create_service_space_heating_warm_air updates __volume_heated_all_services for exhaust air """
        self.heat_dict['source_type'] = 'ExhaustAirMixed'
        self.heat_dict['eahp_mixed_min_temp'] = 20
        self.heat_dict['eahp_mixed_max_temp'] = 30
        self.heat_dict['test_data_EN14825'] = [
            {'test_letter': 'A', 'eahp_mixed_ext_air_ratio': 0.5, 'air_flow_rate': 50, 'design_flow_temp': 45, 'temp_outlet': 35, 'temp_source': 40, 'temp_test': 40, 'capacity': 10, 'cop': 1, 'degradation_coeff': 0.6},
            {'test_letter': 'B', 'eahp_mixed_ext_air_ratio': 0.5, 'air_flow_rate': 50, 'design_flow_temp': 45, 'temp_outlet': 35, 'temp_source': 41, 'temp_test': 41, 'capacity': 11, 'cop': 1, 'degradation_coeff': 0.7},
            {'test_letter': 'C', 'eahp_mixed_ext_air_ratio': 0.5, 'air_flow_rate': 50, 'design_flow_temp': 45, 'temp_outlet': 35, 'temp_source': 42, 'temp_test': 42, 'capacity': 12, 'cop': 1, 'degradation_coeff': 0.8},
            {'test_letter': 'D', 'eahp_mixed_ext_air_ratio': 0.5, 'air_flow_rate': 50, 'design_flow_temp': 45, 'temp_outlet': 35, 'temp_source': 43, 'temp_test': 43, 'capacity': 13, 'cop': 1, 'degradation_coeff': 0.9},
            {'test_letter': 'F', 'eahp_mixed_ext_air_ratio': 0.5, 'air_flow_rate': 50, 'design_flow_temp': 45, 'temp_outlet': 35, 'temp_source': 44, 'temp_test': 44, 'capacity': 14, 'cop': 1, 'degradation_coeff': 1.0}
        ]
        self.energysupply = EnergySupply(FuelType.MAINS_GAS, self.simtime)
        
        self.heat_pump = HeatPump(self.heat_dict, self.energysupply, self.energy_supply_conn_name_auxiliary,
                                  self.simtime, self.extcond, self.number_of_zones, throughput_exhaust_air=1000)
        
        self.heat_pump._HeatPump__sink_type = SinkType.from_string("Air")
        
        self.heat_pump.create_service_space_heating_warm_air("mains_gas", None, 0.5, 100)
        
        self.assertEqual(self.heat_pump._HeatPump__volume_heated_all_services, 100)
    
    def test_get_temp_source(self):
        # Check with source_type OutsideAir
        self.assertAlmostEqual(self.heat_pump._HeatPump__get_temp_source(), 273.15)
        # Check with ExhaustAirMixed
        self.energy_supply_conn_name_auxiliary = 'HeatPump_auxiliary: exhaust_source'
        throughput_exhaust_air = 101
        project = MagicMock()
        project.temp_internal_air_prev_timestep.return_value = 20
        self.heat_pump_exhaust = HeatPump(self.heat_dict_exhaust,
                                 self.energysupply,
                                 self.energy_supply_conn_name_auxiliary,
                                 self.simtime,
                                 self.extcond,
                                 self.number_of_zones,
                                 throughput_exhaust_air = throughput_exhaust_air,
                                 project = project)
        self.assertAlmostEqual(self.heat_pump_exhaust._HeatPump__get_temp_source(),  280.75)
        # Check with heat_network
        self.energy_supply_conn_name_auxiliary = 'HeatPump_auxiliary: heat_nw'
        self.energy_supply_heat_source = EnergySupply(simulation_time = self.simtime ,
                                         fuel_type = FuelType.CUSTOM)
        self.heat_pump_nw = HeatPump(self.heat_dict_heat_nw,
                                 self.energysupply,
                                 self.energy_supply_conn_name_auxiliary,
                                 self.simtime,
                                 self.extcond,
                                 self.number_of_zones,
                                 energy_supply_heat_source = self.energy_supply_heat_source)
        self.assertAlmostEqual(self.heat_pump_nw._HeatPump__get_temp_source(), 293.15)
        
    def test_get_temp_source_waterground(self):
        """ Test that get_temp_source returns the correct values for WaterGround """
        self.extcond = MagicMock()
        self.extcond.air_temp_annual.return_value = 25
        
        self.heat_dict['source_type'] = 'WaterGround'
        self.energy_supply_conn_name_auxiliary = 'HeatPump_auxiliary: heat_nw'
        self.energy_supply_heat_source = EnergySupply(FuelType.CUSTOM, self.simtime)
        self.heat_pump = HeatPump(self.heat_dict, self.energysupply, self.energy_supply_conn_name_auxiliary, self.simtime, self.extcond,
                                     self.number_of_zones, energy_supply_heat_source = self.energy_supply_heat_source)
        self.assertAlmostEqual(self.heat_pump._HeatPump__get_temp_source(), 298.15)
    
    def test_get_temp_source_watersurface(self):
        """ Test that get_temp_source returns the correct values for WaterSurface """
        self.extcond = MagicMock()
        self.extcond.air_temp_monthly.return_value = 26
            
        self.heat_dict['source_type'] = 'WaterSurface'
        self.energy_supply_conn_name_auxiliary = 'HeatPump_auxiliary: heat_nw'
        self.energy_supply_heat_source = EnergySupply(FuelType.CUSTOM, self.simtime)
        self.heat_pump = HeatPump(self.heat_dict, self.energysupply, self.energy_supply_conn_name_auxiliary, self.simtime, self.extcond,
                                     self.number_of_zones, energy_supply_heat_source = self.energy_supply_heat_source)
        self.assertAlmostEqual(self.heat_pump._HeatPump__get_temp_source(), 299.15)
    
    def test_get_temp_source_airmvhr(self):
        """ Test that get_temp_source returns the correct values for ExhaustAirMwhr """
        self.extcond = MagicMock()
        project = MagicMock()
        project.temp_internal_air_prev_timestep.return_value = 20
        
        self.heat_dict['source_type'] = 'Ground'
        self.energy_supply_conn_name_auxiliary = 'HeatPump_auxiliary: heat_nw'
        self.energy_supply_heat_source = EnergySupply(FuelType.CUSTOM, self.simtime)
        self.heat_pump = HeatPump(self.heat_dict, self.energysupply, self.energy_supply_conn_name_auxiliary, self.simtime, self.extcond,
                                     self.number_of_zones, energy_supply_heat_source = self.energy_supply_heat_source, project = project)
        self.heat_pump._HeatPump__source_type = SourceType.EXHAUST_AIR_MVHR
        self.assertAlmostEqual(self.heat_pump._HeatPump__get_temp_source(), 293.15)
        
    def test_get_temp_source_ground(self):
        """ Test that get_temp_source returns the correct values for Ground """
        self.extcond = MagicMock()
        self.extcond.air_temp.return_value = 27
            
        self.heat_dict['source_type'] = 'Ground'
        self.energy_supply_conn_name_auxiliary = 'HeatPump_auxiliary: heat_nw'
        self.energy_supply_heat_source = EnergySupply(FuelType.CUSTOM, self.simtime)
        self.heat_pump = HeatPump(self.heat_dict, self.energysupply, self.energy_supply_conn_name_auxiliary, self.simtime, self.extcond,
                                     self.number_of_zones, energy_supply_heat_source = self.energy_supply_heat_source)
        self.assertAlmostEqual(self.heat_pump._HeatPump__get_temp_source(), 281.15)
        
    def test_get_temp_source_airmev(self):
        """ Test that get_temp_source returns the correct values for ExhaustAirMev """
        self.extcond = MagicMock()
        project = MagicMock()
        project.temp_internal_air_prev_timestep.return_value = 20
            
        self.heat_dict['source_type'] = 'Ground'
        self.energy_supply_conn_name_auxiliary = 'HeatPump_auxiliary: heat_nw'
        self.energy_supply_heat_source = EnergySupply(FuelType.CUSTOM, self.simtime)
        self.heat_pump = HeatPump(self.heat_dict, self.energysupply, self.energy_supply_conn_name_auxiliary, self.simtime, self.extcond,
                                     self.number_of_zones, energy_supply_heat_source = self.energy_supply_heat_source, project = project)
        self.heat_pump._HeatPump__source_type = SourceType.EXHAUST_AIR_MEV
        self.assertAlmostEqual(self.heat_pump._HeatPump__get_temp_source(), 293.15)
    
    def test_thermal_capacity_op_cond(self):
        # Check with source_type OutsideAir
        self.assertAlmostEqual(self.heat_pump._HeatPump__thermal_capacity_op_cond(290.0,260.0),
                                8.607029286155587)
    
        # Check with ExhaustAirMixed
        self.energy_supply_conn_name_auxiliary = 'HeatPump_auxiliary: exhaust_source_capacity'
        throughput_exhaust_air = 101
        project = MagicMock()
        self.heat_pump_exhaust = HeatPump(self.heat_dict_exhaust,
                                 self.energysupply,
                                 self.energy_supply_conn_name_auxiliary,
                                 self.simtime,
                                 self.extcond,
                                 self.number_of_zones,
                                 throughput_exhaust_air = throughput_exhaust_air,
                                 project = project)
        self.assertAlmostEqual(self.heat_pump_exhaust._HeatPump__thermal_capacity_op_cond(300.0,270.0),
                                8.70672362099314)
    
    
    def test_backup_energy_output_max(self):
        # With TopUp backup control
        temp_output =  300.0
        temp_return_feed = 290.0 
        time_available = 1.0
        time_start = 0.0
    
        self.assertAlmostEqual(
            self.heat_pump._HeatPump__backup_energy_output_max(
                temp_output,
                temp_return_feed,
                time_available,
                time_start
                ),
            3.0,
            )
    
        # With substitute backup control
        self.energy_supply_conn_name_auxiliary = 'HeatPump_auxiliary: exhaust_backup_energy' 
        self.heat_pump_exhaust = HeatPump(self.heat_dict_exhaust,
                                 self.energysupply,
                                 self.energy_supply_conn_name_auxiliary,
                                 self.simtime,
                                 self.extcond,
                                 self.number_of_zones,
                                 throughput_exhaust_air = 101)
        self.assertAlmostEqual(
            self.heat_pump._HeatPump__backup_energy_output_max(
                temp_output,
                temp_return_feed,
                time_available,
                time_start,
                ),
            3.0,
            )
    
        #With a hybrid boiler
        self.energy_supply_conn_name_auxiliary = 'HeatPump_auxiliary: hybrid_boiler'
        self.boiler = Boiler(self.boiler_dict,
                             self.energysupply,
                             self.energy_supply_conn_name_auxiliary,
                             self.simtime,
                             self.extcond, 
                             )
        self.ctrl = SetpointTimeControl([21.0,22.0],
                                        self.simtime,
                                        0, #start_day
                                        1.0, #time_series_step
                                        )   
        self.boilerservicespace = self.boiler.create_service_space_heating('service_boilerspace',
                                                     self.ctrl)
        self.heat_pump_with_boiler = HeatPump(self.heat_dict,
                                 self.energysupply,
                                 self.energy_supply_conn_name_auxiliary,
                                 self.simtime,
                                 self.extcond,
                                 self.number_of_zones,
                                 boiler = self.boiler)
        self.assertAlmostEqual(
            self.heat_pump_with_boiler._HeatPump__backup_energy_output_max(
                temp_output,
                temp_return_feed,
                time_available,
                time_start,
                self.boilerservicespace,
                ),
            24.0,
            )
        
        # Test with boiler service water regular
        self.boilerservicewaterregular = self.boiler.create_service_hot_water_regular('service_boilerwater', MagicMock(), self.ctrl, self.ctrl)
        self.assertAlmostEqual(
            self.heat_pump_with_boiler._HeatPump__backup_energy_output_max(
                temp_output,
                temp_return_feed,
                time_available,
                time_start,
                self.boilerservicewaterregular,
                ),
            24.0,
            )
        
        # Should throw on an invalid backup ctrl
        self.heat_pump_with_boiler._HeatPump__backup_ctrl = None
        with self.assertRaises(SystemExit):
            self.heat_pump_with_boiler._HeatPump__backup_energy_output_max(
                temp_output,
                temp_return_feed,
                time_available,
                time_start,
                self.boilerservicespace,
                )
    
    def test_energy_output_max(self):
        ''' Check the maximum energy output'''
        temp_output = 300.0
        temp_return_feed = 295.0         
        hybrid_boiler_service = BoilerServiceSpace(self,                                       
                                        service_name = 'boiler_service_space',
                                        control = MagicMock()
                                    )
    
        #self.simtime_copy = copy.deepcopy(self.simtime)
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(self.heat_pump._HeatPump__energy_output_max(temp_output,
                                                                           temp_return_feed,
                                                                           hybrid_boiler_service),
                [9.015028019161107,9.26483004027644][t_idx])
    
    
    
        # Check with backup SUBSTITUTE
        self.energy_supply_conn_name_auxiliary = 'HeatPump_auxiliary: backup_substitute' 
        project = MagicMock()
        project.temp_internal_air_prev_timestep.return_value = 30
        self.heat_pump_exhaust = HeatPump(self.heat_dict_exhaust,
                                  self.energysupply,
                                  self.energy_supply_conn_name_auxiliary,
                                  self.simtime,
                                  self.extcond,
                                  self.number_of_zones,
                                  throughput_exhaust_air = 101,
                                  project = project) 
        self.simtime.reset()       
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(self.heat_pump_exhaust._HeatPump__energy_output_max(temp_output,
                                                                            temp_return_feed,
                                                                            hybrid_boiler_service),
                    [10.191526455038767, 10.358981076999134][t_idx])
    
        # Test that backup heater takes over when HP source temp lower than operating limit
        project.temp_internal_air_prev_timestep.return_value = -7
        self.simtime.reset()
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(
                    self.heat_pump_exhaust._HeatPump__energy_output_max(
                        temp_output,
                        temp_return_feed,
                        None,
                        ),
                    [3.0, 3.0][t_idx],
                    )
    
    def test_energy_output_max_buffer_tank(self):
        """ Test that energy_output_max returns the correct values with a buffer tank """
        temp_output = 300.0
        temp_return_feed = 295.0
        hybrid_boiler_service = MagicMock()
        
        emitters_data_for_buffer_tank = {
            'temp_emitter_req': 43.32561228292832,
            'power_req_from_buffer_tank': 6.325422354229758,
            'design_flow_temp': 55,
            'target_flow_temp': 48.54166666666667, 
            'temp_rm_prev': 22.488371468978006,
            'variable_flow': True,
            'min_flow_rate': 0.05,
            'max_flow_rate': 0.3,
            'temp_diff_emit_dsgn': 10.0,
            'results': []
        }
        
        self.heat_dict['BufferTank'] = {'daily_losses': 10, 'volume': 100, 'pump_fixed_flow_rate': 50, 'pump_power_at_flow_rate': 10}
        self.energysupply = EnergySupply(FuelType.MAINS_GAS, self.simtime)
        self.heat_pump = HeatPump(self.heat_dict, self.energysupply, self.energy_supply_conn_name_auxiliary,
                                  self.simtime, self.extcond, self.number_of_zones, throughput_exhaust_air=1000)
        
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                energy, emitters_data_for_buffer_tank = self.heat_pump._HeatPump__energy_output_max(temp_output,
                    temp_return_feed,
                    hybrid_boiler_service,
                    emitters_data_for_buffer_tank=emitters_data_for_buffer_tank,
                    service_name='boiler_service_space')
                self.assertAlmostEqual(energy, [8.22273409338514, 8.45325513772415][t_idx])
                
                self.assertEqual(emitters_data_for_buffer_tank['results']['flow_temp_increase_due_to_buffer'], 8.185825328614797)
                self.assertEqual(emitters_data_for_buffer_tank['results']['pump_power_at_flow_rate'], 10)
                self.assertEqual(emitters_data_for_buffer_tank['results']['heat_loss_buffer_kWh'], 0.0964687074719922)
    
    def test_energy_output_max_cost_schedule_hybrid_hp(self):
        """ Test that energy_output_max returns the correct values with a cost_schedule_hybrid_hp """
        temp_output = 300.0
        temp_return_feed = 295.0
        self.boiler = Boiler(self.boiler_dict,
            self.energysupply,
            self.energy_supply_conn_name_auxiliary,
            self.simtime,
            self.extcond, 
            )
        hybrid_boiler_service = BoilerServiceSpace(self.boiler, service_name = 'boiler_service_space', control = MagicMock())
        
        cost_schedule_hybrid_hp = {
            'cost_schedule_start_day': 0, 
            'cost_schedule_time_series_step': 1,
            'cost_schedule_hp': {'main': [16, 20, 24, {'value': 16, 'repeat': 5}]}, 
            'cost_schedule_boiler': {'main': [{'value': 4, 'repeat': 8}]}
        }
        
        self.energysupply = EnergySupply(FuelType.MAINS_GAS, self.simtime)
        self.heat_pump = HeatPump(self.heat_dict, self.energysupply, self.energy_supply_conn_name_auxiliary,
                                  self.simtime, self.extcond, self.number_of_zones, throughput_exhaust_air=1000,
                                  cost_schedule_hybrid_hp=cost_schedule_hybrid_hp, boiler=self.boiler)
        
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                energy = self.heat_pump._HeatPump__energy_output_max(temp_output,
                    temp_return_feed,
                    hybrid_boiler_service,
                    service_name='boiler_service_space')
                self.assertAlmostEqual(energy, [9.015028019161107, 9.26483004027644][t_idx])

    def test_energy_output_max_cost_schedule_hybrid_hp_not_cost_effective(self):
        """ Test that energy_output_max returns the correct values with a cost_schedule_hybrid_hp and not cost effective """
        temp_output = 300.0
        temp_return_feed = 295.0
        self.boiler = Boiler(self.boiler_dict,
            self.energysupply,
            self.energy_supply_conn_name_auxiliary,
            self.simtime,
            self.extcond,
            )
        hybrid_boiler_service = BoilerServiceSpace(self.boiler, service_name = 'boiler_service_space', control = MagicMock())
        
        cost_schedule_hybrid_hp = {
            'cost_schedule_start_day': 0, 
            'cost_schedule_time_series_step': 1,
            'cost_schedule_hp': {'main': [{'value': 40, 'repeat': 8}]}, 
            'cost_schedule_boiler': {'main': [{'value': 5, 'repeat': 8}]}
        }
        
        self.energysupply = EnergySupply(FuelType.MAINS_GAS, self.simtime)
        self.heat_pump = HeatPump(self.heat_dict, self.energysupply, self.energy_supply_conn_name_auxiliary,
                                  self.simtime, self.extcond, self.number_of_zones, throughput_exhaust_air=1000,
                                  cost_schedule_hybrid_hp=cost_schedule_hybrid_hp, boiler=self.boiler)
        
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                energy = self.heat_pump._HeatPump__energy_output_max(temp_output,
                    temp_return_feed,
                    hybrid_boiler_service,
                    service_name='boiler_service_space')
                self.assertAlmostEqual(energy, [24.0, 24.0][t_idx])

    def test_energy_output_max_topup(self):
        """ Test that energy_output_max returns the correct values with a TOPUP backup control type """
        temp_output = 300.0
        temp_return_feed = 295.0
        self.extcond = MagicMock()
        self.boiler = Boiler(self.boiler_dict,
            self.energysupply,
            self.energy_supply_conn_name_auxiliary,
            self.simtime,
            self.extcond, 
            )
        hybrid_boiler_service = BoilerServiceSpace(self.boiler, service_name = 'boiler_service_space', control = MagicMock())
        
        self.extcond.air_temp.return_value = -5
        
        self.heat_dict['BackupCtrlType'] = 'TOPUP'
        
        self.energysupply = EnergySupply(FuelType.MAINS_GAS, self.simtime)
        self.heat_pump = HeatPump(self.heat_dict, self.energysupply, self.energy_supply_conn_name_auxiliary,
                                  self.simtime, self.extcond, self.number_of_zones, throughput_exhaust_air=1000,
                                  boiler=self.boiler)
        
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                energy = self.heat_pump._HeatPump__energy_output_max(temp_output,
                    temp_return_feed,
                    hybrid_boiler_service,
                    service_name='boiler_service_space')
                self.assertAlmostEqual(energy, [24.0, 24.0][t_idx])
    
    def test_cop_deg_coeff_op_cond(self):
        '''Check CoP and degradation coefficient at operating conditions'''
        # Check with type service type SPACE
        temp_spread_correction = MagicMock(return_value= 1.0)
        service_type = 'ServiceType.SPACE',
        temp_output = 320
        temp_source = 275
    
        cop_op_cond, deg_coeff_op_cond = self.heat_pump._HeatPump__cop_deg_coeff_op_cond(service_type,
                                                              temp_output, # Kelvin
                                                              temp_source, # Kelvin
                                                              temp_spread_correction)
        self.assertAlmostEqual(cop_op_cond, 3.5280895101045804)
        self.assertAlmostEqual(deg_coeff_op_cond, 0.9)
    
        # Check with sink type 'AIR'
        self.energy_supply_conn_name_auxiliary = 'auxillary_cop_deg_eff'
        self.heat_pump_sink_air = HeatPump(self.heat_dict_sinktype_air,
                                 self.energysupply,
                                 self.energy_supply_conn_name_auxiliary,
                                 self.simtime,
                                 self.extcond,
                                 self.number_of_zones
                                )
        service_type = 'ServiceType.SPACE'
        cop_op_cond, deg_coeff_op_cond = self.heat_pump_sink_air._HeatPump__cop_deg_coeff_op_cond(service_type,
                                                              temp_output, # Kelvin
                                                              temp_source, # Kelvin
                                                              temp_spread_correction)
        self.assertAlmostEqual(cop_op_cond, 3.6209597192830136)
        self.assertAlmostEqual(deg_coeff_op_cond, 0.25)
    
    def test_cop_deg_coeff_op_cond_lr_equal(self):
        """ Test results for cop_deg_coeff_op_cond if lr_below equals lr_above """
        
        for data in self.heat_pump._HeatPump__test_data._HeatPumpTestData__testdata.values():
            for value in data:
                value['theoretical_load_ratio'] = 1.1
        
        temp_spread_correction = MagicMock(return_value=1.0)
        service_type = 'ServiceType.SPACE',
        temp_output = 320
        temp_source = 275
        cop_op_cond, deg_coeff_op_cond = self.heat_pump._HeatPump__cop_deg_coeff_op_cond(service_type,
                                                              temp_output, # Kelvin
                                                              temp_source, # Kelvin
                                                              temp_spread_correction)
        self.assertAlmostEqual(cop_op_cond, 3.2428941860947256)
        self.assertAlmostEqual(deg_coeff_op_cond, 0.9474000000000001)
    
    def test_energy_output_limited(self):
        ''' Check energy output limited by upper temperature'''
        energy_output_required = 1.5
        temp_output = 320.0
        temp_used_for_scaling = 310.0
        temp_limit_upper = 340.0
    
        self.assertAlmostEqual(self.heat_pump._HeatPump__energy_output_limited(energy_output_required,
                                                                           temp_output,
                                                                           temp_used_for_scaling,
                                                                           temp_limit_upper),                                                                           
                                                                           1.5)
    
        energy_output_required = 1.5
        temp_output = 320.0
        temp_used_for_scaling = 50.0
        temp_limit_upper = 310.0
    
        self.assertAlmostEqual(self.heat_pump._HeatPump__energy_output_limited(energy_output_required,
                                                                           temp_output,
                                                                           temp_used_for_scaling,
                                                                           temp_limit_upper),                                                                           
                                                                           1.4444444444444444)
        
        energy_output_required = 1.5
        temp_output = 320.0
        temp_used_for_scaling = 320.0
        temp_limit_upper = 310.0
    
        self.assertAlmostEqual(self.heat_pump._HeatPump__energy_output_limited(energy_output_required,
                                                                           temp_output,
                                                                           temp_used_for_scaling,
                                                                           temp_limit_upper),                                                                           
                                                                           1.5)
        energy_output_required = 1.5
        temp_output = 310
        temp_used_for_scaling = 320.0
        temp_limit_upper = 300.0
    
        self.assertAlmostEqual(self.heat_pump._HeatPump__energy_output_limited(energy_output_required,
                                                                           temp_output,
                                                                           temp_used_for_scaling,
                                                                           temp_limit_upper),                                                                           
                                                                           0)
    
    def test_backup_heater_delay_time_elapsed(self):
        '''Check if backup heater is available or still in delay period'''
        
        self.heat_pump._HeatPump__create_service_connection('service_backupheater')
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.heat_pump._HeatPump__demand_energy(
                                                service_name = 'service_backupheater',
                                                service_type = ServiceType.WATER_REGULAR,
                                                energy_output_required = 500.0,
                                                temp_output = 330.0, # Kelvin
                                                temp_return_feed =330.0, # Kelvin
                                                temp_limit_upper= 340.0, # Kelvin
                                                time_constant_for_service = 1560,
                                                service_on = True,
                                                temp_spread_correction=1.0,
                                                temp_used_for_scaling = None,
                                                hybrid_boiler_service = None,
                                                emitters_data_for_buffer_tank=None
                                                )
    
                self.assertEqual(self.heat_pump._HeatPump__backup_heater_delay_time_elapsed(),
                                 [False,True][t_idx])
    
                self.heat_pump.timestep_end()
    
    
    
    def test_outside_operating_limits(self):
    
        self.assertFalse(self.heat_pump._HeatPump__outside_operating_limits(temp_return_feed = 300.0))
        #Check with less temp_return_feed_max
        self.heat_dict_exhaust  =  {
                                    'type': 'HeatPump',
                                   'EnergySupply': 'mains_gas',
                                   'source_type': 'ExhaustAirMixed',
                                   'sink_type': 'Water',
                                   'backup_ctrl_type': 'Substitute',
                                   'time_delay_backup': -1,
                                   'modulating_control': True,
                                   'min_modulation_rate_35': 0.35,
                                   'min_modulation_rate_55': 0.4,
                                   'time_constant_onoff_operation': 140,
                                   'temp_return_feed_max': 10,
                                   'temp_lower_operating_limit': -5.0,
                                   'min_temp_diff_flow_return_for_hp_to_operate': 0.0,
                                   'var_flow_temp_ctrl_during_test': True,
                                   'power_heating_circ_pump': 0.015,
                                   'power_source_circ_pump': 0.01,
                                   'power_standby': 0.015,
                                   'power_crankcase_heater': 0.01,
                                   'power_off': 0.015,
                                   'power_max_backup': 3.0,
                                   "eahp_mixed_max_temp": 10,
                                   "eahp_mixed_min_temp": 0,
                                   'test_data_EN14825': [{"air_flow_rate": 100.0,
                                                  'test_letter': 'A', 
                                                  'capacity': 8.4, 
                                                  'cop': 4.6,
                                                  'degradation_coeff': 0.9, 
                                                  'design_flow_temp': 35,
                                                  'temp_outlet': 34,
                                                  'temp_source': 0, 
                                                  'temp_test': -7,
                                                  "eahp_mixed_ext_air_ratio": 0.62}, 
                                                  {"air_flow_rate": 100.0,
                                                   'test_letter': 'B',
                                                    'capacity': 8.3, 
                                                    'cop': 4.9, 
                                                    'degradation_coeff': 0.9, 
                                                    'design_flow_temp': 35, 
                                                    'temp_outlet': 30, 
                                                    'temp_source': 0, 
                                                    'temp_test': 2,
                                                    "eahp_mixed_ext_air_ratio": 0.62},
                                                  {"air_flow_rate": 100.0,
                                                   'test_letter': 'C',
                                                   'capacity': 8.3,
                                                   'cop': 5.1,
                                                   'degradation_coeff': 0.9, 
                                                   'design_flow_temp': 35, 
                                                   'temp_outlet': 27, 
                                                   'temp_source': 0, 
                                                   'temp_test': 7,
                                                   "eahp_mixed_ext_air_ratio": 0.62},
                                                  {"air_flow_rate": 100.0,
                                                   'test_letter': 'D', 
                                                   'capacity': 8.2, 
                                                   'cop': 5.4, 
                                                   'degradation_coeff': 0.95, 
                                                   'design_flow_temp': 35, 
                                                   'temp_outlet': 24, 
                                                   'temp_source': 0, 
                                                   'temp_test': 12,
                                                   "eahp_mixed_ext_air_ratio": 0.62},
                                                   {"air_flow_rate": 100.0,
                                                    'test_letter': 'F', 
                                                    'capacity': 8.4, 
                                                    'cop': 4.6, 
                                                    'degradation_coeff': 0.9, 
                                                    'design_flow_temp': 35, 
                                                    'temp_outlet': 34, 
                                                    'temp_source': 0, 
                                                    'temp_test': -7,
                                                    "eahp_mixed_ext_air_ratio": 0.62}                                                ]
                                   }
        project = MagicMock()
        project.temp_internal_air_prev_timestep.return_value = 20
        self.energy_supply_conn_name_auxiliary = 'aux_outside_operating_limit'
        self.heat_pump_exhaust = HeatPump(self.heat_dict_exhaust,
                                self.energysupply,
                                self.energy_supply_conn_name_auxiliary,
                                self.simtime,
                                self.extcond,
                                self.number_of_zones,
                                throughput_exhaust_air = 101,
                                project = project)
    
        self.assertTrue(self.heat_pump_exhaust._HeatPump__outside_operating_limits(temp_return_feed = 300.0))
    
    def test_outside_operating_limits_sinktypes(self):
        """ Test that outside_operating_limits returns the correct values for different sink types """
        self.heat_pump._HeatPump__sink_type = SinkType.WATER
        self.assertFalse(self.heat_pump._HeatPump__outside_operating_limits(300))
        
        self.heat_pump._HeatPump__sink_type = SinkType.WATER
        self.assertTrue(self.heat_pump._HeatPump__outside_operating_limits(350))
        
        self.heat_pump._HeatPump__sink_type = SinkType.AIR
        self.assertFalse(self.heat_pump._HeatPump__outside_operating_limits(350))
    
    def test_outside_operating_limits_invalid_sinktype(self):
        """ Test that outside_operating_limits throws on an invalid sink type """    
        with self.assertRaises(SystemExit):
            self.heat_pump._HeatPump__sink_type = None
            self.heat_pump._HeatPump__outside_operating_limits(350)
            
    def test_load_ratio_and_mode(self):
        """ Test that load_ratio_and_mode returns the correct values """
        # Test without modulating ctrl
        self.heat_pump._HeatPump__modulating_ctrl = False
        load_ratio, load_ratio_continuous_min, hp_operating_in_onoff_mode = self.heat_pump._HeatPump__load_ratio_and_mode(10, 50)
        
        self.assertAlmostEqual(load_ratio, 10.0)
        self.assertAlmostEqual(load_ratio_continuous_min, 1.0)
        self.assertAlmostEqual(hp_operating_in_onoff_mode, False)
        
        # Test with modulating ctrl
        self.heat_pump._HeatPump__modulating_ctrl = True
        load_ratio, load_ratio_continuous_min, hp_operating_in_onoff_mode = self.heat_pump._HeatPump__load_ratio_and_mode(10, 50)
        
        self.assertAlmostEqual(load_ratio, 10.0)
        self.assertAlmostEqual(load_ratio_continuous_min, 0.35)
        self.assertAlmostEqual(hp_operating_in_onoff_mode, False)
    
    def test_energy_input_compressor(self):
        """ Test that energy_input_compressor returns the correct values for different parameters and sink types """
        energy_input_HP, energy_input_HP_divisor, compressor_power_min_load = self.heat_pump._HeatPump__energy_input_compressor(
            True, False, False, 8.4, 8.4, 2.9, 0.9, 1.0, 1.0, 0.4, 1560, ServiceType.WATER_REGULAR)
        self.assertAlmostEqual(energy_input_HP, 2.896551724137931)
        self.assertEqual(energy_input_HP_divisor, None)
        self.assertAlmostEqual(compressor_power_min_load, 1.1586206896551725)
        
        energy_input_HP, energy_input_HP_divisor, compressor_power_min_load = self.heat_pump._HeatPump__energy_input_compressor(
            False, False, False, 8.4, 8.4, 2.9, 0.9, 1.0, 1.0, 0.4, 1560, ServiceType.WATER_REGULAR)
        self.assertAlmostEqual(energy_input_HP, 0.0)
        self.assertEqual(energy_input_HP_divisor, None)
        self.assertAlmostEqual(compressor_power_min_load, 1.1586206896551725)
        
        energy_input_HP, energy_input_HP_divisor, compressor_power_min_load = self.heat_pump._HeatPump__energy_input_compressor(
            False, False, False, 8.4, None, 2.9, 0.9, 1.0, 1.0, 0.4, 1560, ServiceType.WATER_REGULAR)
        self.assertAlmostEqual(energy_input_HP, 0.0)
        self.assertAlmostEqual(energy_input_HP_divisor, 1.0)
        self.assertAlmostEqual(compressor_power_min_load, 0.0)
        
        energy_input_HP, energy_input_HP_divisor, compressor_power_min_load = self.heat_pump._HeatPump__energy_input_compressor(
            True, False, True, 8.4, 0.4, 2.9, 0.9, 1.0, 1.0, 0.4, 1560, ServiceType.SPACE)
        self.assertAlmostEqual(energy_input_HP, 0.13793103448275862)
        self.assertAlmostEqual(energy_input_HP_divisor, 1.0)
        self.assertAlmostEqual(compressor_power_min_load, 0.05517241379310345)
        
        energy_input_HP, energy_input_HP_divisor, compressor_power_min_load = self.heat_pump._HeatPump__energy_input_compressor(
            True, False, True, 8.4, 0.4, 2.9, 0.9, 1.0, 1.0, 0.4, 1560, ServiceType.WATER_REGULAR)
        self.assertAlmostEqual(energy_input_HP, 0.13793103448275862)
        self.assertAlmostEqual(energy_input_HP_divisor, 1.0)
        self.assertAlmostEqual(compressor_power_min_load, 0.05517241379310345)
        
        self.heat_pump._HeatPump__sink_type = SinkType.AIR
        
        energy_input_HP, energy_input_HP_divisor, compressor_power_min_load = self.heat_pump._HeatPump__energy_input_compressor(
            True, False, True, 8.4, 0.4, 2.9, 0.9, 1.0, 1.0, 0.4, 1560, ServiceType.SPACE)
        self.assertAlmostEqual(energy_input_HP, 0.13793103448275862)
        self.assertAlmostEqual(energy_input_HP_divisor, 1.0)
        self.assertAlmostEqual(compressor_power_min_load, 0.05517241379310345)
        
        energy_input_HP, energy_input_HP_divisor, compressor_power_min_load = self.heat_pump._HeatPump__energy_input_compressor(
            True, False, True, 8.4, 0.4, 2.9, 0.9, 1.0, 1.0, 0.4, 1560, ServiceType.WATER_REGULAR)
        self.assertAlmostEqual(energy_input_HP, 0.058694057226705794)
        self.assertAlmostEqual(energy_input_HP_divisor, 2.35)
        self.assertAlmostEqual(compressor_power_min_load, 0.05517241379310345)
    
    def test_inadequate_capacity(self):  
    
        energy_output_required = 5.0
        thermal_capacity_op_cond = 5.0
        temp_output = 310.0
        time_available = 1.0
        temp_return_feed = 315.0
        hybrid_boiler_service =  None
        time_start = 0.0
    
        self.assertFalse(
            self.heat_pump._HeatPump__inadequate_capacity(
                energy_output_required,
                thermal_capacity_op_cond,
                temp_output,
                time_available,
                temp_return_feed,
                time_start,
                hybrid_boiler_service,
                )
            )
    
    @patch.object(HeatPump, '_HeatPump__backup_heater_delay_time_elapsed', return_value=True)
    @patch.object(HeatPump, '_HeatPump__backup_energy_output_max', return_value=5.0)
    def test_inadequate_capacity_topup(self, mock_backup_energy_output_max, 
                                       mock_backup_heater_delay_time_elapsed):
        ''' Function __inadequate_capacity can be tested with Mock as its function call  
        __backup_energy_output_max references BoilerServiceWaterRegular/BoilerServiceSpace
        which inherits Boiler object.Inherited parameters cannot be accessed from TestHeatPump class'''
    
        self.heat_pump.__backup_ctrl = BackupCtrlType.TOPUP
        result = self.heat_pump._HeatPump__inadequate_capacity(
            energy_output_required= 5.0,
            thermal_capacity_op_cond= 1.0,
            temp_output=343,
            time_available=2,
            time_start=0.0,
            temp_return_feed=313,
            hybrid_boiler_service=None
        )
        self.assertTrue(result)
        mock_backup_heater_delay_time_elapsed.assert_called_once()
        mock_backup_energy_output_max.assert_called_once_with(343, 313, 2, 0.0, None)
    
    @patch.object(HeatPump, '_HeatPump__backup_heater_delay_time_elapsed', return_value=True)
    @patch.object(HeatPump, '_HeatPump__backup_energy_output_max', return_value=5.0)
    def test_inadequate_capacity_substitute(self, mock_backup_energy_output_max,
                                             mock_backup_heater_delay_time_elapsed):
        self.heat_pump.__backup_ctrl = BackupCtrlType.SUBSTITUTE
        result = self.heat_pump._HeatPump__inadequate_capacity(
            energy_output_required=5.0,
            thermal_capacity_op_cond=1,
            temp_output=343,
            temp_return_feed=313,
            time_available=2,
            time_start=0.0,
            hybrid_boiler_service=None
        )
        self.assertTrue(result)
        mock_backup_heater_delay_time_elapsed.assert_called_once()
        mock_backup_energy_output_max.assert_called_once_with(343, 313, 2, 0.0, None)
    
    @patch.object(HeatPump, '_HeatPump__backup_heater_delay_time_elapsed', return_value=False)
    @patch.object(HeatPump, '_HeatPump__backup_energy_output_max', return_value=5.0)
    def test_inadequate_capacity_no_delay_elapsed(self, mock_backup_energy_output_max,
                                                   mock_backup_heater_delay_time_elapsed):
        self.heat_pump.__backup_ctrl = BackupCtrlType.TOPUP
        result = self.heat_pump._HeatPump__inadequate_capacity(
            energy_output_required=5.0,
            thermal_capacity_op_cond=5.0,
            temp_output=343,
            temp_return_feed=313,
            time_available=2,
            time_start=0.0,
            hybrid_boiler_service=None
        )
        self.assertFalse(result)
        mock_backup_heater_delay_time_elapsed.assert_called_once()
        mock_backup_energy_output_max.assert_called_once()
    
    @patch.object(HeatPump, '_HeatPump__backup_heater_delay_time_elapsed', return_value=True)
    @patch.object(HeatPump, '_HeatPump__backup_energy_output_max', return_value=5.0)
    def test_inadequate_capacity_insufficient_backup(self, mock_backup_energy_output_max,
                                                      mock_backup_heater_delay_time_elapsed):
        self.heat_pump.__backup_ctrl = BackupCtrlType.SUBSTITUTE
        result = self.heat_pump._HeatPump__inadequate_capacity(
            energy_output_required=5.0,
            thermal_capacity_op_cond=5.0,
            temp_output=343,
            temp_return_feed=313,
            time_available=2,
            time_start=0.0,
            hybrid_boiler_service=None
        )
        self.assertFalse(result)
        mock_backup_heater_delay_time_elapsed.assert_called_once()
        mock_backup_energy_output_max.assert_called_once_with(343, 313, 2, 0.0, None)
    
    def test_is_heat_pump_cost_effective_equal_cost(self):
    
        cop_op_cond = 3.0
        boiler_eff = 0.9
        self.cost_schedule_hybrid_hp = {'cost_schedule_start_day': 0, 
                                   'cost_schedule_time_series_step': 1,
                                   'cost_schedule_hp':
                                        {'main': [16, 20, 24, {'value': 16, 'repeat': 5}]}, 
                                   'cost_schedule_boiler': {'main': [{'value': 4, 'repeat': 8}]}
                                    }
    
        self.energy_supply_conn_name_auxiliary = 'HeatPump_auxiliary: CostSchedule'
    
        self.heat_pump_with_cost_schedule = HeatPump(self.heat_dict,
                                                     self.energysupply,
                                                     self.energy_supply_conn_name_auxiliary,
                                                     self.simtime,
                                                     self.extcond,
                                                     self.number_of_zones,
                                                     cost_schedule_hybrid_hp = self.cost_schedule_hybrid_hp)
    
        self.heat_pump_with_cost_schedule.__backup_ctrl = BackupCtrlType.SUBSTITUTE
        self.assertFalse(self.heat_pump_with_cost_schedule.\
                         _HeatPump__is_heat_pump_cost_effective(cop_op_cond, boiler_eff))
    
        cop_op_cond = 16
        boiler_eff = 2.0
    
        self.assertTrue(self.heat_pump_with_cost_schedule.\
                        _HeatPump__is_heat_pump_cost_effective(cop_op_cond, boiler_eff))
    
    def test_use_backup_heater_only(self):
    
        cop_op_cond = 3.0
        energy_output_required = 4.0
        thermal_capacity_op_cond = 4.0
        temp_output = 320.0
        time_available = 1.0
        temp_return_feed = 320.0
        time_start = 0.0
    
        self.assertFalse(
            self.heat_pump._HeatPump__use_backup_heater_only(
                cop_op_cond,
                energy_output_required,
                thermal_capacity_op_cond,
                temp_output,
                time_available,
                time_start,
                temp_return_feed,
                )
            )
    
        self.cost_schedule_hybrid_hp = {'cost_schedule_start_day': 0, 
                                   'cost_schedule_time_series_step': 1,
                                   'cost_schedule_hp':
                                        {'main': [16, 20, 24, {'value': 16, 'repeat': 5}]}, 
                                   'cost_schedule_boiler': {'main': [{'value': 4, 'repeat': 8}]}
                                    }
    
        self.energy_supply_conn_name_auxiliary = 'HeatPump_auxiliary: CostSchedule_1'
    
        self.heat_pump_with_cost_schedule = HeatPump(self.heat_dict,
                                                     self.energysupply,
                                                     self.energy_supply_conn_name_auxiliary,
                                                     self.simtime,
                                                     self.extcond,
                                                     self.number_of_zones,
                                                     cost_schedule_hybrid_hp = self.cost_schedule_hybrid_hp)
    
        self.assertTrue(
            self.heat_pump_with_cost_schedule._HeatPump__use_backup_heater_only(
                cop_op_cond,
                energy_output_required,
                thermal_capacity_op_cond,
                temp_output,
                time_available,
                time_start,
                temp_return_feed,
                boiler_eff = 3.0,
                )
            )
    
    def test_run_demand_energy_calc(self):
    
        # Test with hybrid_boiler_service and boiler_eff
        self.energy_supply_conn_name_auxiliary = 'HeatPump_auxiliary: boiler'
        self.boiler = Boiler(self.boiler_dict,
                              self.energysupply,
                              self.energy_supply_conn_name_auxiliary,
                              self.simtime,
                              self.extcond, 
                              )
    
        self.ctrl = SetpointTimeControl([21.0,22.0],
                                         self.simtime,
                                         0, #start_day
                                         1.0, #time_series_step
                                         )
        self.boilerservicespace = self.boiler.create_service_space_heating('service_boilerspace',
                                                      self.ctrl)
    
        self.heat_pump_with_boiler = HeatPump(self.heat_dict,
                                  self.energysupply,
                                  self.energy_supply_conn_name_auxiliary,
                                  self.simtime,
                                  self.extcond,
                                  self.number_of_zones,
                                  boiler = self.boiler)
        self.simtime.reset() 
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(self.heat_pump_with_boiler._HeatPump__run_demand_energy_calc(
                                                          service_name = 'service_boilerspace',
                                                          service_type = ServiceType.WATER_REGULAR,
                                                          energy_output_required = 1.0,
                                                          temp_output = 320.0, # Kelvin
                                                          temp_return_feed =310.0, # Kelvin
                                                          temp_limit_upper= 340.0, # Kelvin
                                                          time_constant_for_service = 1560,
                                                          service_on = True, # bool - is service allowed to run?
                                                          temp_spread_correction=1.0,
                                                          temp_used_for_scaling = None,
                                                          hybrid_boiler_service = self.boilerservicespace,
                                                          boiler_eff = 1.0,
                                                          additional_time_unavailable=0.0,
                                                          ),
                 [{'service_name': 'service_boilerspace', 'service_type': ServiceType.WATER_REGULAR,
                  'service_on': True,'energy_output_required': 1.0, 'temp_output': 320.0,
                  'temp_source': 273.15,'cop_op_cond': 3.421525960735136,
                  'thermal_capacity_op_cond': 8.496784419801095,'time_running': 0.11769158196712368,
                  'deg_coeff_op_cond': 0.9, 'time_constant_for_service': 1560,
                  'use_backup_heater_only': False,
                  'energy_delivered_HP': 1.0, 'energy_input_backup': 0.0, 'energy_delivered_backup': 0.0,
                  'energy_delivered_total': 1.0,
                  'energy_heating_circ_pump': 0.001765373729506855, 'energy_source_circ_pump': 0.0011769158196712369,
                  'energy_output_required_boiler': 0.0, 'energy_heating_warm_air_fan': 0},
                 {'service_name': 'service_boilerspace', 'service_type': ServiceType.WATER_REGULAR,
                  'service_on': True, 'energy_output_required': 1.0, 'temp_output': 320.0,
                  'temp_source': 275.65, 'cop_op_cond': 3.566917590730002,
                  'thermal_capacity_op_cond': 8.732226164023768, 'time_running': 0.11451833486859722,
                  'deg_coeff_op_cond': 0.9, 'time_constant_for_service': 1560,
                  'use_backup_heater_only': False,
                  'energy_delivered_HP': 1.0, 'energy_input_backup': 0.0, 'energy_delivered_backup': 0.0,
                  'energy_delivered_total': 1.0,
                  'energy_heating_circ_pump': 0.0017177750230289582, 'energy_source_circ_pump': 0.0011451833486859722,
                  'energy_output_required_boiler': 0.0, 'energy_heating_warm_air_fan': 0}][t_idx]
                 )                                                                               
    
    
        # Check without boiler and service_on True
        self.simtime.reset() 
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(self.heat_pump._HeatPump__run_demand_energy_calc(service_name = 'service_no_boiler',
                                                          service_type = ServiceType.WATER_REGULAR,
                                                          energy_output_required = 1.0,
                                                          temp_output = 330.0, # Kelvin
                                                          temp_return_feed =330.0, # Kelvin
                                                          temp_limit_upper= 340.0, # Kelvin
                                                          time_constant_for_service = 1560,
                                                          service_on = True, # bool - is service allowed to run?
                                                          temp_spread_correction=1.0,
                                                          temp_used_for_scaling = None,
                                                          hybrid_boiler_service = None,
                                                          boiler_eff = None,
                                                          additional_time_unavailable=0.0,
                                                          ),
                    [{'service_name': 'service_no_boiler', 'service_type': ServiceType.WATER_REGULAR,'service_on': True,
                      'energy_output_required': 1.0, 'temp_output': 330.0, 'temp_source': 273.15,
                      'cop_op_cond': 2.9706605881515196, 'thermal_capacity_op_cond': 8.417674488123662,
                      'time_running': 0.11879765621857688, 'deg_coeff_op_cond': 0.9,
                      'time_constant_for_service': 1560, 'use_backup_heater_only': False,
                      'energy_delivered_HP': 0.9999999999999999,
                      'energy_input_backup': 0.0, 'energy_delivered_backup': 0.0, 
                      'energy_delivered_total': 0.9999999999999999,
                      'energy_heating_circ_pump': 0.001781964843278653, 'energy_source_circ_pump': 0.0011879765621857687,
                      'energy_output_required_boiler': 0.0, 'energy_heating_warm_air_fan': 0},
                      {'service_name': 'service_no_boiler', 'service_type': ServiceType.WATER_REGULAR, 'service_on': True,
                       'energy_output_required': 1.0, 'temp_output': 330.0, 'temp_source': 275.65, 
                       'cop_op_cond': 3.107305509409639, 'thermal_capacity_op_cond': 8.650924134797519,
                       'time_running': 0.11559458670751663, 'deg_coeff_op_cond': 0.9,
                       'time_constant_for_service': 1560, 'use_backup_heater_only': False,
                       'energy_delivered_HP': 1.0,
                       'energy_input_backup': 0.0, 'energy_delivered_backup': 0.0, 
                       'energy_delivered_total': 1.0,
                       'energy_heating_circ_pump': 0.0017339188006127494, 'energy_source_circ_pump': 0.0011559458670751662,
                       'energy_output_required_boiler': 0.0, 'energy_heating_warm_air_fan': 0}][t_idx]
                 )
    
    
        # Check without modulating control
        self.heat_dict_modcontrol = {
                                    'type': 'HeatPump',
                                    'EnergySupply': 'mains_gas',
                                    'source_type': 'OutsideAir',
                                    'sink_type': 'Water',
                                    'backup_ctrl_type': 'Substitute',
                                    'time_delay_backup': 2.0,
                                    'modulating_control': False,
                                    'min_modulation_rate_35': 0.35,
                                    'min_modulation_rate_55': 0.4,
                                    'time_constant_onoff_operation': 140,
                                    'temp_return_feed_max': 70.0,
                                    'temp_lower_operating_limit': -5.0,
                                    'min_temp_diff_flow_return_for_hp_to_operate': 0.0,
                                    'var_flow_temp_ctrl_during_test': True,
                                    'power_heating_circ_pump': 0.015,
                                    'power_source_circ_pump': 0.01,
                                    'power_standby': 0.015,
                                    'power_crankcase_heater': 0.01,
                                    'power_off': 0.015,
                                    'power_max_backup': 3.0,
                                    'test_data_EN14825': [{'test_letter': 'A', 
                                                   'capacity': 8.4, 
                                                   'cop': 4.6,
                                                   'degradation_coeff': 0.9, 
                                                   'design_flow_temp': 35,
                                                   'temp_outlet': 34,
                                                   'temp_source': 0, 
                                                   'temp_test': -7}, 
                                                   {'test_letter': 'B',
                                                     'capacity': 8.3, 
                                                     'cop': 4.9, 
                                                     'degradation_coeff': 0.9, 
                                                     'design_flow_temp': 35, 
                                                     'temp_outlet': 30, 
                                                     'temp_source': 0, 
                                                     'temp_test': 2},
    
                                                   {'test_letter': 'C',
                                                    'capacity': 8.3,
                                                    'cop': 5.1,
                                                    'degradation_coeff': 0.9, 
                                                    'design_flow_temp': 35, 
                                                    'temp_outlet': 27, 
                                                    'temp_source': 0, 
                                                    'temp_test': 7},
                                                   {'test_letter': 'D', 
                                                    'capacity': 8.2, 
                                                    'cop': 5.4, 
                                                    'degradation_coeff': 0.95, 
                                                    'design_flow_temp': 35, 
                                                    'temp_outlet': 24, 
                                                    'temp_source': 0, 
                                                    'temp_test': 12},
                                                    {'test_letter': 'F', 
                                                     'capacity': 8.4, 
                                                     'cop': 4.6, 
                                                     'degradation_coeff': 0.9, 
                                                     'design_flow_temp': 35, 
                                                     'temp_outlet': 34, 
                                                     'temp_source': 0, 
                                                     'temp_test': -7}
                                                   ]
                                    }
    
        self.energy_supply_conn_name_auxiliary = 'HeatPump_auxiliary: modulating_control'
    
        self.heat_pump_mod_ctrl = HeatPump(self.heat_dict_modcontrol,
                                  self.energysupply,
                                  self.energy_supply_conn_name_auxiliary,
                                  self.simtime,
                                  self.extcond,
                                  self.number_of_zones)
        self.simtime.reset() 
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(self.heat_pump_mod_ctrl._HeatPump__run_demand_energy_calc(
                                                        service_name = 'service_backup_modctrl',
                                                        service_type = ServiceType.WATER_REGULAR,
                                                        energy_output_required = 1.0,
                                                        temp_output = 330.0, # Kelvin
                                                        temp_return_feed =330.0, # Kelvin
                                                        temp_limit_upper= 340.0, # Kelvin
                                                        time_constant_for_service = 1560,
                                                        service_on = True, 
                                                        temp_spread_correction=1.0,
                                                        temp_used_for_scaling = None,
                                                        hybrid_boiler_service = None,
                                                        boiler_eff = None,
                                                        additional_time_unavailable=0.0,
                                                        ),
                         [{'service_name': 'service_backup_modctrl', 'service_type': ServiceType.WATER_REGULAR, 'service_on': True,
                           'energy_output_required': 1.0, 'temp_output': 330.0, 'temp_source': 273.15, 
                           'cop_op_cond': 2.955763623095467, 'thermal_capacity_op_cond': 8.857000000000003, 
                           'time_running': 0.11290504685559441, 'deg_coeff_op_cond': 0.9, 'time_constant_for_service': 1560,
                           'use_backup_heater_only': False,
                           'energy_delivered_HP': 1.0, 'energy_input_backup': 0.0, 'energy_delivered_backup': 0.0, 
                           'energy_delivered_total': 1.0, 
                           'energy_heating_circ_pump': 0.0016935757028339162, 'energy_source_circ_pump': 0.0011290504685559442, 
                           'energy_output_required_boiler': 0.0, 'energy_heating_warm_air_fan': 0},
                           {'service_name': 'service_backup_modctrl', 'service_type': ServiceType.WATER_REGULAR, 'service_on': True,
                            'energy_output_required': 1.0, 'temp_output': 330.0, 'temp_source': 275.65, 'cop_op_cond': 3.091723311370327, 
                            'thermal_capacity_op_cond': 8.807000000000002, 'time_running': 0.1135460429204042, 'deg_coeff_op_cond': 0.9, 
                            'time_constant_for_service': 1560, 'use_backup_heater_only': False, 'energy_delivered_HP': 1.0, 
                            'energy_input_backup': 0.0, 'energy_delivered_backup': 0.0,
                            'energy_delivered_total': 1.0, 'energy_heating_circ_pump': 0.001703190643806063, 
                            'energy_source_circ_pump': 0.001135460429204042, 'energy_output_required_boiler': 0.0,
                             'energy_heating_warm_air_fan': 0}][t_idx]
                         )
    
    
        self.simtime.reset() 
        # Check the results with service off and more energy_output_required
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(self.heat_pump._HeatPump__run_demand_energy_calc(service_name = 'service_erengy_output_required',
                                                          service_type = ServiceType.WATER_REGULAR,
                                                          energy_output_required = 50,
                                                          temp_output = 330.0, # Kelvin
                                                          temp_return_feed =330.0, # Kelvin
                                                          temp_limit_upper= 340.0, # Kelvin
                                                          time_constant_for_service = 1560,
                                                          service_on = False, # bool - is service allowed to run?
                                                          temp_spread_correction=1.0,
                                                          temp_used_for_scaling = None,
                                                          hybrid_boiler_service = None,
                                                          boiler_eff = None,
                                                          additional_time_unavailable=0.0,
                                                          ),
                             [{'service_name': 'service_erengy_output_required', 'service_type': ServiceType.WATER_REGULAR, 'service_on': False,
                               'energy_output_required': 50.0, 'temp_output': 330.0, 'temp_source': 273.15, 'cop_op_cond': 2.9706605881515196,
                               'thermal_capacity_op_cond': 8.417674488123662, 'time_running': 0.0, 'deg_coeff_op_cond': 0.9,
                               'time_constant_for_service': 1560, 'use_backup_heater_only': False,
                               'energy_delivered_HP': 0.0, 'energy_input_backup': 0.0, 'energy_delivered_backup': 0.0, 
                               'energy_delivered_total': 0.0, 'energy_heating_circ_pump': 0.0, 
                               'energy_source_circ_pump': 0.0, 'energy_output_required_boiler': 0.0, 'energy_heating_warm_air_fan': 0},
                              {'service_name': 'service_erengy_output_required', 'service_type': ServiceType.WATER_REGULAR, 'service_on': False,
                               'energy_output_required': 50.0, 'temp_output': 330.0, 'temp_source': 275.65, 'cop_op_cond': 3.107305509409639,
                               'thermal_capacity_op_cond': 8.650924134797519, 'time_running': 0.0, 'deg_coeff_op_cond': 0.9,
                               'time_constant_for_service': 1560, 'use_backup_heater_only': False, 'energy_delivered_HP': 0.0, 'energy_input_backup': 0.0, 'energy_delivered_backup': 0.0, 
                               'energy_delivered_total': 0.0, 'energy_heating_circ_pump': 0.0, 
                               'energy_source_circ_pump': 0.0, 'energy_output_required_boiler': 0.0, 'energy_heating_warm_air_fan': 0}][t_idx]
                             )
    
    
        # Check service off with boiler
        self.energy_supply_conn_name_auxiliary = 'HeatPump_auxiliary: boiler_and_sevice_off'
        self.boiler = Boiler(self.boiler_dict,
                              self.energysupply,
                              self.energy_supply_conn_name_auxiliary,
                              self.simtime,
                              self.extcond, 
                              )
    
        self.ctrl = SetpointTimeControl([21.0,22.0],
                                         self.simtime,
                                         0, #start_day
                                         1.0, #time_series_step
                                         )
        self.boilerservicespace = self.boiler.create_service_space_heating('service_boilerspace_service_off',
                                                      self.ctrl)
    
        self.heat_pump_with_boiler = HeatPump(self.heat_dict,
                                  self.energysupply,
                                  self.energy_supply_conn_name_auxiliary,
                                  self.simtime,
                                  self.extcond,
                                  self.number_of_zones,
                                  boiler = self.boiler)
        self.simtime.reset() 
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(self.heat_pump_with_boiler._HeatPump__run_demand_energy_calc(
                                                        service_name = 'service_boilerspace_service_off',
                                                        service_type = ServiceType.WATER_REGULAR,
                                                        energy_output_required = 1.0,
                                                        temp_output = 330.0, # Kelvin
                                                        temp_return_feed =330.0, # Kelvin
                                                        temp_limit_upper= 340.0, # Kelvin
                                                        time_constant_for_service = 1560,
                                                        service_on = False, # bool - is service allowed to run?
                                                        temp_spread_correction=1.0,
                                                        temp_used_for_scaling = None,
                                                        hybrid_boiler_service = self.boilerservicespace,
                                                        boiler_eff = 1.0,
                                                        additional_time_unavailable=0.0,
                                                        ),
                            [{'service_name': 'service_boilerspace_service_off', 'service_type': ServiceType.WATER_REGULAR, 'service_on': False,
                               'energy_output_required': 1.0, 'temp_output': 330.0, 'temp_source': 273.15, 'cop_op_cond': 2.9706605881515196,
                               'thermal_capacity_op_cond': 8.417674488123662, 'time_running': 0.0, 'deg_coeff_op_cond': 0.9,
                               'time_constant_for_service': 1560, 'use_backup_heater_only': False,
                               'energy_delivered_HP': 0.0, 'energy_input_backup': 0.0, 'energy_delivered_backup': 0.0, 
                               'energy_delivered_total': 0.0, 'energy_heating_circ_pump': 0.0, 
                               'energy_source_circ_pump': 0.0, 'energy_output_required_boiler': 0.0, 'energy_heating_warm_air_fan': 0},
                             {'service_name': 'service_boilerspace_service_off', 'service_type': ServiceType.WATER_REGULAR, 'service_on': False,
                               'energy_output_required': 1.0, 'temp_output': 330.0, 'temp_source': 275.65, 'cop_op_cond': 3.107305509409639,
                               'thermal_capacity_op_cond': 8.650924134797519, 'time_running': 0.0, 'deg_coeff_op_cond': 0.9,
                               'time_constant_for_service': 1560, 'use_backup_heater_only': False,
                               'energy_delivered_HP': 0.0, 'energy_input_backup': 0.0, 'energy_delivered_backup': 0.0, 
                               'energy_delivered_total': 0.0, 'energy_heating_circ_pump': 0.0, 
                               'energy_source_circ_pump': 0.0, 'energy_output_required_boiler': 0.0, 'energy_heating_warm_air_fan': 0}][t_idx]
                     )
    
        # Check wtih backup_ctrl_type Substitute
        self.heat_dict_with_sub =  {'type': 'HeatPump',
                                    'EnergySupply': 'mains_gas',
                                    'source_type': 'OutsideAir',
                                    'sink_type': 'Water',
                                    'backup_ctrl_type': 'Substitute',
                                    'time_delay_backup': 2.0,
                                    'modulating_control': True,
                                    'min_modulation_rate_35': 0.35,
                                    'min_modulation_rate_55': 0.4,
                                    'time_constant_onoff_operation': 140,
                                    'temp_return_feed_max': 70.0,
                                    'temp_lower_operating_limit': -5.0,
                                    'min_temp_diff_flow_return_for_hp_to_operate': 0.0,
                                    'var_flow_temp_ctrl_during_test': True,
                                    'power_heating_circ_pump': 0.015,
                                    'power_source_circ_pump': 0.01,
                                    'power_standby': 0.015,
                                    'power_crankcase_heater': 0.01,
                                    'power_off': 0.015,
                                    'power_max_backup': 3.0,
                                    'test_data_EN14825': [{'test_letter': 'A', 
                                                   'capacity': 8.4, 
                                                   'cop': 4.6,
                                                   'degradation_coeff': 0.9, 
                                                   'design_flow_temp': 35,
                                                   'temp_outlet': 34,
                                                   'temp_source': 0, 
                                                   'temp_test': -7}, 
                                                   {'test_letter': 'B',
                                                     'capacity': 8.3, 
                                                     'cop': 4.9, 
                                                     'degradation_coeff': 0.9, 
                                                     'design_flow_temp': 35, 
                                                     'temp_outlet': 30, 
                                                     'temp_source': 0, 
                                                     'temp_test': 2},
                                                   {'test_letter': 'C',
                                                    'capacity': 8.3,
                                                    'cop': 5.1,
                                                    'degradation_coeff': 0.9, 
                                                    'design_flow_temp': 35, 
                                                    'temp_outlet': 27, 
                                                    'temp_source': 0, 
                                                    'temp_test': 7},
                                                   {'test_letter': 'D', 
                                                    'capacity': 8.2, 
                                                    'cop': 5.4, 
                                                    'degradation_coeff': 0.95, 
                                                    'design_flow_temp': 35, 
                                                    'temp_outlet': 24, 
                                                    'temp_source': 0, 
                                                    'temp_test': 12},
                                                    {'test_letter': 'F', 
                                                     'capacity': 8.4, 
                                                     'cop': 4.6, 
                                                     'degradation_coeff': 0.9, 
                                                     'design_flow_temp': 35, 
                                                     'temp_outlet': 34, 
                                                     'temp_source': 0, 
                                                     'temp_test': -7}
                                                   ]
                                    }
        self.energy_supply_conn_name_auxiliary = 'HeatPump_auxiliary: backup'
    
        self.heat_pump_backup = HeatPump(self.heat_dict_with_sub,
                                  self.energysupply,
                                  self.energy_supply_conn_name_auxiliary,
                                  self.simtime,
                                  self.extcond,
                                  self.number_of_zones)
        self.simtime.reset() 
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(self.heat_pump_backup._HeatPump__run_demand_energy_calc(
                                                          service_name = 'service_backup_substitute',
                                                          service_type = ServiceType.SPACE,
                                                          energy_output_required = 1.0,
                                                          temp_output = 330.0, # Kelvin
                                                          temp_return_feed =330.0, # Kelvin
                                                          temp_limit_upper= 340.0, # Kelvin
                                                          time_constant_for_service = 1560,
                                                          service_on = True, 
                                                          temp_spread_correction=1.0,
                                                          temp_used_for_scaling = None,
                                                          hybrid_boiler_service = None,
                                                          boiler_eff = None,
                                                          additional_time_unavailable=0.0,
                                                          ),
                                         [{'service_name': 'service_backup_substitute', 'service_type': ServiceType.SPACE, 'service_on': True,
                                           'energy_output_required': 1.0, 'temp_output': 330.0, 'temp_source': 273.15, 
                                           'cop_op_cond': 2.955763623095467, 'thermal_capacity_op_cond': 6.773123981338176, 
                                           'time_running': 0.1476423586450323, 'deg_coeff_op_cond': 0.9, 
                                           'time_constant_for_service': 1560, 'use_backup_heater_only': False, 
                                           'energy_delivered_HP': 1.0, 'energy_input_backup': 0.0, 
                                           'energy_delivered_backup': 0.0,
                                           'energy_delivered_total': 1.0, 'energy_heating_circ_pump': 0.0022146353796754846, 
                                           'energy_source_circ_pump': 0.0014764235864503231, 'energy_output_required_boiler': 0.0, 
                                           'energy_heating_warm_air_fan': 0},
                                           {'service_name': 'service_backup_substitute', 'service_type': ServiceType.SPACE, 'service_on': True, 
                                            'energy_output_required': 1.0, 'temp_output': 330.0, 'temp_source': 275.65, 
                                            'cop_op_cond': 3.091723311370327, 'thermal_capacity_op_cond': 6.9608039370972525, 
                                            'time_running': 0.1436615668300253, 'deg_coeff_op_cond': 0.9, 
                                            'time_constant_for_service': 1560, 'use_backup_heater_only': False, 
                                            'energy_delivered_HP': 1.0, 
                                            'energy_input_backup': 0.0, 'energy_delivered_backup': 0.0, 
                                            'energy_delivered_total': 1.0, 
                                            'energy_heating_circ_pump': 0.002154923502450379, 'energy_source_circ_pump': 0.0014366156683002528,
                                             'energy_output_required_boiler': 0.0, 'energy_heating_warm_air_fan': 0}][t_idx])
    
    def test_run_demand_energy_calc_other(self):
        """ Test the results of the remaining branches in run_demand_energy_calc """
        
        emitters_data_for_buffer_tank = {
            'temp_emitter_req': 43,
            'power_req_from_buffer_tank': 6,
            'design_flow_temp': 55,
            'target_flow_temp': 48, 
            'temp_rm_prev': 22,
            'variable_flow': True,
            'min_flow_rate': 0.05,
            'max_flow_rate': 0.3,
            'temp_diff_emit_dsgn': 10.0,
            'results': {
                'flow_temp_increase_due_to_buffer': 10,
                'pump_power_at_flow_rate': 20,
                'heat_loss_buffer_kWh': 30
            }
        }
        
        self.energy_supply_conn_name_auxiliary = 'HeatPump_auxiliary: boiler'
        self.boiler = Boiler(self.boiler_dict, self.energysupply, self.energy_supply_conn_name_auxiliary, self.simtime, self.extcond)
    
        self.ctrl = SetpointTimeControl([21.0,22.0], self.simtime, 0, 1.0)
        self.boilerservicespace = self.boiler.create_service_space_heating('service_boilerspace', self.ctrl)
    
        self.heat_pump_with_boiler = HeatPump(self.heat_dict, self.energysupply, self.energy_supply_conn_name_auxiliary, self.simtime, self.extcond, self.number_of_zones, boiler = self.boiler)
        
        # Test with ServiceType.WATER_REGULAR
        results = self.heat_pump_with_boiler._HeatPump__run_demand_energy_calc(
            service_name = 'service_boilerspace',
            service_type = ServiceType.WATER_REGULAR,
            energy_output_required = 1.0,
            temp_output = 320.0,
            temp_return_feed = 310.0,
            temp_limit_upper = 340.0,
            time_constant_for_service = 1560,
            service_on = True,
            temp_spread_correction=1.0,
            temp_used_for_scaling = None,
            hybrid_boiler_service = self.boilerservicespace,
            boiler_eff = 1.0,
            additional_time_unavailable=0.0,
        )
        
        self.assertEqual(results, {
            'service_name': 'service_boilerspace',
            'service_type': ServiceType.WATER_REGULAR,
            'service_on': True,
            'energy_output_required': 1.0,
            'time_constant_for_service': 1560,
            'temp_output': 320.0,
            'temp_source': 273.15,
            'cop_op_cond': 3.421525960735136,
            'thermal_capacity_op_cond': 8.496784419801095,
            'time_running': 0.11769158196712368,
            'deg_coeff_op_cond': 0.9,
            'use_backup_heater_only': False,
            'energy_delivered_HP': 1.0,
            'energy_input_backup': 0.0,
            'energy_delivered_backup': 0.0,
            'energy_delivered_total': 1.0,
            'energy_heating_circ_pump': 0.001765373729506855,
            'energy_source_circ_pump': 0.0011769158196712369,
            'energy_output_required_boiler': 0.0,
            'energy_heating_warm_air_fan': 0
            })
        
        # Test with service_on set to false
        results = self.heat_pump_with_boiler._HeatPump__run_demand_energy_calc(
            service_name = 'service_boilerspace',
            service_type = ServiceType.WATER_REGULAR,
            energy_output_required = 1.0,
            temp_output = None,
            temp_return_feed = 310.0,
            temp_limit_upper = 340.0,
            time_constant_for_service = 1560,
            service_on = False,
            temp_spread_correction=1.0,
            temp_used_for_scaling = None,
            hybrid_boiler_service = self.boilerservicespace,
            boiler_eff = 1.0,
            additional_time_unavailable=0.0,
        )
        
        self.assertEqual(results, {
            'service_name': 'service_boilerspace',
            'service_type': ServiceType.WATER_REGULAR,
            'service_on': False,
            'energy_output_required': 1.0,
            'time_constant_for_service': 1560,
            'temp_output': None,
            'temp_source': 273.15,
            'cop_op_cond': None,
            'thermal_capacity_op_cond': None,
            'time_running': 0.0,
            'deg_coeff_op_cond': None,
            'use_backup_heater_only': False,
            'energy_delivered_HP': 0.0,
            'energy_input_backup': 0.0,
            'energy_delivered_backup': 0.0,
            'energy_delivered_total': 0.0,
            'energy_heating_circ_pump': 0.0,
            'energy_source_circ_pump': 0.0,
            'energy_output_required_boiler': 0.0,
            'energy_heating_warm_air_fan': 0
        })
        
        # Test with an invalid backup_ctrl
        self.heat_pump_with_boiler._HeatPump__backup_ctrl = None
        with self.assertRaises(SystemExit):
            self.heat_pump_with_boiler._HeatPump__run_demand_energy_calc(
                service_name = 'service_boilerspace',
                service_type = ServiceType.WATER_REGULAR,
                energy_output_required = 1.0,
                temp_output = 300,
                temp_return_feed = 310.0,
                temp_limit_upper = 340.0,
                time_constant_for_service = 1560,
                service_on = False,
                temp_spread_correction=1.0,
                temp_used_for_scaling = None,
                hybrid_boiler_service = self.boilerservicespace,
                boiler_eff = 1.0,
                additional_time_unavailable=0.0,
            )
        
        self.assertEqual(results, {
            'service_name': 'service_boilerspace',
            'service_type': ServiceType.WATER_REGULAR,
            'service_on': False,
            'energy_output_required': 1.0,
            'time_constant_for_service': 1560,
            'temp_output': None,
            'temp_source': 273.15,
            'cop_op_cond': None,
            'thermal_capacity_op_cond': None,
            'time_running': 0.0,
            'deg_coeff_op_cond': None,
            'use_backup_heater_only': False,
            'energy_delivered_HP': 0.0,
            'energy_input_backup': 0.0,
            'energy_delivered_backup': 0.0,
            'energy_delivered_total': 0.0,
            'energy_heating_circ_pump': 0.0,
            'energy_source_circ_pump': 0.0,
            'energy_output_required_boiler': 0.0,
            'energy_heating_warm_air_fan': 0
        })
        
        # Test with an invalid backup_ctrl
        with self.assertRaises(SystemExit):
            self.heat_pump_with_boiler._HeatPump__run_demand_energy_calc(
                service_name = 'service_boilerspace',
                service_type = ServiceType.WATER_REGULAR,
                energy_output_required = 1.0,
                temp_output = 330,
                temp_return_feed = 310.0,
                temp_limit_upper = 340.0,
                time_constant_for_service = 1560,
                service_on = True,
                temp_spread_correction=1.0,
                temp_used_for_scaling = None,
                hybrid_boiler_service = self.boilerservicespace,
                boiler_eff = 1.0,
                additional_time_unavailable=0.0,
            )
        
        # Test with BackupCtrlType.SUBSTITUTE and SinkType.AIR
        self.heat_pump_with_boiler._HeatPump__backup_ctrl = BackupCtrlType.SUBSTITUTE
        self.heat_pump_with_boiler._HeatPump__sink_type = SinkType.AIR
        results = self.heat_pump_with_boiler._HeatPump__run_demand_energy_calc(
            service_name = 'service_boilerspace',
            service_type = ServiceType.SPACE,
            energy_output_required = 1.0,
            temp_output = 320.0,
            temp_return_feed = 310.0,
            temp_limit_upper = 340.0,
            time_constant_for_service = 1560,
            service_on = True,
            temp_spread_correction=1.0,
            temp_used_for_scaling = None,
            hybrid_boiler_service = self.boilerservicespace,
            boiler_eff = 1.0,
            additional_time_unavailable=0.0,
        )
        
        self.assertEqual(results, {
            'service_name': 'service_boilerspace',
            'service_type': ServiceType.SPACE,
            'service_on': True,
            'energy_output_required': 1.0,
            'time_constant_for_service': 1560,
            'temp_output': 320.0,
            'temp_source': 273.15,
            'cop_op_cond': 3.421525960735136,
            'thermal_capacity_op_cond': 8.496784419801095,
            'time_running': 0.11769158196712368,
            'deg_coeff_op_cond': 0.25,
            'use_backup_heater_only': False,
            'energy_delivered_HP': 1.0,
            'energy_input_backup': 0.0,
            'energy_delivered_backup': 0.0,
            'energy_delivered_total': 1.0,
            'energy_heating_circ_pump': 0,
            'energy_source_circ_pump': 0.0011769158196712369,
            'energy_output_required_boiler': 0.0,
            'energy_heating_warm_air_fan': 0.0
        })
        
        buffer_tank = MagicMock()
        buffer_tank.get_buffer_loss.return_value = 5
        self.heat_pump_with_boiler._HeatPump__buffer_tank = buffer_tank
        
        # Test with a buffer tank and emitters_data_for_buffer_tank
        self.heat_pump_with_boiler._HeatPump__time_running_continuous = 1
        results = self.heat_pump_with_boiler._HeatPump__run_demand_energy_calc(
            service_name = 'service_boilerspace',
            service_type = ServiceType.SPACE,
            energy_output_required = 1.0,
            temp_output = 320.0,
            temp_return_feed = 310.0,
            temp_limit_upper = 340.0,
            time_constant_for_service = 1560,
            service_on = True,
            temp_spread_correction=1.0,
            temp_used_for_scaling = None,
            hybrid_boiler_service = self.boilerservicespace,
            boiler_eff = 1.0,
            additional_time_unavailable=0.0,
            emitters_data_for_buffer_tank=emitters_data_for_buffer_tank
        )
        
        buffer_tank.update_buffer_loss.assert_called_with(35.0)
        
        self.assertEqual(results, {
            'service_name': 'service_boilerspace',
            'service_type': ServiceType.SPACE,
            'service_on': True,
            'energy_output_required': 36.0,
            'time_constant_for_service': 1560,
            'temp_output': 330.0,
            'temp_source': 273.15,
            'cop_op_cond': 2.9706605881515196,
            'thermal_capacity_op_cond': 8.417674488123662,
            'time_running': 0.0,
            'deg_coeff_op_cond': 0.25,
            'use_backup_heater_only': True,
            'energy_delivered_HP': 0.0,
            'energy_input_backup': 0.0,
            'energy_delivered_backup': 0.0,
            'energy_delivered_total': 0.0,
            'energy_heating_circ_pump': 0,
            'energy_source_circ_pump': 0.0,
            'energy_output_required_boiler': 24.0,
            'energy_heating_warm_air_fan': 0.0
        })
        
        # Test with a buffer tank and emitters_data_for_buffer_tank, and service_on set to False
        results = self.heat_pump_with_boiler._HeatPump__run_demand_energy_calc(
            service_name = 'service_boilerspace',
            service_type = ServiceType.SPACE,
            energy_output_required = 1.0,
            temp_output = 320.0,
            temp_return_feed = 310.0,
            temp_limit_upper = 340.0,
            time_constant_for_service = 1560,
            service_on = False,
            temp_spread_correction=1.0,
            temp_used_for_scaling = None,
            hybrid_boiler_service = self.boilerservicespace,
            boiler_eff = 1.0,
            additional_time_unavailable=0.0,
            emitters_data_for_buffer_tank=emitters_data_for_buffer_tank
        )
        
        buffer_tank.update_buffer_loss.assert_called_with(0.0)
        
        self.assertEqual(results, {
            'service_name': 'service_boilerspace',
            'service_type': ServiceType.SPACE,
            'service_on': False,
            'energy_output_required': 1.0,
            'time_constant_for_service': 1560,
            'temp_output': 330.0,
            'temp_source': 273.15,
            'cop_op_cond': 2.9706605881515196,
            'thermal_capacity_op_cond': 8.417674488123662,
            'time_running': 0.0,
            'deg_coeff_op_cond': 0.25,
            'use_backup_heater_only': False,
            'energy_delivered_HP': 0.0,
            'energy_input_backup': 0.0,
            'energy_delivered_backup': 0.0,
            'energy_delivered_total': 0.0,
            'energy_heating_circ_pump': 0,
            'energy_source_circ_pump': 0.0,
            'energy_output_required_boiler': 0.0,
            'energy_heating_warm_air_fan': 0.0
        })
        
        # Test with a buffer tank and energy delivered greater than buffer heat loss.
        results = self.heat_pump_with_boiler._HeatPump__run_demand_energy_calc(
            service_name = 'service_boilerspace',
            service_type = ServiceType.SPACE,
            energy_output_required = 1.0,
            temp_output = 100.0,
            temp_return_feed = 310.0,
            temp_limit_upper = 340.0,
            time_constant_for_service = 1560,
            service_on = True,
            temp_spread_correction=1.0,
            temp_used_for_scaling = None,
            hybrid_boiler_service = self.boilerservicespace,
            boiler_eff = 1.0,
            additional_time_unavailable=0,
            emitters_data_for_buffer_tank=emitters_data_for_buffer_tank
        )
        
        buffer_tank.update_buffer_loss.assert_called_with(0.0)
        
        self.assertEqual(results, {
            'service_name': 'service_boilerspace',
            'service_type': ServiceType.SPACE,
            'service_on': True,
            'energy_output_required': 36.0,
            'time_constant_for_service': 1560,
            'temp_output': 110.0,
            'temp_source': 273.15,
            'cop_op_cond': 1.0,
            'thermal_capacity_op_cond': 182.87434749613078,
            'time_running': 0.19685647819337637,
            'deg_coeff_op_cond': 0.25,
            'use_backup_heater_only': False,
            'energy_delivered_HP': 36.0,
            'energy_input_backup': 0.0,
            'energy_delivered_backup': 0.0,
            'energy_delivered_total': 1.0,
            'energy_heating_circ_pump': 0,
            'energy_source_circ_pump': 0.0019685647819337637,
            'energy_output_required_boiler': 0.0,
            'energy_heating_warm_air_fan': 0.0
        })
            
    def test_demand_energy(self):
    
        self.energy_supply_conn_name_auxiliary = 'HeatPump_auxiliary: boiler'
        self.boiler = Boiler(self.boiler_dict,
                              self.energysupply,
                              self.energy_supply_conn_name_auxiliary,
                              self.simtime,
                              self.extcond, 
                              )
    
        self.ctrl = SetpointTimeControl([21.0,22.0],
                                         self.simtime,
                                         0, #start_day
                                         1.0, #time_series_step
                                         )
        self.boilerservicespace = self.boiler.create_service_space_heating('service_boilerspace',
                                                      self.ctrl)
    
        self.heat_pump_with_boiler = HeatPump(self.heat_dict,
                                  self.energysupply,
                                  self.energy_supply_conn_name_auxiliary,
                                  self.simtime,
                                  self.extcond,
                                  self.number_of_zones,
                                  boiler = self.boiler)
        self.heat_pump_with_boiler._HeatPump__create_service_connection('service_boiler_demand_energy')
    
    
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(self.heat_pump_with_boiler._HeatPump__demand_energy(
                                                         service_name = 'service_boiler_demand_energy',
                                                         service_type = ServiceType.WATER_REGULAR,
                                                         energy_output_required = 1.0,
                                                         temp_output = 330.0, # Kelvin
                                                         temp_return_feed =330.0, # Kelvin
                                                         temp_limit_upper= 340.0, # Kelvin
                                                         time_constant_for_service = 1560,
                                                         service_on = True,
                                                         temp_spread_correction=1.0,
                                                         temp_used_for_scaling = None,
                                                         hybrid_boiler_service = self.boilerservicespace,
                                                         ),
                                    [1.0,1.0][t_idx] )
        self.assertEqual(self.heat_pump_with_boiler._HeatPump__service_results,
                                 [{'service_name': 'service_boiler_demand_energy', 'service_type': ServiceType.WATER_REGULAR,
                                   'service_on': True, 'energy_output_required': 1.0, 'temp_output': 330.0, 
                                   'temp_source': 273.15, 'cop_op_cond': 2.9706605881515196,
                                   'thermal_capacity_op_cond': 8.417674488123662, 'time_running': 0.11879765621857688,
                                   'deg_coeff_op_cond': 0.9, 'time_constant_for_service': 1560,
                                   'use_backup_heater_only': False,
                                   'energy_delivered_HP': 0.9999999999999999, 'energy_input_backup': 0.0,
                                   'energy_delivered_backup': 0.0,
                                   'energy_delivered_total': 0.9999999999999999, 'energy_heating_circ_pump': 0.001781964843278653,
                                   'energy_source_circ_pump': 0.0011879765621857687, 'energy_output_required_boiler': 0.0,
                                   'energy_heating_warm_air_fan': 0, 'energy_output_delivered_boiler': 0.0},
                                 {'service_name': 'service_boiler_demand_energy', 'service_type': ServiceType.WATER_REGULAR, 
                                  'service_on': True, 'energy_output_required': 1.0, 'temp_output': 330.0, 
                                  'temp_source': 275.65, 'cop_op_cond': 3.107305509409639,
                                  'thermal_capacity_op_cond': 8.650924134797519, 'time_running': 0.11559458670751663,
                                  'deg_coeff_op_cond': 0.9, 'time_constant_for_service': 1560,
                                  'use_backup_heater_only': False,
                                  'energy_delivered_HP': 1.0, 'energy_input_backup': 0.0, 'energy_delivered_backup': 0.0, 
                                  'energy_delivered_total': 1.0,
                                  'energy_heating_circ_pump': 0.0017339188006127494, 'energy_source_circ_pump': 0.0011559458670751662,
                                  'energy_output_required_boiler': 0.0, 'energy_heating_warm_air_fan': 0,
                                   'energy_output_delivered_boiler': 0.0}])
    
    def test_demand_energy_hybrid_boiler_service(self):
        """ Test that demand_energy returns the correct results for different types of hybrid boiler services and backup ctrls """
        self.energy_supply_conn_name_auxiliary = 'HeatPump_auxiliary: boiler'
        self.boiler = Boiler(self.boiler_dict,
                              self.energysupply,
                              self.energy_supply_conn_name_auxiliary,
                              self.simtime,
                              self.extcond, 
                              )
    
        self.ctrl = SetpointTimeControl([21.0,22.0],
                                         self.simtime,
                                         0, #start_day
                                         1.0, #time_series_step
                                         )
        self.boilerservicespace = self.boiler.create_service_space_heating('service_boilerspace',
                                                      self.ctrl)
        
        self.boilerservicespace = self.boiler.create_service_hot_water_regular("service_water", MagicMock(), self.ctrl, self.ctrl)
    
        self.heat_pump_with_boiler = HeatPump(self.heat_dict,
                                  self.energysupply,
                                  self.energy_supply_conn_name_auxiliary,
                                  self.simtime,
                                  self.extcond,
                                  self.number_of_zones,
                                  boiler = self.boiler)
        self.heat_pump_with_boiler._HeatPump__create_service_connection('service_boiler_demand_energy')
        
        self.heat_pump_with_boiler._HeatPump__backup_ctrl = None
        
        with self.assertRaises(SystemExit):
            self.heat_pump_with_boiler._HeatPump__demand_energy(
                service_name = 'service_boiler_demand_energy',
                service_type = ServiceType.WATER_REGULAR,
                energy_output_required = 1.0,
                temp_output = 330.0, # Kelvin
                temp_return_feed = 330.0, # Kelvin
                temp_limit_upper = 340.0, # Kelvin
                time_constant_for_service = 1560,
                service_on = True,
                temp_spread_correction=1.0,
                temp_used_for_scaling = None,
                hybrid_boiler_service = self.boilerservicespace,
                )
        
        self.heat_pump_with_boiler._HeatPump__backup_ctrl = BackupCtrlType.SUBSTITUTE
        
        results = self.heat_pump_with_boiler._HeatPump__demand_energy(
            service_name = 'service_boiler_demand_energy',
            service_type = ServiceType.WATER_REGULAR,
            energy_output_required = 1.0,
            temp_output = 330.0, # Kelvin
            temp_return_feed = 330.0, # Kelvin
            temp_limit_upper = 340.0, # Kelvin
            time_constant_for_service = 1560,
            service_on = True,
            temp_spread_correction=1.0,
            temp_used_for_scaling = None,
            hybrid_boiler_service = self.boilerservicespace,
            )
        
        self.assertAlmostEqual(results, 1.0)
        
        self.assertEqual(self.heat_pump_with_boiler._HeatPump__total_time_running_current_timestep, 0.11879765621857688)
    
    def test_throughput_factor(self):
        """ Test that throughput_factor returns the correct values based on the time running and overvent ratio """
        self.heat_pump._HeatPump__total_time_running_current_timestep = 2
        self.heat_pump._HeatPump__overvent_ratio = 0.8
        self.assertAlmostEqual(self.heat_pump.throughput_factor(), 0.6)
        
        self.heat_pump._HeatPump__total_time_running_current_timestep = 3
        self.heat_pump._HeatPump__overvent_ratio = 0.7
        self.assertAlmostEqual(self.heat_pump.throughput_factor(), 0.09999999999999964)
    
    def test_running_time_throughput_factor(self):
        """ Check the cumulative running time and throughput factor (exhaust air HPs only) """
    
        self.energy_supply_conn_name_auxiliary = 'HeatPump_auxiliary: exhaust_runtime_throughput'
        project = MagicMock()
        project.temp_internal_air_prev_timestep.return_value = 30
    
        self.heat_pump_exhaust = HeatPump(self.heat_dict_exhaust,
                                 self.energysupply,
                                 self.energy_supply_conn_name_auxiliary,
                                 self.simtime,
                                 self.extcond,
                                 self.number_of_zones,
                                 throughput_exhaust_air = 101,
                                 project = project)
    
        time_running, throughput_factor_zone = self.heat_pump_exhaust._HeatPump__running_time_throughput_factor(
                                                        space_heat_running_time_cumulative = 0,
                                                        service_name = 'service_runtime_throughput',
                                                        service_type = ServiceType.WATER_REGULAR,
                                                        energy_output_required = 1.0,
                                                        temp_output = 330.0, # Kelvin
                                                        temp_return_feed =330.0, # Kelvin
                                                        temp_limit_upper= 340.0, # Kelvin
                                                        time_constant_for_service = 1350,
                                                        service_on = True, 
                                                        volume_heated_by_service = 100.0,
                                                        temp_spread_correction=1.0)
        self.assertAlmostEqual(time_running,  0.1305986895949177)
        self.assertAlmostEqual(throughput_factor_zone, 1.0)
    
    def test_calc_throughput_factor(self):
    
        self.assertAlmostEqual(self.heat_pump._HeatPump__calc_throughput_factor(time_running = 10),
                               1.0)
    
    def test_calc_energy_input(self):
        self.heat_pump._HeatPump__energy_supply_connections = {
            'service_water': MagicMock(),
            'service1': MagicMock(),
            'service2': MagicMock(),
            }
        self.heat_pump._HeatPump__service_results = [
            {
                'service_name': 'service_water',
                'service_type': ServiceType.WATER_REGULAR,
                'service_on': True,
                'energy_output_required': 1.0,
                'temp_output': 330.0,
                'temp_source': 273.15,
                'cop_op_cond': 2.9706605881515196,
                'thermal_capacity_op_cond': 8.417674488123662,
                'time_running': 0.11879765621857688,
                'deg_coeff_op_cond': 0.9,
                'time_constant_for_service': 1560,
                'use_backup_heater_only': False,
                'energy_delivered_HP': 0.9999999999999999,
                'energy_input_backup': 0.0,
                'energy_delivered_backup': 0.0,
                'energy_delivered_total': 0.9999999999999999,
                'energy_heating_circ_pump': 0.001781964843278653,
                'energy_source_circ_pump': 0.0011879765621857687,
                'energy_output_required_boiler': 0.0,
                'energy_heating_warm_air_fan': 0,
                'energy_output_delivered_boiler': 0.0,
            },
            {
                'service_name': 'service1',
                'service_type': ServiceType.SPACE,
                'service_on': True,
                'energy_output_required': 1.0,
                'temp_output': 330.0,
                'temp_source': 275.65,
                'cop_op_cond': 3.091723311370327,
                'thermal_capacity_op_cond': 6.9608039370972525,
                'time_running': 0.1476423586450323,
                'deg_coeff_op_cond': 0.9,
                'time_constant_for_service': 1560,
                'use_backup_heater_only': False,
                'energy_delivered_HP': 1.0,
                'energy_input_backup': 0.0,
                'energy_delivered_backup': 0.0,
                'energy_delivered_total': 1.0,
                'energy_heating_circ_pump': 0.0022146353796754846,
                'energy_source_circ_pump': 0.0014764235864503231,
                'energy_output_required_boiler': 0.0,
                'energy_heating_warm_air_fan': 0,
            },
            {
                'service_name': 'service2',
                'service_type': ServiceType.SPACE,
                'service_on': True,
                'energy_output_required': 0.97,
                'temp_output': 330.0,
                'temp_source': 275.65,
                'cop_op_cond': 3.091723311370327,
                'thermal_capacity_op_cond': 6.9608039370972525,
                'time_running': 0.1436615668300253,
                'deg_coeff_op_cond': 0.9,
                'time_constant_for_service': 1560,
                'use_backup_heater_only': False,
                'energy_delivered_HP': 1.0,
                'energy_input_backup': 0.0,
                'energy_delivered_backup': 0.0,
                'energy_delivered_total': 1.0,
                'energy_heating_circ_pump': 0.002154923502450379,
                'energy_source_circ_pump': 0.0014366156683002528,
                'energy_output_required_boiler': 0.0,
                'energy_heating_warm_air_fan': 0,
            },
        ]
        self.heat_pump._HeatPump__calc_energy_input()
        self.assertEqual(
            self.heat_pump._HeatPump__service_results,
            [
                {
                    'service_name': 'service_water',
                    'service_type': ServiceType.WATER_REGULAR,
                    'service_on': True,
                    'energy_output_required': 1.0,
                    'temp_output': 330.0,
                    'temp_source': 273.15,
                    'cop_op_cond': 2.9706605881515196,
                    'thermal_capacity_op_cond': 8.417674488123662,
                    'time_running': 0.11879765621857688,
                    'deg_coeff_op_cond': 0.9,
                    'cop_op_cond': 2.9706605881515196,
                    'compressor_power_min_load': 1.133441433423604,
                    'time_constant_for_service': 1560,
                    'use_backup_heater_only': False,
                    'hp_operating_in_onoff_mode': True,
                    'load_ratio': 0.11879765621857688,
                    'load_ratio_continuous_min': 0.4,
                    'energy_input_HP': 0.33789047423833063,
                    'energy_input_HP_divisor': 1.0,
                    'energy_delivered_HP': 0.9999999999999999,
                    'energy_input_backup': 0.0,
                    'energy_delivered_backup': 0.0,
                    'energy_input_total': 0.34086041564379504,
                    'energy_delivered_total': 0.9999999999999999,
                    'energy_heating_circ_pump': 0.001781964843278653,
                    'energy_source_circ_pump': 0.0011879765621857687,
                    'energy_output_required_boiler': 0.0,
                    'energy_heating_warm_air_fan': 0,
                    'energy_output_delivered_boiler': 0.0,
                },
                {
                    'service_name': 'service1',
                    'service_type': ServiceType.SPACE,
                    'service_on': True,
                    'energy_output_required': 1.0,
                    'temp_output': 330.0,
                    'temp_source': 275.65,
                    'time_constant_for_service': 1560,
                    'cop_op_cond': 3.091723311370327,
                    'thermal_capacity_op_cond': 6.9608039370972525,
                    'time_running': 0.1476423586450323,
                    'deg_coeff_op_cond': 0.9,
                    'compressor_power_min_load': 0.9005726885711587,
                    'load_ratio_continuous_min': 0.4,
                    'load_ratio': 0.29130392547505757,
                    'use_backup_heater_only': False,
                    'hp_operating_in_onoff_mode': True,
                    'energy_input_HP_divisor': 1.0,
                    'energy_input_HP': 0.3348701158353444,
                    'energy_delivered_HP': 1.0,
                    'energy_input_backup': 0.0,
                    'energy_delivered_backup': 0.0,
                    'energy_input_total': 0.3385611748014702,
                    'energy_delivered_total': 1.0,
                    'energy_heating_circ_pump': 0.0022146353796754846,
                    'energy_source_circ_pump': 0.0014764235864503231,
                    'energy_output_required_boiler': 0.0,
                    'energy_heating_warm_air_fan': 0,
                },
                {
                    'service_name': 'service2',
                    'service_type': ServiceType.SPACE,
                    'service_on': True,
                    'energy_output_required': 0.97,
                    'temp_output': 330.0,
                    'temp_source': 275.65,
                    'time_constant_for_service': 1560,
                    'cop_op_cond': 3.091723311370327,
                    'thermal_capacity_op_cond': 6.9608039370972525,
                    'time_running': 0.1436615668300253,
                    'deg_coeff_op_cond': 0.9,
                    'compressor_power_min_load': 0.9005726885711587,
                    'load_ratio_continuous_min': 0.4,
                    'load_ratio': 0.29130392547505757,
                    'use_backup_heater_only': False,
                    'hp_operating_in_onoff_mode': True,
                    'energy_input_HP_divisor': 1.0,
                    'energy_input_HP': 0.3258412149938673,
                    'energy_delivered_HP': 1.0,
                    'energy_input_backup': 0.0,
                    'energy_delivered_backup': 0.0,
                    'energy_input_total': 0.329432754164618,
                    'energy_delivered_total': 1.0,
                    'energy_heating_circ_pump': 0.002154923502450379,
                    'energy_source_circ_pump': 0.0014366156683002528,
                    'energy_output_required_boiler': 0.0,
                    'energy_heating_warm_air_fan': 0,
                }
            ]
        )
        self.heat_pump._HeatPump__energy_supply_connections['service_water'].\
            demand_energy.assert_called_once_with(0.34086041564379504)
        self.heat_pump._HeatPump__energy_supply_connections['service1'].\
            demand_energy.assert_called_once_with(0.3385611748014702)
        self.heat_pump._HeatPump__energy_supply_connections['service2'].\
            demand_energy.assert_called_once_with(0.329432754164618)
    
    def test_calc_ancillary_energy(self):
    
        self.heat_pump._HeatPump__create_service_connection('service_anc_energy')
        self.heat_pump._HeatPump__demand_energy(
                                                service_name = 'service_anc_energy',
                                                service_type = ServiceType.WATER_REGULAR,
                                                          energy_output_required = 1.0,
                                                          temp_output = 330.0, # Kelvin
                                                          temp_return_feed =330.0, # Kelvin
                                                          temp_limit_upper= 340.0, # Kelvin
                                                          time_constant_for_service = 1560,
                                                          service_on = True, # bool - is service allowed to run?
                                                          temp_spread_correction=1.0,
                                                          temp_used_for_scaling = None,
                                                          hybrid_boiler_service = None,
                                                          )
        self.heat_pump._HeatPump__calc_energy_input()
        self.assertEqual(self.heat_pump._HeatPump__service_results[0]['energy_input_HP'], 0.33789047423833063)
        self.assertEqual(self.heat_pump._HeatPump__service_results[0]['energy_input_total'], 0.34086041564379504)
    
        self.heat_pump._HeatPump__calc_ancillary_energy(timestep= 1,
                                                        time_remaining_current_timestep = 0.5)
    
        # Check if the energy_input_HP and energy_input_total were updated correctly
        self.assertEqual(self.heat_pump._HeatPump__service_results[0]['energy_input_HP'], 0.39541428732143846)
        self.assertEqual(self.heat_pump._HeatPump__service_results[0]['energy_input_total'], 0.3983842287269028)
        
        # Check that results don't change after calling with a time_running of 0
        for result in self.heat_pump._HeatPump__service_results:
            result['time_running'] = 0
        
        self.heat_pump._HeatPump__calc_ancillary_energy(1, 0.5)
        
        self.assertEqual(self.heat_pump._HeatPump__service_results[0]['energy_input_HP'], 0.39541428732143846)
        self.assertEqual(self.heat_pump._HeatPump__service_results[0]['energy_input_total'], 0.3983842287269028)
    
    def test_calc_auxiliary_energy(self):
    
        energy_standby, energy_crankcase_heater_mode, \
        energy_off_mode = self.heat_pump._HeatPump__calc_auxiliary_energy(timestep= 1,
                                                        time_remaining_current_timestep = 0.5)
    
        self.assertAlmostEqual(energy_standby, 0.0)
        self.assertAlmostEqual(energy_crankcase_heater_mode, 0.0)
        self.assertAlmostEqual(energy_off_mode, 0.015)
        
    def test_calc_auxiliary_energy_invalid_service_type(self):
        """ Test that calc_auxiliary_energy throws on an invalid service type """
        with self.assertRaises(SystemExit):
            self.heat_pump._HeatPump__service_results = [{"service_type": None}]
            self.heat_pump._HeatPump__calc_auxiliary_energy(1, 0.5)
    
    def test_extract_energy_from_source(self):
    
        self.energy_supply_conn_name_auxiliary = 'HeatPump_auxiliary: hp1'
    
        self.energy_supply_heat_source = EnergySupply(simulation_time = self.simtime ,fuel_type = FuelType.CUSTOM)
        self.heat_pump_with_nw = HeatPump(self.heat_dict_heat_nw,
                                 self.energysupply,
                                 self.energy_supply_conn_name_auxiliary,
                                 self.simtime,
                                 self.extcond,
                                 self.number_of_zones,
                                 energy_supply_heat_source = self.energy_supply_heat_source)
    
        self.heat_pump_with_nw._HeatPump__create_service_connection('service_extract_energy')
        self.heat_pump_with_nw._HeatPump__demand_energy(
                                                          service_name = 'service_extract_energy',
                                                          service_type = ServiceType.WATER_REGULAR,
                                                          energy_output_required = 1.0,
                                                          temp_output = 330.0, # Kelvin
                                                          temp_return_feed =330.0, # Kelvin
                                                          temp_limit_upper= 340.0, # Kelvin
                                                          time_constant_for_service = 1560,
                                                          service_on = True, 
                                                          temp_spread_correction=1.0,
                                                          temp_used_for_scaling = None,
                                                          hybrid_boiler_service = None,
                                                          )
        self.heat_pump_with_nw._HeatPump__calc_energy_input()
        test_service_results = self.heat_pump_with_nw._HeatPump__service_results
        # Call the method under test
        self.heat_pump_with_nw._HeatPump__extract_energy_from_source()
        actual_service_results = self.heat_pump_with_nw._HeatPump__service_results
    
        self.assertEqual(test_service_results, actual_service_results)
    
        # Check demand_energy function is called
        self.heat_pump._HeatPump__service_results = [
            {'service_name': 'service1', 'energy_delivered_HP': 100, 'energy_input_HP': 30},
            ]
        self.heat_pump._HeatPump__energy_supply_heat_source_connections = {
            'service1': MagicMock(),
            }
        self.heat_pump._HeatPump__extract_energy_from_source()
        self.heat_pump._HeatPump__energy_supply_heat_source_connections['service1'].\
            demand_energy.assert_called_once_with(100-30)
        
    def test_timestep_end(self):
        
        # Call demand_energy function to record the state of variables
        self.heat_pump._HeatPump__create_service_connection('servicetimestep_demand_energy')
        self.heat_pump._HeatPump__demand_energy(
                                                service_name = 'servicetimestep_demand_energy',
                                                service_type = ServiceType.WATER_REGULAR,
                                                energy_output_required = 5.0,
                                                temp_output = 330.0, # Kelvin
                                                temp_return_feed =330.0, # Kelvin
                                                temp_limit_upper= 340.0, # Kelvin
                                                time_constant_for_service = 1560,
                                                service_on = True,
                                                temp_spread_correction=1.0,
                                                temp_used_for_scaling = None,
                                                hybrid_boiler_service = None,
                                                )

        self.assertAlmostEqual(self.heat_pump._HeatPump__total_time_running_current_timestep, 0.5939882810928845)
        self.assertEqual(self.heat_pump._HeatPump__service_results,
                         [{'service_name': 'servicetimestep_demand_energy','service_type': ServiceType.WATER_REGULAR, 'service_on': True, 
                          'energy_output_required': 5.0, 'temp_output': 330.0, 'temp_source': 273.15, 'cop_op_cond': 2.9706605881515196,
                          'thermal_capacity_op_cond': 8.417674488123662, 'time_running': 0.5939882810928845, 'deg_coeff_op_cond': 0.9,
                          'time_constant_for_service': 1560, 'use_backup_heater_only': False,
                          'energy_delivered_HP': 5.0, 'energy_input_backup': 0.0, 'energy_delivered_backup': 0.0,
                          'energy_delivered_total': 5.0, 'energy_heating_circ_pump': 0.008909824216393266,
                          'energy_source_circ_pump': 0.005939882810928845, 'energy_output_required_boiler': 0.0, 'energy_heating_warm_air_fan': 0,
                          'energy_output_delivered_boiler': 0.0}])
        
        # Call the method under test
        self.heat_pump.timestep_end()

        self.assertAlmostEqual(self.heat_pump._HeatPump__total_time_running_current_timestep,
                                0.0)
        self.assertEqual(self.heat_pump._HeatPump__service_results,[])      

    def test_timestep_end_extract_energy(self):
        """ Test that timestep_end extracts energy from source for energy_supply_heat_source """
        
        with patch.object(self.heat_pump, '_HeatPump__extract_energy_from_source') as mock_extract_energy_from_source:
            self.heat_pump.timestep_end()
            mock_extract_energy_from_source.assert_not_called()
        
        self.heat_pump._HeatPump__energy_supply_heat_source = MagicMock()
        
        with patch.object(self.heat_pump, '_HeatPump__extract_energy_from_source') as mock_extract_energy_from_source:
            self.heat_pump.timestep_end()
            mock_extract_energy_from_source.assert_called_once()

    def test_output_detailed_results_water(self):
        """ Check that output_detailed_results returns the correct results for water types """
        self.energysupply = EnergySupply(FuelType.MAINS_GAS, self.simtime)
        
        self.heat_pump = HeatPump(self.heat_dict, self.energysupply, self.energy_supply_conn_name_auxiliary,
                                  self.simtime, self.extcond, self.number_of_zones, output_detailed_results=True)
        
        self.heat_pump._HeatPump__create_service_connection('servicetimestep_demand_energy')
        
        for t_idx, _, _ in self.simtime:
            self.heat_pump._HeatPump__demand_energy(
                                                    service_name = 'servicetimestep_demand_energy',
                                                    service_type = ServiceType.WATER_REGULAR,
                                                    energy_output_required = 5.0,
                                                    temp_output = 330.0, # Kelvin
                                                    temp_return_feed =330.0, # Kelvin
                                                    temp_limit_upper= 340.0, # Kelvin
                                                    time_constant_for_service = 1560,
                                                    service_on = True,
                                                    temp_spread_correction=1.0,
                                                    temp_used_for_scaling = None,
                                                    hybrid_boiler_service = None,
                                                    )
            
            self.heat_pump.timestep_end()
        
        expected_results_per_timestep = {
            'auxiliary': {
                ('energy_standby', 'kWh'): [0.006090175783606732, 0.006330405996936252],
                ('energy_crankcase_heater_mode', 'kWh'): [0.0, 0.0],
                ('energy_off_mode', 'kWh'): [0.0, 0.0]
            },
            'servicetimestep_demand_energy': {
                ('service_name', None): ['servicetimestep_demand_energy', 'servicetimestep_demand_energy'],
                ('service_type', None): [ServiceType.WATER_REGULAR, ServiceType.WATER_REGULAR],
                ('service_on', None): [True, True],
                ('energy_output_required', 'kWh'): [5.0, 5.0],
                ('temp_output', 'K'): [330.0, 330.0],
                ('temp_source', 'K'): [273.15, 275.65],
                ('thermal_capacity_op_cond', 'kW'): [8.417674488123662, 8.650924134797519],
                ('cop_op_cond', None): [2.9706605881515196, 3.107305509409639],
                ('time_running', 'hours'): [0.5939882810928845, 0.5779729335375832],
                ('load_ratio', None): [0.5939882810928845, 0.5779729335375832],
                ('hp_operating_in_onoff_mode', None): [False, False],
                ('energy_delivered_HP', 'kWh'): [5.0, 5.0],
                ('energy_delivered_backup', 'kWh'): [0.0, 0.0],
                ('energy_delivered_total', 'kWh'): [5.0, 5.0],
                ('energy_input_HP', 'kWh'): [1.6831273218968539, 1.6091111687791386],
                ('energy_input_backup', 'kWh'): [0.0, 0.0],
                ('energy_heating_circ_pump', 'kWh'): [0.008909824216393266, 0.008669594003063746],
                ('energy_source_circ_pump', 'kWh'): [0.005939882810928845, 0.005779729335375832],
                ('energy_heating_warm_air_fan', 'kWh'): [0, 0],
                ('energy_input_total', 'kWh'): [1.697977028924176, 1.6235604921175781],
                ('energy_output_delivered_boiler', 'kWh'): [0.0, 0.0],
                ('energy_delivered_H4', 'kWh'): [100]
            }
        }
        
        expected_results_annual = {
            'Overall': {
                ('energy_output_required', 'kWh'): 10.0,
                ('time_running', 'hours'): 1.1719612146304677,
                ('energy_delivered_HP', 'kWh'): 10.0,
                ('energy_delivered_backup', 'kWh'): 0.0,
                ('energy_delivered_total', 'kWh'): 10.0,
                ('energy_input_HP', 'kWh'): 3.2922384906759925,
                ('energy_input_backup', 'kWh'): 0.0,
                ('energy_heating_circ_pump', 'kWh'): 0.017579418219457014,
                ('energy_source_circ_pump', 'kWh'): 0.011719612146304677,
                ('energy_heating_warm_air_fan', 'kWh'): 0.0,
                ('energy_input_total', 'kWh'): 3.321537521041754,
                ('energy_output_delivered_boiler', 'kWh'): 0.0,
                ('energy_delivered_H4', 'kWh'): 100.0,
                ('CoP (H1)', None): 3.0260307586181496,
                ('CoP (H2)', None): 3.0153371948829695,
                ('CoP (H3)', None): 3.0153371948829695,
                ('CoP (H4)', 'Note: For water heating services, only valid when HP is only heat source'): 29.9943781283115
            },
            'auxiliary': {
                ('energy_standby', 'kWh'): 0.012420581780542984,
                ('energy_crankcase_heater_mode', 'kWh'): 0.0,
                ('energy_off_mode', 'kWh'): 0.0
            },
            'servicetimestep_demand_energy': {
                ('energy_output_required', 'kWh'): 10.0,
                ('time_running', 'hours'): 1.1719612146304677,
                ('energy_delivered_HP', 'kWh'): 10.0,
                ('energy_delivered_backup', 'kWh'): 0.0,
                ('energy_delivered_total', 'kWh'): 10.0,
                ('energy_input_HP', 'kWh'): 3.2922384906759925,
                ('energy_input_backup', 'kWh'): 0.0,
                ('energy_heating_circ_pump', 'kWh'): 0.017579418219457014,
                ('energy_source_circ_pump', 'kWh'): 0.011719612146304677,
                ('energy_heating_warm_air_fan', 'kWh'): 0,
                ('energy_input_total', 'kWh'): 3.321537521041754,
                ('energy_output_delivered_boiler', 'kWh'): 0.0,
                ('energy_delivered_H4', 'kWh'): 100,
                ('CoP (H1)', None): 3.0374470222376595,
                ('CoP (H2)', None): 3.0266727630286323,
                ('CoP (H3)', None): 3.0266727630286323,
                ('CoP (H4)', 'Note: For water heating services, only valid when HP is only heat source'): 30.106539325991534
            }
        }
        
        results_per_timestep, results_annual = self.heat_pump.output_detailed_results([100])
        
        self.assertEqual(results_per_timestep.keys(), expected_results_per_timestep.keys())
        self.assertEqual(results_annual.keys(), results_annual.keys())
        
        def checkValues(actual, expected):
            if isinstance(expected, list):
                self.assertEqual(len(actual), len(expected))
                for a, e in zip(actual, expected):
                    self.assertAlmostEqual(a, e)
            elif isinstance(expected, float):
                self.assertAlmostEqual(actual, expected)
            else:
                self.assertEqual(actual, expected)
        
        for key in expected_results_per_timestep.keys():
            self.assertEqual(results_per_timestep[key].keys(), expected_results_per_timestep[key].keys())
            for value in expected_results_per_timestep[key]:
                checkValues(results_per_timestep[key][value], expected_results_per_timestep[key][value])
                
        for key in expected_results_annual.keys():
            self.assertEqual(results_annual[key].keys(), expected_results_annual[key].keys())
            for value in expected_results_annual[key]:
                checkValues(results_annual[key][value], expected_results_annual[key][value])

    def test_output_detailed_results_space(self):
        """ Check that output_detailed_results returns the correct results for space types """
        self.energysupply = EnergySupply(FuelType.MAINS_GAS, self.simtime)
        
        self.heat_pump = HeatPump(self.heat_dict, self.energysupply, self.energy_supply_conn_name_auxiliary,
                                  self.simtime, self.extcond, self.number_of_zones, output_detailed_results=True)
        
        self.heat_pump._HeatPump__create_service_connection('servicetimestep_demand_energy')
        
        for t_idx, _, _ in self.simtime:
            self.heat_pump._HeatPump__demand_energy(
                                                    service_name = 'servicetimestep_demand_energy',
                                                    service_type = ServiceType.SPACE,
                                                    energy_output_required = 5.0,
                                                    temp_output = 330.0, # Kelvin
                                                    temp_return_feed =330.0, # Kelvin
                                                    temp_limit_upper= 340.0, # Kelvin
                                                    time_constant_for_service = 1560,
                                                    service_on = True,
                                                    temp_spread_correction=1.0,
                                                    temp_used_for_scaling = None,
                                                    hybrid_boiler_service = None,
                                                    )
            
            self.heat_pump.timestep_end()
        
        expected_results_per_timestep = {
            'auxiliary': {
                ('energy_standby', 'kWh'): [0.006090175783606732, 0.006330405996936252],
                ('energy_crankcase_heater_mode', 'kWh'): [0.004060117189071155, 0.004220270664624168],
                ('energy_off_mode', 'kWh'): [0.0, 0.0]
            },
            'servicetimestep_demand_energy': {
                ('service_name', None): ['servicetimestep_demand_energy', 'servicetimestep_demand_energy'],
                ('service_type', None): [ServiceType.SPACE, ServiceType.SPACE],
                ('service_on', None): [True, True],
                ('energy_output_required', 'kWh'): [5.0, 5.0],
                ('temp_output', 'K'): [330.0, 330.0],
                ('temp_source', 'K'): [273.15, 275.65],
                ('thermal_capacity_op_cond', 'kW'): [8.417674488123662, 8.650924134797519],
                ('cop_op_cond', None): [2.9706605881515196, 3.107305509409639],
                ('time_running', 'hours'): [0.5939882810928845, 0.5779729335375832],
                ('load_ratio', None): [0.5939882810928845, 0.5779729335375832],
                ('hp_operating_in_onoff_mode', None): [False, False],
                ('energy_delivered_HP', 'kWh'): [5.0, 5.000000000000001],
                ('energy_delivered_backup', 'kWh'): [0.0, 0.0],
                ('energy_delivered_total', 'kWh'): [5.0, 5.000000000000001],
                ('energy_input_HP', 'kWh'): [1.6831273218968539, 1.6091111687791386],
                ('energy_input_backup', 'kWh'): [0.0, 0.0],
                ('energy_heating_circ_pump', 'kWh'): [0.008909824216393266, 0.008669594003063746],
                ('energy_source_circ_pump', 'kWh'): [0.005939882810928845, 0.005779729335375832],
                ('energy_heating_warm_air_fan', 'kWh'): [0, 0],
                ('energy_input_total', 'kWh'): [1.697977028924176, 1.6235604921175781],
                ('energy_output_delivered_boiler', 'kWh'): [0.0, 0.0],
                ('energy_delivered_H4', 'kWh'): [5.0, 5.000000000000001]
            }
        }
        
        expected_results_annual = {
            'Overall': {
                ('energy_output_required', 'kWh'): 10.0,
                ('time_running', 'hours'): 1.1719612146304677,
                ('energy_delivered_HP', 'kWh'): 10.0,
                ('energy_delivered_backup', 'kWh'): 0.0,
                ('energy_delivered_total', 'kWh'): 10.0,
                ('energy_input_HP', 'kWh'): 3.2922384906759925,
                ('energy_input_backup', 'kWh'): 0.0,
                ('energy_heating_circ_pump', 'kWh'): 0.017579418219457014,
                ('energy_source_circ_pump', 'kWh'): 0.011719612146304677,
                ('energy_heating_warm_air_fan', 'kWh'): 0.0,
                ('energy_input_total', 'kWh'): 3.321537521041754,
                ('energy_output_delivered_boiler', 'kWh'): 0.0,
                ('energy_delivered_H4', 'kWh'): 10.0,
                ('CoP (H1)', None): 3.0184674727088368,
                ('CoP (H2)', None): 3.007827203350257,
                ('CoP (H3)', None): 3.007827203350257,
                ('CoP (H4)', 'Note: For water heating services, only valid when HP is only heat source'): 2.9920067128355723,
            },
            'auxiliary': {
                ('energy_standby', 'kWh'): 0.012420581780542984,
                ('energy_crankcase_heater_mode', 'kWh'): 0.008280387853695323,
                ('energy_off_mode', 'kWh'): 0.0,
            },
            'servicetimestep_demand_energy': {
                ('energy_output_required', 'kWh'): 10.0,
                ('time_running', 'hours'): 1.1719612146304677,
                ('energy_delivered_HP', 'kWh'): 10.0,
                ('energy_delivered_backup', 'kWh'): 0.0,
                ('energy_delivered_total', 'kWh'): 10.0,
                ('energy_input_HP', 'kWh'): 3.2922384906759925,
                ('energy_input_backup', 'kWh'): 0.0,
                ('energy_heating_circ_pump', 'kWh'): 0.017579418219457014,
                ('energy_source_circ_pump', 'kWh'): 0.011719612146304677,
                ('energy_heating_warm_air_fan', 'kWh'): 0,
                ('energy_input_total', 'kWh'): 3.321537521041754,
                ('energy_output_delivered_boiler', 'kWh'): 0.0,
                ('energy_delivered_H4', 'kWh'): 10.0,
                ('CoP (H1)', None): 3.0374470222376595,
                ('CoP (H2)', None): 3.0266727630286323,
                ('CoP (H3)', None): 3.0266727630286323,
                ('CoP (H4)', 'Note: For water heating services, only valid when HP is only heat source'): 3.0106539325991535,
            }
        }
        
        results_per_timestep, results_annual = self.heat_pump.output_detailed_results([100])
        
        self.assertEqual(results_per_timestep.keys(), expected_results_per_timestep.keys())
        self.assertEqual(results_annual.keys(), results_annual.keys())
        
        def checkValues(actual, expected):
            if isinstance(expected, list):
                self.assertEqual(len(actual), len(expected))
                for a, e in zip(actual, expected):
                    self.assertAlmostEqual(a, e)
            elif isinstance(expected, float):
                self.assertAlmostEqual(actual, expected)
            else:
                self.assertEqual(actual, expected)
        
        for key in expected_results_per_timestep.keys():
            self.assertEqual(results_per_timestep[key].keys(), expected_results_per_timestep[key].keys())
            for value in expected_results_per_timestep[key]:
                checkValues(results_per_timestep[key][value], expected_results_per_timestep[key][value])
                
        for key in expected_results_annual.keys():
            self.assertEqual(results_annual[key].keys(), expected_results_annual[key].keys())
            for value in expected_results_annual[key]:
                checkValues(results_annual[key][value], expected_results_annual[key][value])

    def test_calc_service_cop_zero_values(self):
        """ Check that calc_service_cop returns the correct values with zero values """
        self.energysupply = EnergySupply(FuelType.MAINS_GAS, self.simtime)
        
        self.heat_pump = HeatPump(self.heat_dict, self.energysupply, self.energy_supply_conn_name_auxiliary,
                                  self.simtime, self.extcond, self.number_of_zones, output_detailed_results=True)
        
        results_totals = {
            ('energy_delivered_HP', 'kWh'): 0.0,
            ('energy_input_HP', 'kWh'): 0.0,
            ('energy_source_circ_pump', 'kWh'): 0.0,
            ('energy_delivered_backup', 'kWh'): 0.0,
            ('energy_input_backup', 'kWh'): 0.0,
            ('energy_delivered_H4', 'kWh'): 0.0,
            ('energy_heating_circ_pump', 'kWh'): 0.0,
            ('energy_heating_warm_air_fan', 'kWh'): 0.0
        }
        
        self.heat_pump._HeatPump__calc_service_cop(results_totals)
        
        self.assertEqual(results_totals[('CoP (H1)', None)], 0)
        self.assertEqual(results_totals[('CoP (H2)', None)], 0)
        self.assertEqual(results_totals[('CoP (H3)', None)], 0)
        self.assertEqual(results_totals[('CoP (H4)', None)], 0)

class TestHeatPump_HWOnly(unittest.TestCase):
    def setUp(self):
        self.heat_dict = {
            'M': {
                'cop_dhw': 2.7,
                'hw_tapping_prof_daily_total': 5.845,
                'energy_input_measured': 2.15,
                'power_standby': 0.02,
                'hw_vessel_loss_daily': 1.18
            },
            'L': {
                'cop_dhw': 2.5,
                'hw_tapping_prof_daily_total': 11.655,
                'energy_input_measured': 4.6,
                'power_standby': 0.03,
                'hw_vessel_loss_daily': 1.6
            }
        }
        self.simtime        = SimulationTime(0, 2, 1)
        self.energysupply   = EnergySupply(FuelType.MAINS_GAS, self.simtime)
        self.energy_supply_conn_name = 'HeatPump: hp'
        self.energysupplyconnection = self.energysupply.connection("end_user_name")

        self.power_max = 3.0
        self.vol_daily_average = 150.0
        self.tank_volume = 200.0
        self.daily_losses = 1.5
        self.heat_exchanger_surface_area = 1.2
        self.in_use_factor_mismatch = 0.6
        self.tank_volume_declared = 180.0
        self.heat_exchanger_surface_area_declared = 1.0
        self.daily_losses_declared = 1.2

        self.controlmin = SetpointTimeControl([52, 52, None, 52], self.simtime, 0, 1)
        self.controlmax = SetpointTimeControl([60, 60, 60, 60], self.simtime, 0, 1)

        self.heat_pump = HeatPump_HWOnly(self.power_max, self.heat_dict, self.vol_daily_average,
            self.tank_volume, self.daily_losses, self.heat_exchanger_surface_area,
            self.in_use_factor_mismatch, self.tank_volume_declared,
            self.heat_exchanger_surface_area_declared, self.daily_losses_declared,
            self.energysupplyconnection, self.simtime, controlmin=self.controlmin, controlmax=self.controlmax)
    
    def test_init_efficiencies(self):
        """ Test that initial_efficiency is initialised to the correct value based on heat_dict and vol_daily_average """
        
        self.heat_dict = {
            'M': {
                'cop_dhw': 2.7,
                'hw_tapping_prof_daily_total': 5.845,
                'energy_input_measured': 2.15,
                'power_standby': 0.02,
                'hw_vessel_loss_daily': 1.18
            }
        }
        
        self.heat_pump = HeatPump_HWOnly(self.power_max, self.heat_dict, self.vol_daily_average,
            self.tank_volume, self.daily_losses, self.heat_exchanger_surface_area,
            self.in_use_factor_mismatch, self.tank_volume_declared,
            self.heat_exchanger_surface_area_declared, self.daily_losses_declared,
            self.energysupplyconnection, self.simtime, controlmin=self.controlmin, controlmax=self.controlmax)
        
        self.assertEqual(self.heat_pump._HeatPump_HWOnly__initial_efficiency, 3.0478653375963884)
        
        self.heat_dict = {
            'M': {
                'cop_dhw': 2.7,
                'hw_tapping_prof_daily_total': 5.845,
                'energy_input_measured': 2.15,
                'power_standby': 0.02,
                'hw_vessel_loss_daily': 1.18
            },
            'L': {
                'cop_dhw': 2.5,
                'hw_tapping_prof_daily_total': 11.655,
                'energy_input_measured': 4.6,
                'power_standby': 0.03,
                'hw_vessel_loss_daily': 1.6
            }
        }
        
        self.vol_daily_average = 90
        
        self.heat_pump = HeatPump_HWOnly(self.power_max, self.heat_dict, self.vol_daily_average,
            self.tank_volume, self.daily_losses, self.heat_exchanger_surface_area,
            self.in_use_factor_mismatch, self.tank_volume_declared,
            self.heat_exchanger_surface_area_declared, self.daily_losses_declared,
            self.energysupplyconnection, self.simtime, controlmin=self.controlmin, controlmax=self.controlmax)
        
        self.assertEqual(self.heat_pump._HeatPump_HWOnly__initial_efficiency, 3.0478653375963884)
        
        self.vol_daily_average = 200
        
        self.heat_pump = HeatPump_HWOnly(self.power_max, self.heat_dict, self.vol_daily_average,
            self.tank_volume, self.daily_losses, self.heat_exchanger_surface_area,
            self.in_use_factor_mismatch, self.tank_volume_declared,
            self.heat_exchanger_surface_area_declared, self.daily_losses_declared,
            self.energysupplyconnection, self.simtime, controlmin=self.controlmin, controlmax=self.controlmax)
        
        self.assertEqual(self.heat_pump._HeatPump_HWOnly__initial_efficiency, 2.7473226825842696)
    
    def test_init_efficiencies_invalid(self):
        """ Test that the constructor throws on invalid heat_dict data """
        self.heat_dict = {}
        with self.assertRaises(SystemExit):
            self.heat_pump = HeatPump_HWOnly(self.power_max, self.heat_dict, self.vol_daily_average,
                self.tank_volume, self.daily_losses, self.heat_exchanger_surface_area,
                self.in_use_factor_mismatch, self.tank_volume_declared,
                self.heat_exchanger_surface_area_declared, self.daily_losses_declared,
                self.energysupplyconnection, self.simtime, controlmin=self.controlmin, controlmax=self.controlmax)
    
    def test_calc_efficiency(self):
        self.assertAlmostEqual(self.heat_pump.calc_efficiency(), 1.738556406)
        
    def test_calc_efficiency_criteria(self):
        """ Test that calc_efficiency returns the correct value if the heat pump does not meet criteria """
        self.heat_pump._HeatPump_HWOnly__daily_losses = 1.1
        
        self.assertAlmostEqual(self.heat_pump.calc_efficiency(), 2.8975940100903292)

    def test_setpnt(self):
        """ Test that setpnt returns the setpoints from the controls """
        minsetpnt, maxsetpnt = self.heat_pump.setpnt()
        self.assertEqual(minsetpnt, 52)
        self.assertEqual(maxsetpnt, 60)
    
    def test_demand_energy(self):
        """ Test that demand_energy returns the correct value """
        self.assertAlmostEqual(self.heat_pump.demand_energy(10, 50, 40), 3.0)
        
    def test_demand_energy_off(self):
        """ test that demand_energy returns 0 if the control is off """
        self.heat_pump._HeatPump_HWOnly__controlmin = OnOffTimeControl([False], self.simtime, 0, 1)
        
        self.assertAlmostEqual(self.heat_pump.demand_energy(10, 50, 40), 0)
        
    def test_energy_output_max(self):
        """ Test that energy_output_max returns the correct value """
        self.assertAlmostEqual(self.heat_pump.energy_output_max(50, 40), 3.0)
    
    def test_energy_output_max_off(self):
        """ Test that energy_output_max returns 0 if the control is off """
        self.heat_pump._HeatPump_HWOnly__controlmin = OnOffTimeControl([False], self.simtime, 0, 1)
        
        self.assertAlmostEqual(self.heat_pump.energy_output_max(50, 40), 0)
