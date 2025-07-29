#!/usr/bin/env python3
import scipy.interpolate

"""
This module provides objects to model waste water heat recovery systems of different types.
"""
# Temperature reduction of water during the shower from temp_target
delta_T_shower = 6.0

class WWHRS_InstantaneousSystemB:
    """ A class to represent instantaneous waste water heat recovery systems with arrangement B
    
    For System B WWHRS, output of the heat exchanger is fed to the shower only.
    Implements the algebraic solution from Recommendations to avoid circularity.
    """

    def __init__(self, flow_rates, efficiencies, cold_water_source, utilisation_factor):
        self.__cold_water_source = cold_water_source
        self.__flow_rates = flow_rates
        self.__efficiencies = efficiencies
        self.__utilisation_factor = utilisation_factor
        # Efficiency reduction factor for System B (18-20%)
        self.__system_b_efficiency_factor = 0.81  # Average of 0.80-0.82 from Technical Recommendations

    def return_temperature(self, temp_target, flowrate_waste_water=None, flowrate_cold_water=None, temp_hot=None):
        """
        Calculate the pre-heated water temperature for System B using the algebraic solution
        from Recommendations to avoid circularity.
        
        Args:
            temp_target: Target shower temperature (T_shower)
            flowrate_waste_water: Flow rate of waste water (for efficiency lookup)
            flowrate_cold_water: Not used in new calculation (kept for compatibility)
            temp_hot: Hot water temperature (T_hot) - required for System B calculation
        
        Returns:
            Temperature of pre-heated water (T_pre)
        """
        if temp_hot is None:
            raise ValueError("temp_hot must be provided for System B calculation")
        
        # Get cold feed temperature (T_main)
        temp_main = self.__cold_water_source.temperature()
        
        # Get base efficiency from flow rate and apply System B reduction
        base_efficiency = self.get_efficiency_from_flowrate(flowrate_waste_water) / 100.0
        efficiency_adjusted = base_efficiency * self.__system_b_efficiency_factor
        
        # Apply utilisation factor
        eta_uf = efficiency_adjusted * self.__utilisation_factor
        
        # Calculate drain temperature (T_drain = T_shower - 6)
        temp_drain = temp_target - delta_T_shower
        
        # Implement algebraic solution from Technical Recommendations:
        # temp = η × U_F × (T_drain - T_main) / (T_hot - T_shower)
        # T_pre = (T_main + T_hot × temp) / (1 + temp)
        
        # Avoid division by zero
        if abs(temp_hot - temp_target) < 0.001:
            return temp_main
        
        temp = eta_uf * (temp_drain - temp_main) / (temp_hot - temp_target)
        temp_pre = (temp_main + temp_hot * temp) / (1 + temp)
        
        return temp_pre

    def get_efficiency_from_flowrate(self, flowrate):
        """Get the interpolated efficiency from the flowrate of waste water"""
        if flowrate <= self.__flow_rates[0]:
            return self.__efficiencies[0]
        elif flowrate >= self.__flow_rates[-1]:
            return self.__efficiencies[-1]
        
        y_interp = scipy.interpolate.interp1d(self.__flow_rates, self.__efficiencies)
        return float(y_interp(flowrate))

        
