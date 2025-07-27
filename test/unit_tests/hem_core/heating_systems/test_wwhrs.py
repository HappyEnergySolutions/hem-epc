#!/usr/bin/env python3

"""
This module contains unit tests for the heat_battery module
"""

# Standard library imports
import unittest

# Local imports
from hem_core.heating_systems.wwhrs import *
from hem_core.simulation_time import SimulationTime
from hem_core.water_heat_demand.cold_water_source import ColdWaterSource

class TestWWHRS_InstantaneousSystemB(unittest.TestCase):

    def setUp(self):
        self.simtime = SimulationTime(0, 3, 1)
        self.cold_water_source = ColdWaterSource(cold_water_temps = [17.0,17.0,17.0],
                                                 simulation_time = self.simtime, 
                                                 start_day = 0,
                                                 time_series_step = 1            
                                                  )
        self.flow_rates = [5, 7, 9, 11, 13]
        self.efficiencies = [44.8, 39.1, 34.8, 31.4, 28.6]
        self.utilisation_factor = 0.7
        
        self.wwhrsb = WWHRS_InstantaneousSystemB(self.flow_rates, 
                                                 self.efficiencies,
                                                 self.cold_water_source, 
                                                 self.utilisation_factor)
        
    def test_return_temperature(self):
        '''Check the return temperature of cold water'''
        # Test as outline in Technical Recommendations parameters
        # System B applies efficiency reduction factor of ~0.81
        # temp = η × U_F × (T_drain - T_main) / (T_hot - T_shower)
        # T_pre = (T_main + T_hot × temp) / (1 + temp)
        
        temp_shower = 35.0
        temp_hot = 55.0
        flowrate = 8.0
        
        result = self.wwhrsb.return_temperature(temp_target = temp_shower,
                                              flowrate_waste_water = flowrate, 
                                              flowrate_cold_water = flowrate,
                                              temp_hot = temp_hot)
        
        # Calculate expected value
        # Efficiency at 8 L/min = 36.95% (interpolated)
        # With System B factor (0.81) and utilisation factor (0.7): 36.95 * 0.81 * 0.7 = 20.95%
        # T_drain = 35 - 6 = 29°C
        # temp = 0.2095 * (29 - 17) / (55 - 35) = 0.1257
        # T_pre = (17 + 55 * 0.1257) / (1 + 0.1257) = 21.243343387190897°C
        
        self.assertAlmostEqual(result, 21.243343387190897, places=2)
        
    def test_get_efficiency_from_flowrate(self):
        ''' Check the interpolated efficiency from the flowrate of waste water'''
        
        self.assertAlmostEqual(self.wwhrsb.get_efficiency_from_flowrate(flowrate = 5.0),
                               44.8)

    def test_return_temperature_without_temp_hot(self):
        """Test that ValueError is raised when temp_hot is not provided"""
        with self.assertRaises(ValueError) as context:
            self.wwhrsb.return_temperature(
                temp_target=35.0,
                flowrate_waste_water=8.0,
                flowrate_cold_water=8.0,
                temp_hot=None
            )
        self.assertEqual(str(context.exception), "temp_hot must be provided for System B calculation")
    
    def test_return_temperature_division_by_zero(self):
        """Test edge case where temp_hot equals temp_target (division by zero protection)"""
        result = self.wwhrsb.return_temperature(
            temp_target=35.0,
            flowrate_waste_water=8.0,
            flowrate_cold_water=8.0,
            temp_hot=35.0  # Same as temp_target
        )
        # Should return temp_main when division by zero would occur
        self.assertEqual(result, 17.0)  # temp_main from cold water source
    
    def test_get_efficiency_from_flowrate_above_max(self):
        """Test efficiency interpolation when flowrate exceeds maximum"""
        # Test with flowrate above maximum (13 L/min)
        result = self.wwhrsb.get_efficiency_from_flowrate(flowrate=15.0)
        # Should return the efficiency at maximum flow rate
        self.assertEqual(result, 28.6)  # Efficiency at 13 L/min
    
    def test_get_efficiency_from_flowrate_at_min(self):
        """Test efficiency interpolation at minimum flowrate"""
        result = self.wwhrsb.get_efficiency_from_flowrate(flowrate=5.0)
        self.assertEqual(result, 44.8)  # Efficiency at 5 L/min
    
    def test_get_efficiency_from_flowrate_below_min(self):
        """Test efficiency interpolation when flowrate is below minimum"""
        result = self.wwhrsb.get_efficiency_from_flowrate(flowrate=3.0)
        # Should return the efficiency at minimum flow rate
        self.assertEqual(result, 44.8)  # Efficiency at 5 L/min


