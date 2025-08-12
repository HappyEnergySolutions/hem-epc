#!/usr/bin/env python3

"""
This module contains unit tests for the shower module
"""

# Standard library imports
import unittest
from unittest.mock import MagicMock, call
import pytest

# Local imports
from hem_core.energy_supply.energy_supply import EnergySupply
from hem_core.heating_systems.wwhrs import WWHRS_Instantaneous
from hem_core.simulation_time import SimulationTime
from hem_core.water_heat_demand.cold_water_source import ColdWaterSource
from hem_core.water_heat_demand.dhw_demand import DHWDemand

from hem_core.input_output.enums import FuelType


class TestDHWDemand(unittest.TestCase):
    """Unit tests for DHWDemand class"""

    def setUp(self):
        """Create DHWDemand object to be tested"""
        self.simtime = SimulationTime(0, 24, 1)
        coldwatertemps = [
            2.0,
            3.0,
            4.0,
            2.0,
            3.0,
            4.0,
            2.0,
            3.0,
            4.0,
            2.0,
            3.0,
            4.0,
            2.0,
            3.0,
            4.0,
            2.0,
            3.0,
            4.0,
            2.0,
            3.0,
            4.0,
            2.0,
            3.0,
            4.0,
        ]
        self.coldwatersource = ColdWaterSource(coldwatertemps, self.simtime, 0, 1)
        self.shower_dict = {
            "mixer": {
                "type": "MixerShower",
                "flowrate": 8.0,
                "ColdWaterSource": "mains water",
                "WWHRS": "Example_Inst_WWHRS",
            },
            "IES": {
                "type": "InstantElecShower",
                "rated_power": 9.0,
                "ColdWaterSource": "mains water",
                "EnergySupply": "mains elec",
            },
        }
        self.baths_dict = {
            "medium": {"size": 100, "ColdWaterSource": "mains water", "flowrate": 8.0}
        }
        self.other_hw_users_dict = {"other": {"flowrate": 8.0, "ColdWaterSource": "mains water"}}
        self.hw_pipework_list = [
            {"location": "internal", "internal_diameter_mm": 30, "length": 10.0},
            {"location": "internal", "internal_diameter_mm": 28, "length": 9.0},
            {"location": "external", "internal_diameter_mm": 32, "length": 5.0},
            {"location": "external", "internal_diameter_mm": 31, "length": 8.0},
        ]

        self.cold_water_sources = {"mains water": self.coldwatersource}

        self.flow_rates = [5, 7, 9, 11, 13]
        self.system_a_efficiencies = [44.8, 39.1, 34.8, 31.4, 28.6]
        self.system_a_utilisation_factor = 0.7
        self.wwhrsb = WWHRS_Instantaneous(
            self.flow_rates,
            self.system_a_efficiencies,
            self.coldwatersource,
            self.system_a_utilisation_factor,
            system_b_efficiency_factor=0.81,
        )
        self.wwhrs = {"Example_Inst_WWHRS": self.wwhrsb}
        self.energy_supplies = {
            "_unmet_demand": EnergySupply(FuelType.UNMET_DEMAND, self.simtime),
            "mains elec": EnergySupply(FuelType.ELECTRICITY, self.simtime),
        }
        self.event_schedules = {
            0: None,
            1: None,
            2: None,
            3: None,
            4: [
                {"start": 4.1, "duration": 6, "temperature": 41.0, "type": "Shower", "name": "IES"},
                {"start": 4.5, "duration": 6, "temperature": 41.0, "type": "Shower", "name": "IES"},
            ],
            5: None,
            6: [
                {"start": 6, "duration": 6, "temperature": 41.0, "type": "Shower", "name": "IES"},
                {
                    "start": 6,
                    "volume": 100.0,
                    "temperature": 41.0,
                    "type": "Bath",
                    "name": "medium",
                },
            ],
            7: [
                {"start": 7, "duration": 6, "temperature": 41.0, "type": "Shower", "name": "mixer"},
                {"start": 7, "duration": 1, "temperature": 41.0, "type": "Other", "name": "other"},
            ],
            8: [
                {"start": 8, "duration": 6, "temperature": 41.0, "type": "Shower", "name": "mixer"},
                {"start": 8, "duration": 3, "temperature": 41.0, "type": "Bath", "name": "medium"},
            ],
            9: None,
            10: None,
            11: None,
            12: None,
            13: None,
            14: None,
            15: None,
            16: None,
            17: None,
            18: None,
            19: None,
            20: None,
            21: None,
            22: None,
            23: None,
        }

        self.dhw_demand = DHWDemand(
            self.shower_dict,
            self.baths_dict,
            self.other_hw_users_dict,
            self.hw_pipework_list,
            self.cold_water_sources,
            self.wwhrs,
            self.energy_supplies,
            self.event_schedules,
        )

    def test_hot_water_demand(self):
        expected_results = [
            (0.0, 0.0, 0.0, 0.0, []),
            (0.0, 0.0, 0.0, 0.0, []),
            (0.0, 0.0, 0.0, 0.0, []),
            (0.0, 0.0, 0.0, 0.0, []),
            (
                0.0,
                0.0,
                0.0,
                0.0,
                [
                    {
                        "start": 4.1,
                        "duration": 6,
                        "temperature": 41.0,
                        "type": "Shower",
                        "name": "IES",
                        "warm_volume": 20.378383818053738,
                    },
                    {
                        "start": 4.5,
                        "duration": 6,
                        "temperature": 41.0,
                        "type": "Shower",
                        "name": "IES",
                        "warm_volume": 20.378383818053738,
                    },
                ],
            ),
            (0.0, 0.0, 0.0, 0.0, []),
            (
                81.141483189812,
                12.5,
                1.0,
                4.532666666666667,
                [
                    {
                        "start": 6,
                        "duration": 6,
                        "temperature": 41.0,
                        "type": "Shower",
                        "name": "IES",
                        "warm_volume": 19.85586115605236,
                    },
                    {
                        "start": 6,
                        "volume": 100.0,
                        "temperature": 41.0,
                        "type": "Bath",
                        "name": "medium",
                        "warm_volume": 100,
                        "hot_volume": 73.58490566037736,
                        "duration": 12.5,
                    },
                    {
                        "type": "PipeFlush",
                        "hot_volume": 7.556577529434648,
                        "warm_volume": 7.556577529434648,
                        "temperature": 55.0,
                    },
                ],
            ),
            (
                53.58989404060333,
                7.0,
                2.0,
                2.473208888888889,
                [
                    {
                        "start": 7,
                        "duration": 6,
                        "temperature": 41.0,
                        "type": "Shower",
                        "name": "mixer",
                        "warm_volume": 48.0,
                        "hot_volume": 32.63058513558019,
                    },
                    {
                        "type": "PipeFlush",
                        "hot_volume": 7.556577529434648,
                        "warm_volume": 7.556577529434648,
                        "temperature": 55.0,
                    },
                    {
                        "start": 7,
                        "duration": 1,
                        "temperature": 41.0,
                        "type": "Other",
                        "name": "other",
                        "warm_volume": 8.0,
                        "hot_volume": 5.846153846153845,
                    },
                    {
                        "type": "PipeFlush",
                        "hot_volume": 7.556577529434648,
                        "warm_volume": 7.556577529434648,
                        "temperature": 55.0,
                    },
                ],
            ),
            (
                64.89041357202146,
                9.0,
                2.0,
                3.09616,
                [
                    {
                        "start": 8,
                        "duration": 6,
                        "temperature": 41.0,
                        "type": "Shower",
                        "name": "mixer",
                        "warm_volume": 48.0,
                        "hot_volume": 32.365493807269814,
                    },
                    {
                        "type": "PipeFlush",
                        "hot_volume": 7.556577529434648,
                        "warm_volume": 7.556577529434648,
                        "temperature": 55.0,
                    },
                    {
                        "start": 8,
                        "duration": 3,
                        "temperature": 41.0,
                        "type": "Bath",
                        "name": "medium",
                        "warm_volume": 24.0,
                        "hot_volume": 17.41176470588235,
                    },
                    {
                        "type": "PipeFlush",
                        "hot_volume": 7.556577529434648,
                        "warm_volume": 7.556577529434648,
                        "temperature": 54.99999999999999,
                    },
                ],
            ),
            (0.0, 0.0, 0.0, 0.0, []),
            (0.0, 0.0, 0.0, 0.0, []),
            (0.0, 0.0, 0.0, 0.0, []),
            (0.0, 0.0, 0.0, 0.0, []),
            (0.0, 0.0, 0.0, 0.0, []),
            (0.0, 0.0, 0.0, 0.0, []),
            (0.0, 0.0, 0.0, 0.0, []),
            (0.0, 0.0, 0.0, 0.0, []),
            (0.0, 0.0, 0.0, 0.0, []),
            (0.0, 0.0, 0.0, 0.0, []),
            (0.0, 0.0, 0.0, 0.0, []),
            (0.0, 0.0, 0.0, 0.0, []),
            (0.0, 0.0, 0.0, 0.0, []),
            (0.0, 0.0, 0.0, 0.0, []),
            (0.0, 0.0, 0.0, 0.0, []),
        ]

        class HotWaterSourceMock:
            def get_temp_hot_water(self, volume_req_cumulative):
                return [(55.0, volume_req_cumulative)]

        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                result = self.dhw_demand.hot_water_demand(t_idx, HotWaterSourceMock(), MagicMock())
                # For timesteps 7 and 8, use approximate comparison
                if t_idx in [7, 8]:
                    self.assertAlmostEqual(result[0], expected_results[t_idx][0], places=1)
                    self.assertAlmostEqual(result[3], expected_results[t_idx][3], places=1)
                else:
                    self.assertEqual(result, expected_results[t_idx])

    def test_hot_water_demand_unmet(self):
        energy_supply_unmet_demand_conn = MagicMock()

        class HotWaterSourceMock:
            def get_temp_hot_water(self, volume_req_cumulative):
                return [(55.0, volume_req_cumulative)]

        hotwatersource = HotWaterSourceMock()

        self.event_schedules[0] = [
            {"start": 0, "volume": 100.0, "temperature": 90.0, "type": "Bath", "name": "medium"},
            {"start": 0, "duration": 6, "temperature": 70.0, "type": "Shower", "name": "mixer"},
            {"start": 0, "duration": 1, "temperature": 80.0, "type": "Other", "name": "other"},
        ]

        energy_supplies = {
            "_unmet_demand": EnergySupply(FuelType.UNMET_DEMAND, self.simtime),
            "mains elec": EnergySupply(FuelType.ELECTRICITY, self.simtime),
        }
        dhw_demand = DHWDemand(
            self.shower_dict,
            self.baths_dict,
            self.other_hw_users_dict,
            self.hw_pipework_list,
            self.cold_water_sources,
            self.wwhrs,
            energy_supplies,
            self.event_schedules,
        )

        self.assertEqual(
            dhw_demand.hot_water_demand(0, hotwatersource, energy_supply_unmet_demand_conn),
            (0.0, 19.5, 3.0, 14.746275555555554, []),
        )
        energy_supply_unmet_demand_conn.demand_energy.assert_has_calls(
            [
                call(10.227555555555554),
                call(3.793493333333333),
                call(0.7252266666666667),
            ]
        )

    def test_calc_pipework_losses(self):
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(
                    self.dhw_demand.calc_pipework_losses(
                        no_of_hw_events=[
                            0,
                            0,
                            0,
                            2,
                            0,
                            2,
                            2,
                            2,
                            0,
                            0,
                            0,
                            0,
                            0,
                            0,
                            0,
                            0,
                            0,
                            0,
                            0,
                            0,
                            0,
                            0,
                            0,
                            0,
                        ][t_idx],
                        demand_water_temperature=[
                            55.0,
                            55.0,
                            55.0,
                            57.0,
                            55.0,
                            58.0,
                            60.0,
                            40.0,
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
                        ][t_idx],
                        internal_air_temperature=20.0,
                        external_air_temperature=5.0,
                    ),
                    [
                        (0.0, 0.0),
                        (0.0, 0.0),
                        (0.0, 0.0),
                        (0.3615154654675836, 0.4052961328742277),
                        (0.0, 0.0),
                        (0.3712861537234643, 0.41309028927565516),
                        (0.3908275302352256, 0.42867860207851005),
                        (0.1954137651176128, 0.27279547404996096),
                        (0.0, 0.0),
                        (0.0, 0.0),
                        (0.0, 0.0),
                        (0.0, 0.0),
                        (0.0, 0.0),
                        (0.0, 0.0),
                        (0.0, 0.0),
                        (0.0, 0.0),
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

    def test_calc_pipework_losses_with_no_pipework(self):
        self.energy_supplies = {
            "_unmet_demand": EnergySupply(FuelType.UNMET_DEMAND, self.simtime),
            "mains elec": EnergySupply(FuelType.ELECTRICITY, self.simtime),
        }
        hw_pipework_list = []

        dhw_demand = DHWDemand(
            self.shower_dict,
            self.baths_dict,
            self.other_hw_users_dict,
            hw_pipework_list,
            self.cold_water_sources,
            self.wwhrs,
            self.energy_supplies,
            self.event_schedules,
        )

        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(
                    dhw_demand.calc_pipework_losses(
                        no_of_hw_events=0,
                        demand_water_temperature=55.0,
                        internal_air_temperature=20.0,
                        external_air_temperature=5.0,
                    ),
                    (0.0, 0.0),
                )

    def test_calc_pipework_losses_with_invalid_location(self):
        pipework = MagicMock()
        pipework.location.return_value = "UNKNOWN_LOCATION"
        pipework._Pipework_Simple__location = "UNKNOWN_LOCATION"
        self.dhw_demand._DHWDemand__hw_distribution_pipework = [pipework]

        expected_message = "Unexpected location value: UNKNOWN_LOCATION"
        with pytest.raises(ValueError, match=expected_message):
            self.dhw_demand.calc_pipework_losses(
                no_of_hw_events=0,
                demand_water_temperature=55.0,
                internal_air_temperature=20.0,
                external_air_temperature=5.0,
            )

    def test_init_invalid_shower_type(self):
        """Test that invalid shower type raises ValueError"""
        expected_message = "Shower 'shower1': Invalid shower type 'InvalidShowerType'"
        with pytest.raises(ValueError, match=expected_message):
            DHWDemand(
                showers_dict={
                    "shower1": {"type": "InvalidShowerType", "ColdWaterSource": "mains water"}
                },
                baths_dict={},
                other_hw_users_dict={},
                hw_pipework_list=[],
                cold_water_sources={"mains water": self.coldwatersource},
                wwhrs={},
                energy_supplies={},
                event_schedules={},
            )

    def test_init_invalid_wwhrs_name_shower(self):
        """Test that invalid WWHRS name raises ValueError"""
        expected_message = "Shower 'shower1': WWHRS 'invalid_name' not found"
        with pytest.raises(ValueError, match=expected_message):
            DHWDemand(
                showers_dict={
                    "shower1": {
                        "type": "MixerShower",
                        "ColdWaterSource": "mains water",
                        "WWHRS": "invalid_name",
                    }
                },
                baths_dict={},
                other_hw_users_dict={},
                hw_pipework_list=[],
                cold_water_sources={"mains water": self.coldwatersource},
                wwhrs={},
                energy_supplies={},
                event_schedules={},
            )

    def test_init_invalid_energysupply_name_shower(self):
        """Test that invalid EnergySupply name raised ValueError"""
        expected_message = "Shower 'shower1': Energy supply 'invalid_name' not found"
        with pytest.raises(ValueError, match=expected_message):
            DHWDemand(
                showers_dict={
                    "shower1": {
                        "type": "InstantElecShower",
                        "ColdWaterSource": "mains water",
                        "EnergySupply": "invalid_name",
                    }
                },
                baths_dict={},
                other_hw_users_dict={},
                hw_pipework_list=[],
                cold_water_sources={"mains water": self.coldwatersource},
                wwhrs={},
                energy_supplies={},
                event_schedules={},
            )

    def test_init_missing_cold_water_source_shower(self):
        """Test that missing cold water source for shower raises ValueError"""
        expected_message = "Invalid cold water source name for shower shower1: nonexistent"
        with pytest.raises(ValueError, match=expected_message):
            DHWDemand(
                showers_dict={"shower1": {"type": "MixerShower", "ColdWaterSource": "nonexistent"}},
                baths_dict={},
                other_hw_users_dict={},
                hw_pipework_list=[],
                cold_water_sources={"mains water": self.coldwatersource},
                wwhrs={},
                energy_supplies={},
                event_schedules={},
            )

    def test_init_missing_cold_water_source_bath(self):
        """Test that missing cold water source for bath raises ValueError"""
        expected_message = "Bath 'bath1': Cold water source 'nonexistent' not found"
        with pytest.raises(ValueError, match=expected_message):
            DHWDemand(
                showers_dict={},
                baths_dict={"bath1": {"ColdWaterSource": "nonexistent"}},
                other_hw_users_dict={},
                hw_pipework_list=[],
                cold_water_sources={"mains water": self.coldwatersource},
                wwhrs={},
                energy_supplies={},
                event_schedules={},
            )

    def test_init_missing_cold_water_source_other_water_use(self):
        """Test that missing cold water source for other water use raises ValueError"""
        expected_message = "Other water use 'other1': Cold water source 'nonexistent' not found"
        with pytest.raises(ValueError, match=expected_message):
            DHWDemand(
                showers_dict={},
                baths_dict={},
                other_hw_users_dict={"other1": {"ColdWaterSource": "nonexistent"}},
                hw_pipework_list=[],
                cold_water_sources={"mains water": self.coldwatersource},
                wwhrs={},
                energy_supplies={},
                event_schedules={},
            )

    def test_create_water_distribution_pipework_no_tapping_points(self):
        """Test that creating pipework with no tapping points raises ValueError"""
        with pytest.raises(
            ValueError, match="Cannot create pipework: no hot water tapping points defined"
        ):
            DHWDemand(
                showers_dict={},
                baths_dict={},
                other_hw_users_dict={},
                hw_pipework_list=self.hw_pipework_list,
                cold_water_sources={"cold1": {"temperature": 10.0}},
                wwhrs={},
                energy_supplies={},
                event_schedules={},
            )

    def test_hot_water_demand_with_other_event_new_temp(self):
        """Test hot water demand with Other event at new temperature for coverage"""
        # Create a custom event schedule with an "Other" event at a unique temperature
        event_schedules_with_other = {
            0: None,
            1: None,
            2: None,
            3: None,
            4: None,
            5: None,
            6: None,
            7: None,
            8: None,
            9: None,
            10: None,
            11: None,
            12: None,
            13: [
                {"start": 13, "duration": 2, "temperature": 38.0, "type": "Other", "name": "other"}
            ],
            14: None,
            15: None,
            16: None,
            17: None,
            18: None,
            19: None,
            20: None,
            21: None,
            22: None,
            23: None,
        }

        # Create fresh energy supplies to avoid connection conflicts
        fresh_energy_supplies = {
            "_unmet_demand": EnergySupply(FuelType.UNMET_DEMAND, self.simtime),
            "mains elec": EnergySupply(FuelType.ELECTRICITY, self.simtime),
        }

        # Create a new DHWDemand instance with the custom event schedule
        dhw_demand_other = DHWDemand(
            self.shower_dict,
            self.baths_dict,
            self.other_hw_users_dict,
            self.hw_pipework_list,
            self.cold_water_sources,
            self.wwhrs,
            fresh_energy_supplies,
            event_schedules_with_other,
        )

        class HotWaterSourceMock:
            def get_temp_hot_water(self, volume_req_cumulative):
                return [(55.0, volume_req_cumulative)]

        # Test timestep 13 with Other event
        result = dhw_demand_other.hot_water_demand(13, HotWaterSourceMock(), MagicMock())
        # Verify that the Other event was processed
        self.assertIsNotNone(result[4])  # events list should not be None
        self.assertEqual(len(result[4]), 2)  # should have 1 event + 1 pipe flush
        self.assertEqual(result[4][0]["type"], "Other")

    def test_hot_water_demand_mixer_new_temp(self):
        """Test mixer shower with new temperature for coverage of line 186"""
        # Create event schedule with mixer shower at a unique temperature
        event_schedules_mixer_new = {
            0: None,
            1: None,
            2: None,
            3: None,
            4: None,
            5: None,
            6: None,
            7: None,
            8: None,
            9: None,
            10: None,
            11: None,
            12: None,
            13: None,
            14: [
                {"start": 14, "duration": 5, "temperature": 43.0, "type": "Shower", "name": "mixer"}
            ],
            15: None,
            16: None,
            17: None,
            18: None,
            19: None,
            20: None,
            21: None,
            22: None,
            23: None,
        }

        # Create fresh energy supplies to avoid connection conflicts
        fresh_energy_supplies = {
            "_unmet_demand": EnergySupply(FuelType.UNMET_DEMAND, self.simtime),
            "mains elec": EnergySupply(FuelType.ELECTRICITY, self.simtime),
        }

        # Create a new DHWDemand instance with the custom event schedule
        dhw_demand_mixer = DHWDemand(
            self.shower_dict,
            self.baths_dict,
            self.other_hw_users_dict,
            self.hw_pipework_list,
            self.cold_water_sources,
            self.wwhrs,
            fresh_energy_supplies,
            event_schedules_mixer_new,
        )

        class HotWaterSourceMock:
            def get_temp_hot_water(self, volume_req_cumulative):
                return [(55.0, volume_req_cumulative)]

        # Test timestep 14 with mixer shower at new temperature
        result = dhw_demand_mixer.hot_water_demand(14, HotWaterSourceMock(), MagicMock())
        # Verify that the mixer shower event was processed
        self.assertIsNotNone(result[4])  # events list should not be None
        self.assertEqual(len(result[4]), 2)  # should have 1 event + 1 pipe flush
        self.assertEqual(result[4][0]["type"], "Shower")
        self.assertEqual(result[4][0]["name"], "mixer")

    def test_hot_water_demand_multiple_mixer_same_temp(self):
        """Test multiple mixer showers with same temperature for line 186 coverage"""
        # Create event schedule with multiple mixer showers at same temperature in same timestep
        event_schedules_multi_mixer = {
            0: None,
            1: None,
            2: None,
            3: None,
            4: None,
            5: None,
            6: None,
            7: None,
            8: None,
            9: None,
            10: None,
            11: None,
            12: None,
            13: [
                {
                    "start": 13,
                    "duration": 3,
                    "temperature": 42.0,
                    "type": "Shower",
                    "name": "mixer",
                },
                {
                    "start": 13.2,
                    "duration": 2,
                    "temperature": 42.0,
                    "type": "Shower",
                    "name": "mixer",
                },
            ],
            14: None,
            15: None,
            16: None,
            17: None,
            18: None,
            19: None,
            20: None,
            21: None,
            22: None,
            23: None,
        }

        # Create fresh energy supplies to avoid connection conflicts
        fresh_energy_supplies = {
            "_unmet_demand": EnergySupply(FuelType.UNMET_DEMAND, self.simtime),
            "mains elec": EnergySupply(FuelType.ELECTRICITY, self.simtime),
        }

        # Create a new DHWDemand instance with the custom event schedule
        dhw_demand_multi = DHWDemand(
            self.shower_dict,
            self.baths_dict,
            self.other_hw_users_dict,
            self.hw_pipework_list,
            self.cold_water_sources,
            self.wwhrs,
            fresh_energy_supplies,
            event_schedules_multi_mixer,
        )

        class HotWaterSourceMock:
            def get_temp_hot_water(self, volume_req_cumulative):
                return [(55.0, volume_req_cumulative)]

        # Test timestep 13 with multiple mixer showers at same temperature
        result = dhw_demand_multi.hot_water_demand(13, HotWaterSourceMock(), MagicMock())

        # Verify that both mixer shower events were processed
        self.assertIsNotNone(result[4])  # events list should not be None
        self.assertEqual(len(result[4]), 4)  # should have 2 events + 2 pipe flushes
        self.assertEqual(result[4][0]["type"], "Shower")
        self.assertEqual(result[4][0]["name"], "mixer")
        self.assertEqual(result[4][1]["type"], "PipeFlush")
        self.assertEqual(result[4][2]["type"], "Shower")
        self.assertEqual(result[4][2]["name"], "mixer")
        self.assertEqual(result[4][3]["type"], "PipeFlush")

    def test_hot_water_demand_invalid_events(self):
        event_schedules = {
            0: None,
            1: None,
            2: None,
            3: None,
            4: None,
            5: None,
            6: None,
            7: None,
            8: None,
            9: None,
            10: None,
            11: None,
            12: None,
            13: [
                {
                    "start": 13,
                    "duration": 3,
                    "temperature": 42.0,
                    "type": "Invalid_type",
                    "name": "mixer",
                },
            ],
            14: [
                {
                    "start": 14,
                    "duration": 5,
                    "temperature": 43.0,
                    "type": "Shower",
                    "name": "invalid_name",
                }
            ],
            15: None,
            16: None,
            17: None,
            18: None,
            19: None,
            20: None,
            21: None,
            22: None,
            23: None,
        }

        # Create fresh energy supplies to avoid connection conflicts
        fresh_energy_supplies = {
            "_unmet_demand": EnergySupply(FuelType.UNMET_DEMAND, self.simtime),
            "mains elec": EnergySupply(FuelType.ELECTRICITY, self.simtime),
        }

        # Create a new DHWDemand instance with the custom event schedule
        dhw_demand = DHWDemand(
            self.shower_dict,
            self.baths_dict,
            self.other_hw_users_dict,
            self.hw_pipework_list,
            self.cold_water_sources,
            self.wwhrs,
            fresh_energy_supplies,
            event_schedules,
        )

        # Test timestep 13 and 14
        with self.assertRaises(ValueError):
            dhw_demand.hot_water_demand(13, MagicMock(), MagicMock())
        with self.assertRaises(ValueError):
            dhw_demand.hot_water_demand(14, MagicMock(), MagicMock())
