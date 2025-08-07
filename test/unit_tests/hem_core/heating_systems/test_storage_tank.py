#!/usr/bin/env python3

"""
This module contains unit tests for the Storage Tank module
"""

# Standard library imports
import unittest
from unittest.mock import MagicMock, patch
from copy import deepcopy


from hem_core.heating_systems.heat_pump import HeatPump_HWOnly
from hem_core.input_output import enums

# Local imports
from hem_core.input_output.enums import SolarCollectorLoopLocation
from hem_core.simulation_time import SimulationTime
from hem_core.heating_systems.storage_tank import (
    StorageTank,
    ImmersionHeater,
    PVDiverter,
    SolarThermalSystem,
    SmartHotWaterTank,
)
from hem_core.water_heat_demand.cold_water_source import ColdWaterSource
from hem_core.energy_supply.energy_supply import EnergySupply
from hem_core.controls.time_control import SetpointTimeControl
from hem_core.external_conditions import ExternalConditions
from hem_core.pipework import Pipework
from hem_core.input_output.enums import WaterPipeworkLocation, PipeworkContents

from hem_core.input_output.enums import FuelType


def get_test_data_pairs_solthermal():
    return [
        ({}, None),
        (
            {41.0: [41.0, 48.0], "temp_hot_water": [55.0, 32.60190808710678]},
            [
                {
                    "start": 7,
                    "duration": 6,
                    "temperature": 41.0,
                    "type": "Shower",
                    "name": "mixer",
                    "warm_volume": 48.0,
                    "hot_volume": 30.5956261482843,
                }
            ],
        ),
        ({}, None),
        (
            {45.0: [45.0, 48.0], "temp_hot_water": [55.0, 37.953086226276454]},
            [
                {
                    "start": 9,
                    "duration": 6,
                    "temperature": 45.0,
                    "type": "Shower",
                    "name": "mixer",
                    "warm_volume": 48.0,
                    "hot_volume": 36.4281898110265,
                }
            ],
        ),
        ({}, None),
        (
            {41.0: [41.0, 52.0], "temp_hot_water": [55.0, 35.30764905040529]},
            [
                {
                    "start": 11,
                    "duration": 6.5,
                    "temperature": 41.0,
                    "type": "Shower",
                    "name": "mixer",
                    "warm_volume": 52.0,
                    "hot_volume": 34.4038433055010,
                }
            ],
        ),
        ({}, None),
        ({}, None),
        ({}, None),
        (
            {41.0: [41.0, 48.0], "temp_hot_water": [55.0, 32.60190808710678]},
            [
                {
                    "start": 7,
                    "duration": 6,
                    "temperature": 41.0,
                    "type": "Shower",
                    "name": "mixer",
                    "warm_volume": 48.0,
                    "hot_volume": 33.3416695316938,
                }
            ],
        ),
        ({}, None),
        ({45.0: [45.0, 48.0], "temp_hot_water": [55.0, 37.953086226276454]}, []),
        ({}, None),
        (
            {41.0: [41.0, 52.0], "temp_hot_water": [55.0, 35.30764905040529]},
            [
                {
                    "start": 11,
                    "duration": 6.5,
                    "temperature": 41.0,
                    "type": "Shower",
                    "name": "mixer",
                    "warm_volume": 52.0,
                    "hot_volume": 40.521971319747124,
                }
            ],
        ),
        ({}, None),
        ({}, None),
        ({}, None),
        (
            {41.0: [41.0, 48.0], "temp_hot_water": [55.0, 32.60190808710678]},
            [
                {
                    "start": 7,
                    "duration": 6,
                    "temperature": 41.0,
                    "type": "Shower",
                    "name": "mixer",
                    "warm_volume": 48.0,
                    "hot_volume": 30.59562614828424,
                }
            ],
        ),
        ({}, None),
        (
            {45.0: [45.0, 48.0], "temp_hot_water": [55.0, 37.953086226276454]},
            [
                {
                    "start": 9,
                    "duration": 6,
                    "temperature": 45.0,
                    "type": "Shower",
                    "name": "mixer",
                    "warm_volume": 48.0,
                    "hot_volume": 36.42818981102645,
                }
            ],
        ),
        ({}, None),
        (
            {41.0: [41.0, 52.0], "temp_hot_water": [55.0, 35.30764905040529]},
            [
                {
                    "start": 11,
                    "duration": 6.5,
                    "temperature": 41.0,
                    "type": "Shower",
                    "name": "mixer",
                    "warm_volume": 52.0,
                    "hot_volume": 34.40384330550096,
                }
            ],
        ),
        ({}, None),
        ({}, None),
    ]


def get_test_data_pairs_immersion():
    return [
        (
            {
                41.0: [41.0, 48.0],
                43.0: [43.0, 100],
                40.0: [40.0, 8.0],
                "temp_hot_water": [55.0, 110.59194954841298],
            },
            [
                {
                    "start": 6,
                    "duration": 6,
                    "temperature": 41.0,
                    "type": "Shower",
                    "name": "IES",
                    "warm_volume": 48.0,
                },
                {
                    "start": 6,
                    "duration": 6,
                    "temperature": 41.0,
                    "type": "Shower",
                    "name": "mixer",
                    "warm_volume": 48.0,
                    "hot_volume": 33.0666666666667,
                },
                {
                    "start": 6.0,
                    "duration": 20,
                    "temperature": 43.0,
                    "type": "Bath",
                    "name": "medium",
                    "warm_volume": 100,
                    "hot_volume": 73.3333333333333,
                },
                {
                    "start": 6,
                    "duration": 1,
                    "temperature": 40.0,
                    "type": "Other",
                    "name": "other",
                    "warm_volume": 8.0,
                    "hot_volume": 5.3333333333333,
                },
            ],
        ),
        (
            {41.0: [41.0, 48.0], "temp_hot_water": [55.0, 32.60190808710678]},
            [
                {
                    "start": 7,
                    "duration": 6,
                    "temperature": 41.0,
                    "type": "Shower",
                    "name": "mixer",
                    "warm_volume": 48.0,
                    "hot_volume": 33.0334075723831,
                }
            ],
        ),
        ({}, None),
        (
            {45.0: [45.0, 48.0], "temp_hot_water": [55.0, 37.953086226276454]},
            [
                {
                    "start": 9,
                    "duration": 6,
                    "temperature": 45.0,
                    "type": "Shower",
                    "name": "mixer",
                    "warm_volume": 48.0,
                    "hot_volume": 37.8988082756996,
                }
            ],
        ),
        ({}, None),
        (
            {41.0: [41.0, 52.0], "temp_hot_water": [55.0, 35.30764905040529]},
            [
                {
                    "start": 11,
                    "duration": 6.5,
                    "temperature": 41.0,
                    "type": "Shower",
                    "name": "mixer",
                    "warm_volume": 52.0,
                    "hot_volume": 35.4545454545455,
                }
            ],
        ),
        ({}, None),
        ({}, None),
    ]


def get_usage_event():
    return get_test_data_pairs_immersion()[0]


class DummyProject:
    def __init__(self, temp_internal_air):
        self.__temp_internal_air = temp_internal_air

    def temp_internal_air_prev_timestep(self):
        return self.__temp_internal_air


