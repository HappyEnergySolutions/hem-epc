#!/usr/bin/env python3

"""
This module contains unit tests for the heat_battery module
"""

# Standard library imports
import re
import unittest
from unittest.mock import MagicMock, patch

import pytest

from hem_core.controls.time_control import ChargeControl, SetpointTimeControl
from hem_core.energy_supply.energy_supply import EnergySupply
from hem_core.external_conditions import ExternalConditions
from hem_core.heating_systems.enums import HeatingServiceType
from hem_core.heating_systems.heat_battery import (
    HeatBattery,
    HeatBatteryOperationMode,
    HeatBatteryServiceBase,
    HeatBatteryServiceSpace,
    HeatBatteryServiceWaterRegular,
)
from hem_core.input_output.enums import (
    ControlLogicType,
    FuelType,
)

# Local imports
from hem_core.schedule import expand_schedule
from hem_core.simulation_time import SimulationTime


def contains_value(dicts, key, value):
    """Function to determine the list of dict has a specific value"""
    return any(d.get(key) == value for d in dicts)


class TestHeatBatteryService(unittest.TestCase):
    def setUp(self):
        self.mock_heat_battery = MagicMock()
        self.service_name = "TestService"
        self.simtime = SimulationTime(starttime=0, endtime=2, step=1)

    def test_service_is_on_with_control(self):
        """Test a HeatBatteryService object control"""
        # Test when control is provided and returns True
        self.ctrl_true = SetpointTimeControl(
            schedule=[21.0],
            simulation_time=self.simtime,
            start_day=0,  # start_day
            time_series_step=1.0,  # time_series_step
        )
        self.heat_battery_service = HeatBatteryServiceBase(
            heat_battery=self.mock_heat_battery,
            service_name=self.service_name,
            control=self.ctrl_true,
        )
        self.assertTrue(self.heat_battery_service.is_on())

        # Test when control is provided and returns False
        self.ctrl_false = SetpointTimeControl(
            schedule=[None],
            simulation_time=self.simtime,
            start_day=0,  # start_day
            time_series_step=1.0,  # time_series_step
        )

        self.heat_battery_service = HeatBatteryServiceBase(
            heat_battery=self.mock_heat_battery,
            service_name=self.service_name,
            control=self.ctrl_false,
        )

        self.assertFalse(self.heat_battery_service.is_on())

    def test_service_is_on_without_control(self):
        # Create a service without control
        self.heat_battery_service_no_control = HeatBatteryServiceBase(
            heat_battery=self.mock_heat_battery, service_name=self.service_name
        )
        self.assertTrue(self.heat_battery_service_no_control.is_on())


class TestHeatBatteryServiceWaterRegular(unittest.TestCase):
    def setUp(self):
        self.simtime = SimulationTime(starttime=0, endtime=8, step=1)
        self.mock_heat_battery = MagicMock()
        self.mock_heat_battery_data = MagicMock()
        self.mock_cold_feed = MagicMock()
        self.mock_control = MagicMock()
        self.service_name = "WaterHeating"
        self.controlmin = SetpointTimeControl(
            schedule=[52.0, None, None, None, 52.0, 52.0, 52.0, 52.0],
            simulation_time=self.simtime,
            start_day=0,
            time_series_step=1,
        )
        self.controlmax = SetpointTimeControl(
            schedule=[55.0, 55.0, 55.0, 55.0, 55.0, 55.0, 55.0, 55.0],
            simulation_time=self.simtime,
            start_day=0,
            time_series_step=1,
        )
        self.heat_battery_service = HeatBatteryServiceWaterRegular(
            heat_battery=self.mock_heat_battery,
            heat_battery_data=self.mock_heat_battery_data,
            service_name=self.service_name,
            cold_feed=self.mock_cold_feed,
            simulation_time=self.simtime,
            controlmin=self.controlmin,
            controlmax=self.controlmax,
        )

    def test_setpnt(self):
        """Test that setpnt returns the control set points"""
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                control_min, control_max = self.heat_battery_service.setpnt()
                self.assertAlmostEqual(control_min, [52, None, None, None, 52, 52, 52, 52][t_idx])
                self.assertAlmostEqual(control_max, [55, 55, 55, 55, 55, 55, 55, 55][t_idx])

    def test_get_cold_water_source(self):
        """Test that get_cold_water_source returns the cold feed"""
        self.assertEqual(self.heat_battery_service.get_cold_water_source(), self.mock_cold_feed)

    def test_get_temp_hot_water(self):
        """Test that get_temp_hot_water returns the correct value based on the cold_feed temperature"""
        self.mock_heat_battery._HeatBattery__get_temp_hot_water.return_value = 50
        self.mock_cold_feed.get_temp_cold_water.return_value = [(25, 20.0)]

        self.assertEqual(self.heat_battery_service.get_temp_hot_water(20.0), [(50, 20.0)])

        self.assertEqual(
            self.mock_heat_battery._HeatBattery__get_temp_hot_water.call_args[0][0], 25
        )
        self.assertEqual(
            self.mock_heat_battery._HeatBattery__get_temp_hot_water.call_args[0][1], 20
        )

        self.assertEqual(self.heat_battery_service.get_temp_hot_water(0.0), [(None, 0.0)])

    def test_demand_hot_water(self):
        """Test that demand_hot_water returns the correct value and has the correct energy_demand"""
        usage_events = [
            {"temperature": 30, "warm_volume": 100, "hot_volume": 30.0},
            {"temperature": 20, "warm_volume": 90, "hot_volume": 30.0},
            {"temperature": 40, "warm_volume": 80, "hot_volume": 30.0},
            {"temperature": 40, "warm_volume": 0.0, "hot_volume": 0.0},
        ]

        self.mock_cold_feed.draw_off_water.return_value = [(10, 30.0)]
        self.mock_heat_battery._HeatBattery__demand_energy.return_value = 100

        result = self.heat_battery_service.demand_hot_water(usage_events=usage_events)

        self.assertEqual(
            self.mock_heat_battery._HeatBattery__demand_energy.call_args[0][2], 6.159777777777778
        )

        self.assertEqual(result, 100)

        # Test it returns the correct value when fsum(hot_volume) close to 0.0
        usage_events = [
            {"temperature": 30, "warm_volume": 100, "hot_volume": 0.0},
            {"temperature": 20, "warm_volume": 90, "hot_volume": 0.0},
            {"temperature": 40, "warm_volume": 80, "hot_volume": 0.0},
            {"temperature": 40, "warm_volume": 0.0, "hot_volume": 0.0},
        ]
        self.mock_cold_feed.get_temp_cold_water.return_value = [(3.0, 1.0)]
        result = self.heat_battery_service.demand_hot_water(usage_events=usage_events)
        self.assertEqual(result, 100)

    def test_demand_hot_water_off(self):
        """Test that demand_hot_water uses an energy_demand of 0 if the control if off"""
        self.controlmin = SetpointTimeControl([None], self.simtime, 0, 1)
        self.mock_cold_feed.draw_off_water.return_value = [(10, 30.0)]

        self.heat_battery_service = HeatBatteryServiceWaterRegular(
            heat_battery=self.mock_heat_battery,
            heat_battery_data=self.mock_heat_battery_data,
            service_name=self.service_name,
            cold_feed=self.mock_cold_feed,
            simulation_time=self.simtime,
            controlmin=self.controlmin,
            controlmax=self.controlmax,
        )

        usage_events = [
            {"temperature": 30, "warm_volume": 100, "hot_volume": 30.0},
            {"temperature": 20, "warm_volume": 90, "hot_volume": 30.0},
            {"temperature": 40, "warm_volume": 80, "hot_volume": 30.0},
        ]

        self.heat_battery_service.demand_hot_water(usage_events=usage_events)

        self.assertEqual(self.mock_heat_battery._HeatBattery__demand_energy.call_args[0][2], 0.0)

    @patch.object(HeatBatteryServiceWaterRegular, "is_on", return_value=True)
    def test_demand_energy(self, mock_is_on):
        """Test demand energy with service on"""
        energy_demand = 10.0
        temp_return = 40.0
        # Call the method under test
        self.heat_battery_service.demand_energy(energy_demand, temp_return)
        # Check if the heat battery's demand_energy method was called correctly
        self.mock_heat_battery._HeatBattery__demand_energy.assert_called_once_with(
            self.service_name,
            HeatingServiceType.DOMESTIC_HOT_WATER_REGULAR,
            energy_demand,
            temp_return,
            55.0,
            True,
            update_heat_source_state=True,
        )

    @patch.object(HeatBatteryServiceWaterRegular, "is_on", return_value=False)
    def test_demand_energy_service_off(self, mock_is_on):
        """Test demand energy with service off"""
        energy_demand = 10.0
        temp_return = 40.0
        # Call the method under test
        self.heat_battery_service.demand_energy(energy_demand, temp_return)
        # Check if the heat battery's demand_energy method was called with zero energy demand
        self.mock_heat_battery._HeatBattery__demand_energy.assert_called_once_with(
            self.service_name,
            HeatingServiceType.DOMESTIC_HOT_WATER_REGULAR,
            0.0,
            temp_return,
            55,
            False,
            update_heat_source_state=True,
        )

    @patch.object(HeatBatteryServiceWaterRegular, "is_on", return_value=True)
    def test_energy_output_max_service_on(self, mock_is_on):
        """Test maximum energy output function is called with correct arguments"""
        temp_flow = 55.0
        temp_return = 40.0
        # Call the method under test
        self.heat_battery_service.energy_output_max(temp_flow, temp_return)
        # Check if the heat battery's __energy_output_max method was called correctly
        self.mock_heat_battery._HeatBattery__energy_output_max.assert_called_once_with(55)

    @patch.object(HeatBatteryServiceWaterRegular, "is_on", return_value=False)
    def test_energy_output_max_service_off(self, mock_is_on):
        """Test maximum energy output function when service is off"""
        temp_flow = 50.0
        temp_return = 40.0
        # Call the method under test
        result = self.heat_battery_service.energy_output_max(
            temp_flow=temp_flow, temp_return=temp_return
        )
        # Check the result
        self.assertEqual(result, 0.0)