class TestWWHRS_InstantaneousSystemC(unittest.TestCase):

    def setUp(self):
        self.simtime = SimulationTime(0, 3, 1)
        self.cold_water_source = ColdWaterSource(cold_water_temps = [17.1,17.2,17.3],
                                                 simulation_time = self.simtime, 
                                                 start_day = 0,
                                                 time_series_step = 1            
                                                  )
        self.flow_rates = [5, 7, 9, 11, 13]
        self.efficiencies = [44.8, 39.1, 34.8, 31.4, 28.6]
        self.utilisation_factor = 0.7
        
        self.wwhrsc = WWHRS_InstantaneousSystemC(self.flow_rates, 
                                                 self.efficiencies,
                                                 self.cold_water_source, 
                                                 self.utilisation_factor)
        
    def test_return_temperature(self):
        '''Check the return temperature of cold water'''
        # Test as outline in Technical Recommendations parameters
        # System C applies efficiency reduction factor of ~0.87
        # T_pre_C = T_main + η × U_F × (T_drain - T_main) × (T_hot - T_main) / (T_shower - T_main)
        
        temp_shower = 35.0
        temp_hot = 55.0
        flowrate = 8.0
        
        result = self.wwhrsc.return_temperature(temp_target = temp_shower,
                                              flowrate_waste_water = flowrate, 
                                              flowrate_cold_water = flowrate,
                                              temp_hot = temp_hot)
        
        # Calculate expected value
        # T_main = 17.1°C (first timestep)
        # Efficiency at 8 L/min = 36.95% (interpolated)
        # With System C factor (0.87) and utilisation factor (0.7): 36.95 * 0.87 * 0.7 = 22.50255%
        # T_drain = 35 - 6 = 29°C
        # T_pre = 17.1 + 0.2250255 * (29 - 17.1) * (55 - 17.1) / (35 - 17.1) = 22.769762612011174°C
        
        self.assertAlmostEqual(result, 22.769762612011174, places=2)
        
    def test_get_efficiency_from_flowrate(self):
        ''' Check the interpolated efficiency from the flowrate of waste water'''
        
        self.assertAlmostEqual(self.wwhrsc.get_efficiency_from_flowrate(flowrate = 7.0),
                               39.1)
        
    def test_temperature(self):
        '''Test that the temperature is taken from the cold water source or set temperature'''
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                if t_idx == 2:
                    self.wwhrsc.set_temperature_for_return(16)
                self.assertEqual(
                    self.wwhrsc.temperature(),
                    [17.1, 17.1, 16][t_idx]
                    )

    def test_return_temperature_without_temp_hot(self):
        """Test that ValueError is raised when temp_hot is not provided"""
        with self.assertRaises(ValueError) as context:
            self.wwhrsc.return_temperature(
                temp_target=35.0,
                flowrate_waste_water=8.0,
                flowrate_cold_water=8.0,
                temp_hot=None
            )
        self.assertEqual(str(context.exception), "temp_hot must be provided for System C calculation")
    
    def test_return_temperature_division_by_zero(self):
        """Test edge case where temp_target equals temp_main (division by zero protection)"""
        # Need to set up cold water temperature to match target temperature
        self.simtime = SimulationTime(0, 3, 1)
        self.cold_water_source = ColdWaterSource(
            cold_water_temps=[35.0, 35.0, 35.0],  # Same as temp_target
            simulation_time=self.simtime, 
            start_day=0,
            time_series_step=1            
        )
        self.wwhrsc = WWHRS_InstantaneousSystemC(
            self.flow_rates, 
            self.efficiencies,
            self.cold_water_source, 
            self.utilisation_factor
        )
        
        result = self.wwhrsc.return_temperature(
            temp_target=35.0,
            flowrate_waste_water=8.0,
            flowrate_cold_water=8.0,
            temp_hot=55.0
        )
        # Should return temp_main when division by zero would occur
        self.assertEqual(result, 35.0)
    
    def test_get_efficiency_from_flowrate_above_max(self):
        """Test efficiency interpolation when flowrate exceeds maximum"""
        result = self.wwhrsc.get_efficiency_from_flowrate(flowrate=20.0)
        # Should return the efficiency at maximum flow rate
        self.assertEqual(result, 28.6)  # Efficiency at 13 L/min
    
    def test_get_efficiency_from_flowrate_below_min(self):
        """Test efficiency interpolation when flowrate is below minimum"""
        result = self.wwhrsc.get_efficiency_from_flowrate(flowrate=2.0)
        # Should return the efficiency at minimum flow rate
        self.assertEqual(result, 44.8)  # Efficiency at 5 L/min
        

