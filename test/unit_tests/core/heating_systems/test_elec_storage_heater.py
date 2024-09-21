import unittest
from unittest.mock import Mock
import numpy as np
from core.heating_systems.elec_storage_heater import ElecStorageHeater, AirFlowType, OutputMode

class TestElecStorageHeater(unittest.TestCase):

    def setUp(self):
        self.mock_zone = Mock()
        self.mock_zone.temp_internal_air.return_value = 20.0
        self.mock_zone.setpnt_init.return_value = 21.0
        
        self.mock_energy_supply_conn = Mock()
        self.mock_simulation_time = Mock()
        self.mock_simulation_time.timestep.return_value = 1.0
        self.mock_simulation_time.current_hour.return_value = 12
        self.mock_simulation_time.index.return_value = 1
        
        self.mock_control = Mock()
        self.mock_charge_control = Mock()
        self.mock_charge_control.logic_type.return_value = "AUTOMATIC"
        self.mock_charge_control.target_charge.return_value = 0.8
        
        self.ESH_min_output = [[0.0, 0.0], [0.5, 0.02], [1.0, 0.05] ]
        self.ESH_max_output = [[0.0, 0.0], [0.5, 1.5], [1.0, 3.0] ]
        
        self.heater = ElecStorageHeater(
            pwr_in=3.5,  # kW
            rated_power_instant=2.5,  # kW
            storage_capacity=10.0,  # kWh
            air_flow_type='fan-assisted',
            frac_convective=0.7,
            fan_pwr=0.1,  # W
            n_units=1,
            zone=self.mock_zone,
            energy_supply_conn=self.mock_energy_supply_conn,
            simulation_time=self.mock_simulation_time,
            control=self.mock_control,
            charge_control=self.mock_charge_control,
            ESH_min_output=self.ESH_min_output,
            ESH_max_output=self.ESH_max_output,
            ext_cond=None
        )

        self.heater._ElecStorageHeater__state_of_charge = 0.5

    def test_initialisation(self):
        """Test that the ElecStorageHeater is initialised correctly."""
        self.assertEqual(self.heater._ElecStorageHeater__pwr_in, 3.5)
        self.assertEqual(self.heater._ElecStorageHeater__storage_capacity, 10.0)
        self.assertIsInstance(self.heater._ElecStorageHeater__air_flow_type, AirFlowType)
        self.assertEqual(self.heater._ElecStorageHeater__air_flow_type, AirFlowType.FAN_ASSISTED)

    def test_energy_output_min(self):
        """Test minimum energy output calculation."""
        min_energy_output = self.heater.energy_output_min()
        self.assertAlmostEqual(min_energy_output, 0.028922146787848574)  # Expected min output is 0.02 kWh

    def test_energy_output_max(self):
        """Test maximum energy output calculation."""
        max_energy_output = self.heater._ElecStorageHeater__energy_output_max()
        energy, time_used, __, __ = max_energy_output
        self.assertAlmostEqual(energy, 1.7040912035887112)  # Expected max output is 1.5 kWh

    def test_electric_charge(self):
        """Test electric charge calculation."""
        self.mock_simulation_time.index.return_value = 1
        pwr_required = self.heater._ElecStorageHeater__electric_charge(time=1.0)
        self.assertAlmostEqual(pwr_required, 3.0)

    def test_demand_energy(self):
        """Test demand energy functionality."""
        energy_delivered = self.heater.demand_energy(5.0)
        self.assertAlmostEqual(energy_delivered, 4.204091203588711)

    def test_invalid_air_flow_type(self):
        """Test invalid air flow type."""
        with self.assertRaises(SystemExit):
            ElecStorageHeater(
                pwr_in=3.5,
                rated_power_instant=2.5,
                storage_capacity=10.0,
                air_flow_type='invalid-type',  # Invalid airflow type
                frac_convective=0.7,
                fan_pwr=0.1,
                n_units=1,
                zone=self.mock_zone,
                energy_supply_conn=self.mock_energy_supply_conn,
                simulation_time=self.mock_simulation_time,
                control=self.mock_control,
                charge_control=self.mock_charge_control,
                ESH_min_output=self.ESH_min_output,
                ESH_max_output=self.ESH_max_output,
                ext_cond=None
            )

if __name__ == "__main__":
    unittest.main()