class TestHeatBatteryServiceSpace(unittest.TestCase):
    def setUp(self):
        self.simtime = SimulationTime(starttime=0, endtime=2, step=1)
        self.sched = [21.0, 21.0]
        self.setptctrl = SetpointTimeControl(
            schedule=self.sched,
            simulation_time=self.simtime,
            start_day=0,
            time_series_step=1,
            setpoint_min=None,
            setpoint_max=None,
            default_to_max=None,
            duration_advanced_start=0.0,
        )
        self.heat_battery = MagicMock()
        self.service_name = "service_space"
        self.heat_battery_space = HeatBatteryServiceSpace(
            heat_battery=self.heat_battery, service_name=self.service_name, control=self.setptctrl
        )

    def test_temp_setpnt(self):
        self.assertAlmostEqual(self.heat_battery_space.temp_setpnt(), 21.0)

    def test_in_required_period(self):
        self.assertTrue(self.heat_battery_space.in_required_period())

    @patch.object(HeatBatteryServiceSpace, "is_on", return_value=True)
    def test_demand_energy_service_on(self, mock_is_on):
        """Test demand energy with the service on."""
        energy_demand = 10.0
        temp_return = 40.0
        temp_flow = 1.0
        time_start = 0.1
        update_heat_source_state = True

        self.heat_battery_space.demand_energy(
            energy_demand=energy_demand,
            temp_flow=temp_flow,
            temp_return=temp_return,
            time_start=time_start,
            update_heat_source_state=update_heat_source_state,
        )

        self.heat_battery_space._heat_battery._HeatBattery__demand_energy.assert_called_once_with(
            self.heat_battery_space._service_name,  # Correct attribute reference
            HeatingServiceType.SPACE,
            energy_demand,
            temp_return,
            temp_flow,
            True,
            time_start,
            update_heat_source_state=update_heat_source_state,  # Explicit keyword argument
        )

    @patch.object(HeatBatteryServiceSpace, "is_on", return_value=False)
    def test_demand_energy_service_off(self, mock_is_on):
        """Test demand energy with the service off."""
        energy_demand = 10.0
        temp_return = 40.0
        temp_flow = 1.0
        time_start = 0.2
        update_heat_source_state = True

        # Mock the _HeatBattery__demand_energy method to return 0.0
        self.heat_battery_space._heat_battery._HeatBattery__demand_energy.return_value = 0.0

        # Call the method under test
        result = self.heat_battery_space.demand_energy(
            energy_demand, temp_flow, temp_return, time_start, update_heat_source_state
        )

        # Assert that the result is 0.0 since the service is off
        self.assertEqual(result, 0.0)

        # Ensure the private method __demand_energy is called with energy_demand set to 0.0
        self.heat_battery_space._heat_battery._HeatBattery__demand_energy.assert_called_once_with(
            self.heat_battery_space._service_name,  # Correct service name
            HeatingServiceType.SPACE,
            0.0,  # energy_demand should be 0.0
            temp_return,
            temp_flow,
            False,  # service_on should be False
            time_start,
            update_heat_source_state=update_heat_source_state,
        )

    @patch.object(HeatBatteryServiceSpace, "is_on", return_value=True)
    def test_energy_output_max_service_on(self, mock_is_on):
        """Test maximum energy output with the service on."""
        temp_output = 70
        temp_return_feed = 40
        time_start = 0.1

        self.heat_battery_space.energy_output_max(
            temp_output=temp_output, temp_return_feed=temp_return_feed, time_start=time_start
        )

        self.heat_battery_space._heat_battery._HeatBattery__energy_output_max.assert_called_once_with(
            temp_output, time_start
        )

    @patch.object(HeatBatteryServiceSpace, "is_on", return_value=False)
    def test_energy_output_max_service_off(self, mock_is_on):
        """Test maximum energy output with the service off."""
        temp_output = 70
        temp_return_feed = 40
        time_start = 0.1

        result = self.heat_battery_space.energy_output_max(
            temp_output=temp_output, temp_return_feed=temp_return_feed, time_start=time_start
        )

        self.assertEqual(result, 0.0)