class Test_StorageTank(unittest.TestCase):
    """Unit tests for StorageTank class"""

    def setUp(self):
        """Create StorageTank object to be tested"""
        self.coldwatertemps = [10.0, 10.1, 10.2, 10.5, 10.6, 11.0, 11.5, 12.1]
        self.simtime = SimulationTime(0, 8, 1)
        self.coldfeed = ColdWaterSource(self.coldwatertemps, self.simtime, 0, 1)
        self.controlmin = SetpointTimeControl(
            [52.0, None, None, None, 52.0, 52.0, 52.0, 52.0], self.simtime, 0, 1
        )
        self.controlmax = SetpointTimeControl(
            [55.0, 55.0, 55.0, 55.0, 55.0, 55.0, 55.0, 55.0], self.simtime, 0, 1
        )
        self.controlmax2 = SetpointTimeControl(
            [60.0, 60.0, 60.0, 60.0, 60.0, 60.0, 60.0, 60.0], self.simtime, 0, 1
        )
        self.energysupply = EnergySupply(FuelType.ELECTRICITY, self.simtime)
        self.energysupplyconn = self.energysupply.connection("immersion")
        self.imheater = ImmersionHeater(
            50.0, self.energysupplyconn, self.simtime, self.controlmin, self.controlmax
        )
        self.heat_source_dict = {self.imheater: (0.1, 0.33)}
        self.windspeed = [3.7, 3.8, 3.9, 4.0, 4.1, 4.2, 4.3, 4.4]
        self.wind_direction = [0.0] * 8
        self.energy_supply_conn_name_auxiliary = "Boiler_auxiliary"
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
            {"number": 8, "start": -135, "end": -180},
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
            self.shading_segments,
        )
        self.storagetank = StorageTank(
            150.0,
            1.68,
            55.0,
            self.coldfeed,
            self.simtime,
            self.heat_source_dict,
            DummyProject(20),
            self.extcond,
            True,
        )

        # Also test case where heater does not heat all layers, to ensure this is handled correctly
        self.energysupplyconn2 = self.energysupply.connection("immersion2")
        self.imheater2 = ImmersionHeater(
            5.0, self.energysupplyconn2, self.simtime, self.controlmin, self.controlmax2
        )
        self.heat_source_dict2 = {self.imheater2: (0.6, 0.6)}
        self.storagetank2 = StorageTank(
            210.0,
            1.61,
            60.0,
            self.coldfeed,
            self.simtime,
            self.heat_source_dict2,
            DummyProject(20),
            self.extcond,
        )

        # Also test case where the cold feed is a pre-heated source
        energysupplyconn3 = self.energysupply.connection("immersion3")
        imheater3 = ImmersionHeater(
            5.0, energysupplyconn3, self.simtime, self.controlmin, self.controlmax
        )
        heat_source_dict3 = {imheater3: (0.6, 0.6)}
        preheatfeed = StorageTank(
            80, 1.61, 30, self.coldfeed, self.simtime, None, DummyProject(20), self.extcond
        )
        self.storagetank3 = StorageTank(
            210.0,
            1.61,
            52.0,
            preheatfeed,
            self.simtime,
            heat_source_dict3,
            DummyProject(20),
            self.extcond,
        )

        # Also test case where the heater is a SolarThermalSystem
        coldwatertemps = [
            17.0,
            17.1,
            17.2,
            17.3,
            17.4,
            17.5,
            17.6,
            17.7,
            17.0,
            17.1,
            17.2,
            17.3,
            17.4,
            17.5,
            17.6,
            17.7,
            17.0,
            17.1,
            17.2,
            17.3,
            17.4,
            17.5,
            17.6,
            17.7,
        ]
        self.simtime_solthermal = SimulationTime(5088, 5112, 1)
        coldfeed = ColdWaterSource(coldwatertemps, self.simtime_solthermal, 212, 1)
        self.controlmax_solthermal = SetpointTimeControl(
            [
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
            ],
            self.simtime_solthermal,
            212,
            1,
        )
        self.energysupply_solthermal = EnergySupply(FuelType.ELECTRICITY, self.simtime_solthermal)
        energy_supply_from_environment = EnergySupply(
            enums.FuelType.ENERGY_FROM_ENVIRONMENT, self.simtime_solthermal
        )

        self.energysupplyconnst_solthermal = self.energysupply_solthermal.connection("solthermal")
        self.energy_supply_from_environment_conn = energy_supply_from_environment.connection(
            "SolarThermalSystem"
        )
        proj_dict = {
            "ExternalConditions": {
                "air_temperatures": [
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                ],
                "wind_speeds": [
                    3.9,
                    3.8,
                    3.9,
                    4.1,
                    3.8,
                    4.2,
                    4.3,
                    4.1,
                    3.9,
                    3.8,
                    3.9,
                    4.1,
                    3.8,
                    4.2,
                    4.3,
                    4.1,
                    3.9,
                    3.8,
                    3.9,
                    4.1,
                    3.8,
                    4.2,
                    4.3,
                    4.1,
                ],
                "wind_directions": [
                    300,
                    250,
                    220,
                    180,
                    150,
                    120,
                    100,
                    80,
                    60,
                    40,
                    20,
                    10,
                    50,
                    100,
                    140,
                    190,
                    200,
                    320,
                    330,
                    340,
                    350,
                    355,
                    315,
                    5,
                ],
                "diffuse_horizontal_radiation": [
                    0,
                    0,
                    0,
                    0,
                    35,
                    73,
                    139,
                    244,
                    320,
                    361,
                    369,
                    348,
                    318,
                    249,
                    225,
                    198,
                    121,
                    68,
                    19,
                    0,
                    0,
                    0,
                    0,
                    0,
                ],
                "direct_beam_radiation": [
                    0,
                    0,
                    0,
                    0,
                    0,
                    0,
                    7,
                    53,
                    63,
                    164,
                    339,
                    242,
                    315,
                    577,
                    385,
                    285,
                    332,
                    126,
                    7,
                    0,
                    0,
                    0,
                    0,
                    0,
                ],
                "solar_reflectivity_of_ground": [
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                ],
                "latitude": 51.383,
                "longitude": -0.783,
                "timezone": 0,
                "start_day": 212,
                "end_day": 212,
                "time_series_step": 1,
                "january_first": 1,
                "daylight_savings": "not applicable",
                "leap_day_included": False,
                "direct_beam_conversion_needed": False,
                "shading_segments": [
                    {"number": 1, "start": 180, "end": 135},
                    {"number": 2, "start": 135, "end": 90},
                    {"number": 3, "start": 90, "end": 45},
                    {
                        "number": 4,
                        "start": 45,
                        "end": 0,
                        "shading": [{"type": "obstacle", "height": 10.5, "distance": 12}],
                    },
                    {"number": 5, "start": 0, "end": -45},
                    {"number": 6, "start": -45, "end": -90},
                    {"number": 7, "start": -90, "end": -135},
                    {"number": 8, "start": -135, "end": -180},
                ],
            }
        }
        self.__external_conditions_solthermal = ExternalConditions(
            self.simtime_solthermal,
            proj_dict["ExternalConditions"]["air_temperatures"],
            proj_dict["ExternalConditions"]["wind_speeds"],
            proj_dict["ExternalConditions"]["wind_directions"],
            proj_dict["ExternalConditions"]["diffuse_horizontal_radiation"],
            proj_dict["ExternalConditions"]["direct_beam_radiation"],
            proj_dict["ExternalConditions"]["solar_reflectivity_of_ground"],
            proj_dict["ExternalConditions"]["latitude"],
            proj_dict["ExternalConditions"]["longitude"],
            proj_dict["ExternalConditions"]["timezone"],
            proj_dict["ExternalConditions"]["start_day"],
            proj_dict["ExternalConditions"]["end_day"],
            proj_dict["ExternalConditions"]["time_series_step"],
            proj_dict["ExternalConditions"]["january_first"],
            proj_dict["ExternalConditions"]["daylight_savings"],
            proj_dict["ExternalConditions"]["leap_day_included"],
            proj_dict["ExternalConditions"]["direct_beam_conversion_needed"],
            proj_dict["ExternalConditions"]["shading_segments"],
        )
        self.solthermal = SolarThermalSystem(
            SolarCollectorLoopLocation.OUT,
            3,
            1,
            0.8,
            0.9,
            3.5,
            0,
            1,
            100,
            10,
            self.energysupplyconnst_solthermal,
            30,
            0,
            0.5,
            self.__external_conditions_solthermal,
            self.simtime_solthermal,
            DummyProject(20),
            self.controlmax_solthermal,
            energy_supply_from_environment_conn=self.energy_supply_from_environment_conn,
        )
        heat_source_dict = {self.solthermal: (0.1, 0.33)}

        self.storagetank_solthermal = StorageTank(
            150.0,
            1.68,
            55.0,
            coldfeed,
            self.simtime_solthermal,
            heat_source_dict,
            DummyProject(20),
            self.__external_conditions_solthermal,
        )

        self.heat_dict = {
            "M": {
                "cop_dhw": 2.7,
                "hw_tapping_prof_daily_total": 5.845,
                "energy_input_measured": 2.15,
                "power_standby": 0.02,
                "hw_vessel_loss_daily": 1.18,
            },
            "L": {
                "cop_dhw": 2.5,
                "hw_tapping_prof_daily_total": 11.655,
                "energy_input_measured": 4.6,
                "power_standby": 0.03,
                "hw_vessel_loss_daily": 1.6,
            },
        }
        self.energysupplyconnection_heat_pump = self.energysupply.connection("end_user_name")

        self.power_max = 3.0
        self.vol_daily_average = 150.0
        self.tank_volume = 200.0
        self.daily_losses = 1.5
        self.heat_exchanger_surface_area = 1.2
        self.in_use_factor_mismatch = 0.6
        self.tank_volume_declared = 180.0
        self.heat_exchanger_surface_area_declared = 1.0
        self.daily_losses_declared = 1.2

        self.heat_pump = HeatPump_HWOnly(
            self.power_max,
            self.heat_dict,
            self.vol_daily_average,
            self.tank_volume,
            self.daily_losses,
            self.heat_exchanger_surface_area,
            self.in_use_factor_mismatch,
            self.tank_volume_declared,
            self.heat_exchanger_surface_area_declared,
            self.daily_losses_declared,
            self.energysupplyconnection_heat_pump,
            self.simtime,
            controlmin=self.controlmin,
            controlmax=self.controlmax,
        )
        self.heat_source_dict_heat_pump = {self.heat_pump: (0.1, 0.33)}

        self.storagetank_heat_pump = StorageTank(
            150.0,
            self.daily_losses,
            55.0,
            self.coldfeed,
            self.simtime,
            self.heat_source_dict_heat_pump,
            DummyProject(20),
            self.extcond,
        )

        self.heat_source_dict_heat_pump = {self.heat_pump: (0.1, 0.33)}

    def test_demand_hot_water(self):
        # Expected results for the unit test
        test_data_pairs = get_test_data_pairs_immersion()
        expected_temperatures_1 = [
            [55.0, 55.0, 55.0, 55.0],
            [15.448000000000006, 54.595555555555556, 54.595555555555556, 54.595555555555556],
            [15.448000000000006, 54.19530534979424, 54.19530534979424, 54.19530534979424],
            [10.5, 15.39537857738237, 53.39140601130916, 53.79920588690748],
            [55.0, 55.0, 55.0, 55.0],
            [13.400000000000002, 54.595555555555556, 54.595555555555556, 54.595555555555556],
            [13.400000000000002, 54.19530534979424, 54.19530534979424, 54.19530534979424],
            [13.400000000000002, 53.79920588690749, 53.79920588690749, 53.79920588690749],
        ]

        expected_temperatures_2 = [
            [10.0, 24.55607367670878, 60.0, 60.0],
            [10.056616089321501, 16.312757933665832, 39.76314001211786, 59.687654320987654],
            [10.056616089321501, 16.31053773845771, 39.59445105524171, 59.37752591068435],
            [10.342751590114434, 12.274601927758184, 24.50747434931655, 46.393323819752034],
            [10.342751590114434, 12.274601927758184, 60.0, 60.0],
            [10.741316223514428, 11.103100848370719, 60.0, 60.0],
            [10.741316223514428, 11.103100848370719, 59.687654320987654, 59.687654320987654],
            [10.741316223514428, 11.103100848370719, 59.37752591068435, 59.37752591068435],
        ]

        # Loop through the timesteps and the associated data pairs using `subTest`
        for t_idx, _, _ in self.simtime:  # Assuming simtime generates correct time indices
            volume_demanded_target, usage_events = test_data_pairs[t_idx]

            # Convert usage events based on HW temp of 55 to equivalent 60:
            usage_events2 = deepcopy(usage_events)
            temp_hot = 60.0 if t_idx == 0 else expected_temperatures_2[t_idx - 1][-1]
            if usage_events2 is not None:
                for event in usage_events2:
                    if "hot_volume" in event:
                        event["hot_volume"] = (
                            event["warm_volume"]
                            * (event["temperature"] - self.coldwatertemps[t_idx])
                            / (temp_hot - self.coldwatertemps[t_idx])
                        )

            with self.subTest(timestep=t_idx):
                self.storagetank.demand_hot_water(usage_events)

                # Verify the temperatures against expected results
                for i in range(len(self.storagetank._temp_n)):
                    self.assertAlmostEqual(
                        self.storagetank._temp_n[i],
                        expected_temperatures_1[t_idx][i],
                        msg="incorrect temperatures returned",
                    )

                self.assertAlmostEqual(
                    self.energysupply.results_by_end_user()["immersion"][t_idx],
                    [5.9141614815, 0.0, 0.0, 0.0, 3.8585103966, 0.0, 0.0, 0.0][t_idx],
                    msg="incorrect energy supplied returned",
                )

                self.storagetank2.demand_hot_water(usage_events2)

                # Verify the temperatures against expected results
                for i in range(len(self.storagetank._temp_n)):
                    self.assertAlmostEqual(
                        self.storagetank2._temp_n[i],
                        expected_temperatures_2[t_idx][i],
                        msg="incorrect temperatures returned in case where heater does not heat all layers",
                    )

                self.assertAlmostEqual(
                    self.energysupply.results_by_end_user()["immersion2"][t_idx],
                    [
                        0.6719988461,
                        0.0,
                        0.0,
                        0.0,
                        3.0339862161,
                        1.8040212455,
                        0.0,
                        0.0,
                    ][t_idx],
                    msg="incorrect energy supplied returned in case where heater does not heat all layers",
                )
                self.assertTrue(
                    self.storagetank.output_results(), "List have to contain some entries"
                )

    def test_demand_hot_water_solthermal(self):
        test_data_pairs = get_test_data_pairs_solthermal()
        for t_idx, _, _ in self.simtime_solthermal:
            volume_demanded_target, usage_events = test_data_pairs[t_idx]
            with self.subTest(timestep=t_idx):
                self.storagetank_solthermal.demand_hot_water(usage_events)
                self.assertAlmostEqual(
                    self.storagetank_solthermal.test_energy_demand(),
                    [
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        0.39440131536356493,
                        0.8431945125549533,
                        1.3874298880308749,
                        1.092014226211686,
                        1.1503560996860809,
                        1.484510483919223,
                        0.9003607869563452,
                        0.4981024012117776,
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                    ][t_idx],
                    msg="incorrect energy demand from tank",
                )

    def test_temp_surrounding_primary_pipework(self):
        # External Pipe
        self.pipework = Pipework(
            WaterPipeworkLocation.EXTERNAL,
            0.025,
            0.027,
            1.0,
            0.035,
            0.038,
            False,
            PipeworkContents.WATER,
        )
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(
                    self.storagetank.temp_surrounding_primary_pipework(self.pipework),
                    [0.0, 2.5, 5.0, 7.5, 10.0, 12.5, 15.0, 20.0][t_idx],
                )

        # Internal Pipe
        self.pipework = Pipework(
            WaterPipeworkLocation.INTERNAL,
            0.025,
            0.027,
            1.0,
            0.035,
            0.038,
            False,
            PipeworkContents.WATER,
        )
        self.simtime.reset()
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(
                    self.storagetank.temp_surrounding_primary_pipework(self.pipework),
                    [20.0, 20.0, 20.0, 20.0, 20.0, 20.0, 20.0, 20.0][t_idx],
                )

        # Invalid pipe location
        with self.assertRaises(ValueError):
            self.pipework = Pipework(
                "Invalid location", 0.025, 0.027, 1.0, 0.035, 0.038, False, PipeworkContents.WATER
            )
            self.storagetank.temp_surrounding_primary_pipework(self.pipework)

    def test_get_cold_water_source(self):
        self.assertTrue(isinstance(self.storagetank.get_cold_water_source(), ColdWaterSource))

    def test_get_temp_hot_water(self):
        self.assertEqual(
            self.storagetank.get_temp_hot_water(100.0), [(55.0, 37.5), (55.0, 37.5), (55.0, 25.0)]
        )

    def test_stand_by_losses_coefficient(self):
        self.assertAlmostEqual(self.storagetank.stand_by_losses_coefficient(), 1.5555555555555556)

    def test_potential_energy_input(self):
        # Immersionheater as heat_source
        temp_s3_n = [55.0, 55.0, 55.0, 55.0, 55.0, 55.0, 55.0, 55.0]
        self.assertEqual(
            self.storagetank.potential_energy_input(temp_s3_n, self.imheater, 0, 7), [0.0, 0, 0, 0]
        )

        # SolarThermal as Heat source
        temp_s3_n = [
            25.0,
            15.0,
            35.0,
            45.0,
            55.0,
            50.0,
            30.0,
            20.0,
            25.0,
            15.0,
            35.0,
            45.0,
            55.0,
            50.0,
            30.0,
            20.0,
            25.0,
            15.0,
            35.0,
            45.0,
            55.0,
            50.0,
            30.0,
            20.0,
            25.0,
            15.0,
            35.0,
            45.0,
            55.0,
            50.0,
            30.0,
            20.0,
        ]

        for t_idx, _, _ in self.simtime:
            with self.subTest(timestep=t_idx):
                actual_result = self.storagetank_solthermal.potential_energy_input(
                    temp_s3_n, self.solthermal, 0, 7
                )

                expected_result = [
                    [0, 0, 0, 0],
                    [0, 0, 0, 0],
                    [0, 0, 0, 0],
                    [0, 0, 0, 0],
                    [0, 0, 0, 0],
                    [0, 0, 0, 0],
                    [0, 0, 0, 0],
                    [0, 0, 0, 0],
                    [0.47214338269526945, 0, 0, 0],
                    [0.794165996101526, 0, 0, 0],
                    [1.2488375719961642, 0, 0, 0],
                    [1.0218936489635675, 0, 0, 0],
                    [1.1483985152150102, 0, 0, 0],
                    [1.5175839864027383, 0, 0, 0],
                    [0.9602170463493307, 0, 0, 0],
                    [0.5981490998786696, 0, 0, 0],
                    [0.3454397002046902, 0, 0, 0],
                    [0, 0, 0, 0],
                    [0, 0, 0, 0],
                    [0, 0, 0, 0],
                    [0, 0, 0, 0],
                    [0, 0, 0, 0],
                    [0, 0, 0, 0],
                    [0, 0, 0, 0],
                ][t_idx]

                # Compare each element using assertAlmostEqual
                for expected_value, actual_value in zip(
                    expected_result, actual_result, strict=False
                ):
                    self.assertAlmostEqual(expected_value, actual_value, places=13)

        # With heat pump as a heat source
        self.setUp()
        temp_s3_n = [55.0, 55.0, 55.0, 55.0, 55.0, 55.0, 55.0, 30.0]
        self.assertEqual(
            self.storagetank_heat_pump.potential_energy_input(temp_s3_n, self.heat_pump, 0, 7),
            [3.0, 0, 0, 0],
        )

    def test_storage_tank_potential_effect(self):
        energy_proposed = 0
        temp_s3_n = [25.0, 15.0, 35.0, 45.0, 55.0, 50.0, 30.0, 20.0]
        self.assertEqual(
            self.storagetank.storage_tank_potential_effect(energy_proposed, temp_s3_n), (20.0, 45.0)
        )

    def test_energy_input(self):
        temp_s3_n = [25.0, 15.0, 35.0, 45.0, 55.0, 50.0, 30.0, 20.0]
        Q_x_in_n = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7]
        self.assertEqual(
            self.storagetank.calc_temps_with_energy_input(temp_s3_n, Q_x_in_n),
            (5.83, [25.0, 17.294455066921607, 39.588910133843214, 51.883365200764814]),
        )

    def test_rearrange_temperatures(self):
        temp_s6_n = [2.5, 3.7, 10.36, 17.43, 32.95, 35.91, 35.91, 42.2]
        self.assertEqual(
            self.storagetank.rearrange_temperatures(temp_s6_n),
            (
                [0.10895833333333334, 0.16125833333333334, 0.45152333333333333, 0.7596575],
                [2.5, 3.7, 10.36, 17.43, 32.95, 35.91, 35.91, 42.2],
            ),
        )

    def test_thermal_losses(self):
        temp_s7_n = [12.0, 18.0, 25.0, 32.0, 37.0, 45.0, 49.0, 58.0]
        Q_x_in_n = [0, 1, 2.0, 3, 4, 5, 6, 7, 8]
        Q_h_sto_s7 = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8]
        heater_layer = 2
        Q_ls_n_prev_heat_source = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
        setpntmax = 55.0
        self.assertEqual(
            self.storagetank.calc_temps_after_thermal_losses(
                temp_s7_n, Q_x_in_n, Q_h_sto_s7, heater_layer, Q_ls_n_prev_heat_source, setpntmax
            ),
            (
                36.0,
                0.012203333333333333,
                [12.0, 17.97925925925926, 24.906666666666666, 31.834074074074074],
                [0.0, 0.0009039506172839507, 0.004067777777777778, 0.007231604938271605],
            ),
        )

    def test_run_heat_sources(self):
        temp_s3_n = [5.0, 10.0, 15.0, 20.0, 25.0, 30.0, 35.0, 40.0]
        heat_source = self.imheater
        heater_layer = 2
        thermostat_layer = 7
        Q_ls_prev_heat_source = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
        self.assertEqual(
            self.storagetank.run_heat_sources(
                temp_s3_n, heat_source, heater_layer, thermostat_layer, Q_ls_prev_heat_source
            ),
            (
                [5.0, 10.0, 55.0, 55.0],
                [0, 0, 50.0, 0],
                52.17916666666666,
                [5.0, 10.0, 1162.227533460803, 20.0],
                [5.0, 10.0, 591.1137667304015, 591.1137667304015],
                3.3040040740740793,
                0.03525407407407408,
                [0.0, 0.0, 0.01762703703703704, 0.01762703703703704],
            ),
        )

    def test_calculate_temperatures(self):
        temp_s3_n = [10, 15, 20, 25, 25, 30, 35, 50]
        heat_source = self.imheater
        Q_x_in_n = [0, 1, 2.0, 3, 4, 5, 6, 7, 8]
        heater_layer = 2
        Q_ls_n_prev_heat_source = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]

        self.assertEqual(
            self.storagetank.calc_final_temps(
                temp_s3_n, heat_source, Q_x_in_n, heater_layer, Q_ls_n_prev_heat_source
            ),
            (
                [10.0, 37.71697755116492, 55.0, 55.0],
                [0, 1, 2.0, 3, 4, 5, 6, 7, 8],
                9.050833333333333,
                [10.0, 37.944550669216056, 65.88910133843211, 93.83365200764818],
                [10.0, 37.944550669216056, 65.88910133843211, 93.83365200764818],
                33.86817074074074,
                0.04517246913580247,
                [0.0, 0.009918395061728393, 0.01762703703703704, 0.01762703703703704],
            ),
        )

        # Check edge cases for controlmax and controlmin
        with (
            patch.object(heat_source, "_ImmersionHeater__controlmax") as mock_controlmax,
            patch.object(heat_source, "_ImmersionHeater__controlmin") as mock_controlmin,
        ):
            mock_controlmax.setpnt.return_value = None
            mock_controlmin.setpnt.return_value = 50
            with self.assertRaises(ValueError):
                self.storagetank.calc_final_temps(
                    temp_s3_n, heat_source, Q_x_in_n, heater_layer, Q_ls_n_prev_heat_source
                )
            mock_controlmax.setpnt.return_value = 30
            mock_controlmin.setpnt.return_value = 50
            with self.assertRaises(ValueError):
                self.storagetank.calc_final_temps(
                    temp_s3_n, heat_source, Q_x_in_n, heater_layer, Q_ls_n_prev_heat_source
                )
            mock_controlmax.setpnt.return_value = None
            mock_controlmin.setpnt.return_value = None
            self.assertEqual(
                self.storagetank.calc_final_temps(
                    temp_s3_n, heat_source, Q_x_in_n, heater_layer, Q_ls_n_prev_heat_source
                ),
                (
                    [10.0, 37.71697755116492, 65.37173288010763, 93.02648820905036],
                    [0, 1, 2.0, 3, 4, 5, 6, 7, 8],
                    9.050833333333333,
                    [10.0, 37.944550669216056, 65.88910133843211, 93.83365200764818],
                    [10.0, 37.944550669216056, 65.88910133843211, 93.83365200764818],
                    36.0,
                    0.06764592592592593,
                    [0.0, 0.009918395061728393, 0.02254864197530864, 0.03517888888888889],
                ),
            )

    def test_extract_hot_water(self):
        self.storagetank._StorageTank__temp_average_drawoff_volweighted = 0.0
        self.storagetank._StorageTank__total_volume_drawoff = 0.0

        event = {
            "start": 0,
            "duration": 1,
            "temperature": 41.0,
            "type": "Other",
            "name": "other",
            "warm_volume": 8.0,
            "hot_volume": 5.511111111111113,
        }

        # TODO improve withdrawl logic
        # Current behaviour: Volume is drawn off second layer rather
        # than top layer despite available volume in the top layer. This occurs
        # because pipework withdrawl happens in the next iteration following the event draw off.
        # Future improvement: Update logic to priortise withdrawing from the
        # current layer if sufficient volume is available.
        self.assertEqual(
            self.storagetank.extract_hot_water(event),
            (5.51111111111112, 0.2882311111111112, [37.5, 37.5, 37.5, 31.988888888888887]),
        )

    def test_extract_hot_water_skips_empty_layer(self):
        self.storagetank._StorageTank__temp_average_drawoff_volweighted = 0.0
        self.storagetank._StorageTank__total_volume_drawoff = 0.0

        # Test with a layer that has no volume
        event = {
            "start": 0,
            "duration": 1,
            "temperature": 41.0,
            "type": "Other",
            "name": "other",
            "warm_volume": 8.0,
            "hot_volume": 5.511111111111113,
        }
        self.storagetank._Vol_n = [37.5, 37.5, 37.5, 0.0]
        self.assertEqual(
            self.storagetank.extract_hot_water(event),
            (43.01111111111112, 0.2882311111111112, [37.5, 37.5, 31.988888888888887, 0.0]),
        )

    def test_calc_temps_ater_extraction(self):
        remaining_vol = [0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4]
        self.assertEqual(
            self.storagetank.calc_temps_after_extraction(remaining_vol),
            ([10.0, 10.0, 10.0, 16.0], False),
        )

        remaining_vol = [40, 40, 40, 40]
        self.assertEqual(
            self.storagetank.calc_temps_after_extraction(remaining_vol),
            ([55.0, 55.0, 55.0, 55.0], False),
        )

    def test_additional_energy_input(self):
        heat_source = self.imheater
        energy_input = 5.0
        setpnt_diverter = SetpointTimeControl([60, 60, 60, 60], self.simtime, 0, 1)

        self.storagetank._StorageTank__Q_ls_n_prev_heat_source = [0.0, 0.1, 0.2, 0.3]
        self.assertEqual(
            self.storagetank.additional_energy_input(heat_source, energy_input, setpnt_diverter),
            0.8915535802469137,
        )

        # Test with no energy input
        heat_source = self.imheater2
        energy_input = 0.0
        self.storagetank._StorageTank__Q_ls_n_prev_heat_source = [0.0, 0.1, 0.2, 0.3]
        self.assertEqual(
            self.storagetank.additional_energy_input(heat_source, energy_input, setpnt_diverter),
            0.0,
        )

    def test_internal_gains(self):
        self.storagetank._StorageTank__Q_sto_h_ls_rbl = 0.05
        self.assertEqual(self.storagetank.internal_gains(), 50.0)

    def test_primary_pipework_losses(self):
        input_energy_adj = 0.0
        setpnt_max = 55.0
        nb_vol = 4
        primary_pipework_lst = [
            {
                "location": "internal",
                "internal_diameter_mm": 24,
                "external_diameter_mm": 27,
                "length": 2.0,
                "insulation_thermal_conductivity": 0.035,
                "insulation_thickness_mm": 40,
                "surface_reflectivity": False,
                "pipe_contents": "water",
                "internal_diameter": 0.024,
                "external_diameter": 0.027,
                "insulation_thickness": 0.04,
            },
            {
                "location": "external",
                "internal_diameter_mm": 25,
                "external_diameter_mm": 27,
                "length": 0.0,
                "insulation_thermal_conductivity": 0.035,
                "insulation_thickness_mm": 38,
                "surface_reflectivity": False,
                "pipe_contents": "water",
                "internal_diameter": 0.025,
                "external_diameter": 0.027,
                "insulation_thickness": 0.038,
            },
        ]

        self.storagetank_with_pipework = StorageTank(
            150.0,
            1.68,
            55.0,
            self.coldfeed,
            self.simtime,
            self.heat_source_dict,
            DummyProject(20),
            self.extcond,
            False,
            nb_vol,
            primary_pipework_lst,
        )
        for t_idx, _, _ in self.simtime:
            with self.subTest(timestep=t_idx):
                self.assertEqual(
                    self.storagetank_with_pipework._StorageTank__primary_pipework_losses(
                        input_energy_adj, setpnt_max
                    ),
                    [
                        (0.0, 0.0),
                        (0.0, 0.0),
                        (0.0, 0.0),
                        (0.0, 0.0),
                        (0.0, 0.0),
                        (0.0, 0.0),
                        (0.0, 0.0),
                        (0.0, 0.0),
                    ][t_idx],
                )

        # With value for input_energy_adj
        input_energy_adj = 3.0

        self.simtime.reset()
        for t_idx, _, _ in self.simtime:
            with self.subTest(timestep=t_idx):
                self.assertEqual(
                    self.storagetank_with_pipework._StorageTank__primary_pipework_losses(
                        input_energy_adj, setpnt_max
                    ),
                    (0.04746228058715814, 10.657894331822993),
                )

    def test_primary_pipework_losses_end_of_heating(self):
        """Test the end of heating event scenario in __primary_pipework_losses method"""
        # Set up storage tank with pipework
        setpnt_max = 55.0
        nb_vol = 4
        primary_pipework_lst = [
            {
                "location": "internal",
                "internal_diameter_mm": 24,
                "external_diameter_mm": 27,
                "length": 2.0,
                "insulation_thermal_conductivity": 0.035,
                "insulation_thickness_mm": 40,
                "surface_reflectivity": False,
                "pipe_contents": "water",
                "internal_diameter": 0.024,
                "external_diameter": 0.027,
                "insulation_thickness": 0.04,
            },
            {
                "location": "external",
                "internal_diameter_mm": 25,
                "external_diameter_mm": 27,
                "length": 0.0,
                "insulation_thermal_conductivity": 0.035,
                "insulation_thickness_mm": 38,
                "surface_reflectivity": False,
                "pipe_contents": "water",
                "internal_diameter": 0.025,
                "external_diameter": 0.027,
                "insulation_thickness": 0.038,
            },
        ]

        storage_tank = StorageTank(
            150.0,
            1.68,
            55.0,
            self.coldfeed,
            self.simtime,
            self.heat_source_dict,
            DummyProject(20),
            self.extcond,
            False,
            nb_vol,
            primary_pipework_lst,
        )

        storage_tank._StorageTank__input_energy_adj_prev_timestep = 3.0

        input_energy_adj = 0.0
        original_cool_down_loss = Pipework.calculate_cool_down_loss

        try:
            cool_down_loss_result = 0.05  # kWh

            def mock_cool_down_loss(self, inside_temp, outside_temp):
                # Only return the mocked value for internal pipework
                if self.location == WaterPipeworkLocation.INTERNAL:
                    return cool_down_loss_result
                return 0.0  # pragma: no cover

            Pipework.calculate_cool_down_loss = mock_cool_down_loss

            losses, gains = storage_tank._StorageTank__primary_pipework_losses(
                input_energy_adj, setpnt_max
            )

            expected_gains = (
                cool_down_loss_result * 1000 / storage_tank._simulation_time.timestep()
            )  # W
            self.assertEqual(gains, expected_gains)

            # No losses should be recorded for the end of heating event
            self.assertEqual(losses, 0.0)

        finally:
            # Restore the original method
            Pipework.calculate_cool_down_loss = original_cool_down_loss

    def test_toreport(self):
        usage_event = get_usage_event()
        self.storagetank.demand_hot_water(usage_event[1])
        self.assertEqual(self.storagetank.toreport(), (0, 0.07050814814814815))

    def test_energy_demand(self):
        usage_event = get_usage_event()
        self.storagetank.demand_hot_water(usage_event[1])
        self.assertAlmostEqual(self.storagetank.test_energy_demand(), 5.9141614814815)

    def test_temperature_and_draw_off_hot_water(self):
        """Test the temperature method of the StorageTank class."""
        coldwatertemps = [60.0, 10.1, 10.2, 10.5, 10.6, 11.0, 11.5, 12.1]
        self.storagetank._cold_feed = ColdWaterSource(coldwatertemps, self.simtime, 0, 1)
        self.assertEqual(self.storagetank.draw_off_hot_water(240), (56.875, 240.0))

        # Setup to reset cold feed
        self.setUp()

        self.assertEqual(self.storagetank.draw_off_hot_water(0), (None, 0.0))
        self.assertEqual(self.storagetank.draw_off_water(0), [(55.0, 0.0)])
        self.assertEqual(self.storagetank.draw_off_water(22.3), [(55.0, 22.3)])
        self.assertEqual(
            self.storagetank.draw_off_water(165),
            [(55.0, 37.5), (55.0, 37.5), (55.0, 37.5), (28.24, 37.5)],
        )

    def test_heat_source_output(self):
        self.assertEqual(self.storagetank.heat_source_output(self.imheater, 43.2), 43.2)
        self.assertEqual(self.storagetank.heat_source_output(self.solthermal, 43.2), 0)
        self.assertEqual(self.storagetank.heat_source_output(self.heat_pump, 43.2), 3)


