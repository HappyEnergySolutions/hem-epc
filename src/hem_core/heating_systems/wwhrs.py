#!/usr/bin/env python3
import scipy.interpolate

"""
This module provides objects to model waste water heat recovery systems of different types.
Updated to use a unified WWHRS class that handles all system types (A, B, C).
"""
# Temperature reduction of water during the shower from temp_target
delta_T_shower = 6.0

class WWHRS_Instantaneous:
    """ A unified class to represent instantaneous waste water heat recovery systems
    
    This class can handle all three system configurations (A, B, C) based on the
    system type specified when calling the calculation methods. Each physical WWHRS
    unit is defined once and can be connected to multiple showers with different
    configurations.
    """
    
    def __init__(self, flow_rates, system_a_efficiencies, cold_water_source,
                 system_a_utilisation_factor,
                 system_b_efficiencies=None, system_b_utilisation_factor=None,
                 system_c_efficiencies=None, system_c_utilisation_factor=None,
                 system_b_efficiency_factor=0.81, system_c_efficiency_factor=0.87):
        """
        Initialize the WWHRS with efficiency data for all system types.
        
        Args:
            flow_rates: List of test flow rates (e.g., [5, 7, 9, 11, 13])
            system_a_efficiencies: Measured efficiencies for System A at test flow rates
            cold_water_source: Cold water source object
            system_a_utilisation_factor: Utilisation factor for System A
            system_b_efficiencies: Efficiencies for System B (optional, will use reduction factor if not provided)
            system_b_utilisation_factor: Utilisation factor for System B
            system_c_efficiencies: Efficiencies for System C (optional, will use reduction factor if not provided)
            system_c_utilisation_factor: Utilisation factor for System C
            system_b_efficiency_factor: Reduction factor for System B (default 0.81)
            system_c_efficiency_factor: Reduction factor for System C (default 0.87)
        """
        self.__cold_water_source = cold_water_source
        self.__flow_rates = flow_rates
        
        # System A data
        self.__system_a_efficiencies = system_a_efficiencies
        self.__system_a_utilisation_factor = system_a_utilisation_factor
        
        # System B data
        self.__system_b_efficiencies = system_b_efficiencies if system_b_efficiencies else system_a_efficiencies
        self.__system_b_utilisation_factor = system_b_utilisation_factor if system_b_utilisation_factor else system_a_utilisation_factor
        self.__system_b_efficiency_factor = system_b_efficiency_factor
        
        # System C data
        self.__system_c_efficiencies = system_c_efficiencies if system_c_efficiencies else system_a_efficiencies
        self.__system_c_utilisation_factor = system_c_utilisation_factor if system_c_utilisation_factor else system_a_utilisation_factor
        self.__system_c_efficiency_factor = system_c_efficiency_factor
        
        # For compatibility with existing code that expects temperature storage
        self.__stored_temperature = self.__cold_water_source.temperature()
        
        # Future expansion - track last use time
        self.__last_used_time = None

    def calculate_performance(self, system_type, temp_target, flowrate_waste_water, 
                            temp_hot=None, flowrate_cold_water=None):
        """
        Calculate WWHRS performance based on system type.
        
        Args:
            system_type: 'A', 'B', or 'C'
            temp_target: Target shower temperature (T_shower)
            flowrate_waste_water: Flow rate of waste water
            temp_hot: Hot water temperature (required for Systems B and C)
            flowrate_cold_water: Not used in current implementation
            
        Returns:
            Dictionary with:
                - T_pre: Pre-heated water temperature
                - T_cyl_feed: Temperature of water feeding the cylinder
                - m_hot: Hot water flow rate (if calculable)
        """
        if system_type.upper() == 'A':
            return self._calculate_system_a(temp_target, flowrate_waste_water)
        elif system_type.upper() == 'B':
            return self._calculate_system_b(temp_target, flowrate_waste_water, temp_hot)
        elif system_type.upper() == 'C':
            return self._calculate_system_c(temp_target, flowrate_waste_water, temp_hot)
        else:
            raise ValueError(f"Invalid system type: {system_type}. Must be 'A', 'B', or 'C'")

    def _calculate_system_a(self, temp_target, flowrate_waste_water):
        """Calculate performance for System A configuration."""
        temp_main = self.__cold_water_source.temperature()
        
        # Get efficiency for System A
        efficiency = self.get_efficiency_from_flowrate(flowrate_waste_water, 'A') / 100.0
        eta_uf = efficiency * self.__system_a_utilisation_factor
        
        # Calculate drain temperature
        temp_drain = temp_target - delta_T_shower
        
        # For System A: T_pre_A = T_main + η × U_F × (T_drain - T_main)
        temp_pre = temp_main + eta_uf * (temp_drain - temp_main)
        
        # For System A, both shower and cylinder are fed with pre-heated water
        return {
            'T_pre': temp_pre,
            'T_cyl_feed': temp_pre,
            'm_hot': None  # Can be calculated by shower object if needed
        }

    def _calculate_system_b(self, temp_target, flowrate_waste_water, temp_hot):
        """Calculate performance for System B configuration using algebraic solution."""
        if temp_hot is None:
            raise ValueError("temp_hot must be provided for System B calculation")
        
        temp_main = self.__cold_water_source.temperature()
        
        # Get base efficiency and apply System B reduction if using factor
        if self.__system_b_efficiencies == self.__system_a_efficiencies:
            # Using reduction factor approach
            base_efficiency = self.get_efficiency_from_flowrate(flowrate_waste_water, 'A') / 100.0
            efficiency_adjusted = base_efficiency * self.__system_b_efficiency_factor
        else:
            # Using specific System B efficiencies
            efficiency_adjusted = self.get_efficiency_from_flowrate(flowrate_waste_water, 'B') / 100.0
        
        # Apply utilisation factor
        eta_uf = efficiency_adjusted * self.__system_b_utilisation_factor
        
        # Calculate drain temperature
        temp_drain = temp_target - delta_T_shower
        
        # Implement algebraic solution from Technical Recommendations
        if abs(temp_hot - temp_target) < 0.001:
            temp_pre = temp_main
        else:
            temp = eta_uf * (temp_drain - temp_main) / (temp_hot - temp_target)
            temp_pre = (temp_main + temp_hot * temp) / (1 + temp)
        
        # Calculate hot water flow rate
        if abs(temp_hot - temp_pre) < 0.001:
            m_hot = 0
        else:
            # Assuming shower flow rate is provided or calculable
            # This would typically come from the shower object
            m_hot = None  # Shower object will calculate this
        
        # For System B, only shower is fed with pre-heated water
        return {
            'T_pre': temp_pre,
            'T_cyl_feed': temp_main,  # Cylinder still gets mains water
            'm_hot': m_hot
        }

    def _calculate_system_c(self, temp_target, flowrate_waste_water, temp_hot):
        """Calculate performance for System C configuration."""
        if temp_hot is None:
            raise ValueError("temp_hot must be provided for System C calculation")
        
        temp_main = self.__cold_water_source.temperature()
        
        # Get base efficiency and apply System C reduction if using factor
        if self.__system_c_efficiencies == self.__system_a_efficiencies:
            # Using reduction factor approach
            base_efficiency = self.get_efficiency_from_flowrate(flowrate_waste_water, 'A') / 100.0
            efficiency_adjusted = base_efficiency * self.__system_c_efficiency_factor
        else:
            # Using specific System C efficiencies
            efficiency_adjusted = self.get_efficiency_from_flowrate(flowrate_waste_water, 'C') / 100.0
        
        # Apply utilisation factor
        eta_uf = efficiency_adjusted * self.__system_c_utilisation_factor
        
        # Calculate drain temperature
        temp_drain = temp_target - delta_T_shower
        
        # Direct calculation for System C
        if abs(temp_target - temp_main) < 0.001:
            temp_pre = temp_main
        else:
            temp_pre = temp_main + eta_uf * (temp_drain - temp_main) * (temp_hot - temp_main) / (temp_target - temp_main)
        
        # For System C, only cylinder is fed with pre-heated water
        return {
            'T_pre': temp_pre,
            'T_cyl_feed': temp_pre,  # Cylinder gets pre-heated water
            'm_hot': None  # Can be calculated by shower object if needed
        }

    def get_efficiency_from_flowrate(self, flowrate, system_type='A'):
        """Get the interpolated efficiency from the flowrate for specified system type."""
        if system_type.upper() == 'A':
            efficiencies = self.__system_a_efficiencies
        elif system_type.upper() == 'B':
            efficiencies = self.__system_b_efficiencies
        elif system_type.upper() == 'C':
            efficiencies = self.__system_c_efficiencies
        else:
            raise ValueError(f"Invalid system type: {system_type}")
        
        if flowrate <= self.__flow_rates[0]:
            return efficiencies[0]
        elif flowrate >= self.__flow_rates[-1]:
            return efficiencies[-1]
        
        y_interp = scipy.interpolate.interp1d(self.__flow_rates, efficiencies)
        return float(y_interp(flowrate))

    def set_last_used_time(self, time):
        """Set the time when this WWHRS was last used (for future expansion)."""
        self.__last_used_time = time

    def get_last_used_time(self):
        """Get the time when this WWHRS was last used (for future expansion)."""
        return self.__last_used_time

    # Compatibility methods for existing code
    def return_temperature(self, temp_target, system_type='A', flowrate_waste_water=None, 
                         flowrate_cold_water=None, temp_hot=None):
        """
        Compatibility method that returns just the pre-heated temperature.
        
        Args:
            temp_target: Target shower temperature
            system_type: 'A', 'B', or 'C' (default 'A' for backward compatibility)
            flowrate_waste_water: Flow rate of waste water
            flowrate_cold_water: Not used
            temp_hot: Hot water temperature (required for Systems B and C)
            
        Returns:
            Pre-heated water temperature (T_pre)
        """
        result = self.calculate_performance(system_type, temp_target, flowrate_waste_water, 
                                          temp_hot, flowrate_cold_water)
        return result['T_pre']

    def set_temperature_for_return(self, water_temperature):
        """Compatibility method for systems expecting temperature storage."""
        self.__stored_temperature = water_temperature

    def temperature(self, volume_needed=0.0):
        """Compatibility method for systems expecting temperature retrieval."""
        return self.__stored_temperature