class TestHeatBattery(unittest.TestCase):
    def setUp(self):
        self.heat_dict = {
            "type": "HeatBattery",
            "EnergySupply": "mains elec",
            "electricity_circ_pump": 0.0600,
            "electricity_standby": 0.0244,
            "rated_charge_power": 20.0,
            "max_rated_losses": 0.1,
            "number_of_units": 1,
            "simultaneous_charging_and_discharging": False,
            "ControlCharge": "hb_charge_control",
            "heat_storage_zone_material_kJ_per_K_above_Phase_transition": 47.6875,
            "heat_storage_zone_material_kJ_per_K_below_Phase_transition": 38.15,
            "heat_storage_zone_material_kJ_per_K_during_Phase_transition": 1539.625,
            "phase_transition_temperature_upper": 59,
            "phase_transition_temperature_lower": 57,
            "max_temperature": 80,
            "velocity_in_HEX_tube_at_1_l_per_min_m_per_s": 0.035,
            "capillary_diameter_m": 0.0065,
            "A": 19.744,
            "B": -105.5,
            "heat_exchanger_surface_area_m2": 8.83,
            "flow_rate_l_per_min": 10,
        }
        self.simtime = SimulationTime(starttime=0, endtime=2, step=1)
        self.sched = expand_schedule(bool, {"main": [{"repeat": 1, "value": False}]}, "main", False)

        self.energysupply = EnergySupply(fuel_type=FuelType.MAINS_GAS, simulation_time=self.simtime)
        self.energysupplyconn = self.energysupply.connection(end_user_name="WaterHeating")
        self.windspeed = [3.7, 3.8]
        self.wind_direction = [200, 220]
        self.airtemp = [0.0, 2.5]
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
            simulation_time=self.simtime,
            air_temps=self.airtemp,
            wind_speeds=self.windspeed,
            wind_directions=self.wind_direction,
            diffuse_horizontal_radiation=self.diffuse_horizontal_radiation,
            direct_beam_radiation=self.direct_beam_radiation,
            solar_reflectivity_of_ground=self.solar_reflectivity_of_ground,
            latitude=self.latitude,
            longitude=self.longitude,
            timezone=self.timezone,
            start_day=self.start_day,
            end_day=self.end_day,
            time_series_step=self.time_series_step,
            january_first=self.january_first,
            daylight_savings=self.daylight_savings,
            leap_day_included=self.leap_day_included,
            direct_beam_conversion_needed=self.direct_beam_conversion_needed,
            shading_segments=self.shading_segments,
        )
        self.external_sensor = {
            "correlation": [
                {"temperature": 0.0, "max_charge": 1.0},
                {"temperature": 10.0, "max_charge": 0.9},
                {"temperature": 18.0, "max_charge": 0.0},
            ]
        }
        self.ctrl = ChargeControl(
            logic_type=ControlLogicType.MANUAL,
            schedule=self.sched,
            simulation_time=self.simtime,
            start_day=0,
            time_series_step=1,
            charge_level=0.2,
            extcond=self.extcond,
            external_sensor=self.external_sensor,
        )
        self.heatbattery = HeatBattery(
            heat_battery_dict=self.heat_dict,
            charge_control=self.ctrl,
            energy_supply=self.energysupply,
            energy_supply_conn=self.energysupplyconn,
            simulation_time=self.simtime,
            ext_cond=self.extcond,
            n_zones=8,
            hb_time_step=20,
            minimum_time_required_to_run=120,
        )

    def test_create_service_connection(self):
        """Test that create_service_connection creates a connection and throws when service name already exists"""
        service_name = "new_service"
        self.heatbattery._HeatBattery__create_service_connection(service_name=service_name)

        # Check that the service name was added to __energy_supply_connections
        self.assertIn(service_name, self.heatbattery._HeatBattery__energy_supply_connections)

        # Check ValueError is raised when connection is created with existing service name
        expected_message = f"Service name already used: {service_name}"

        with pytest.raises(ValueError, match=re.escape(expected_message)):
            self.heatbattery._HeatBattery__create_service_connection(service_name=service_name)

    def test_create_service_hot_water_regular(self):
        """Test that create_service_hot_water_regular creates a service from the given parameters"""
        service_name = "new_service"
        heat_battery_data = MagicMock()
        cold_feed = MagicMock()

        service = self.heatbattery.create_service_hot_water_regular(
            heat_battery_data=heat_battery_data,
            service_name=service_name,
            cold_feed=cold_feed,
            controlmin=self.ctrl,
            controlmax=self.ctrl,
        )

        self.assertEqual(service.get_cold_water_source(), cold_feed)

        self.assertIn(service_name, self.heatbattery._HeatBattery__energy_supply_connections)

    def test_create_service_space_heating(self):
        """Test that create_service_space_heating creates a service from the given parameters"""
        service_name = "new_service"
        control = MagicMock()

        control.is_on.return_value = True

        service = self.heatbattery.create_service_space_heating(
            service_name=service_name, control=control
        )

        self.assertEqual(service.is_on(), True)

        control.is_on.assert_called()

        self.assertIn(service_name, self.heatbattery._HeatBattery__energy_supply_connections)

    def test_electric_charge(self):
        """Test to check calculation of power required"""
        # __charge_control is off
        self.assertAlmostEqual(self.heatbattery._HeatBattery__electric_charge(), 0.0)

        self.sched = expand_schedule(bool, {"main": [{"repeat": 1, "value": True}]}, "main", False)
        self.ctrl = ChargeControl(
            logic_type=ControlLogicType.MANUAL,
            schedule=self.sched,
            simulation_time=self.simtime,
            start_day=0,
            time_series_step=1,
            charge_level=[0.2, 0.2],
            extcond=self.extcond,
            external_sensor=self.external_sensor,
        )
        self.heatbattery = HeatBattery(
            heat_battery_dict=self.heat_dict,
            charge_control=self.ctrl,
            energy_supply=self.energysupply,
            energy_supply_conn=self.energysupplyconn,
            simulation_time=self.simtime,
            ext_cond=self.extcond,
            n_zones=8,
            hb_time_step=20,
            minimum_time_required_to_run=120,
        )
        # __charge_control is on
        self.assertAlmostEqual(self.heatbattery._HeatBattery__electric_charge(), 20.0)

    def test_first_call(self):
        self.sched = expand_schedule(
            bool,
            {"main": [{"value": True, "repeat": 2}, {"value": True, "repeat": 1}]},
            "main",
            True,
        )
        self.ctrl = ChargeControl(
            logic_type=ControlLogicType.MANUAL,
            schedule=self.sched,
            simulation_time=self.simtime,
            start_day=0,
            time_series_step=1,
            charge_level=[0.2, 1],
            extcond=self.extcond,
            external_sensor=self.external_sensor,
        )

        self.heatbattery = HeatBattery(
            heat_battery_dict=self.heat_dict,
            charge_control=self.ctrl,
            energy_supply=self.energysupply,
            energy_supply_conn=self.energysupplyconn,
            simulation_time=self.simtime,
            ext_cond=self.extcond,
            n_zones=8,
            hb_time_step=20,
            minimum_time_required_to_run=120,
        )

        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                # Call the method under test
                self.heatbattery._HeatBattery__first_call()
                # Assertions to check if the internal state was updated correctly
                self.assertFalse(self.heatbattery._HeatBattery__flag_first_call)
            self.heatbattery.timestep_end()

    def test_demand_energy(self):
        self.sched = expand_schedule(
            bool,
            {"main": [{"value": True, "repeat": 1}, {"value": True, "repeat": 2}]},
            "main",
            True,
        )
        self.ctrl = ChargeControl(
            logic_type=ControlLogicType.MANUAL,
            schedule=self.sched,
            simulation_time=self.simtime,
            start_day=0,
            time_series_step=1,
            charge_level=[0.2, 0.3],
            extcond=self.extcond,
            external_sensor=self.external_sensor,
        )

        self.heatbattery = HeatBattery(
            heat_battery_dict=self.heat_dict,
            charge_control=self.ctrl,
            energy_supply=self.energysupply,
            energy_supply_conn=self.energysupplyconn,
            simulation_time=self.simtime,
            ext_cond=self.extcond,
            n_zones=8,
            hb_time_step=20,
            minimum_time_required_to_run=120,
        )

        # Define expected zone_temp_C_dist values for each timestep
        expected_zone_temp_C_dist = [
            [
                79.71165314809511,
                79.85379912318692,
                79.92587158056449,
                79.96241457173316,
                79.98094301175232,
                79.99033751063061,
                79.99510081553287,
                79.99751596017077,
            ],  # First timestep
            [
                78.48854379731785,
                78.76743300209962,
                78.90934369283018,
                78.9815529739174,
                79.01829519996613,
                79.03699050188325,
                79.04650298972031,
                79.05134304583224,
            ],  # Second timestep
        ]

        self.heatbattery._HeatBattery__create_service_connection("new_service")
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(
                    self.heatbattery._HeatBattery__demand_energy(
                        "new_service",
                        HeatingServiceType.DOMESTIC_HOT_WATER_REGULAR,
                        5.0,
                        40.0,
                        52.5,
                        55,
                        True,
                    ),
                    [0.007714304589733515, 0.007530418147738887][t_idx],
                )
                self.assertTrue(
                    contains_value(
                        self.heatbattery._HeatBattery__service_results,
                        "service_name",
                        "new_service",
                    )
                )
                self.assertAlmostEqual(
                    self.heatbattery._HeatBattery__charge_level, [0.0, 0.0][t_idx]
                )
                self.assertAlmostEqual(
                    self.heatbattery._HeatBattery__total_time_running_current_timestep,
                    [0.0002777777777777778, 0.0002777777777777778][t_idx],
                )
                # Assert zone temperatures
                self.assertListEqual(
                    self.heatbattery._HeatBattery__zone_temp_C_dist_initial,
                    expected_zone_temp_C_dist[t_idx],
                )

            self.heatbattery.timestep_end()

    def test_demand_energy_simultaneous_charging_and_discharging(self):
        """Test that demand_energy passes the power to process_heat_battery_zones when simultaneous_charging_and_discharging is True"""
        self.sched = expand_schedule(
            sched_type=bool,
            sched_dict={"main": [{"value": True, "repeat": 1}, {"value": True, "repeat": 2}]},
            sched_main="main",
            nullable=True,
        )
        self.ctrl = ChargeControl(
            logic_type=ControlLogicType.MANUAL,
            schedule=self.sched,
            simulation_time=self.simtime,
            start_day=0,
            time_series_step=1,
            charge_level=[0.2, 0.3],
            extcond=self.extcond,
            external_sensor=self.external_sensor,
        )
        self.energysupply = EnergySupply(fuel_type=FuelType.MAINS_GAS, simulation_time=self.simtime)
        self.heatbattery = HeatBattery(
            heat_battery_dict=self.heat_dict,
            charge_control=self.ctrl,
            energy_supply=self.energysupply,
            energy_supply_conn=self.energysupplyconn,
            simulation_time=self.simtime,
            ext_cond=self.extcond,
            n_zones=8,
            hb_time_step=20,
            minimum_time_required_to_run=120,
        )
        self.heatbattery._HeatBattery__create_service_connection(service_name="new_service")

        # Test without simultaneous charging
        with patch.object(
            self.heatbattery,
            "_HeatBattery__process_heat_battery_zones",
            wraps=self.heatbattery._HeatBattery__process_heat_battery_zones,
        ) as mock_process:
            self.heatbattery._HeatBattery__demand_energy(
                service_name="new_service",
                service_type=HeatingServiceType.DOMESTIC_HOT_WATER_REGULAR,
                energy_output_required=0.08,
                temp_return_feed=40,
                temp_output=79,
                service_on=True,
            )
            self.assertAlmostEqual(mock_process.call_args[1]["pwr_in"], 0)

        self.heat_dict["simultaneous_charging_and_discharging"] = True
        self.energysupply = EnergySupply(FuelType.MAINS_GAS, self.simtime)
        self.heatbattery = HeatBattery(
            heat_battery_dict=self.heat_dict,
            charge_control=self.ctrl,
            energy_supply=self.energysupply,
            energy_supply_conn=self.energysupplyconn,
            simulation_time=self.simtime,
            ext_cond=self.extcond,
            n_zones=8,
            hb_time_step=20,
            minimum_time_required_to_run=120,
        )
        self.heatbattery._HeatBattery__create_service_connection(service_name="new_service")

        # Test with simultaneous charging
        with patch.object(
            self.heatbattery,
            "_HeatBattery__process_heat_battery_zones",
            wraps=self.heatbattery._HeatBattery__process_heat_battery_zones,
        ) as mock_process:
            self.heatbattery._HeatBattery__demand_energy(
                service_name="new_service",
                service_type=HeatingServiceType.DOMESTIC_HOT_WATER_REGULAR,
                energy_output_required=0.08,
                temp_return_feed=40,
                temp_output=79,
                service_on=True,
            )
            self.assertAlmostEqual(mock_process.call_args[1]["pwr_in"], 20)

    def test_demand_energy_simultaneous_no_temp_output(self):
        """Test that demand_energy returns the correct values with no temp_output"""
        self.heatbattery = HeatBattery(
            heat_battery_dict=self.heat_dict,
            charge_control=self.ctrl,
            energy_supply=self.energysupply,
            energy_supply_conn=self.energysupplyconn,
            simulation_time=self.simtime,
            ext_cond=self.extcond,
            n_zones=8,
            hb_time_step=20,
            minimum_time_required_to_run=120,
        )
        self.heatbattery._HeatBattery__create_service_connection(service_name="new_service")

        self.assertAlmostEqual(
            self.heatbattery._HeatBattery__demand_energy(
                service_name="new_service",
                service_type=HeatingServiceType.DOMESTIC_HOT_WATER_REGULAR,
                energy_output_required=0.08,
                temp_return_feed=40,
                temp_output=None,
                service_on=True,
            ),
            0.08021138263537801,
        )

        self.assertAlmostEqual(
            self.heatbattery._HeatBattery__demand_energy(
                service_name="new_service",
                service_type=HeatingServiceType.DOMESTIC_HOT_WATER_REGULAR,
                energy_output_required=0.06,
                temp_return_feed=40,
                temp_output=None,
                service_on=True,
            ),
            0,
        )

    def test_demand_energy_other(self):
        """Test that remaining branches of demand_energy_other return the correct values"""

        def createHeatBattery():
            self.sched = expand_schedule(
                bool,
                {"main": [{"value": True, "repeat": 1}, {"value": True, "repeat": 2}]},
                "main",
                True,
            )
            self.ctrl = ChargeControl(
                logic_type=ControlLogicType.MANUAL,
                schedule=self.sched,
                simulation_time=self.simtime,
                start_day=0,
                time_series_step=1,
                charge_level=[0.2, 0.3],
                extcond=self.extcond,
                external_sensor=self.external_sensor,
            )
            self.energysupply = EnergySupply(FuelType.MAINS_GAS, self.simtime)
            self.heatbattery = HeatBattery(
                heat_battery_dict=self.heat_dict,
                charge_control=self.ctrl,
                energy_supply=self.energysupply,
                energy_supply_conn=self.energysupplyconn,
                simulation_time=self.simtime,
                ext_cond=self.extcond,
                n_zones=8,
                hb_time_step=20,
                minimum_time_required_to_run=120,
            )
            self.heatbattery._HeatBattery__create_service_connection("new_service")

        createHeatBattery()
        self.assertEqual(
            self.heatbattery._HeatBattery__demand_energy(
                service_name="new_service",
                service_type=HeatingServiceType.DOMESTIC_HOT_WATER_REGULAR,
                energy_output_required=0.08,
                temp_return_feed=40,
                temp_output=40,
                service_on=True,
            ),
            0.08021138263537801,
        )

        createHeatBattery()
        self.heatbattery._HeatBattery__hb_time_step = 119
        self.assertEqual(
            self.heatbattery._HeatBattery__demand_energy(
                service_name="new_service",
                service_type=HeatingServiceType.DOMESTIC_HOT_WATER_REGULAR,
                energy_output_required=0.08,
                temp_return_feed=40,
                temp_output=40,
                service_on=True,
            ),
            0.08021138263537801,
        )

        createHeatBattery()
        self.heatbattery._HeatBattery__hb_time_step = 20
        self.assertEqual(
            self.heatbattery._HeatBattery__demand_energy(
                service_name="new_service",
                service_type=HeatingServiceType.DOMESTIC_HOT_WATER_REGULAR,
                energy_output_required=0.08,
                temp_return_feed=40,
                temp_output=80,
                service_on=True,
            ),
            0,
        )

        createHeatBattery()
        self.assertEqual(
            self.heatbattery._HeatBattery__demand_energy(
                service_name="new_service",
                service_type=HeatingServiceType.DOMESTIC_HOT_WATER_REGULAR,
                energy_output_required=0.08,
                temp_return_feed=40,
                temp_output=79,
                service_on=True,
            ),
            0.08021138263537801,
        )

    def test_calc_auxiliary_energy(self):
        """Check heat battery auxilary energy consumption"""

        self.heatbattery._HeatBattery__energy_supply_conn = MagicMock()
        self.heatbattery._HeatBattery__calc_auxiliary_energy(1.0, 0.5)

        time_remaining_current_timestep = 0.5
        expected_energy_aux = (
            self.heatbattery._HeatBattery__total_time_running_current_timestep
            * self.heatbattery._HeatBattery__power_circ_pump
        ) + (self.heatbattery._HeatBattery__power_standby * time_remaining_current_timestep)

        self.heatbattery._HeatBattery__energy_supply_conn.demand_energy.assert_called_once_with(
            expected_energy_aux
        )

    def test_timestep_end(self):
        self.sched = expand_schedule(
            sched_type=bool,
            sched_dict={"main": [{"value": True, "repeat": 1}, {"value": True, "repeat": 2}]},
            sched_main="main",
            nullable=True,
        )
        self.ctrl = ChargeControl(
            logic_type=ControlLogicType.MANUAL,
            schedule=self.sched,
            simulation_time=self.simtime,
            start_day=0,
            time_series_step=1,
            charge_level=[1.0, 1.5],
            extcond=self.extcond,
            external_sensor=self.external_sensor,
        )

        self.heatbattery = HeatBattery(
            heat_battery_dict=self.heat_dict,
            charge_control=self.ctrl,
            energy_supply=self.energysupply,
            energy_supply_conn=self.energysupplyconn,
            simulation_time=self.simtime,
            ext_cond=self.extcond,
            n_zones=8,
            hb_time_step=20,
            minimum_time_required_to_run=120,
        )

        self.heatbattery._HeatBattery__create_service_connection(
            service_name="new_timestep_end_service"
        )

        # Change the state of HeatBattery object parameters
        self.heatbattery._HeatBattery__demand_energy(
            service_name="new_timestep_end_service",
            service_type=HeatingServiceType.DOMESTIC_HOT_WATER_REGULAR,
            energy_output_required=5.0,
            temp_return_feed=40.0,
            temp_output=55.0,
            service_on=True,
        )

        # Assertions to check the internal state
        self.assertAlmostEqual(
            self.heatbattery._HeatBattery__total_time_running_current_timestep, 0.25690463025906096
        )
        self.assertTrue(
            contains_value(
                self.heatbattery._HeatBattery__service_results,
                "service_name",
                "new_timestep_end_service",
            )
        )

        # Call the method under test
        self.heatbattery.timestep_end()

        # Assertions to check if the internal state was updated correctly
        self.assertFalse(not self.heatbattery._HeatBattery__flag_first_call)

        self.assertAlmostEqual(
            self.heatbattery._HeatBattery__total_time_running_current_timestep, 0.0
        )
        self.assertEqual(self.heatbattery._HeatBattery__service_results, [])

    def test_energy_output_max(self):
        self.sched = expand_schedule(
            sched_type=bool,
            sched_dict={"main": [{"value": True, "repeat": 1}, {"value": True, "repeat": 1}]},
            sched_main="main",
            nullable=True,
        )
        self.ctrl = ChargeControl(
            logic_type=ControlLogicType.MANUAL,
            schedule=self.sched,
            simulation_time=self.simtime,
            start_day=0,
            time_series_step=1,
            charge_level=[1.5, 1.6],
            extcond=self.extcond,
            external_sensor=self.external_sensor,
        )
        self.heatbattery = HeatBattery(
            heat_battery_dict=self.heat_dict,
            charge_control=self.ctrl,
            energy_supply=self.energysupply,
            energy_supply_conn=self.energysupplyconn,
            simulation_time=self.simtime,
            ext_cond=self.extcond,
            n_zones=8,
            hb_time_step=20,
            minimum_time_required_to_run=120,
        )
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(
                    self.heatbattery._HeatBattery__energy_output_max(0.0),
                    [108864.87597021714, 124118.95144251334][t_idx],
                )

            self.heatbattery.timestep_end()

        self.simtime.reset()

        self.heatbattery = HeatBattery(
            heat_battery_dict=self.heat_dict,
            charge_control=self.ctrl,
            energy_supply=self.energysupply,
            energy_supply_conn=self.energysupplyconn,
            simulation_time=self.simtime,
            ext_cond=self.extcond,
            n_zones=8,
            hb_time_step=20,
            minimum_time_required_to_run=120,
        )

        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(
                    self.heatbattery._HeatBattery__energy_output_max(90),
                    [0, 72281.56558957469][t_idx],
                )

            self.heatbattery.timestep_end()

    def test_get_zone_properties_losses(self):
        """Test that get_zone_properties returns the correct energy_transf with losses model"""
        energy_transf, zone_index, zone_temp_C_start, outlet_temp_C = (
            self.heatbattery._HeatBattery__get_zone_properties(
                index=0,
                mode=HeatBatteryOperationMode.LOSSES,
                zone_temp_C_dist=[42, 57, 58, 58, 59, 59, 60, 61],
                inlet_temp_C=40,
                inlet_temp_C_Zone=40,
                Q_max_kJ=5,
                reynold_number_at_1_l_per_min=414,
                flow_rate_kg_per_s=0.16,
                time_step_s=20,
            )
        )

        self.assertAlmostEqual(energy_transf, 0.625)

    def test_get_zone_properties_no_energy_transf(self):
        """Test that get_zone_properties returns energy_transf as 0 with losses model and higher zone_temp_C_start than inlet_temp_C"""
        energy_transf, zone_index, zone_temp_C_start, outlet_temp_C = (
            self.heatbattery._HeatBattery__get_zone_properties(
                index=0,
                mode=HeatBatteryOperationMode.LOSSES,
                zone_temp_C_dist=[42, 57, 58, 58, 59, 59, 60, 61],
                inlet_temp_C=45,
                inlet_temp_C_Zone=45,
                Q_max_kJ=5,
                reynold_number_at_1_l_per_min=414,
                flow_rate_kg_per_s=0.16,
                time_step_s=20,
            )
        )

        self.assertEqual(energy_transf, 0)

    def test_get_zone_properties_invalid_mode(self):
        """Test that get_zone_properties throws if the mode is invalid"""
        invalid_mode = "invalid_mode"
        expected_message = f"Invalid heat battery operation mode: {invalid_mode}."
        with pytest.raises(ValueError, match=re.escape(expected_message)):
            self.heatbattery._HeatBattery__get_zone_properties(
                index=0,
                mode=invalid_mode,
                zone_temp_C_dist=[42, 57, 58, 58, 59, 59, 60, 61],
                inlet_temp_C=40,
                inlet_temp_C_Zone=40,
                Q_max_kJ=0,
                reynold_number_at_1_l_per_min=414,
                flow_rate_kg_per_s=0.16,
                time_step_s=20,
            )

    def test_calculate_zone_energy_required(self):
        """Test that calculate_zone_energy_required returns the correct values around the phase transition temperatures"""
        required = self.heatbattery._HeatBattery__calculate_zone_energy_required(
            zone_temp_C_start=50, target_temp=80
        )
        self.assertAlmostEqual(required, -4347.7375)

        required = self.heatbattery._HeatBattery__calculate_zone_energy_required(
            zone_temp_C_start=58, target_temp=80
        )
        self.assertAlmostEqual(required, -2541.0625)

        required = self.heatbattery._HeatBattery__calculate_zone_energy_required(
            zone_temp_C_start=60, target_temp=80
        )
        self.assertAlmostEqual(required, -953.75)

        required = self.heatbattery._HeatBattery__calculate_zone_energy_required(
            zone_temp_C_start=58, target_temp=58.5
        )
        self.assertAlmostEqual(required, -769.8125)

        required = self.heatbattery._HeatBattery__calculate_zone_energy_required(
            zone_temp_C_start=55, target_temp=58.5
        )
        self.assertAlmostEqual(required, -2385.7375)

        required = self.heatbattery._HeatBattery__calculate_zone_energy_required(
            zone_temp_C_start=60, target_temp=58.5
        )
        self.assertAlmostEqual(required, 71.53125)

        required = self.heatbattery._HeatBattery__calculate_zone_energy_required(
            zone_temp_C_start=50, target_temp=55
        )
        self.assertAlmostEqual(required, -190.75)

        required = self.heatbattery._HeatBattery__calculate_zone_energy_required(
            zone_temp_C_start=58, target_temp=55
        )
        self.assertAlmostEqual(required, 4618.875)

        required = self.heatbattery._HeatBattery__calculate_zone_energy_required(
            zone_temp_C_start=60, target_temp=55
        )
        self.assertAlmostEqual(required, 238.4375)

    def test_process_zone_simultaneous_charging(self):
        """Test that process_zone_simultaneous_charging returns correct values for Q_max_kJ, energy_transf, energy_charged"""
        Q_max_kJ, energy_charged, energy_transf = (
            self.heatbattery._HeatBattery__process_zone_simultaneous_charging(
                zone_temp_C_start=58,
                target_temp=120,
                Q_max_kJ=-2000,
                energy_transf=1900,
                energy_charged=0,
            )
        )
        self.assertAlmostEqual(Q_max_kJ, 0)
        self.assertAlmostEqual(energy_charged, 0.5555555555555556)
        self.assertAlmostEqual(energy_transf, -100)

        Q_max_kJ, energy_charged, energy_transf = (
            self.heatbattery._HeatBattery__process_zone_simultaneous_charging(
                zone_temp_C_start=58,
                target_temp=120,
                Q_max_kJ=-2000,
                energy_transf=-1900,
                energy_charged=0,
            )
        )
        self.assertAlmostEqual(Q_max_kJ, 0)
        self.assertAlmostEqual(energy_charged, 0.5555555555555556)
        self.assertAlmostEqual(energy_transf, -3900)

        Q_max_kJ, energy_charged, energy_transf = (
            self.heatbattery._HeatBattery__process_zone_simultaneous_charging(
                zone_temp_C_start=58,
                target_temp=120,
                Q_max_kJ=-3000,
                energy_transf=-1900,
                energy_charged=0,
            )
        )
        self.assertAlmostEqual(Q_max_kJ, -451.4375)
        self.assertAlmostEqual(energy_charged, 0.7079340277777778)
        self.assertAlmostEqual(energy_transf, -4448.5625)

    def test_process_zone_simultaneous_charging_warning1(self):
        """Test that process_zone_simultaneous_charging flags a warning if inlet temperature would take zone over target temperature"""
        Q_max_kJ, energy_charged, energy_transf = (
            self.heatbattery._HeatBattery__process_zone_simultaneous_charging(
                zone_temp_C_start=58,
                target_temp=120,
                Q_max_kJ=-3000,
                energy_transf=-5000,
                energy_charged=0,
            )
        )
        self.assertAlmostEqual(Q_max_kJ, -3000)
        self.assertAlmostEqual(energy_charged, 0)
        self.assertAlmostEqual(energy_transf, -5000)

        self.assertFalse(self.heatbattery._HeatBattery__flag_1_warning[0])

    def test_process_zone_simultaneous_charging_warning2(self):
        """Test that process_zone_simultaneous_charging flags a warning if inlet temperature pushing over battery max temp"""
        Q_max_kJ, energy_charged, energy_transf = (
            self.heatbattery._HeatBattery__process_zone_simultaneous_charging(
                zone_temp_C_start=58,
                target_temp=20,
                Q_max_kJ=-3000,
                energy_transf=-1900,
                energy_charged=-10,
            )
        )
        self.assertAlmostEqual(Q_max_kJ, -3000)
        self.assertAlmostEqual(energy_charged, -10)
        self.assertAlmostEqual(energy_transf, -1900)

        self.assertFalse(self.heatbattery._HeatBattery__flag_1_warning[1])

    def test_calculate_new_zone_temperature(self):
        """Test the calculate_new_zone_temperature returns the correct values for each condition"""
        expected_results = [
            {"zone_temp_C_start": 55, "energy_transf": 3000, "result": -23.63695937090432},
            {"zone_temp_C_start": 58, "energy_transf": 3000, "result": 18.720183486238533},
            {"zone_temp_C_start": 60, "energy_transf": 3000, "result": 57.08244702443777},
            {"zone_temp_C_start": 55, "energy_transf": 4000, "result": -49.84927916120577},
            {"zone_temp_C_start": 58, "energy_transf": 4000, "result": -7.49213630406291},
            {"zone_temp_C_start": 60, "energy_transf": 4000, "result": 34.11500655307995},
            {"zone_temp_C_start": 60, "energy_transf": 10, "result": 59.79030144167759},
            {"zone_temp_C_start": 50, "energy_transf": -4000, "result": 72.70799475753604},
            {"zone_temp_C_start": 50, "energy_transf": -3000, "result": 58.77507509945603},
            {"zone_temp_C_start": 50, "energy_transf": -100, "result": 52.62123197903014},
            {"zone_temp_C_start": 58, "energy_transf": -2000, "result": 68.65399737876803},
            {"zone_temp_C_start": 58, "energy_transf": -1000, "result": 58.64950880896322},
            {"zone_temp_C_start": 60, "energy_transf": -1000, "result": 80.96985583224115},
        ]

        for expected in expected_results:
            result = self.heatbattery._HeatBattery__calculate_new_zone_temperature(
                zone_temp_C_start=expected["zone_temp_C_start"],
                energy_transf=expected["energy_transf"],
            )
            with self.subTest(
                zone_temp_C_start=expected["zone_temp_C_start"],
                energy_transf=expected["energy_transf"],
            ):
                self.assertAlmostEqual(result, expected["result"])

    def test_charge_battery_hydraulic(self):
        """Test that charge_battery_hydraulic returns the correct values"""
        self.assertAlmostEqual(
            self.heatbattery._HeatBattery__charge_battery_hydraulic(inlet_temp_C=70), 0
        )
        self.assertAlmostEqual(
            self.heatbattery._HeatBattery__charge_battery_hydraulic(inlet_temp_C=80),
            -138.85748246864733,
        )
        self.assertAlmostEqual(
            self.heatbattery._HeatBattery__charge_battery_hydraulic(inlet_temp_C=90),
            -3814.99999900312,
        )

    def test_get_temp_hot_water(self):
        """Test that get_temp_hot_water returns the correct values"""
        self.assertAlmostEqual(
            self.heatbattery._HeatBattery__get_temp_hot_water(inlet_temp=50, volume=20),
            79.868961365603,
        )
        self.assertAlmostEqual(
            self.heatbattery._HeatBattery__get_temp_hot_water(inlet_temp=50, volume=10),
            79.868961365603,
        )
        self.assertAlmostEqual(
            self.heatbattery._HeatBattery__get_temp_hot_water(inlet_temp=40, volume=10),
            79.825281820804,
        )
        self.assertAlmostEqual(
            self.heatbattery._HeatBattery__get_temp_hot_water(inlet_temp=60, volume=100),
            75.71329168924312,
        )

    @patch.object(
        HeatBattery, "_HeatBattery__process_heat_battery_zones", return_value=(60, 10, [-100], 10)
    )
    def test_energy_output_max_negative(self, mock_is_on):
        """Test that energy_output_max returns 0 if energy_delivered_HB is negative"""
        self.assertEqual(self.heatbattery._HeatBattery__energy_output_max(50), 0)

    def test_output_detailed_results_water_regular(self):
        """Test that output_detailed_results returns the correct value with a water regular service type"""
        self.simtime = SimulationTime(starttime=0, endtime=2, step=1)

        self.ctrl_true = SetpointTimeControl(
            schedule=[21, 20], simulation_time=self.simtime, start_day=0, time_series_step=2
        )

        self.heatbattery = HeatBattery(
            heat_battery_dict=self.heat_dict,
            charge_control=self.ctrl,
            energy_supply=self.energysupply,
            energy_supply_conn=self.energysupplyconn,
            simulation_time=self.simtime,
            ext_cond=self.extcond,
            n_zones=8,
            hb_time_step=20,
            minimum_time_required_to_run=120,
            output_detailed_results=True,
        )

        service_name = "new_service"

        expected_results_per_timestep = {
            "auxiliary": {
                ("energy_aux", "kWh"): [0.04576988888888889, 0.02440988888888889],
                ("battery_losses", "kWh"): [0.1, 0.1],
                ("Temps_after_losses0", "degC"): [38.820445855997, 37.65152023806077],
                ("Temps_after_losses1", "degC"): [38.8204572824464, 37.646291909236616],
                ("Temps_after_losses2", "degC"): [38.82080642079071, 37.64398128462821],
                ("Temps_after_losses3", "degC"): [38.8296999723795, 37.65144926083802],
                ("Temps_after_losses4", "degC"): [39.034679962724795, 37.853939536503674],
                ("Temps_after_losses5", "degC"): [43.478593735809916, 42.25839459597332],
                ("Temps_after_losses6", "degC"): [57.61395867265822, 57.58106402363985],
                ("Temps_after_losses7", "degC"): [58.293983020604955, 58.26274413179798],
                ("total_charge", "kWh"): [0.0, 0.0],
                ("end_of_timestep_charge", "kWh"): [0.0, 0.0],
                ("hb_after_only_charge_zone_temp0", "degC"): [38.820445855997, 37.65152023806077],
                ("hb_after_only_charge_zone_temp1", "degC"): [38.8204572824464, 37.646291909236616],
                ("hb_after_only_charge_zone_temp2", "degC"): [38.82080642079071, 37.64398128462821],
                ("hb_after_only_charge_zone_temp3", "degC"): [38.8296999723795, 37.65144926083802],
                ("hb_after_only_charge_zone_temp4", "degC"): [
                    39.034679962724795,
                    37.853939536503674,
                ],
                ("hb_after_only_charge_zone_temp5", "degC"): [
                    43.478593735809916,
                    42.25839459597332,
                ],
                ("hb_after_only_charge_zone_temp6", "degC"): [57.61395867265822, 57.58106402363985],
                ("hb_after_only_charge_zone_temp7", "degC"): [
                    58.293983020604955,
                    58.26274413179798,
                ],
            },
            "new_service": {
                ("service_name", None): ["new_service", "new_service"],
                ("service_type", None): [
                    HeatingServiceType.DOMESTIC_HOT_WATER_REGULAR,
                    HeatingServiceType.DOMESTIC_HOT_WATER_REGULAR,
                ],
                ("service_on", None): [True, True],
                ("energy_output_required", "kWh"): [100, 100],
                ("temp_output", "degC"): [55.0, 55.0],
                ("temp_inlet", "degC"): [40, 40],
                ("time_running", "secs"): [2161, 1],
                ("energy_left_in_pipe", "kWh"): [0.0, 0.0],
                ("temperature_left_in_pipe", "degC"): [0.0, 0.0],
                ("energy_delivered_HB", "kWh"): [9.19855850069865, 0],
                ("energy_delivered_backup", "kWh"): [0.0, 0.0],
                ("energy_delivered_total", "kWh"): [9.19855850069865, 0.0],
                ("energy_delivered_low_temp", "kWh"): [0.05784055632343514, 0.0026590298671086633],
                ("energy_charged_during_service", "kWh"): [0, 0],
                ("hb_zone_temperatures0", "degC"): [40.00000024656057, 38.831074628624336],
                ("hb_zone_temperatures1", "degC"): [40.000011673009965, 38.82584629980018],
                ("hb_zone_temperatures2", "degC"): [40.00036081135428, 38.82353567519178],
                ("hb_zone_temperatures3", "degC"): [40.00925436294307, 38.83100365140159],
                ("hb_zone_temperatures4", "degC"): [40.21423435328836, 39.03349392706724],
                ("hb_zone_temperatures5", "degC"): [44.65814812637348, 43.43794898653689],
                ("hb_zone_temperatures6", "degC"): [57.64318656906156, 57.61029192004319],
                ("hb_zone_temperatures7", "degC"): [58.323210917008296, 58.29197202820132],
                ("current_hb_power", "kW"): [15.323836465763602, 0.0],
                ("energy_delivered_H4", "kWh"): [100],
            },
        }

        expected_results_annual = {
            "Overall": {
                ("energy_output_required", "kWh"): 200.0,
                ("time_running", "secs"): 2162.0,
                ("energy_left_in_pipe", "kWh"): 0.0,
                ("energy_delivered_HB", "kWh"): 9.19855850069865,
                ("energy_delivered_backup", "kWh"): 0.0,
                ("energy_delivered_total", "kWh"): 9.19855850069865,
                ("energy_delivered_low_temp", "kWh"): 0.060499586190543804,
                ("energy_charged_during_service", "kWh"): 0.0,
                ("energy_delivered_H4", "kWh"): 100.0,
            },
            "auxiliary": {
                ("energy_aux", "kWh"): 0.07017977777777779,
                ("battery_losses", "kWh"): 0.2,
                ("total_charge", "kWh"): 0.0,
                ("end_of_timestep_charge", "kWh"): 0.0,
            },
            "new_service": {
                ("energy_output_required", "kWh"): 200,
                ("time_running", "secs"): 2162,
                ("energy_left_in_pipe", "kWh"): 0.0,
                ("energy_delivered_HB", "kWh"): 9.19855850069865,
                ("energy_delivered_backup", "kWh"): 0.0,
                ("energy_delivered_total", "kWh"): 9.19855850069865,
                ("energy_delivered_low_temp", "kWh"): 0.060499586190543804,
                ("energy_charged_during_service", "kWh"): 0,
                ("energy_delivered_H4", "kWh"): 100,
            },
        }

        self.heatbattery.create_service_hot_water_regular(
            heat_battery_data=MagicMock(),
            service_name=service_name,
            cold_feed=MagicMock(),
            controlmin=self.ctrl,
            controlmax=self.ctrl,
        )

        for _ in self.simtime:
            self.heatbattery._HeatBattery__demand_energy(
                service_name=service_name,
                service_type=HeatingServiceType.DOMESTIC_HOT_WATER_REGULAR,
                energy_output_required=100,
                temp_return_feed=40,
                temp_output=55.0,
                service_on=True,
                update_heat_source_state=True,
            )

            self.heatbattery.timestep_end()

        results_per_timestep, results_annual = self.heatbattery.output_detailed_results(
            hot_water_energy_output=[100]
        )

        self.assertEqual(results_per_timestep.keys(), expected_results_per_timestep.keys())
        self.assertEqual(results_annual.keys(), results_annual.keys())

        for key in expected_results_per_timestep.keys():
            self.assertEqual(
                results_per_timestep[key].keys(), expected_results_per_timestep[key].keys()
            )
            for value in expected_results_per_timestep[key]:
                self.assertEqual(
                    results_per_timestep[key][value], expected_results_per_timestep[key][value]
                )

        for key in expected_results_annual.keys():
            self.assertEqual(results_annual[key].keys(), expected_results_annual[key].keys())
            for value in expected_results_annual[key]:
                self.assertEqual(results_annual[key][value], expected_results_annual[key][value])

    def test_output_detailed_results_space(self):
        """Test that output_detailed_results returns the correct value with a space service type"""
        self.simtime = SimulationTime(starttime=0, endtime=2, step=1)

        self.ctrl_true = SetpointTimeControl(
            schedule=[21, 20], simulation_time=self.simtime, start_day=0, time_series_step=2
        )

        self.heatbattery = HeatBattery(
            heat_battery_dict=self.heat_dict,
            charge_control=self.ctrl,
            energy_supply=self.energysupply,
            energy_supply_conn=self.energysupplyconn,
            simulation_time=self.simtime,
            ext_cond=self.extcond,
            n_zones=8,
            hb_time_step=20,
            minimum_time_required_to_run=120,
            output_detailed_results=True,
        )

        service_name = "new_service"

        expected_results_per_timestep = {
            "auxiliary": {
                ("battery_losses", "kWh"): [0.1, 0.1],
                ("energy_aux", "kWh"): [0.04576988888888889, 0.02440988888888889],
                ("Temps_after_losses0", "degC"): [38.820445855997, 37.65152023806077],
                ("Temps_after_losses1", "degC"): [38.8204572824464, 37.646291909236616],
                ("Temps_after_losses2", "degC"): [38.82080642079071, 37.64398128462821],
                ("Temps_after_losses3", "degC"): [38.8296999723795, 37.65144926083802],
                ("Temps_after_losses4", "degC"): [39.034679962724795, 37.853939536503674],
                ("Temps_after_losses5", "degC"): [43.478593735809916, 42.25839459597332],
                ("Temps_after_losses6", "degC"): [57.61395867265822, 57.58106402363985],
                ("Temps_after_losses7", "degC"): [58.293983020604955, 58.26274413179798],
                ("total_charge", "kWh"): [0.0, 0.0],
                ("end_of_timestep_charge", "kWh"): [0.0, 0.0],
                ("hb_after_only_charge_zone_temp0", "degC"): [38.820445855997, 37.65152023806077],
                ("hb_after_only_charge_zone_temp1", "degC"): [38.8204572824464, 37.646291909236616],
                ("hb_after_only_charge_zone_temp2", "degC"): [38.82080642079071, 37.64398128462821],
                ("hb_after_only_charge_zone_temp3", "degC"): [38.8296999723795, 37.65144926083802],
                ("hb_after_only_charge_zone_temp4", "degC"): [
                    39.034679962724795,
                    37.853939536503674,
                ],
                ("hb_after_only_charge_zone_temp5", "degC"): [
                    43.478593735809916,
                    42.25839459597332,
                ],
                ("hb_after_only_charge_zone_temp6", "degC"): [57.61395867265822, 57.58106402363985],
                ("hb_after_only_charge_zone_temp7", "degC"): [
                    58.293983020604955,
                    58.26274413179798,
                ],
            },
            "new_service": {
                ("current_hb_power", "kW"): [15.323836465763602, 0.0],
                ("energy_charged_during_service", "kWh"): [0, 0],
                ("energy_delivered_backup", "kWh"): [0.0, 0.0],
                ("energy_delivered_H4", "kWh"): [9.19855850069865, 0.0],
                ("energy_delivered_HB", "kWh"): [9.19855850069865, 0],
                ("energy_delivered_low_temp", "kWh"): [0.05784055632343514, 0.0026590298671086633],
                ("energy_delivered_total", "kWh"): [9.19855850069865, 0.0],
                ("energy_left_in_pipe", "kWh"): [0.0, 0.0],
                ("energy_output_required", "kWh"): [100, 100],
                ("hb_zone_temperatures0", "degC"): [40.00000024656057, 38.831074628624336],
                ("hb_zone_temperatures1", "degC"): [40.000011673009965, 38.82584629980018],
                ("hb_zone_temperatures2", "degC"): [40.00036081135428, 38.82353567519178],
                ("hb_zone_temperatures3", "degC"): [40.00925436294307, 38.83100365140159],
                ("hb_zone_temperatures4", "degC"): [40.21423435328836, 39.03349392706724],
                ("hb_zone_temperatures5", "degC"): [44.65814812637348, 43.43794898653689],
                ("hb_zone_temperatures6", "degC"): [57.64318656906156, 57.61029192004319],
                ("hb_zone_temperatures7", "degC"): [58.323210917008296, 58.29197202820132],
                ("service_name", None): ["new_service", "new_service"],
                ("service_on", None): [True, True],
                ("service_type", None): [HeatingServiceType.SPACE, HeatingServiceType.SPACE],
                ("temp_inlet", "degC"): [40, 40],
                ("temp_output", "degC"): [55.0, 55.0],
                ("temperature_left_in_pipe", "degC"): [0.0, 0.0],
                ("time_running", "secs"): [2161, 1],
            },
        }

        expected_results_annual = {
            "Overall": {
                ("energy_charged_during_service", "kWh"): 0.0,
                ("energy_delivered_H4", "kWh"): 9.19855850069865,
                ("energy_delivered_HB", "kWh"): 9.19855850069865,
                ("energy_delivered_backup", "kWh"): 0.0,
                ("energy_delivered_low_temp", "kWh"): 0.060499586190543804,
                ("energy_delivered_total", "kWh"): 9.19855850069865,
                ("energy_left_in_pipe", "kWh"): 0.0,
                ("energy_output_required", "kWh"): 200.0,
                ("time_running", "secs"): 2162.0,
            },
            "auxiliary": {
                ("battery_losses", "kWh"): 0.2,
                ("end_of_timestep_charge", "kWh"): 0.0,
                ("energy_aux", "kWh"): 0.07017977777777779,
                ("total_charge", "kWh"): 0.0,
            },
            "new_service": {
                ("energy_charged_during_service", "kWh"): 0,
                ("energy_delivered_H4", "kWh"): 9.19855850069865,
                ("energy_delivered_HB", "kWh"): 9.19855850069865,
                ("energy_delivered_backup", "kWh"): 0.0,
                ("energy_delivered_low_temp", "kWh"): 0.060499586190543804,
                ("energy_delivered_total", "kWh"): 9.19855850069865,
                ("energy_left_in_pipe", "kWh"): 0.0,
                ("energy_output_required", "kWh"): 200,
                ("time_running", "secs"): 2162,
            },
        }

        self.heatbattery.create_service_hot_water_regular(
            heat_battery_data=MagicMock(),
            service_name=service_name,
            cold_feed=MagicMock(),
            controlmin=self.ctrl,
            controlmax=self.ctrl,
        )

        for _ in self.simtime:
            self.heatbattery._HeatBattery__demand_energy(
                service_name=service_name,
                service_type=HeatingServiceType.SPACE,
                energy_output_required=100,
                temp_return_feed=40,
                temp_output=55.0,
                service_on=True,
                update_heat_source_state=True,
            )

            self.heatbattery.timestep_end()

        results_per_timestep, results_annual = self.heatbattery.output_detailed_results(
            hot_water_energy_output=[100]
        )

        self.assertEqual(results_per_timestep.keys(), expected_results_per_timestep.keys())
        self.assertEqual(results_annual.keys(), results_annual.keys())

        for key in expected_results_per_timestep.keys():
            self.assertEqual(
                results_per_timestep[key].keys(), expected_results_per_timestep[key].keys()
            )
            for value in expected_results_per_timestep[key]:
                self.assertEqual(
                    results_per_timestep[key][value], expected_results_per_timestep[key][value]
                )

        for key in expected_results_annual.keys():
            self.assertEqual(results_annual[key].keys(), expected_results_annual[key].keys())
            for value in expected_results_annual[key]:
                self.assertEqual(results_annual[key][value], expected_results_annual[key][value])

    def test_demand_energy_low_temp_minimum_run_coverage(self):
        # Create a fresh heat battery
        self.simtime = SimulationTime(starttime=0, endtime=2, step=1)
        self.energysupply = EnergySupply(fuel_type="mains_gas", simulation_time=self.simtime)
        self.energysupplyconn = self.energysupply.connection(end_user_name="WaterHeating")

        self.heatbattery = HeatBattery(
            heat_battery_dict=self.heat_dict,
            charge_control=self.ctrl,
            energy_supply=self.energysupply,
            energy_supply_conn=self.energysupplyconn,
            simulation_time=self.simtime,
            ext_cond=self.extcond,
            n_zones=8,
            hb_time_step=5,  # Small time step
            minimum_time_required_to_run=120,  # Large minimum time
        )

        # Set all zones to high temperature
        self.heatbattery._HeatBattery__zone_temp_C_dist_initial = [50.2] * 8

        self.heatbattery._HeatBattery__create_service_connection(service_name="test_service")

        # Very small energy demand that will be satisfied in first loop iteration
        # But will need to continue running to meet minimum time
        self.heatbattery._HeatBattery__demand_energy(
            service_name="test_service",
            service_type=HeatingServiceType.DOMESTIC_HOT_WATER_REGULAR,
            energy_output_required=0.1,  # Tiny energy demand
            temp_return_feed=40.0,
            temp_output=50.0,  # easily met
            service_on=True,
            time_start=0.0,
            update_heat_source_state=True,
        )

        # Check that minimum time was enforced
        service_result = self.heatbattery._HeatBattery__service_results[-1]
        self.assertEqual(service_result["time_running"], 120)

    def test_timestep_end_with_uncalled_services(self):
        """Test that timestep_end correctly handles services that weren't called in a timestep"""
        self.simtime = SimulationTime(0, 2, 1)

        self.heatbattery = HeatBattery(
            heat_battery_dict=self.heat_dict,
            charge_control=self.ctrl,
            energy_supply=self.energysupply,
            energy_supply_conn=self.energysupplyconn,
            simulation_time=self.simtime,
            ext_cond=self.extcond,
            n_zones=8,
            hb_time_step=20,
            minimum_time_required_to_run=120,
            output_detailed_results=True,  # Enable detailed results
        )

        # Create three services
        service1 = "water_heating"
        service2 = "space_heating_zone1"
        service3 = "space_heating_zone2"

        self.heatbattery._HeatBattery__create_service_connection(service_name=service1)
        self.heatbattery._HeatBattery__create_service_connection(service_name=service2)
        self.heatbattery._HeatBattery__create_service_connection(service_name=service3)

        # Set up pipe energy for services
        self.heatbattery._HeatBattery__pipe_energy[service1] = {"energy": 1.5, "temperature": 45.0}
        self.heatbattery._HeatBattery__pipe_energy[service2] = {"energy": 2.0, "temperature": 50.0}
        self.heatbattery._HeatBattery__pipe_energy[service3] = {"energy": 0.5, "temperature": 40.0}

        # In timestep 1: Call only service1 and service3 (skip service2)
        self.heatbattery._HeatBattery__demand_energy(
            service_name=service1,
            service_type=HeatingServiceType.DOMESTIC_HOT_WATER_REGULAR,
            energy_output_required=5.0,
            temp_return_feed=40.0,
            temp_output=55.0,
            service_on=True,
            time_start=0.0,
            update_heat_source_state=True,
        )

        self.heatbattery._HeatBattery__demand_energy(
            service_name=service3,
            service_type=HeatingServiceType.SPACE,
            energy_output_required=3.0,
            temp_return_feed=35.0,
            temp_output=50.0,
            service_on=True,
            time_start=0.0,
            update_heat_source_state=True,
        )

        # Call timestep_end
        self.heatbattery.timestep_end()

        # Check that detailed results were created
        self.assertEqual(len(self.heatbattery._HeatBattery__detailed_results), 1)
        timestep_results = self.heatbattery._HeatBattery__detailed_results[0]

        # Should have 3 service results + 1 auxiliary result = 4 total
        self.assertEqual(len(timestep_results), 4)

        # Check service1 (was called)
        self.assertEqual(timestep_results[0]["service_name"], service1)
        self.assertEqual(
            timestep_results[0]["service_type"], HeatingServiceType.DOMESTIC_HOT_WATER_REGULAR
        )
        self.assertTrue(timestep_results[0]["service_on"])
        self.assertGreater(timestep_results[0]["time_running"], 0)

        # Check service2 (was NOT called - should have placeholder values)
        self.assertEqual(timestep_results[1]["service_name"], service2)
        self.assertIsNone(timestep_results[1]["service_type"])
        self.assertFalse(timestep_results[1]["service_on"])
        self.assertEqual(timestep_results[1]["energy_output_required"], 0.0)
        self.assertEqual(timestep_results[1]["time_running"], 0.0)
        self.assertEqual(timestep_results[1]["energy_delivered_HB"], 0.0)
        self.assertEqual(timestep_results[1]["energy_left_in_pipe"], 2.0)  # From pipe_energy
        self.assertEqual(timestep_results[1]["temperature_left_in_pipe"], 50.0)  # From pipe_energy
        self.assertEqual(timestep_results[1]["current_hb_power"], 0.0)

        # Check service3 (was called)
        self.assertEqual(timestep_results[2]["service_name"], service3)
        self.assertEqual(timestep_results[2]["service_type"], HeatingServiceType.SPACE)
        self.assertTrue(timestep_results[2]["service_on"])
        self.assertGreater(timestep_results[2]["time_running"], 0)

        # Check auxiliary results (last entry)
        self.assertIn("energy_aux", timestep_results[3])
        self.assertIn("battery_losses", timestep_results[3])
        self.assertIn("Temps_after_losses", timestep_results[3])
        self.assertIn("total_charge", timestep_results[3])
        self.assertIn("end_of_timestep_charge", timestep_results[3])
        self.assertIn("hb_after_only_charge_zone_temp", timestep_results[3])

        # In timestep 2: Call only service2 (skip service1 and service3)
        self.heatbattery._HeatBattery__demand_energy(
            service_name=service2,
            service_type=HeatingServiceType.SPACE,
            energy_output_required=4.0,
            temp_return_feed=38.0,
            temp_output=52.0,
            service_on=True,
            time_start=0.0,
            update_heat_source_state=True,
        )

        self.heatbattery.timestep_end()

        # Check second timestep results
        self.assertEqual(len(self.heatbattery._HeatBattery__detailed_results), 2)
        timestep2_results = self.heatbattery._HeatBattery__detailed_results[1]

        # service1 should have placeholder values this time
        self.assertEqual(timestep2_results[0]["service_name"], service1)
        self.assertIsNone(timestep2_results[0]["service_type"])
        self.assertFalse(timestep2_results[0]["service_on"])
        self.assertEqual(timestep2_results[0]["time_running"], 0.0)

        # service2 should have actual values
        self.assertEqual(timestep2_results[1]["service_name"], service2)
        self.assertEqual(timestep2_results[1]["service_type"], HeatingServiceType.SPACE)
        self.assertTrue(timestep2_results[1]["service_on"])
        self.assertGreater(timestep2_results[1]["time_running"], 0)

        # service3 should have placeholder values
        self.assertEqual(timestep2_results[2]["service_name"], service3)
        self.assertIsNone(timestep2_results[2]["service_type"])
        self.assertFalse(timestep2_results[2]["service_on"])
        self.assertEqual(timestep2_results[2]["time_running"], 0.0)

    def test_timestep_end_no_services_called(self):
        """Test timestep_end when no services are called but services are registered"""
        self.simtime = SimulationTime(0, 1, 1)

        self.heatbattery = HeatBattery(
            heat_battery_dict=self.heat_dict,
            charge_control=self.ctrl,
            energy_supply=self.energysupply,
            energy_supply_conn=self.energysupplyconn,
            simulation_time=self.simtime,
            ext_cond=self.extcond,
            n_zones=8,
            hb_time_step=20,
            minimum_time_required_to_run=120,
            output_detailed_results=True,
        )

        # Create services but don't call them
        service1 = "water_heating"
        service2 = "space_heating"

        self.heatbattery._HeatBattery__create_service_connection(service_name=service1)
        self.heatbattery._HeatBattery__create_service_connection(service_name=service2)

        # Call timestep_end without calling any services
        self.heatbattery.timestep_end()

        # Check that detailed results were created with placeholder entries
        self.assertEqual(len(self.heatbattery._HeatBattery__detailed_results), 1)
        timestep_results = self.heatbattery._HeatBattery__detailed_results[0]

        # Should have 2 service results + 1 auxiliary result = 3 total
        self.assertEqual(len(timestep_results), 3)

        # Both services should have placeholder values
        for i in range(2):
            self.assertIn("service_name", timestep_results[i])
            self.assertIsNone(timestep_results[i]["service_type"])
            self.assertFalse(timestep_results[i]["service_on"])
            self.assertEqual(timestep_results[i]["energy_output_required"], 0.0)
            self.assertEqual(timestep_results[i]["time_running"], 0.0)
            self.assertEqual(timestep_results[i]["energy_delivered_HB"], 0.0)
            self.assertEqual(timestep_results[i]["current_hb_power"], 0.0)

    def test_timestep_end_mixed_services_with_pipe_energy(self):
        """Test timestep_end handling of pipe energy for uncalled services"""
        self.simtime = SimulationTime(starttime=0, endtime=1, step=1)

        self.heatbattery = HeatBattery(
            heat_battery_dict=self.heat_dict,
            charge_control=self.ctrl,
            energy_supply=self.energysupply,
            energy_supply_conn=self.energysupplyconn,
            simulation_time=self.simtime,
            ext_cond=self.extcond,
            n_zones=8,
            hb_time_step=20,
            minimum_time_required_to_run=120,
            output_detailed_results=True,
        )

        # Create a service without pre-existing pipe energy
        service_no_pipe = "service_without_pipe_energy"
        self.heatbattery._HeatBattery__create_service_connection(service_name=service_no_pipe)

        # Don't set pipe energy for this service - test the .get() fallback

        # Call timestep_end without calling the service
        self.heatbattery.timestep_end()

        # Check that the service has default pipe energy values (0.0)
        timestep_results = self.heatbattery._HeatBattery__detailed_results[0]
        self.assertEqual(timestep_results[0]["service_name"], service_no_pipe)
        self.assertEqual(timestep_results[0]["energy_left_in_pipe"], 0.0)
        self.assertEqual(timestep_results[0]["temperature_left_in_pipe"], 0.0)
