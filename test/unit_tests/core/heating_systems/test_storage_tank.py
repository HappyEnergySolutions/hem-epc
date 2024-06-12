#!/usr/bin/env python3

"""
This module contains unit tests for the Storage Tank module
"""

# Standard library imports
import unittest

# Set path to include modules to be tested (must be before local imports)
from unit_tests.common import test_setup
test_setup()

# Local imports
from core.simulation_time import SimulationTime
from core.material_properties import WATER, MaterialProperties
from core.heating_systems.storage_tank import StorageTank, ImmersionHeater
from core.water_heat_demand.cold_water_source import ColdWaterSource
from core.energy_supply.energy_supply import EnergySupply, EnergySupplyConnection
from core.controls.time_control import SetpointTimeControl
from core.external_conditions import ExternalConditions
from core import project

class DummyProject:
  def __init__(self, temp_internal_air):
    self.__temp_internal_air = temp_internal_air
  def temp_internal_air(self):
      return self.__temp_internal_air

class Test_StorageTank(unittest.TestCase):
    """ Unit tests for StorageTank class """

    def setUp(self):
        """ Create StorageTank object to be tested """
        coldwatertemps = [10.0, 10.1, 10.2, 10.5, 10.6, 11.0, 11.5, 12.1]
        self.simtime     = SimulationTime(0, 8, 1)
        coldfeed         = ColdWaterSource(coldwatertemps, self.simtime, 0, 1)
        controlmin = SetpointTimeControl(
                               [52.0, None, None, None, 52.0, 52.0, 52.0, 52.0],
                               self.simtime,
                               0,
                               1
                               )
        controlmax = SetpointTimeControl(
                               [55.0, 55.0, 55.0, 55.0, 55.0, 55.0, 55.0, 55.0],
                               self.simtime,
                               0,
                               1
                               )
        controlmax2 = SetpointTimeControl(
                               [60.0, 60.0, 60.0, 60.0, 60.0, 60.0, 60.0, 60.0],
                               self.simtime,
                               0,
                               1
                               )
        self.energysupply = EnergySupply("electricity", self.simtime)
        energysupplyconn = self.energysupply.connection("immersion")
        imheater         = ImmersionHeater(50.0, energysupplyconn, self.simtime, controlmin, controlmax)
        heat_source_dict = {imheater: (0.1, 0.33)}
        self.windspeed = [3.7, 3.8, 3.9, 4.0, 4.1, 4.2, 4.3, 4.4]
        wind_direction = [0.0] * 8
        energy_supply_conn_name_auxiliary = 'Boiler_auxiliary'
        self.airtemp = [0.0, 2.5, 5.0, 7.5, 10.0, 12.5, 15.0, 20.0]
        self.diffuse_horizontal_radiation = [333, 610, 572, 420, 0, 10, 90, 275]
        self.direct_beam_radiation = [420, 750, 425, 500, 0, 40, 0, 388]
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
            {"number": 3, "start": 90, "end": 45},
            {"number": 4, "start": 45, "end": 0},
            {"number": 5, "start": 0, "end": -45},
            {"number": 6, "start": -45, "end": -90},
            {"number": 7, "start": -90, "end": -135},
            {"number": 8, "start": -135, "end": -180}
        ]
        extcond = ExternalConditions(
            self.simtime,
            self.airtemp,
            self.windspeed,
            wind_direction,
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
        self.storagetank = StorageTank(150.0, 1.68, 55.0, coldfeed, self.simtime, heat_source_dict, DummyProject(20), extcond)

        # Also test case where heater does not heat all layers, to ensure this is handled correctly
        energysupplyconn2 = self.energysupply.connection("immersion2")
        imheater2         = ImmersionHeater(5.0, energysupplyconn2, self.simtime, controlmin, controlmax2)
        heat_source_dict2 = {imheater2: (0.6, 0.6)}
        self.storagetank2 = StorageTank(210.0, 1.61, 60.0, coldfeed, self.simtime, heat_source_dict2, DummyProject(20), extcond)

    def test_demand_hot_water(self):

        test_data_pairs = [
            ({41.0: [41.0, 48.0], 43.0: [43.0, 100], 40.0: [40.0, 8.0], 'temp_hot_water': [55.0, 110.59194954841298]},
             [{'start': 6, 'duration': 6, 'temperature': 41.0, 'type': 'Shower', 'name': 'IES'},
              {'start': 6, 'duration': 6, 'temperature': 41.0, 'type': 'Shower', 'name': 'mixer', 'warm_volume': 48.0},
              {'start': 6.0, 'duration': 20, 'temperature': 43.0, 'type': 'Bath', 'name': 'medium', 'warm_volume': 100},
              {'start': 6, 'duration': 1, 'temperature': 40.0, 'type': 'Other', 'name': 'other', 'warm_volume': 8.0}]),

            ({41.0: [41.0, 48.0], 'temp_hot_water': [55.0, 32.60190808710678]},
             [{'start': 7, 'duration': 6, 'temperature': 41.0, 'type': 'Shower', 'name': 'mixer', 'warm_volume': 48.0}]),

            ({}, None),

            ({45.0: [45.0, 48.0], 'temp_hot_water': [55.0, 37.953086226276454]},
             [{'start': 9, 'duration': 6, 'temperature': 45.0, 'type': 'Shower', 'name': 'mixer', 'warm_volume': 48.0}]),

            ({}, None),

            ({41.0: [41.0, 52.0], 'temp_hot_water': [55.0, 35.30764905040529]},
             [{'start': 11, 'duration': 6.5, 'temperature': 41.0, 'type': 'Shower', 'name': 'mixer', 'warm_volume': 52.0}]),

            ({}, None),

            ({}, None)
        ]

        # Expected results for the unit test
        expected_temperatures_1 = [
            [55.0, 55.0, 55.0, 55.0],
            [15.45, 54.595555555555556, 54.595555555555556, 54.595555555555556],
            [15.45, 54.19530534979424, 54.19530534979424, 54.19530534979424],
            [10.5, 15.4, 53.38820740740741, 53.80385185185185],
            [55.0, 55.0, 55.0, 55.0],
            [13.4, 54.595555555555556, 54.595555555555556, 54.595555555555556],
            [13.4, 54.19530534979424, 54.19530534979424, 54.19530534979424],
            [13.4, 53.79920588690749, 53.79920588690749, 53.79920588690749],
        ]

        expected_temperatures_2 = [
            [10.0, 24.55880864197531, 60.0, 60.0],
            [10.06, 16.317728395061728, 39.76012654320988, 59.687654320987654],
            [10.06, 16.315472915714068, 39.59145897824265, 59.37752591068435],
            [10.34, 12.28, 24.509163580246913, 46.392706790123455],
            [10.34, 12.28, 60.0, 60.0],
            [10.74, 11.1, 60.0, 60.0],
            [10.74, 11.1, 59.687654320987654, 59.687654320987654],
            [10.74, 11.1, 59.37752591068435, 59.37752591068435],
        ]
        
        # Loop through the timesteps and the associated data pairs using `subTest`
        for t_idx, _, _ in self.simtime:  # Assuming simtime generates correct time indices
            volume_demanded_target, usage_events = test_data_pairs[t_idx]
            with self.subTest(timestep=t_idx):
                self.storagetank.demand_hot_water(usage_events)
        
                # Verify the temperatures against expected results
                self.assertListEqual(
                    self.storagetank._StorageTank__temp_n,  
                    expected_temperatures_1[t_idx],
                    "incorrect temperatures returned"
                )
                #print(self.energysupply.results_by_end_user()["immersion"][t_idx])
                self.assertAlmostEqual(
                    self.energysupply.results_by_end_user()["immersion"][t_idx],
                    [5.913725648148166,
                     0.0,
                     0.0,
                     0.0,
                     3.858245898765432,
                     0.0,
                     0.0,
                     0.0][t_idx],
                    msg="incorrect energy supplied returned",
                    )

                self.storagetank2.demand_hot_water(usage_events)
        
                #print(self.storagetank2._StorageTank__temp_n)
                # Verify the temperatures against expected results
                self.assertListEqual(
                    self.storagetank2._StorageTank__temp_n,  
                    expected_temperatures_2[t_idx],
                    "incorrect temperatures returned in case where heater does not heat all layers"
                    )
                #print(self.energysupply.results_by_end_user()["immersion2"][t_idx])
                self.assertAlmostEqual(
                    self.energysupply.results_by_end_user()["immersion2"][t_idx],
                    [0.6720797510288063,
                     0.0,
                     0.0,
                     0.0,
                     3.033920793930041,
                     1.8039389176954712,
                     0.0,
                     0.0,
                    ][t_idx],
                    msg="incorrect energy supplied returned in case where heater does not heat all layers",
                    )

class Test_ImmersionHeater(unittest.TestCase):
    """ Unit tests for ImmersionHeater class """

    def setUp(self):
        """ Create ImmersionHeater object to be tested """
        self.simtime          = SimulationTime(0, 4, 1)
        energysupply          = EnergySupply("mains_gas", self.simtime)
        energysupplyconn      = energysupply.connection("shower")
        controlmin               = SetpointTimeControl([52, 52, None, 52], self.simtime, 0, 1)
        controlmax               = SetpointTimeControl([60, 60, 60, 60], self.simtime, 0, 1)
        self.immersionheater  = ImmersionHeater(50, energysupplyconn, self.simtime, controlmin, controlmax)

    def test_demand_energy(self):
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(
                    self.immersionheater.demand_energy([40.0, 100.0, 30.0, 20.0][t_idx]),
                    [40.0, 50.0, 0.0, 20.0][t_idx],
                    "incorrect energy supplied returned",
                    )