class TestWWHRS_InstantaneousSystemA(unittest.TestCase):

    def setUp(self):
        self.simtime = SimulationTime(0, 3, 1)
        self.cold_water_source = ColdWaterSource(cold_water_temps = [17.1,17.2,17.3],
                                                 simulation_time = self.simtime, 
                                                 start_day = 0,
                                                 time_series_step = 1            
                                                  )
        self.flow_rates = [5, 7, 9, 11, 13]
        self.efficiencies = [44.8, 39.1, 34.8, 31.4, 28.6]
        self.utilisation_factor = 0.7
        
        self.wwhrsa = WWHRS_InstantaneousSystemA(self.flow_rates, 
                                                 self.efficiencies,
                                                 self.cold_water_source, 
                                                 self.utilisation_factor)
        
    def test_return_temperature(self):
        '''Check the return temperature of cold water'''
        # System A has no efficiency reduction factor
        # T_pre_A = T_main + η × U_F × (T_drain - T_main)
        
        temp_shower = 35.0
        flowrate = 8.0
        
        result = self.wwhrsa.return_temperature(temp_target = temp_shower,
                                              flowrate_waste_water = flowrate, 
                                              flowrate_cold_water = flowrate)
        
        # Calculate expected value
        # T_main = 17.1°C
        # Efficiency at 8 L/min = 36.95% (interpolated)
        # With utilisation factor (0.7): 36.95 * 0.7 = 25.865%
        # T_drain = 35 - 6 = 29°C
        # T_pre = 17.1 + 0.25865 * (29 - 17.1) = 20.18°C
        
        self.assertAlmostEqual(result, 20.18, places=2)
        
    def test_get_efficiency_from_flowrate(self):
        ''' Check the interpolated efficiency from the flowrate of waste water'''
        
        self.assertAlmostEqual(self.wwhrsa.get_efficiency_from_flowrate(flowrate = 8.0),
                               36.95)
        
    def test_temperature(self):
        '''Test that the temperature is taken from the cold water source or set temperature'''
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                if t_idx == 2:
                    self.wwhrsa.set_temperature_for_return(16)
                self.assertEqual(
                    self.wwhrsa.temperature(),
                    [17.1, 17.1, 16][t_idx]
                    )

    def test_get_efficiency_from_flowrate_above_max(self):
        """Test efficiency interpolation when flowrate exceeds maximum"""
        result = self.wwhrsa.get_efficiency_from_flowrate(flowrate=25.0)
        # Should return the efficiency at maximum flow rate
        self.assertEqual(result, 28.6)  # Efficiency at 13 L/min
    
    def test_get_efficiency_from_flowrate_below_min(self):
        """Test efficiency interpolation when flowrate is below minimum"""
        result = self.wwhrsa.get_efficiency_from_flowrate(flowrate=1.0)
        # Should return the efficiency at minimum flow rate
        self.assertEqual(result, 44.8)  # Efficiency at 5 L/min
    
    def test_get_efficiency_from_flowrate_interpolation(self):
        """Test efficiency interpolation for intermediate values"""
        # Test interpolation between 7 and 9 L/min
        result = self.wwhrsa.get_efficiency_from_flowrate(flowrate=8.0)
        # Should interpolate between 39.1 (at 7) and 34.8 (at 9)
        self.assertAlmostEqual(result, 36.95, places=2)
    
    def test_return_temperature_with_high_efficiency(self):
        """Test return temperature calculation with different parameters"""
        # Test with different shower temperature
        result = self.wwhrsa.return_temperature(
            temp_target=45.0,  # Higher shower temperature
            flowrate_waste_water=5.0,  # Low flow rate = high efficiency
            flowrate_cold_water=5.0
        )
        
        # At 5 L/min: efficiency = 44.8%
        # With utilisation factor 0.7: 44.8 * 0.7 = 31.36%
        # T_drain = 45 - 6 = 39°C
        # T_pre = 17.1 + 0.3136 * (39 - 17.1) = 23.96°C
        self.assertAlmostEqual(result, 23.96, places=1)