class WWHRS_InstantaneousSystemC:
    """ A class to represent instantaneous waste water heat recovery systems with arrangement C
    
    For System C WWHRS, output of the heat exchanger is fed to the hot water system only.
    Implements the direct calculation as outline in Technical Recommendations.
    """
    
    def __init__(self, flow_rates, efficiencies, cold_water_source, utilisation_factor):
        self.__cold_water_source = cold_water_source
        self.__stored_temperature = self.__cold_water_source.temperature()
        self.__flow_rates = flow_rates
        self.__efficiencies = efficiencies
        self.__utilisation_factor = utilisation_factor
        # Efficiency reduction factor for System C (11-15%)
        self.__system_c_efficiency_factor = 0.87  # Average of 0.85-0.89

    def set_temperature_for_return(self, water_temperature):
        self.__stored_temperature = water_temperature

    def temperature(self, volume_needed = 0.0):
        # volume_needed -- added for compatibility with other pre-heated sources such as storage tanks
        return (self.__stored_temperature)

    def return_temperature(self, temp_target, flowrate_waste_water=None, flowrate_cold_water=None, temp_hot=None):
        """
        Calculate the pre-heated water temperature for System C using the direct calculation
        as outlined Technical Paper: "Instantaneous WWHRS systems B and C calculations have 
        circularity between calculation of flow rate on cold side of heat exchanger and calculation 
        of heat recovery efficiency".
        
        Args:
            temp_target: Target shower temperature (T_shower)
            flowrate_waste_water: Flow rate of waste water (for efficiency lookup)
            flowrate_cold_water: Not used directly (flow is determined by hot water demand)
            temp_hot: Hot water temperature (T_hot) - required for System C calculation
        
        Returns:
            Temperature of pre-heated water (T_pre)
        """
        if temp_hot is None:
            raise ValueError("temp_hot must be provided for System C calculation")
        
        # Get cold feed temperature (T_main)
        temp_main = self.__cold_water_source.temperature()
        
        # Get base efficiency from flow rate and apply System C reduction
        base_efficiency = self.get_efficiency_from_flowrate(flowrate_waste_water) / 100.0
        efficiency_adjusted = base_efficiency * self.__system_c_efficiency_factor
        
        # Apply utilisation factor
        eta_uf = efficiency_adjusted * self.__utilisation_factor
        
        # Calculate drain temperature (T_drain = T_shower - 6)
        temp_drain = temp_target - delta_T_shower
        
        # Implement direct calculation as outline in Technical Recommendations:
        # T_pre_C = T_main + η × U_F × (T_drain - T_main) × (T_hot - T_main) / (T_shower - T_main)
        
        # Avoid division by zero
        if abs(temp_target - temp_main) < 0.001:
            return temp_main
        
        temp_pre = temp_main + eta_uf * (temp_drain - temp_main) * (temp_hot - temp_main) / (temp_target - temp_main)
        
        return temp_pre

    def get_efficiency_from_flowrate(self, flowrate):
        """Get the interpolated efficiency from the flowrate of waste water"""
        if flowrate <= self.__flow_rates[0]:
            return self.__efficiencies[0]
        elif flowrate >= self.__flow_rates[-1]:
            return self.__efficiencies[-1]
        
        y_interp = scipy.interpolate.interp1d(self.__flow_rates, self.__efficiencies)
        return float(y_interp(flowrate))


class WWHRS_InstantaneousSystemA:
    """ A class to represent instantaneous waste water heat recovery systems with arrangement A
    
    For System A WWHRS, output of the heat exchanger is fed to both the shower
    and the hot water system. This system has balanced flow rates and no circularity issues.
    """
    
    def __init__(self, flow_rates, efficiencies, cold_water_source, utilisation_factor):
        self.__cold_water_source = cold_water_source
        self.__stored_temperature = self.__cold_water_source.temperature()
        self.__flow_rates = flow_rates
        self.__efficiencies = efficiencies
        self.__utilisation_factor = utilisation_factor

    def set_temperature_for_return(self, water_temperature):
        self.__stored_temperature = water_temperature

    def temperature(self, volume_needed = 0.0):
        # volume_needed -- added for compatibility with other pre-heated sources such as storage tanks
        return (self.__stored_temperature)

    def return_temperature(self, temp_target, flowrate_waste_water=None, flowrate_cold_water=None, temp_hot=None):
        """
        Calculate the pre-heated water temperature for System A.
        System A has balanced flow rates so no special calculation needed.
        
        Args:
            temp_target: Target shower temperature (T_shower)
            flowrate_waste_water: Flow rate of waste water (same as cold water flow for System A)
            flowrate_cold_water: Not used (same as waste water flow for System A)
            temp_hot: Not required for System A calculation
        
        Returns:
            Temperature of pre-heated water (T_pre)
        """
        # Get cold feed temperature (T_main)
        temp_main = self.__cold_water_source.temperature()
        
        # Get efficiency (no reduction needed for System A)
        efficiency = self.get_efficiency_from_flowrate(flowrate_waste_water) / 100.0
        
        # Apply utilisation factor
        eta_uf = efficiency * self.__utilisation_factor
        
        # Calculate drain temperature (T_drain = T_shower - 6)
        temp_drain = temp_target - delta_T_shower
        
        # For System A: T_pre_A = T_main + η × U_F × (T_drain - T_main)
        temp_pre = temp_main + eta_uf * (temp_drain - temp_main)
        
        return temp_pre

    def get_efficiency_from_flowrate(self, flowrate):
        """Get the interpolated efficiency from the flowrate of waste water"""
        if flowrate <= self.__flow_rates[0]:
            return self.__efficiencies[0]
        elif flowrate >= self.__flow_rates[-1]:
            return self.__efficiencies[-1]
        
        y_interp = scipy.interpolate.interp1d(self.__flow_rates, self.__efficiencies)
        return float(y_interp(flowrate))