class Test_ImmersionHeater(unittest.TestCase):
    """Unit tests for ImmersionHeater class"""

    def setUp(self):
        """Create ImmersionHeater object to be tested"""
        self.simtime = SimulationTime(0, 4, 1)
        self.energysupply = EnergySupply(FuelType.MAINS_GAS, self.simtime)
        energysupplyconn = self.energysupply.connection("shower")
        controlmin = SetpointTimeControl([52, 52, None, 52], self.simtime, 0, 1)
        controlmax = SetpointTimeControl([60, 60, 60, 60], self.simtime, 0, 1)
        self.immersionheater = ImmersionHeater(
            50, energysupplyconn, self.simtime, controlmin, controlmax
        )

    def test_demand_energy(self):
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(
                    self.immersionheater.demand_energy([40.0, 100.0, 30.0, 20.0][t_idx]),
                    [40.0, 50.0, 0.0, 20.0][t_idx],
                    "incorrect energy supplied returned",
                )

        with self.assertRaises(ValueError):
            self.immersionheater.demand_energy(-1)

    def test_energy_output_max(self):
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(
                    self.immersionheater.energy_output_max(ignore_standard_ctrl=True),
                    [50.0, 50.0, 50.0, 50.0][t_idx],
                )

        self.simtime.reset()
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(
                    self.immersionheater.energy_output_max(ignore_standard_ctrl=False),
                    [50.0, 50.0, 0.0, 50.0][t_idx],
                )


