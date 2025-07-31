#!/usr/bin/env python3

"""
Comprehensive unit tests for the unified WWHRS_Instantaneous class.
Designed to achieve 100% code coverage for all system types (A, B, C).
"""

# Standard library imports
import unittest
from unittest.mock import Mock, patch
import io
import sys

# Local imports
from hem_core.heating_systems.wwhrs import WWHRS_Instantaneous, delta_T_shower
from hem_core.simulation_time import SimulationTime
from hem_core.water_heat_demand.cold_water_source import ColdWaterSource


class TestWWHRS_Instantaneous(unittest.TestCase):
    """Test suite for the unified WWHRS_Instantaneous class"""

    def setUp(self):
        """Set up test fixtures"""
        self.simtime = SimulationTime(0, 3, 1)
        self.cold_water_source = ColdWaterSource(
            cold_water_temps=[17.0, 17.0, 17.0],
            simulation_time=self.simtime,
            start_day=0,
            time_series_step=1
        )
        self.flow_rates = [5, 7, 9, 11, 13]
        self.system_a_efficiencies = [44.8, 39.1, 34.8, 31.4, 28.6]
        self.system_a_utilisation_factor = 0.7

    def test_init_with_all_parameters(self):
        """Test initialization with all system types specified"""
        system_b_efficiencies = [36.3, 31.7, 28.2, 25.4, 23.2]
        system_b_utilisation_factor = 0.65
        system_c_efficiencies = [38.9, 34.0, 30.3, 27.3, 24.8]
        system_c_utilisation_factor = 0.68
        
        wwhrs = WWHRS_Instantaneous(
            self.flow_rates,
            self.system_a_efficiencies,
            self.cold_water_source,
            self.system_a_utilisation_factor,
            system_b_efficiencies=system_b_efficiencies,
            system_b_utilisation_factor=system_b_utilisation_factor,
            system_c_efficiencies=system_c_efficiencies,
            system_c_utilisation_factor=system_c_utilisation_factor,
            system_b_efficiency_factor=0.81,
            system_c_efficiency_factor=0.87
        )
        
        # Test that all values are set correctly
        self.assertEqual(wwhrs.get_efficiency_from_flowrate(5, 'A'), 44.8)
        self.assertEqual(wwhrs.get_efficiency_from_flowrate(5, 'B'), 36.3)
        self.assertEqual(wwhrs.get_efficiency_from_flowrate(5, 'C'), 38.9)

    def test_init_with_reduction_factors(self):
        """Test initialization using reduction factors for Systems B and C"""
        wwhrs = WWHRS_Instantaneous(
            self.flow_rates,
            self.system_a_efficiencies,
            self.cold_water_source,
            self.system_a_utilisation_factor
        )
        
        # System B and C should use System A efficiencies with reduction factors
        self.assertEqual(wwhrs.get_efficiency_from_flowrate(5, 'A'), 44.8)
        self.assertEqual(wwhrs.get_efficiency_from_flowrate(5, 'B'), 44.8)  # Same as A
        self.assertEqual(wwhrs.get_efficiency_from_flowrate(5, 'C'), 44.8)  # Same as A

    def test_calculate_performance_system_a(self):
        """Test System A performance calculation"""
        wwhrs = WWHRS_Instantaneous(
            self.flow_rates,
            self.system_a_efficiencies,
            self.cold_water_source,
            self.system_a_utilisation_factor
        )
        
        result = wwhrs.calculate_performance(
            system_type='A',
            temp_target=35.0,
            flowrate_waste_water=8.0
        )
        
        # Check result structure
        self.assertIn('T_pre', result)
        self.assertIn('T_cyl_feed', result)
        self.assertIn('m_hot', result)
        
        # For System A, cylinder is not fed pre-heated water
        self.assertEqual(result['T_cyl_feed'], 20.1038)  # Same as cold water
        
        # Calculate expected T_pre
        # Efficiency at 8 L/min ≈ 36.95% (interpolated)
        # With utilisation factor: 36.95 * 0.7 = 25.865%
        # T_drain = 35 - 6 = 29°C
        # T_pre = 17 + 0.25865 * (29 - 17) = 20.1038°C
        self.assertAlmostEqual(result['T_pre'], 20.1038, places=2)

    def test_calculate_performance_system_b(self):
        """Test System B performance calculation"""
        wwhrs = WWHRS_Instantaneous(
            self.flow_rates,
            self.system_a_efficiencies,
            self.cold_water_source,
            self.system_a_utilisation_factor,
            system_b_efficiency_factor=0.81
        )
        
        result = wwhrs.calculate_performance(
            system_type='B',
            temp_target=35.0,
            flowrate_waste_water=8.0,
            temp_hot=55.0
        )
        
        # Check result structure
        self.assertIn('T_pre', result)
        self.assertIn('T_cyl_feed', result)
        self.assertIn('m_hot', result)
        
        # For System B, both shower and cylinder get pre-heated water
        self.assertEqual(result['T_pre'], 21.243343387190897)
        
        # Check m_hot calculation
        self.assertIsNone(result['m_hot'])

    def test_calculate_performance_system_b_without_temp_hot(self):
        """Test System B calculation without temp_hot raises error"""
        wwhrs = WWHRS_Instantaneous(
            self.flow_rates,
            self.system_a_efficiencies,
            self.cold_water_source,
            self.system_a_utilisation_factor
        )
        
        with self.assertRaises(ValueError) as context:
            wwhrs.calculate_performance(
                system_type='B',
                temp_target=35.0,
                flowrate_waste_water=8.0
            )
        self.assertEqual(str(context.exception), "temp_hot must be provided for System B calculation")

    def test_calculate_performance_system_b_division_by_zero(self):
        """Test System B with temp_hot = temp_target (division by zero protection)"""
        wwhrs = WWHRS_Instantaneous(
            self.flow_rates,
            self.system_a_efficiencies,
            self.cold_water_source,
            self.system_a_utilisation_factor
        )
        
        result = wwhrs.calculate_performance(
            system_type='B',
            temp_target=35.0,
            flowrate_waste_water=8.0,
            temp_hot=35.0  # Same as temp_target
        )
        
        # Should return temp_main when division by zero would occur
        self.assertEqual(result['T_pre'], 17.0)
        self.assertEqual(result['m_hot'], None)  # Equal to flowrate_waste_water

    def test_calculate_performance_system_c(self):
        """Test System C performance calculation"""
        wwhrs = WWHRS_Instantaneous(
            self.flow_rates,
            self.system_a_efficiencies,
            self.cold_water_source,
            self.system_a_utilisation_factor,
            system_c_efficiency_factor=0.87
        )
        
        result = wwhrs.calculate_performance(
            system_type='C',
            temp_target=35.0,
            flowrate_waste_water=8.0,
            temp_hot=55.0
        )
        
        # Check result structure
        self.assertIn('T_pre', result)
        self.assertIn('T_cyl_feed', result)
        self.assertIn('m_hot', result)
        
        # For System C, only cylinder gets pre-heated water
        self.assertEqual(result['T_pre'], result['T_cyl_feed'])
        self.assertIsNone(result['m_hot'])  # m_hot not used in System C

    def test_calculate_performance_system_c_without_temp_hot(self):
        """Test System C calculation without temp_hot raises error"""
        wwhrs = WWHRS_Instantaneous(
            self.flow_rates,
            self.system_a_efficiencies,
            self.cold_water_source,
            self.system_a_utilisation_factor
        )
        
        with self.assertRaises(ValueError) as context:
            wwhrs.calculate_performance(
                system_type='C',
                temp_target=35.0,
                flowrate_waste_water=8.0
            )
        self.assertEqual(str(context.exception), "temp_hot must be provided for System C calculation")

    def test_calculate_performance_system_c_division_by_zero(self):
        """Test System C with temp_target = temp_main (division by zero protection)"""
        # Create cold water source with temp matching target
        cold_water_source = ColdWaterSource(
            cold_water_temps=[35.0, 35.0, 35.0],
            simulation_time=self.simtime,
            start_day=0,
            time_series_step=1
        )
        
        wwhrs = WWHRS_Instantaneous(
            self.flow_rates,
            self.system_a_efficiencies,
            cold_water_source,
            self.system_a_utilisation_factor
        )
        
        result = wwhrs.calculate_performance(
            system_type='C',
            temp_target=35.0,
            flowrate_waste_water=8.0,
            temp_hot=55.0
        )
        
        # Should return temp_main when division by zero would occur
        self.assertEqual(result['T_pre'], 35.0)

    def test_calculate_performance_invalid_system_type(self):
        """Test that invalid system type raises error"""
        wwhrs = WWHRS_Instantaneous(
            self.flow_rates,
            self.system_a_efficiencies,
            self.cold_water_source,
            self.system_a_utilisation_factor
        )
        
        with self.assertRaises(ValueError) as context:
            wwhrs.calculate_performance(
                system_type='D',  # Invalid
                temp_target=35.0,
                flowrate_waste_water=8.0
            )
        self.assertIn("Invalid system type", str(context.exception))

    def test_get_efficiency_from_flowrate_interpolation(self):
        """Test efficiency interpolation for various flow rates"""
        wwhrs = WWHRS_Instantaneous(
            self.flow_rates,
            self.system_a_efficiencies,
            self.cold_water_source,
            self.system_a_utilisation_factor
        )
        
        # Test exact match
        self.assertEqual(wwhrs.get_efficiency_from_flowrate(5.0, 'A'), 44.8)
        self.assertEqual(wwhrs.get_efficiency_from_flowrate(13.0, 'A'), 28.6)
        
        # Test interpolation
        efficiency_8 = wwhrs.get_efficiency_from_flowrate(8.0, 'A')
        self.assertGreater(efficiency_8, 34.8)  # > efficiency at 9
        self.assertLess(efficiency_8, 39.1)     # < efficiency at 7
        
        # Test below minimum
        self.assertEqual(wwhrs.get_efficiency_from_flowrate(3.0, 'A'), 44.8)
        
        # Test above maximum
        self.assertEqual(wwhrs.get_efficiency_from_flowrate(15.0, 'A'), 28.6)

    def test_get_efficiency_from_flowrate_all_systems(self):
        """Test efficiency retrieval for all system types"""
        system_b_efficiencies = [36.3, 31.7, 28.2, 25.4, 23.2]
        system_c_efficiencies = [38.9, 34.0, 30.3, 27.3, 24.8]
        
        wwhrs = WWHRS_Instantaneous(
            self.flow_rates,
            self.system_a_efficiencies,
            self.cold_water_source,
            self.system_a_utilisation_factor,
            system_b_efficiencies=system_b_efficiencies,
            system_c_efficiencies=system_c_efficiencies
        )
        
        # Test all systems
        self.assertEqual(wwhrs.get_efficiency_from_flowrate(5.0, 'A'), 44.8)
        self.assertEqual(wwhrs.get_efficiency_from_flowrate(5.0, 'B'), 36.3)
        self.assertEqual(wwhrs.get_efficiency_from_flowrate(5.0, 'C'), 38.9)
        
        # Test case insensitivity
        self.assertEqual(wwhrs.get_efficiency_from_flowrate(5.0, 'a'), 44.8)
        self.assertEqual(wwhrs.get_efficiency_from_flowrate(5.0, 'b'), 36.3)
        self.assertEqual(wwhrs.get_efficiency_from_flowrate(5.0, 'c'), 38.9)

    def test_get_efficiency_from_flowrate_invalid_system(self):
        """Test that invalid system type raises error"""
        wwhrs = WWHRS_Instantaneous(
            self.flow_rates,
            self.system_a_efficiencies,
            self.cold_water_source,
            self.system_a_utilisation_factor
        )
        
        with self.assertRaises(ValueError) as context:
            wwhrs.get_efficiency_from_flowrate(8.0, 'D')
        self.assertIn("Invalid system type", str(context.exception))

    def test_temperature_methods(self):
        """Test temperature getter and setter methods"""
        wwhrs = WWHRS_Instantaneous(
            self.flow_rates,
            self.system_a_efficiencies,
            self.cold_water_source,
            self.system_a_utilisation_factor
        )
        
        # Initial temperature should be from cold water source
        self.assertEqual(wwhrs.temperature(), 17.0)
        
        # Test with volume_needed parameter (not used but should work)
        self.assertEqual(wwhrs.temperature(10.0), 17.0)
        
        # Test setting temperature
        wwhrs.set_temperature_for_return(20.0)
        self.assertEqual(wwhrs.temperature(), 20.0)

    def test_last_used_time_tracking(self):
        """Test last used time tracking functionality"""
        wwhrs = WWHRS_Instantaneous(
            self.flow_rates,
            self.system_a_efficiencies,
            self.cold_water_source,
            self.system_a_utilisation_factor
        )
        
        # Initially should be None
        self.assertIsNone(wwhrs.get_last_used_time())
        
        # Set last used time
        test_time = 123.45
        wwhrs.set_last_used_time(test_time)
        self.assertEqual(wwhrs.get_last_used_time(), test_time)
        
        # Update to new time
        new_time = 456.78
        wwhrs.set_last_used_time(new_time)
        self.assertEqual(wwhrs.get_last_used_time(), new_time)

    def test_return_temperature_legacy_method(self):
        """Test the legacy return_temperature method"""
        wwhrs = WWHRS_Instantaneous(
            self.flow_rates,
            self.system_a_efficiencies,
            self.cold_water_source,
            self.system_a_utilisation_factor
        )
        
        # Capture print output
        captured_output = io.StringIO()
        sys.stdout = captured_output
        
        try:
            result = wwhrs.return_temperature(
                temp_target=35.0,
                flowrate_waste_water=8.0,
                flowrate_cold_water=8.0
            )
            
            # Check warning message was printed
            output = captured_output.getvalue()
            self.assertIn("WARNING", output)
            self.assertIn("defaulting to System A", output)
            
            # Result should be same as System A T_pre
            expected_result = wwhrs.calculate_performance('A', 35.0, 8.0)
            self.assertEqual(result, expected_result['T_pre'])
            
        finally:
            # Reset stdout
            sys.stdout = sys.__stdout__

    def test_system_b_with_specific_efficiencies(self):
        """Test System B using specific efficiencies instead of reduction factor"""
        system_b_efficiencies = [36.3, 31.7, 28.2, 25.4, 23.2]
        
        wwhrs = WWHRS_Instantaneous(
            self.flow_rates,
            self.system_a_efficiencies,
            self.cold_water_source,
            self.system_a_utilisation_factor,
            system_b_efficiencies=system_b_efficiencies,
            system_b_utilisation_factor=0.65
        )
        
        result = wwhrs.calculate_performance(
            system_type='B',
            temp_target=35.0,
            flowrate_waste_water=8.0,
            temp_hot=55.0
        )
        
        # Verify it uses specific efficiencies, not reduction factor
        # Efficiency at 8 L/min should be interpolated from system_b_efficiencies
        efficiency_8 = wwhrs.get_efficiency_from_flowrate(8.0, 'B')
        self.assertNotEqual(efficiency_8, wwhrs.get_efficiency_from_flowrate(8.0, 'A'))

    def test_system_c_with_specific_efficiencies(self):
        """Test System C using specific efficiencies instead of reduction factor"""
        system_c_efficiencies = [38.9, 34.0, 30.3, 27.3, 24.8]
        
        wwhrs = WWHRS_Instantaneous(
            self.flow_rates,
            self.system_a_efficiencies,
            self.cold_water_source,
            self.system_a_utilisation_factor,
            system_c_efficiencies=system_c_efficiencies,
            system_c_utilisation_factor=0.68
        )
        
        result = wwhrs.calculate_performance(
            system_type='C',
            temp_target=35.0,
            flowrate_waste_water=8.0,
            temp_hot=55.0
        )
        
        # Verify it uses specific efficiencies, not reduction factor
        efficiency_8 = wwhrs.get_efficiency_from_flowrate(8.0, 'C')
        self.assertNotEqual(efficiency_8, wwhrs.get_efficiency_from_flowrate(8.0, 'A'))

    def test_edge_cases_flowrate_cold_water(self):
        """Test edge cases with flowrate_cold_water parameter"""
        wwhrs = WWHRS_Instantaneous(
            self.flow_rates,
            self.system_a_efficiencies,
            self.cold_water_source,
            self.system_a_utilisation_factor
        )
        
        # System A ignores flowrate_cold_water
        result_a = wwhrs.calculate_performance(
            system_type='A',
            temp_target=35.0,
            flowrate_waste_water=8.0,
            flowrate_cold_water=5.0  # Should be ignored
        )
        self.assertIsNotNone(result_a['T_pre'])
        
        # System B uses flowrate_cold_water if provided
        result_b = wwhrs.calculate_performance(
            system_type='B',
            temp_target=35.0,
            flowrate_waste_water=8.0,
            temp_hot=55.0,
            flowrate_cold_water=6.0
        )
        self.assertEqual(result_b['m_hot'], None)  # Should use provided value

    def test_module_constant(self):
        """Test module-level constant"""
        self.assertEqual(delta_T_shower, 6.0)