class TestPVDiverter(unittest.TestCase):
    """Unit tests for TestPVDiverter class"""

    def setUp(self):
        """Create PVDiverter object to be tested"""
        self.simtime = SimulationTime(0, 4, 1)
        self.coldwatertemps = [10.6, 11.0, 11.5, 12.1]
        self.coldfeed = ColdWaterSource(self.coldwatertemps, self.simtime, 0, 1)
        self.energysupply = EnergySupply(FuelType.MAINS_GAS, self.simtime)
        energysupplyconn = self.energysupply.connection("shower")
        controlmin = SetpointTimeControl([52, 52, None, 52], self.simtime, 0, 1)
        controlmax = SetpointTimeControl([60, 60, 60, 60], self.simtime, 0, 1)
        setpnt_diverter_control = SetpointTimeControl([60, 60, 60, 60], self.simtime, 0, 1)
        self.immersionheater = ImmersionHeater(
            50, energysupplyconn, self.simtime, controlmin, controlmax
        )
        self.heat_source_dict = {self.immersionheater: (0.1, 0.33)}
        self.windspeed = [3.7, 3.8, 3.9, 4.0, 4.1, 4.2, 4.3, 4.4]
        self.wind_direction = [0.0] * 8
        self.energy_supply_conn_name_auxiliary = "Boiler_auxiliary"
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
            {"number": 8, "start": -135, "end": -180},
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
            self.shading_segments,
        )
        self.storagetank = StorageTank(
            150.0,
            1.68,
            55.0,
            self.coldfeed,
            self.simtime,
            self.heat_source_dict,
            DummyProject(20),
            self.extcond,
        )
        self.pvdiverter = PVDiverter(
            self.storagetank, self.immersionheater, setpnt_diverter_control
        )

    def test_capacity_used(self):
        capacity_used = 2.3
        self.pvdiverter.increment_capacity_used(capacity_used)
        self.assertEqual(self.pvdiverter.capacity_used, capacity_used)

    def test_timestep_end(self):
        self.pvdiverter.increment_capacity_used(2.3)
        self.pvdiverter.timestep_end()
        self.assertEqual(self.pvdiverter.capacity_used, 0)

    def test_divert_surplus(self):
        # _StorageTank__Q_ls_n_prev_heat_source is needed for the functions to
        # run the test but have no bearing in the results
        self.storagetank._StorageTank__Q_ls_n_prev_heat_source = [0.0, 0.1, 0.2, 0.3]

        self.assertAlmostEqual(
            self.pvdiverter.divert_surplus(supply_surplus=-1.0), 0.891553580246915
        )
        self.assertAlmostEqual(self.pvdiverter.divert_surplus(supply_surplus=0.0), 0.0)
        self.assertAlmostEqual(self.pvdiverter.divert_surplus(supply_surplus=1.0), 0.0)


class TestSolarThermalSystem(unittest.TestCase):
    """Unit tests for SolarThermalSystem class"""

    def setUp(self):
        """Create SolarThermalSystem object to be tested"""
        coldwatertemps = [
            17.0,
            17.1,
            17.2,
            17.3,
            17.4,
            17.5,
            17.6,
            17.7,
            17.0,
            17.1,
            17.2,
            17.3,
            17.4,
            17.5,
            17.6,
            17.7,
            17.0,
            17.1,
            17.2,
            17.3,
            17.4,
            17.5,
            17.6,
            17.7,
        ]
        self.simtime = SimulationTime(5088, 5112, 1)
        coldfeed = ColdWaterSource(coldwatertemps, self.simtime, 212, 1)
        self.controlmax = SetpointTimeControl(
            [
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
                55.0,
            ],
            self.simtime,
            212,
            1,
        )
        self.energysupply = EnergySupply(FuelType.ELECTRICITY, self.simtime)
        self.energysupplyconnst = self.energysupply.connection("solarthermal")

        # Adding solarthermal to the test
        proj_dict = {
            "ExternalConditions": {
                "air_temperatures": [
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                    19.0,
                ],
                "wind_speeds": [
                    3.9,
                    3.8,
                    3.9,
                    4.1,
                    3.8,
                    4.2,
                    4.3,
                    4.1,
                    3.9,
                    3.8,
                    3.9,
                    4.1,
                    3.8,
                    4.2,
                    4.3,
                    4.1,
                    3.9,
                    3.8,
                    3.9,
                    4.1,
                    3.8,
                    4.2,
                    4.3,
                    4.1,
                ],
                "wind_directions": [
                    300,
                    250,
                    220,
                    180,
                    150,
                    120,
                    100,
                    80,
                    60,
                    40,
                    20,
                    10,
                    50,
                    100,
                    140,
                    190,
                    200,
                    320,
                    330,
                    340,
                    350,
                    355,
                    315,
                    5,
                ],
                "diffuse_horizontal_radiation": [
                    0,
                    0,
                    0,
                    0,
                    35,
                    73,
                    139,
                    244,
                    320,
                    361,
                    369,
                    348,
                    318,
                    249,
                    225,
                    198,
                    121,
                    68,
                    19,
                    0,
                    0,
                    0,
                    0,
                    0,
                ],
                "direct_beam_radiation": [
                    0,
                    0,
                    0,
                    0,
                    0,
                    0,
                    7,
                    53,
                    63,
                    164,
                    339,
                    242,
                    315,
                    577,
                    385,
                    285,
                    332,
                    126,
                    7,
                    0,
                    0,
                    0,
                    0,
                    0,
                ],
                "solar_reflectivity_of_ground": [
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                    0.2,
                ],
                "latitude": 51.383,
                "longitude": -0.783,
                "timezone": 0,
                "start_day": 212,
                "end_day": 212,
                "time_series_step": 1,
                "january_first": 1,
                "daylight_savings": "not applicable",
                "leap_day_included": False,
                "direct_beam_conversion_needed": False,
                "shading_segments": [
                    {"number": 1, "start": 180, "end": 135},
                    {"number": 2, "start": 135, "end": 90},
                    {"number": 3, "start": 90, "end": 45},
                    {
                        "number": 4,
                        "start": 45,
                        "end": 0,
                        "shading": [{"type": "obstacle", "height": 10.5, "distance": 12}],
                    },
                    {"number": 5, "start": 0, "end": -45},
                    {"number": 6, "start": -45, "end": -90},
                    {"number": 7, "start": -90, "end": -135},
                    {"number": 8, "start": -135, "end": -180},
                ],
            }
        }
        self.__external_conditions = ExternalConditions(
            self.simtime,
            proj_dict["ExternalConditions"]["air_temperatures"],
            proj_dict["ExternalConditions"]["wind_speeds"],
            proj_dict["ExternalConditions"]["wind_directions"],
            proj_dict["ExternalConditions"]["diffuse_horizontal_radiation"],
            proj_dict["ExternalConditions"]["direct_beam_radiation"],
            proj_dict["ExternalConditions"]["solar_reflectivity_of_ground"],
            proj_dict["ExternalConditions"]["latitude"],
            proj_dict["ExternalConditions"]["longitude"],
            proj_dict["ExternalConditions"]["timezone"],
            proj_dict["ExternalConditions"]["start_day"],
            proj_dict["ExternalConditions"]["end_day"],
            proj_dict["ExternalConditions"]["time_series_step"],
            proj_dict["ExternalConditions"]["january_first"],
            proj_dict["ExternalConditions"]["daylight_savings"],
            proj_dict["ExternalConditions"]["leap_day_included"],
            proj_dict["ExternalConditions"]["direct_beam_conversion_needed"],
            proj_dict["ExternalConditions"]["shading_segments"],
        )
        self.solthermal = SolarThermalSystem(
            SolarCollectorLoopLocation.OUT,
            3,
            1,
            0.8,
            0.9,
            3.5,
            0,
            1,
            100,
            10,
            self.energysupplyconnst,
            30,
            0,
            0.5,
            self.__external_conditions,
            self.simtime,
            DummyProject(20),
            self.controlmax,
        )
        heat_source_dict = {self.solthermal: (0.1, 0.33)}

        self.storagetank = StorageTank(
            150.0,
            1.68,
            55.0,
            coldfeed,
            self.simtime,
            heat_source_dict,
            DummyProject(20),
            self.__external_conditions,
        )

    def test_energy_output_max(self):
        self.temp_storage_tank_s3_n = [
            17.2,
            17.2,
            17.2,
            17.2,
            17.43,
            32.95,
            35.91,
            35.91,
            35.91,
            42.25,
            43.46,
            43.46,
            43.46,
            43.46,
            43.46,
            43.46,
            43.46,
            43.46,
            43.46,
            43.46,
            43.46,
            43.46,
            43.46,
            43.46,
        ]

        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(
                    self.solthermal.energy_output_max(
                        self.storagetank, self.temp_storage_tank_s3_n
                    ),
                    [
                        0,
                        0,
                        0,
                        0,
                        0,
                        0,
                        0,
                        0.5441009409757523,
                        0.7375096332994749,
                        1.043768276267769,
                        1.4751675743361337,
                        1.2419712751344847,
                        1.3717388178387737,
                        1.7256641787433769,
                        1.1745201463530213,
                        0.8403815010507395,
                        0.6056200608960752,
                        0,
                        0,
                        0,
                        0,
                        0,
                        0,
                        0,
                    ][t_idx],
                )

        self.sol_loc = SolarCollectorLoopLocation.NHS
        self.solar_thermal_system_NHS = SolarThermalSystem(
            self.sol_loc,
            3,
            1,
            0.8,
            0.9,
            3.5,
            0,
            1,
            100,
            10,
            self.energysupplyconnst,
            30,
            0,
            0.5,
            self.__external_conditions,
            self.simtime,
            DummyProject(20),
            self.controlmax,
        )

        self.simtime.reset()
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(
                    self.solar_thermal_system_NHS.energy_output_max(
                        self.storagetank, self.temp_storage_tank_s3_n
                    ),
                    [
                        0,
                        0,
                        0,
                        0,
                        0,
                        0,
                        0,
                        0.5443432944582923,
                        0.7377445749305638,
                        1.044003444574131,
                        1.4754027357101285,
                        1.2422064367204904,
                        1.371973979418296,
                        1.7258993403230973,
                        1.1747553079327355,
                        0.8406166626304539,
                        0.6058552224757895,
                        0,
                        0,
                        0,
                        0,
                        0,
                        0,
                        0,
                    ][t_idx],
                )

        self.sol_loc = SolarCollectorLoopLocation.HS
        self.solar_thermal_system_HS = SolarThermalSystem(
            self.sol_loc,
            3,
            1,
            0.8,
            0.9,
            3.5,
            0,
            1,
            100,
            10,
            self.energysupplyconnst,
            30,
            0,
            0.5,
            self.__external_conditions,
            self.simtime,
            DummyProject(20),
            self.controlmax,
        )
        self.simtime.reset()
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(
                    self.solar_thermal_system_HS.energy_output_max(
                        self.storagetank, self.temp_storage_tank_s3_n
                    ),
                    [
                        0,
                        0,
                        0,
                        0,
                        0,
                        0,
                        0,
                        0.5445856479408322,
                        0.7379795165616525,
                        1.044238612880493,
                        1.475637897084123,
                        1.2424415983064963,
                        1.372209140997818,
                        1.7261345019028178,
                        1.1749904695124498,
                        0.8408518242101682,
                        0.6060903840555039,
                        0,
                        0,
                        0,
                        0,
                        0,
                        0,
                        0,
                    ][t_idx],
                )

    def test_demand_energy(self):
        self.temp_storage_tank_s3_n = [
            17.2,
            17.2,
            17.2,
            17.2,
            17.43,
            32.95,
            35.91,
            35.91,
            35.91,
            42.25,
            43.46,
            43.46,
            43.46,
            43.46,
            43.46,
            43.46,
            43.46,
            43.46,
            43.46,
            43.46,
            43.46,
            43.46,
            43.46,
            43.46,
        ]

        self.solthermal.energy_output_max(self.storagetank, self.temp_storage_tank_s3_n)
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(
                    self.solthermal.demand_energy(energy_demand=100),
                    [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0][t_idx],
                )

    def test_energy_potential(self):
        self.assertEqual(self.solthermal.energy_potential(), 0)

    def test_energy_supply(self):
        self.assertEqual(self.solthermal.energy_supplied(), 0)