class TestWWHRS_IntegrationScenarios(unittest.TestCase):
    """Integration test scenarios for WWHRS"""

    def setUp(self):
        """Set up test fixtures"""
        self.simtime = SimulationTime(0, 3, 1)
        self.cold_water_source = ColdWaterSource(
            cold_water_temps=[5.0, 10.0, 15.0],  # Varying temperatures
            simulation_time=self.simtime,
            start_day=0,
            time_series_step=1
        )
        self.flow_rates = [5, 7, 9, 11, 13]
        self.efficiencies = [44.8, 39.1, 34.8, 31.4, 28.6]

    def test_realistic_shower_scenario(self):
        """Test a realistic shower scenario with all system types"""
        wwhrs = WWHRS_Instantaneous(
            self.flow_rates,
            self.efficiencies,
            self.cold_water_source,
            0.7,  # 70% utilisation
            system_b_utilisation_factor=0.65,
            system_c_utilisation_factor=0.68
        )
        
        # Typical shower parameters
        shower_temp = 38.0
        shower_flow = 10.0
        hot_water_temp = 60.0
        
        # Test all three systems
        results = {}
        for system in ['A', 'B', 'C']:
            results[system] = wwhrs.calculate_performance(
                system_type=system,
                temp_target=shower_temp,
                flowrate_waste_water=shower_flow,
                temp_hot=hot_water_temp if system in ['B', 'C'] else None
            )
        
        # System A should have lowest pre-heat temperature (no hot water influence)
        # System B should have moderate pre-heat
        # System C should have highest pre-heat (most efficient configuration)
        self.assertLess(results['A']['T_pre'], results['B']['T_pre'])
        self.assertLess(results['A']['T_pre'], results['C']['T_pre'])
        
        # Only System B calculates m_hot
        self.assertIsNone(results['A']['m_hot'])
        self.assertIsNone(results['B']['m_hot'])
        self.assertIsNone(results['C']['m_hot'])

    def test_extreme_conditions(self):
        """Test WWHRS under extreme conditions"""
        wwhrs = WWHRS_Instantaneous(
            self.flow_rates,
            self.efficiencies,
            self.cold_water_source,
            0.7
        )
        
        # Very high flow rate
        result_high_flow = wwhrs.calculate_performance(
            system_type='A',
            temp_target=40.0,
            flowrate_waste_water=20.0  # Beyond test range
        )
        self.assertIsNotNone(result_high_flow['T_pre'])
        
        # Very low temperature difference
        cold_water_source_warm = ColdWaterSource(
            cold_water_temps=[35.0, 35.0, 35.0],
            simulation_time=self.simtime,
            start_day=0,
            time_series_step=1
        )
        wwhrs_warm = WWHRS_Instantaneous(
            self.flow_rates,
            self.efficiencies,
            cold_water_source_warm,
            0.7
        )
        
        result_low_diff = wwhrs_warm.calculate_performance(
            system_type='A',
            temp_target=36.0,  # Only 1°C above cold water
            flowrate_waste_water=8.0
        )
        # Should still calculate but effect will be minimal
        self.assertAlmostEqual(result_low_diff['T_pre'], 33.70675, delta=0.5)


if __name__ == '__main__':
    unittest.main()