class TestSmartHotWaterTank(unittest.TestCase):
    """Unit tests for SmartHotWaterTank class"""

    def setUp(self):
        """Create SmartHotWaterTank object to be tested"""
        self.coldwatertemps = [10.0, 10.1, 10.2, 10.5, 10.6, 11.0, 11.5, 12.1]
        self.simtime = SimulationTime(0, 8, 1)
        self.coldfeed = ColdWaterSource(self.coldwatertemps, self.simtime, 0, 1)
        self.controlmin = SetpointTimeControl(
            [0.5, None, None, None, 0.5, 0.5, 0.5, 0.5], self.simtime, 0, 1
        )
        self.controlmax = SetpointTimeControl(
            [1.0, 1.0, 0.9, 0.8, 0.7, 1.0, 0.9, 0.8], self.simtime, 0, 1
        )
        self.controlmax2 = SetpointTimeControl(
            [1.0, 1.0, 0.9, 0.8, 0.7, 1.0, 0.9, 0.8], self.simtime, 0, 1
        )
        self.windspeed = [3.7, 3.8, 3.9, 4.0, 4.1, 4.2, 4.3, 4.4]
        self.wind_direction = [0.0] * 8
        self.energy_supply_conn_name_auxiliary = "Boiler_auxiliary"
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
            {"number": 8, "start": -135, "end": -180},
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
            self.shading_segments,
        )

        self.temp_setpnt_max = SetpointTimeControl(
            [50.0, 40.0, 30.0, 20.0, 50.0, 50.0, 50.0, 50.0], self.simtime, 0, 1
        )
        self.energysupply = EnergySupply(FuelType.ELECTRICITY, self.simtime)
        energysupplyconn = self.energysupply.connection("immersion")
        self.imheater = ImmersionHeater(
            5.0, energysupplyconn, self.simtime, self.controlmin, self.controlmax
        )
        self.heat_source_dict = {self.imheater: (0.6, None)}
        self.__max_flow_rate_pump_l_per_min = 1000
        self.__temp_usable = 40
        self.energy_supply_conn_pump = MagicMock()
        self.smarthotwatertank = SmartHotWaterTank(
            300.0,
            1.68,
            50,
            5,
            self.__max_flow_rate_pump_l_per_min,
            self.__temp_usable,
            self.temp_setpnt_max,
            self.coldfeed,
            self.simtime,
            self.heat_source_dict,
            DummyProject(20),
            self.extcond,
            energy_supply_conn_pump=self.energy_supply_conn_pump,
            nb_vol=4,
        )

        # Also test case where heater does not heat all layers, to ensure this is handled correctly
        self.energysupplyconn2 = self.energysupply.connection("immersion2")
        imheater2 = ImmersionHeater(
            5.0, self.energysupplyconn2, self.simtime, self.controlmin, self.controlmax2
        )
        self.heat_source_dict2 = {imheater2: (0.6, None)}
        self.smarthotwatertank2 = SmartHotWaterTank(
            210.0,
            1.61,
            60.0,
            5,
            self.__max_flow_rate_pump_l_per_min,
            self.__temp_usable,
            self.temp_setpnt_max,
            self.coldfeed,
            self.simtime,
            self.heat_source_dict2,
            DummyProject(20),
            self.extcond,
            energy_supply_conn_pump=self.energy_supply_conn_pump,
            nb_vol=4,
            detailed_output=True,
        )

    def test_calc_state_of_charge(self):
        T_h = [
            43.984858220267675,
            43.984858220267675,
            43.984858220267675,
            43.984858220267725,
            43.984858220267725,
            43.98485822026773,
            43.984858220267775,
            43.984858220267775,
        ]
        soc = self.smarthotwatertank.calc_state_of_charge(T_h)
        self.assertAlmostEqual(soc, 0.850, places=2)

    def test_calc_state_of_charge_low_high(self):
        T_h_low = [10, 20, 25, 30, 35, 35, 35, 35]
        T_h_high = [50, 50, 50, 50, 50, 50, 50, 50]
        soc_low = self.smarthotwatertank.calc_state_of_charge(T_h_low)
        soc_high = self.smarthotwatertank.calc_state_of_charge(T_h_high)
        self.assertEqual(soc_low, 0.0)
        self.assertEqual(soc_high, 1.0)

    def test_calc_state_of_charge_varied(self):
        T_h_high = [50, 40, 30, 20, 50, 50, 50, 50]
        soc_high = self.smarthotwatertank.calc_state_of_charge(T_h_high)
        self.assertEqual(soc_high, 0.71875)

    def test_bottom_to_top_pump_volume_no_pumping(self):
        temp_s6_n = [10, 20, 25, 30, 35, 35, 35, 35]
        Qin = 0
        heater_layer = 7
        volumes = [10, 10, 10, 10, 10, 10, 10, 10]
        volume_pumped = self.smarthotwatertank.bottom_to_top_pump_volume(
            temp_s6_n, Qin, heater_layer, volumes
        )
        self.assertEqual(volume_pumped, 0)

    def test_soc_over_time(self):
        expected_soc = [
            0.5625,
            0.75042,
            1.13005,
            2.33553,
            0.56155,
            0.5609,
            0.56006,
            0.55904,
        ]
        T_h_high = [50, 40, 30, 20, 30, 40, 50, 50]
        for t_idx, _, _ in self.simtime:
            with self.subTest(timestep=t_idx):
                soc = self.smarthotwatertank.calc_state_of_charge(T_h_high)
                # Verify the temperatures against expected results
                self.assertAlmostEqual(
                    soc, expected_soc[t_idx], places=5, msg="incorrect state of charge returned"
                )

    def test_demand_hot_water(self):
        # Expected results for the unit test
        test_data_pairs = get_test_data_pairs_immersion()
        expected_temperatures_1 = [
            [42.06412979639594, 50.0, 50.0, 50.0],
            [26.168457194735883, 45.942228008024884, 49.87555555555556, 49.87555555555556],
            [26.115731861133547, 45.86963541543229, 49.802962962962965, 49.802962962962965],
            [17.336010881790145, 34.751355008536194, 47.57251929648306, 49.782222222222224],
            [31.875588805820787, 50.0, 50.0, 50.0],
            [20.717353598198578, 40.20747289529573, 49.82370370370371, 49.82370370370371],
            [20.69289324620792, 40.08195266546827, 49.64832153635117, 49.64832153635117],
            [20.668559725672026, 39.95708328127696, 49.47384875801453, 49.47384875801453],
        ]

        expected_temperatures_2 = [
            [10.0, 24.55607367670878, 50.03631427851564, 59.092295619623506],
            [10.057665043481068, 16.16115527929868, 35.205810167360966, 53.69978967126601],
            [10.057665043481068, 16.160011275772792, 35.10642745131158, 53.60040695521663],
            [10.381386078348926, 11.69403406025759, 21.212174941529444, 40.037268379332176],
            [11.520424219588156, 48.63806146445693, 48.63806146445693, 48.63806146445693],
            [50.0, 50.0, 50.0, 50.0],
            [49.75864197530864, 49.75864197530864, 49.75864197530864, 49.75864197530864],
            [49.518997294619716, 49.518997294619716, 49.518997294619716, 49.518997294619716],
        ]

        # Loop through the timesteps and the associated data pairs using `subTest`
        for t_idx, _, _ in self.simtime:  # Assuming simtime generates correct time indices
            volume_demanded_target, usage_events = test_data_pairs[t_idx]

            # Convert usage events based on HW temp of 55 to equivalent 50:
            usage_events1 = deepcopy(usage_events)
            temp_hot = 50.0 if t_idx == 0 else expected_temperatures_1[t_idx - 1][-1]
            if usage_events1 is not None:
                for event in usage_events1:
                    if "hot_volume" in event:
                        event["hot_volume"] = (
                            event["warm_volume"]
                            * (event["temperature"] - self.coldwatertemps[t_idx])
                            / (temp_hot - self.coldwatertemps[t_idx])
                        )

            # Convert usage events based on HW temp of 55 to equivalent 60:
            usage_events2 = deepcopy(usage_events)
            temp_hot = 60.0 if t_idx == 0 else expected_temperatures_2[t_idx - 1][-1]
            if usage_events2 is not None:
                for event in usage_events2:
                    if "hot_volume" in event:
                        event["hot_volume"] = (
                            event["warm_volume"]
                            * (event["temperature"] - self.coldwatertemps[t_idx])
                            / (temp_hot - self.coldwatertemps[t_idx])
                        )

            with self.subTest(timestep=t_idx):
                self.smarthotwatertank.demand_hot_water(usage_events1)

                # Verify the temperatures against expected results
                for i in range(len(self.smarthotwatertank._temp_n)):
                    self.assertAlmostEqual(
                        self.smarthotwatertank._temp_n[i],
                        expected_temperatures_1[t_idx][i],
                        msg="incorrect temperatures returned",
                    )

                self.assertAlmostEqual(
                    self.energysupply.results_by_end_user()["immersion"][t_idx],
                    [2.2101151057, 0.0, 0.0, 0.0, 2.0951108105, 0.0, 0.0, 0.0][t_idx],
                    msg="incorrect energy supplied returned",
                )

                self.smarthotwatertank2.demand_hot_water(usage_events2)

                # Verify the temperatures against expected results
                for i in range(len(self.smarthotwatertank2._temp_n)):
                    self.assertAlmostEqual(
                        self.smarthotwatertank2._temp_n[i],
                        expected_temperatures_2[t_idx][i],
                        msg="incorrect temperatures returned in case where heater does not heat all layers",
                    )

                self.assertAlmostEqual(
                    self.energysupply.results_by_end_user()["immersion2"][t_idx],
                    [
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        4.5043354264,
                        0.1956556236,
                        0.0,
                        0.0,
                    ][t_idx],
                    msg="incorrect energy supplied returned in case where heater does not heat all layers",
                )
                self.assertTrue(self.smarthotwatertank2._detailed_results)

    def test_demand_hot_water_edge_cases(self):
        usage_event = get_usage_event()
        with (
            patch.object(
                self.smarthotwatertank._StorageTank__heat_source_data[0][0],
                "_ImmersionHeater__controlmax",
            ) as mock_controlmax,
            patch.object(
                self.smarthotwatertank._StorageTank__heat_source_data[0][0],
                "_ImmersionHeater__controlmin",
            ) as mock_controlmin,
        ):
            mock_controlmin.setpnt.return_value = 3
            mock_controlmax.setpnt.return_value = 3
            with self.assertRaises(ValueError):
                self.smarthotwatertank.demand_hot_water(usage_event[1])
            mock_controlmin.setpnt.return_value = 1
            with self.assertRaises(ValueError):
                self.smarthotwatertank.demand_hot_water(usage_event[1])

    def test_calc_temps_after_extraction(self):
        expected_temps = [10.0, 10.0, 10.0, 12.666666666666666]
        remaining_vol = [0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4]

        temps_after_extraction, flag_rearrange_layers = (
            self.smarthotwatertank.calc_temps_after_extraction(remaining_vol)
        )

        for i, temp in enumerate(temps_after_extraction):
            self.assertAlmostEqual(temp, expected_temps[i])
        self.assertEqual(flag_rearrange_layers, False)

    def test_calc_final_temps(self):
        temp_s3_n = [10, 15, 20, 25, 25, 30, 35, 50]

        Q_x_in_n = [0, 1, 2.0, 3, 4, 5, 6, 7, 8]
        heater_layer = 2
        Q_ls_n_prev_heat_source = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
        final_temps = self.smarthotwatertank.calc_final_temps(
            temp_s3_n,
            self.imheater,
            Q_x_in_n,
            heater_layer,
            Q_ls_n_prev_heat_source,
            self.controlmax,
        )

        self.assertEqual(
            final_temps,
            (
                [50.0, 50.0, 50.0, 50.0],
                [0, 1, 2.0, 3, 4, 5, 6, 7, 8],
                42.10166666666667,
                [10.0, 15.0, 433.00191204588907, 25.0],
                [229.00095602294454, 229.00095602294454, 229.00095602294454, 229.00095602294454],
                4.824900987654324,
                0.061468641975308644,
                [
                    0.015367160493827161,
                    0.015367160493827161,
                    0.015367160493827161,
                    0.015367160493827161,
                ],
            ),
        )

        self.smarthotwatertank._SmartHotWaterTank__temp_usable = 100
        self.controlmax = SetpointTimeControl(
            [0.0, 1.0, 0.9, 0.8, 0.7, 1.0, 0.9, 0.8], self.simtime, 0, 1
        )
        self.assertEqual(
            self.smarthotwatertank.calc_final_temps(
                temp_s3_n,
                self.imheater,
                Q_x_in_n,
                heater_layer,
                Q_ls_n_prev_heat_source,
                self.controlmax,
            ),
            (
                [50.0, 50.0, 50.0, 50.0],
                [0, 1, 2.0, 3, 4, 5, 6, 7, 8],
                42.10166666666667,
                [10.0, 15.0, 433.00191204588907, 25.0],
                [229.00095602294454, 229.00095602294454, 229.00095602294454, 229.00095602294454],
                4.824900987654324,
                0.061468641975308644,
                [
                    0.015367160493827161,
                    0.015367160493827161,
                    0.015367160493827161,
                    0.015367160493827161,
                ],
            ),
        )

    def test_temps_after_pumping(self):
        volumes = [120, 37.5, 37.5, 37.5]
        temps_after_pumping = self.smarthotwatertank.temps_after_pumping(
            10, volumes, self.smarthotwatertank._temp_n
        )
        self.assertEqual(temps_after_pumping, [50, 50.0, 50.0, 50.0])

    def test_bottom_to_top_pump_volume(self):
        temp_s7_n = [60, 20, 25, 30, 35, 35, 35, 55]
        Qin = 1
        heater_layer = 7
        volumes = [10, 10, 10, 10, 10, 10, 10, 10]
        volume_pumped = self.smarthotwatertank.bottom_to_top_pump_volume(
            temp_s7_n, Qin, heater_layer, volumes
        )
        self.assertAlmostEqual(volume_pumped, 14.853944719917525)
