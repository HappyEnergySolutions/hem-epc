#!/usr/bin/env python3

"""
This module provides object(s) to model the behaviour of heat batteries.
"""

# Third-party imports
import sys
from enum import Enum, auto
import numpy as np
#import types
#from typing import Union

# Local imports
# TODO: Decide which imports are relevant
import core.units as units
#from core.space_heat_demand.zone import Zone
#from core.energy_supply.energy_supply import EnergySupplyConnection
from core.simulation_time import SimulationTime
from core.controls.time_control import ChargeControl
from core.units import Celcius2Kelvin, Kelvin2Celcius
#from core.controls.time_control import SetpointTimeControl
from core.material_properties import WATER
#from numpy import interp

class ServiceType(Enum):
    WATER_REGULAR = auto()
    SPACE = auto()

class HeatBatteryService:
    """ A base class for objects representing services (e.g. water heating) provided by a heat battery.

    This object encapsulates the name of the service, meaning that the system
    consuming the energy does not have to specify this on every call, and
    helping to enforce that each service has a unique name.

    Separate subclasses need to be implemented for different types of service
    (e.g. HW and space heating). These should implement the following functions:
    - demand_energy(self, energy_demand)
    """

    def __init__(self, heat_battery, service_name, control=None):
        """ Construct a HeatBatteryService object

        Arguments:
        heat_battery -- reference to the Heat Battery object providing the service
        service_name -- name of the service demanding energy from the heat battery
        control -- reference to a control object which must implement is_on() func
        """
        self._heat_battery = heat_battery
        self._service_name = service_name
        self.__control = control

    def is_on(self):
        if self.__control is not None:
            service_on = self.__control.is_on()
        else:
            service_on = True
        return service_on

class HeatBatteryServiceWaterRegular(HeatBatteryService):
    """ An object to represent a water heating service provided by a regular heat battery.

    This object contains the parts of the heat battery calculation that are
    specific to providing hot water.
    """

    def __init__(self,
                 heat_battery,
                 heat_battery_data,
                 service_name,
                 cold_feed,
                 simulation_time,
                 controlmin=None,
                 controlmax=None
                ):
        """ Construct a HeatBatteryServiceWaterRegular object

        Arguments:
        heat_battery       -- reference to the Heat Battery object providing the service
        heat_battery_data  -- regular heat battery heating properties
        service_name       -- name of the service demanding energy from the heat_battery_data
        cold_feed          -- reference to ColdWaterSource object
        simulation_time    -- reference to SimulationTime object
        controlmin            -- reference to a control object which must select current
                                the minimum timestep temperature
        controlmax            -- reference to a control object which must select current
                                the maximum timestep temperature
        """
        super().__init__(heat_battery, service_name, controlmin)
        
        self.__cold_feed = cold_feed
        self.__service_name = service_name
        self.__simulation_time = simulation_time
        self.__controlmin = controlmin
        self.__controlmax = controlmax


    def temp_setpnt(self):
        return self.__controlmin.setpnt(), self.__controlmax.setpnt()

    def demand_energy(self, energy_demand, temp_return, time_start=0.0, update_heat_source_state=True):
        """ Demand energy (in kWh) from the heat_battery """
        service_on = self.is_on()
        if not service_on:
            energy_demand = 0.0

        return self._heat_battery._HeatBattery__demand_energy(
            self.__service_name,
            ServiceType.WATER_REGULAR,
            energy_demand,
            temp_return,
            self.__controlmax.setpnt(),
            service_on,
            update_heat_source_state = update_heat_source_state
            )

    def energy_output_max(self, temp_return):
        """ Calculate the maximum energy output of the heat_battery"""
        service_on = self.is_on()
        if not service_on:
            return 0.0

        return self._heat_battery._HeatBattery__energy_output_max(self.__controlmax.setpnt())

class HeatBatteryServiceSpace(HeatBatteryService):
    """ An object to represent a space heating service provided by a heat_battery to e.g. radiators.

    This object contains the parts of the heat battery calculation that are
    specific to providing space heating.
    """
    
    def __init__(self, heat_battery, service_name, control):
        """ Construct a HeatBatteryServiceSpace object

        Arguments:
        heat_battery -- reference to the Heat Battery object providing the service
        service_name -- name of the service demanding energy from the heat battery
        control      -- reference to a control object which must implement is_on() and setpnt() funcs
        """
        super().__init__(heat_battery, service_name, control)
        self.__service_name = service_name
        self.__control = control

    def temp_setpnt(self):
        return self.__control.setpnt()

    def in_required_period(self):
        return self.__control.in_required_period()

    def demand_energy(self, energy_demand, temp_flow, temp_return, time_start=0.0, update_heat_source_state=True):
        """ Demand energy (in kWh) from the heat battery """
        service_on = self.is_on()
        if not service_on:
            energy_demand = 0.0
            
        return self._heat_battery._HeatBattery__demand_energy(
            self.__service_name,
            ServiceType.SPACE,
            energy_demand,
            temp_return,
            temp_flow,
            service_on,
            update_heat_source_state = update_heat_source_state,
            )

    def energy_output_max(self, temp_output, temp_return_feed, time_start=0.0):
        """ Calculate the maximum energy output of the heat battery"""
        if not self.is_on():
            return 0.0

        return self._heat_battery._HeatBattery__energy_output_max(temp_output, time_start)

class HeatBattery:
    """ Class to represent hydronic Heat Batteries that are electrically charged """
    
    """ This in an initial implicit ('EDI' - experimental data interpolation) modelling approach 
        that is more heavily dependent on manufacturer's test data for each device. 
        It is PCM (phase changed material) ready for which we are developing theoretical 
        characteristic curves in addition to the existing standard curves already included in this
        file. 
        
        The explicit ('DEI' - differential equation integration) modelling approach used in the 
        electric storage heater model would be available as a replacement for the 'EDI' model
        implemented here depending on feedback from industry stakeholders we are seeking.  
        
        This class has been introduced as a replacement for heat sources like boilers. 
        TODO: A different type of heat battery, primarily PCM that can be charged by different
        heat sources (heat pumps, solar thermal, etc.) in addition to electricity, will be implemented
        in a second phase once additional information is provided by industry stakeholders.  
    """

    def __init__(self,
                heat_battery_dict,
                charge_control,
                energy_supply,
                energy_supply_conn,
                simulation_time,
                ext_cond,
                output_detailed_results=False,
                ):
        
        """Construct a HeatBattery object

        Arguments:
        n_units               -- number of units installed in zone

        rated_charge_power    -- in kW (Charging)
        heat_storage_capacity -- in kWh
        max_rated_heat_output -- in kW (Output to hot water and space heat services)
        max_rated_losses      -- in kW (Losses to internal or external)

        energy_supply         -- reference to EnergySupplyConnection object
        simulation_time       -- reference to SimulationTime object
        control               -- reference to a control object which must implement is_on() and setpnt() funcs
        
        Other variables:
        energy_supply_connections
                              -- dictionary with service name strings as keys and corresponding
                                 EnergySupplyConnection objects as values
        output_detailed_results -- flag to create detailed emitter output results
                                 
        """

        self.__energy_supply = energy_supply
        self.__energy_supply_conn = energy_supply_conn
        self.__simulation_time: SimulationTime = simulation_time
        self.__external_conditions = ext_cond
        self.__energy_supply_connections = {}
        self.__heat_battery_location = heat_battery_dict["heat_battery_location"]

        self.__pwr_in: float = heat_battery_dict["rated_charge_power"]
        self.__heat_storage_capacity: float = heat_battery_dict["heat_storage_capacity"]
        self.__max_rated_heat_output: float = heat_battery_dict["max_rated_heat_output"]
        self.__max_rated_losses: float = heat_battery_dict["max_rated_losses"]

        self.__power_circ_pump = heat_battery_dict["electricity_circ_pump"]
        self.__power_standby = heat_battery_dict["electricity_standby"]

        self.__n_units: int = heat_battery_dict["number_of_units"]
        self.__charge_control: ChargeControl = charge_control
        
        self.__time_unit: float = units.seconds_per_hour
        self.__total_time_running_current_timestep = 0.0
        self.__flag_first_call = True
        # Set the initial charge level of the heat battery to zero.
        self.__charge_level: float = 0.0
        self.__energy_charged = 0.0
        self.__temp_of_charge = 80
        # lab_test for heat battery reaching 650 degC
        # Assuming it struggles to deliver heat power at 80 degC (return temperature) 
        # from 23% of the charge level
        # TODO: Possibly need for more curves at different return temperatures that might affect
        # the lower data points in the curve.

        # Number of zones in heat battery
        self.__n_zones = heat_battery_dict['n_zones']
        # Zone temperatures
        self.__zone_temp_C_dist_initial = self.__n_zones * [self.__temp_of_charge]
        # heat capacity zone material in kJ per K above T transition
        self.__heat_storage_zone_material_kJ_per_K_above_T_transition = heat_battery_dict[
            'heat_storage_zone_material_kJ_per_K_above_T_transition']
        # heat capacity zone material in kJ per K below T transition
        self.__heat_storage_zone_material_kJ_per_K_below_T_transition = heat_battery_dict[
            'heat_storage_zone_material_kJ_per_K_below_T_transition']
        # heat capacity zone material in kJ per K during transition
        self.__heat_storage_zone_material_kJ_per_K_during_transition = heat_battery_dict[
            'heat_storage_zone_material_kJ_per_K_during_transition']
        # phase transition temperature upper
        self.__phase_transition_temperature_upper = heat_battery_dict['phase_transition_temperature_upper']
        # phase transition temperature lower
        self.__phase_transition_temperature_lower = heat_battery_dict['phase_transition_temperature_lower']
        # velocity in HEX tube at 1 l per min in m per s
        self.__velocity_in_HEX_tube_at_1_l_per_min_m_per_s = heat_battery_dict['velocity_in_HEX_tube_at_1_l_per_min_m_per_s']
        # capillary tube diameter in m
        self.__diameter_m = heat_battery_dict['diameter_m']
        # charge heat transfer factor A
        self.__A = heat_battery_dict['A']
        # charge heat transfer factor B
        self.__B = heat_battery_dict['B']
        self.__surface_area_m2 = heat_battery_dict['surface_area_m2']
        self.__flow_rate_l_per_min = heat_battery_dict['flow_rate']
        
        self.__pipe_energy = 0

        self.__service_results = []
        self.__output_detailed_results = output_detailed_results
        # If detailed results are to be output, initialise list
        if output_detailed_results:
            self.__detailed_results = []
        else:
            self.__detailed_results = None

        
    def __create_service_connection(self, service_name):
        #Create an EnergySupplyConnection for the service name given 
        # Check that service_name is not already registered
        if service_name in self.__energy_supply_connections.keys():
            sys.exit("Error: Service name already used: "+service_name)
            # TODO Exit just the current case instead of whole program entirely?

        # Set up EnergySupplyConnection for this service
        self.__energy_supply_connections[service_name] = \
            self.__energy_supply.connection(service_name)
    
    def create_service_hot_water_regular(
            self,
            heat_battery_data,
            service_name,
            cold_feed,
            controlmin=None,
            controlmax=None,
            ):
            """ Return a HeatBatteryServiceWaterRegular object and create an EnergySupplyConnection for it

            Arguments:
            service_name     -- name of the service demanding energy from the heat battery
            temp_limit_upper -- upper operating limit for temperature, in deg C
            cold_feed        -- reference to ColdWaterSource object
            controlmin       -- reference to a control object which must select current
                                the minimum timestep temperature
            controlmax       -- reference to a control object which must select current
                                the maximum timestep temperature
            """
            
            self.__create_service_connection(service_name)
            return HeatBatteryServiceWaterRegular(
                self,
                heat_battery_data,
                service_name,
                cold_feed,
                self.__simulation_time,
                controlmin,
                controlmax,
                )

    def create_service_space_heating(
            self,
            service_name,
            control,
            ):
        """ Return a HeatBatteryServiceSpace object and create an EnergySupplyConnection for it

        Arguments:
        service_name -- name of the service demanding energy from the heat battery
        control -- reference to a control object which must implement is_on() and setpnt() funcs
        """
        self.__create_service_connection(service_name)
        return HeatBatteryServiceSpace(
            self,
            service_name,
            control,
            )

    def __convert_to_energy(self, power: float, timestep: float) -> float:
        """ Converts power value supplied to the correct units
        
        Arguments:
        power    -- Power in watts
        timestep -- length of the timestep

        returns  -- Energy in kWH
        """
        return power * timestep * self.__n_units

    def __electric_charge(self, time: float) -> float:
        """ Calculates power required for unit
        
        Arguments
        time    -- current time period that we are looking at

        returns -- Power required in watts
        """
        if self.__charge_control.is_on(): 
            return self.__pwr_in
        else:
            return 0.0
        
    def __time_available(self, time_start, timestep):
        """ Calculate time available for the current service """
        # Assumes that time spent on other services is evenly spread throughout
        # the timestep so the adjustment for start time below is a proportional
        # reduction of the overall time available, not simply a subtraction
        time_available \
            = (timestep - self.__total_time_running_current_timestep) \
            * (1.0 - time_start / timestep)
        return time_available

    
    def __calculate_heat_transfer_coeff(self,
                                         A, 
                                         B, 
                                         flow_rate_l_per_min,
                                         reynold_number_at_1_l_per_min):
        
        return A * np.log(reynold_number_at_1_l_per_min * flow_rate_l_per_min) + B

    def __calculate_heat_transfer_kW_per_K(self,
                                           heat_transfer_coeff,
                                           surface_area_m2):
        
        return (heat_transfer_coeff * surface_area_m2) / 1000
    
    def __calculate_outlet_temp_C(self, 
                                  heat_transfer_kW_per_K,
                                  zone_temp_C, inlet_temp_C,
                                  flow_rate_kg_per_s):
        
        return ((2 * heat_transfer_kW_per_K * zone_temp_C - heat_transfer_kW_per_K * inlet_temp_C
              + 2 * flow_rate_kg_per_s * WATER.specific_heat_capacity_kWh() * units.kJ_per_kWh * inlet_temp_C)
             / (2 * flow_rate_kg_per_s * WATER.specific_heat_capacity_kWh() * units.kJ_per_kWh + heat_transfer_kW_per_K))
    
    def __calculate_heat_ranges(self,
                                h,
                                h_range):
        """
        For a given h (heat) return the corresponding part in the h_range 
        Arguments:
        h: heat
        h_range: initial zone temp - transition temperature (upper limit) - transition temperature (lower limit) - min HB temperature
        """
        if h < h_range[0]:
            delta_1 = h
            delta_2 = 0
            delta_3 = 0
        elif h_range[0] < h < (h_range[1] + h_range[0]):
            delta_1 = h_range[0]
            delta_2 = h - delta_1
            delta_3 = 0
        elif (h_range[0] + h_range[1]) < h < (h_range[0] + h_range[1] + h_range[2]):
            delta_1 = h_range[0]
            delta_2 = h_range[1]
            delta_3 = h - delta_2 - delta_1
        else:
            delta_1 = 0
            delta_2 = 0
            delta_3 = 0

        return delta_1, delta_2, delta_3

    def __calculate_water_kinematic_viscosity_m2_per_s(self,
                                                       inlet_temp_C,
                                                       outlet_temp_C):
        
        average_temp = (inlet_temp_C + outlet_temp_C) / 2
        return 0.000000000145238 * average_temp**2 - 0.0000000248238 * average_temp + 0.000001432
        
    
    def __calculate_reynold_number_at_1_l_per_min(self,
                                                  water_kinematic_viscosity_m2_per_s, 
                                                  velocity_in_HEX_tube_at_1_l_per_min_m_per_s,
                                                  diameter_m):
        
        return ((velocity_in_HEX_tube_at_1_l_per_min_m_per_s * diameter_m)
                 / water_kinematic_viscosity_m2_per_s)
    
    def __process_heat_battery_zones(self, 
                                   inlet_temp_C, 
                                   zone_temp_C_dist, 
                                   flow_rate_kg_per_s, 
                                   time_step_s, 
                                   reynold_number_at_1_l_per_min,
                                   pwr_in=0,
                                   only_charging = False):
        outlet_temp_C = 0
        target_temp = self.__temp_of_charge
        Q0_delivered = self.__n_zones * [0]
        energy_charged = 0
        
        Q_max_kJ = -pwr_in * time_step_s / units.seconds_per_hour * units.kJ_per_kWh
        Q_required = len(zone_temp_C_dist) * [0]

        inlet_temp_C_Zone = inlet_temp_C
        for j in range(len(zone_temp_C_dist)):
            if only_charging:
                i = len(zone_temp_C_dist) - j - 1
                Q0 = 0
                zone_temp_C_start = zone_temp_C_dist[i]
            else:
                i = j
                zone_temp_C_start = zone_temp_C_dist[i]
                heat_transfer_coeff = self.__calculate_heat_transfer_coeff(self.__A, self.__B, self.__flow_rate_l_per_min, reynold_number_at_1_l_per_min)
                heat_transfer_kW_per_K = self.__calculate_heat_transfer_kW_per_K(heat_transfer_coeff, self.__surface_area_m2) 
        
                # Calculate outlet temperature and heat exchange for this zone
                outlet_temp_C = self.__calculate_outlet_temp_C(heat_transfer_kW_per_K, zone_temp_C_start, inlet_temp_C_Zone, flow_rate_kg_per_s)
                Q0 = (WATER.specific_heat_capacity_kWh() * units.kJ_per_kWh * flow_rate_kg_per_s * (outlet_temp_C - inlet_temp_C_Zone) * time_step_s)
                
            Q0_delivered[i] += Q0

            if Q_max_kJ < 0:
                Q_required[i] = 0
                if zone_temp_C_start < target_temp: # zone initially below full charge
                    if zone_temp_C_start >= self.__phase_transition_temperature_upper:
                        Q_required[i] -= self.__heat_storage_zone_material_kJ_per_K_above_T_transition * (target_temp - zone_temp_C_start)
                    elif zone_temp_C_start >= self.__phase_transition_temperature_lower:
                        Q_required[i] -= (self.__heat_storage_zone_material_kJ_per_K_above_T_transition * (target_temp - self.__phase_transition_temperature_upper) + \
                                        self.__heat_storage_zone_material_kJ_per_K_during_transition * (self.__phase_transition_temperature_upper - zone_temp_C_start))
                    else:
                        Q_required[i] -= (self.__heat_storage_zone_material_kJ_per_K_above_T_transition * (target_temp - self.__phase_transition_temperature_upper) + \
                                        self.__heat_storage_zone_material_kJ_per_K_during_transition * (self.__phase_transition_temperature_upper - self.__phase_transition_temperature_lower) + \
                                        self.__heat_storage_zone_material_kJ_per_K_below_T_transition * (self.__phase_transition_temperature_lower - zone_temp_C_start))

                    if Q0 >= 0: # inlet water withdraws energy from battery
                        if -Q_max_kJ >= Q0: # Charging is enough to recover energy withdrawn and possibly more
                            Q_max_kJ += Q0
                            energy_charged += ( Q0 / units.kJ_per_kWh )
                            Q0 = 0
                            
                            if Q_max_kJ > Q_required[i]: # Charging is not enough to push zone temperature to target
                                Q_required[i] = Q_max_kJ
                                energy_charged += ( -Q_max_kJ / units.kJ_per_kWh )
                                Q_max_kJ = 0.0
                            else: # Charging is enough to push zone temperature to target temperature
                                Q_max_kJ -= Q_required[i]
                                energy_charged += ( -Q_required[i] / units.kJ_per_kWh)
                            # Update zone temperature with energy from charging
                            Q0 += Q_required[i]
                        else: # Charging can only recover partially the energy withdrawn
                            Q0 += Q_max_kJ
                            energy_charged += ( -Q_max_kJ / units.kJ_per_kWh )
                            Q_max_kJ = 0
                    else: # inlet water adds energy to battery
                        if Q_max_kJ + Q0 > Q_required[i]: # inlet water + charging is not enough to push zone temperature to target
                            Q_required[i] = Q_max_kJ + Q0
                            energy_charged += ( -Q_max_kJ / units.kJ_per_kWh )
                            Q_max_kJ = 0.0
                            
                            Q0 = Q_required[i]
                        else: # inlet temperature + charging can take zone temperature to target temp
                            if Q0 < Q_required[i]: # inlet temperature would take zone temperature over target temperature!
                                exit("Inet temperature pushing over battery max temp!")
                            else:
                                if Q_max_kJ > Q_required[i] - Q0: # Charging cannot take zone temperature to target after zone warmed by inlet water...
                                    Q_required[i] = Q_max_kJ + Q0
                                    energy_charged += ( -Q_max_kJ / units.kJ_per_kWh )
                                    Q_max_kJ = 0.0
                                    
                                    Q0 += Q_required[i]
                                else: # There is plenty of charging after taking zone temperature to target
                                    Q_max_kJ -= (Q_required[i] - Q0)
                                    energy_charged += ( -(Q_required[i] - Q0) / units.kJ_per_kWh )
                        
                                    Q0 = Q_required[i]
                else: # zone initially fully charged
                    if Q0 >= 0: # inlet water withdraws energy from battery 
                        if -Q_max_kJ > Q0: # Charging is enough to recover energy withdrawn
                            Q_max_kJ += Q0
                            energy_charged += ( Q0 / units.kJ_per_kWh )
                            Q0 = 0
                        else: # Charging can only recover partially the energy withdrawn
                            Q0 += Q_max_kJ
                            energy_charged += ( -Q_max_kJ / units.kJ_per_kWh )
                            Q_max_kJ = 0
                    else:
                        exit(f"Inlet temperature would push battery over max temp! {Q0}")


            delta_temp_1 = 0
            delta_temp_2 = 0
            delta_temp_3 = 0
            if Q0 > 0: # zone delivering energy to water
                if zone_temp_C_start >= self.__phase_transition_temperature_upper:
                    heat_range_1 = ((zone_temp_C_start - self.__phase_transition_temperature_upper)
                                     * self.__heat_storage_zone_material_kJ_per_K_above_T_transition)
                    heat_range_2 = ((self.__phase_transition_temperature_upper - self.__phase_transition_temperature_lower)
                                     * self.__heat_storage_zone_material_kJ_per_K_during_transition)
                    heat_range_3 = ((self.__phase_transition_temperature_lower - inlet_temp_C_Zone)
                                     * self.__heat_storage_zone_material_kJ_per_K_below_T_transition)
      
                    if Q0 <= heat_range_1:
                        delta_temp_1 = Q0 / self.__heat_storage_zone_material_kJ_per_K_above_T_transition
                    else:
                        delta_temp_1 = zone_temp_C_start - self.__phase_transition_temperature_upper 
                        
                        Q0 -= heat_range_1
                        if Q0 <= heat_range_2:
                            delta_temp_2 = Q0 / self.__heat_storage_zone_material_kJ_per_K_during_transition
                        else:
                            delta_temp_2 = self.__phase_transition_temperature_upper - self.__phase_transition_temperature_lower
                            
                            Q0 -= heat_range_2
                            if Q0 <= heat_range_3:
                                delta_temp_3 = Q0 / self.__heat_storage_zone_material_kJ_per_K_below_T_transition
                            else:
                                if Q0 > 0.01: exit(f"Q0 too big 1 {Q0}") #delta_temp_3 = self.__phase_transition_temperature_lower - inlet_temp_C_Zone
                            
                elif self.__phase_transition_temperature_lower < zone_temp_C_start <= self.__phase_transition_temperature_upper:
                    heat_range_2 = ((zone_temp_C_start - self.__phase_transition_temperature_lower)
                                     * self.__heat_storage_zone_material_kJ_per_K_above_T_transition)
                    heat_range_3 = ((self.__phase_transition_temperature_lower - inlet_temp_C_Zone)
                                     * self.__heat_storage_zone_material_kJ_per_K_below_T_transition)
                    
                    if Q0 <= heat_range_2:
                        delta_temp_2 = Q0 / self.__heat_storage_zone_material_kJ_per_K_during_transition
                    else:
                        delta_temp_2 = zone_temp_C_start - self.__phase_transition_temperature_lower
                        
                        Q0 -= heat_range_2
                        if Q0 <= heat_range_3:
                            delta_temp_3 = Q0 / self.__heat_storage_zone_material_kJ_per_K_below_T_transition
                        else:
                            if Q0 > 0.01: exit(f"Q0 too big 2 {Q0}") #delta_temp_3 = self.__phase_transition_temperature_lower - inlet_temp_C_Zone
                                 
                else:
                    heat_range_3 = ((zone_temp_C_start - inlet_temp_C_Zone)
                                     * self.__heat_storage_zone_material_kJ_per_K_below_T_transition)

                    if Q0 <= heat_range_3:
                        delta_temp_3 = Q0 / self.__heat_storage_zone_material_kJ_per_K_below_T_transition
                    else:
                        if Q0 > 0.01: exit(f"Q0 too big 3 {Q0}") #delta_temp_3 = self.__phase_transition_temperature_lower - inlet_temp_C_Zone
                
            elif Q0 < 0: # zone retriving energy from water
                if zone_temp_C_start < self.__phase_transition_temperature_lower:
                    heat_range_1 = ((self.__phase_transition_temperature_upper - target_temp)
                                     * self.__heat_storage_zone_material_kJ_per_K_above_T_transition)
                    heat_range_2 = ((self.__phase_transition_temperature_lower - self.__phase_transition_temperature_upper)
                                  * self.__heat_storage_zone_material_kJ_per_K_during_transition)
                    heat_range_3 = ((zone_temp_C_start - self.__phase_transition_temperature_lower)
                                 * self.__heat_storage_zone_material_kJ_per_K_below_T_transition)
                    
                    if Q0 >= heat_range_3:
                        delta_temp_3 = Q0 / self.__heat_storage_zone_material_kJ_per_K_below_T_transition
                    else:
                        delta_temp_3 = zone_temp_C_start - self.__phase_transition_temperature_lower
                        
                        Q0 -= heat_range_3
                        if Q0 >= heat_range_2:
                            delta_temp_2 = Q0 / self.__heat_storage_zone_material_kJ_per_K_during_transition
                        else:
                            delta_temp_2 = self.__phase_transition_temperature_lower - self.__phase_transition_temperature_upper
                        
                            Q0 -= heat_range_2
                            if Q0 >= heat_range_1:
                                delta_temp_1 = Q0 / self.__heat_storage_zone_material_kJ_per_K_above_T_transition
                            else:
                                if Q0 < -0.01: exit(f"Q0 too big 4 {Q0}") #delta_temp_3 = self.__phase_transition_temperature_lower - inlet_temp_C_Zone
                    
                elif  self.__phase_transition_temperature_lower < zone_temp_C_start < self.__phase_transition_temperature_upper:
                    heat_range_1 = ((self.__phase_transition_temperature_upper - target_temp)
                                     * self.__heat_storage_zone_material_kJ_per_K_above_T_transition)
                    heat_range_2 = ((zone_temp_C_start - self.__phase_transition_temperature_upper)
                                  * self.__heat_storage_zone_material_kJ_per_K_during_transition)

                    if Q0 >= heat_range_2:
                        delta_temp_2 = Q0 / self.__heat_storage_zone_material_kJ_per_K_during_transition
                    else:
                        delta_temp_2 = zone_temp_C_start - self.__phase_transition_temperature_upper
                    
                        Q0 -= heat_range_2
                        if Q0 >= heat_range_1:
                            delta_temp_1 = Q0 / self.__heat_storage_zone_material_kJ_per_K_above_T_transition
                        else:
                            if Q0 < -0.01: exit(f"Q0 too big 5 {Q0}") #delta_temp_3 = self.__phase_transition_temperature_lower - inlet_temp_C_Zone

                else:
                    heat_range_1 = ((zone_temp_C_start - target_temp)
                                     * self.__heat_storage_zone_material_kJ_per_K_above_T_transition)
                    
                    if Q0 >= heat_range_1:
                        delta_temp_1 = Q0 / self.__heat_storage_zone_material_kJ_per_K_above_T_transition
                    else:
                        if Q0 < -0.01: exit(f"Q0 too big 6 {Q0} for heat range 1 {heat_range_1}") #delta_temp_3 = self.__phase_transition_temperature_lower - inlet_temp_C_Zone
                        
                        

            zone_temp_C_dist[i] = zone_temp_C_start - (delta_temp_1 + delta_temp_2 + delta_temp_3)
    
            # Update values for the next iteration
            inlet_temp_C_Zone = outlet_temp_C



        """

        
        if not only_charging:
            inlet_temp_C_Zone = inlet_temp_C
            for i in range(len(zone_temp_C_dist)):
                zone_temp_C_start = zone_temp_C_dist[i]
                heat_transfer_coeff = self.__calculate_heat_transfer_coeff(self.__A, self.__B, self.__flow_rate_l_per_min, reynold_number_at_1_l_per_min)
                heat_transfer_kW_per_K = self.__calculate_heat_transfer_kW_per_K(heat_transfer_coeff, self.__surface_area_m2) 
        
                # Calculate outlet temperature and heat exchange for this zone
                outlet_temp_C = self.__calculate_outlet_temp_C(heat_transfer_kW_per_K, zone_temp_C_start, inlet_temp_C_Zone, flow_rate_kg_per_s)
                Q0 = (WATER.specific_heat_capacity_kWh() * units.kJ_per_kWh * flow_rate_kg_per_s * (outlet_temp_C - inlet_temp_C_Zone) * time_step_s)
                    
                Q0_delivered[i] += Q0
        
                # Calculate heat ranges and temperature changes
                heat_ranges = [
                    abs((self.__phase_transition_temperature_upper - self.__zone_temp_C_dist_initial[i]) * self.__heat_storage_zone_material_kJ_per_K_above_T_transition),
                    abs((self.__phase_transition_temperature_lower - self.__phase_transition_temperature_upper) * self.__heat_storage_zone_material_kJ_per_K_during_transition),
                    abs((-100 - self.__phase_transition_temperature_lower) * self.__heat_storage_zone_material_kJ_per_K_below_T_transition)
                ]
        
                Q1, Q2, Q3 = self.__calculate_heat_ranges(Q0_delivered[i], heat_ranges)
                delta_temp_1 = Q1 / self.__heat_storage_zone_material_kJ_per_K_above_T_transition
                delta_temp_2 = Q2 / self.__heat_storage_zone_material_kJ_per_K_during_transition
                delta_temp_3 = Q3 / self.__heat_storage_zone_material_kJ_per_K_below_T_transition
                
                total_delta_temp = delta_temp_1 + delta_temp_2 + delta_temp_3 - total_delta_temp_dist[i]
                zone_temp_C_end = zone_temp_C_start - total_delta_temp
        
                # Update values for the next iteration
                inlet_temp_C_Zone = outlet_temp_C
                zone_temp_C_dist[i] = zone_temp_C_end
                total_delta_temp_dist[i] += total_delta_temp

        energy_charged = 0.0
        if pwr_in > 0:
            Q_max_kJ = pwr_in * time_step_s / units.seconds_per_hour * units.kJ_per_kWh
            Q_required = len(zone_temp_C_dist) * [0]
            for i in range(len(zone_temp_C_dist) - 1, -1, -1):
                if Q_max_kJ > 0:
                    if zone_temp_C_dist[i] < target_temp:
                        if zone_temp_C_dist[i] > self.__phase_transition_temperature_upper:
                            Q_required[i] = self.__heat_storage_zone_material_kJ_per_K_above_T_transition * (target_temp - zone_temp_C_dist[i])
                        elif zone_temp_C_dist[i] > self.__phase_transition_temperature_lower:
                            Q_required[i] = self.__heat_storage_zone_material_kJ_per_K_above_T_transition * (target_temp - self.__phase_transition_temperature_upper) + \
                                            self.__heat_storage_zone_material_kJ_per_K_during_transition * (self.__phase_transition_temperature_upper - zone_temp_C_dist[i])
                        else:
                            Q_required[i] = self.__heat_storage_zone_material_kJ_per_K_above_T_transition * (target_temp - self.__phase_transition_temperature_upper) + \
                                            self.__heat_storage_zone_material_kJ_per_K_during_transition * (self.__phase_transition_temperature_upper - self.__phase_transition_temperature_lower) + \
                                            self.__heat_storage_zone_material_kJ_per_K_below_T_transition * (self.__phase_transition_temperature_lower - zone_temp_C_dist[i])
                                            
                        if Q_max_kJ < Q_required[i]:
                            Q_required[i] = Q_max_kJ
                            Q_max_kJ = 0.0
                        else:
                            Q_max_kJ -= Q_required[i]
                        
                        Q0_delivered[i] -= Q_required[i] 
                        
                        energy_charged += ( Q_required[i] / units.kJ_per_kWh )
                            
                        # Calculate heat ranges and temperature changes
                        heat_ranges = [
                            abs((self.__phase_transition_temperature_upper - self.__zone_temp_C_dist_initial[i]) * self.__heat_storage_zone_material_kJ_per_K_above_T_transition),
                            abs((self.__phase_transition_temperature_lower - self.__phase_transition_temperature_upper) * self.__heat_storage_zone_material_kJ_per_K_during_transition),
                            abs((-100 - self.__phase_transition_temperature_lower) * self.__heat_storage_zone_material_kJ_per_K_below_T_transition)
                        ]
                
                        Q1, Q2, Q3 = self.__calculate_heat_ranges(Q0_delivered[i], heat_ranges)
                        delta_temp_1 = Q1 / self.__heat_storage_zone_material_kJ_per_K_above_T_transition
                        delta_temp_2 = Q2 / self.__heat_storage_zone_material_kJ_per_K_during_transition
                        delta_temp_3 = Q3 / self.__heat_storage_zone_material_kJ_per_K_below_T_transition
                        
                        total_delta_temp = delta_temp_1 + delta_temp_2 + delta_temp_3 - total_delta_temp_dist[i]
                        zone_temp_C_end = zone_temp_C_dist[i] - total_delta_temp
                        
                        # Update values for the next iteration
                        zone_temp_C_dist[i] = zone_temp_C_end
                        total_delta_temp_dist[i] += total_delta_temp
                else:
                    break
        """
        
        return outlet_temp_C, zone_temp_C_dist, Q0_delivered, energy_charged

    def __charge_battery_hidraulic(self,
                      inlet_temp_C,
                      ):
    # Charge the battery (update the zones temperature).
    # It follows the same methodology as energy_demand function.
    # TODO Create code to be used in both functions.
        total_time_s = self.__simulation_time.timestep() * units.seconds_per_hour
        time_step_s = 20
        # Initial Reynold number
        water_kinematic_viscosity_m2_per_s = self.__calculate_water_kinematic_viscosity_m2_per_s(10, 53)
        reynold_number_at_1_l_per_min = self.__calculate_reynold_number_at_1_l_per_min(water_kinematic_viscosity_m2_per_s, self.__velocity_in_HEX_tube_at_1_l_per_min_m_per_s, self.__diameter_m)
        
        flow_rate_kg_per_s = (self.__flow_rate_l_per_min / 60) * WATER.density()
        n_time_steps = int(total_time_s / time_step_s)
    
        zone_temp_C_dist = self.__zone_temp_C_dist_initial.copy()
    
        Q0_charged = self.__n_zones*[0]
        # These three heats are the same.
        # Q0 = Heat given by the water. 
        # Q0 = Heat exchanged between water and zone material.
        # Q0 = Heat taken by the zone material.
        #iterating through time steps.
        total_charge = 0
        for j in range(n_time_steps):
            # Processing HB zones
            outlet_temp_C, zone_temp_C_dist, Q0_charged, __ = self.__process_heat_battery_zones(
                inlet_temp_C=inlet_temp_C,
                zone_temp_C_dist=zone_temp_C_dist,
                flow_rate_kg_per_s=flow_rate_kg_per_s,
                time_step_s=time_step_s,
                reynold_number_at_1_l_per_min=reynold_number_at_1_l_per_min,
                pwr_in=0)
            
            # RN for next time step.
            water_kinematic_viscosity_m2_per_s = self.__calculate_water_kinematic_viscosity_m2_per_s(inlet_temp_C, outlet_temp_C)
            reynold_number_at_1_l_per_min = self.__calculate_reynold_number_at_1_l_per_min(water_kinematic_viscosity_m2_per_s, self.__velocity_in_HEX_tube_at_1_l_per_min_m_per_s, self.__diameter_m)
            
            #water_density_kg_per_m3 = WATER.density() * units.litres_per_cubic_metre
            #flow_rate_m3_per_s = self.__flow_rate_l_per_min / units.m3_per_s_to_l_per_min
            #charge_per_time_step_kwh = (WATER.specific_heat_capacity_kWh() * units.kJ_per_kWh * water_density_kg_per_m3 * flow_rate_m3_per_s * (inlet_temp_C - outlet_temp_C))*time_step_s/units.seconds_per_hour
            energy_charged_ts = sum(Q0_charged)
            if outlet_temp_C < inlet_temp_C:
                total_charge += energy_charged_ts
            else:
                break
            
        self.__zone_temp_C_dist_initial = zone_temp_C_dist
        
        return total_charge

    def __charge_battery(self,
                      inlet_temp_C,
                      ):
    # Charge the battery (update the zones temperature).
    # It follows the same methodology as energy_demand function.
    # TODO Create code to be used in both functions.
        timestep: float = self.__simulation_time.timestep()
        time_available = self.__time_available(0.0, timestep)

        if self.__charge_control.is_on():
            pwr_in = self.__pwr_in
        else:
            pwr_in = 0.0
    
        time_step_s = 20
        # Initial Reynold number
        #water_kinematic_viscosity_m2_per_s = self.__calculate_water_kinematic_viscosity_m2_per_s(10, 53)
        #reynold_number_at_1_l_per_min = self.__calculate_reynold_number_at_1_l_per_min(water_kinematic_viscosity_m2_per_s, self.__velocity_in_HEX_tube_at_1_l_per_min_m_per_s, self.__diameter_m)
        
        #flow_rate_kg_per_s = (self.__flow_rate_l_per_min / 60) * WATER.density()
        n_time_steps = int(time_available * units.seconds_per_hour / time_step_s)

        zone_temp_C_dist = self.__zone_temp_C_dist_initial.copy()
    
        energy_charged = 0
        for j in range(n_time_steps):
            # Processing HB zones
            __, zone_temp_C_dist, __ , energy_charged_ts = self.__process_heat_battery_zones(
                inlet_temp_C=inlet_temp_C,
                zone_temp_C_dist=zone_temp_C_dist,
                flow_rate_kg_per_s=0,
                time_step_s=time_step_s,
                reynold_number_at_1_l_per_min=0,
                pwr_in=pwr_in,
                only_charging=True)
            
            self.__energy_charged += energy_charged_ts
            energy_charged += energy_charged_ts
            
            if energy_charged_ts == 0:
                break
             
        self.__zone_temp_C_dist_initial = zone_temp_C_dist
        
        return energy_charged, zone_temp_C_dist
    
    def __energy_output_max(self,
                            temp_output,
                            time_start=0.0):

        # Return the energy the battery can provide assuming the HB temperature inlet
        # is constant during HEM time step equal to the required emitter temperature (temp_output)
        # Maximun energy for a given HB zones temperature distribution and inlet temperature.
        # The calculation methodology is the same as described in the demand_energy function.
        # TODO create code to be used in both functions.
        
        total_time_s = self.__simulation_time.timestep() * units.seconds_per_hour
        time_step_s = 20
        
        if self.__charge_control.is_on():
            pwr_in = self.__pwr_in
        else:
            pwr_in = 0.0

        # Initial Reynold number
        water_kinematic_viscosity_m2_per_s = self.__calculate_water_kinematic_viscosity_m2_per_s(10, 53)
        reynold_number_at_1_l_per_min = self.__calculate_reynold_number_at_1_l_per_min(water_kinematic_viscosity_m2_per_s, self.__velocity_in_HEX_tube_at_1_l_per_min_m_per_s, self.__diameter_m)
        
        flow_rate_kg_per_s = (self.__flow_rate_l_per_min / 60) * WATER.density()
        
        zone_temp_C_dist = self.__zone_temp_C_dist_initial.copy()
        energy_delivered_HB = 0
        inlet_temp_C = temp_output
        n_time_steps = int(total_time_s / time_step_s)
        
        #iterating through time steps.
        for j in range(n_time_steps):
            # Processing HB zones
            outlet_temp_C, zone_temp_C_dist, Q0_delivered, __ = self.__process_heat_battery_zones(
                inlet_temp_C=inlet_temp_C,
                zone_temp_C_dist=zone_temp_C_dist,
                flow_rate_kg_per_s=flow_rate_kg_per_s,
                time_step_s=time_step_s,
                reynold_number_at_1_l_per_min=reynold_number_at_1_l_per_min,
                pwr_in=0)
                
            # RN for next time step.
            water_kinematic_viscosity_m2_per_s = self.__calculate_water_kinematic_viscosity_m2_per_s(inlet_temp_C, outlet_temp_C)
            reynold_number_at_1_l_per_min = self.__calculate_reynold_number_at_1_l_per_min(water_kinematic_viscosity_m2_per_s, self.__velocity_in_HEX_tube_at_1_l_per_min_m_per_s, self.__diameter_m)
            
            # Calculating the energy assuming that the radiator temperature is kept to the temp_output
            #water_density_kg_per_m3 = WATER.density() * units.litres_per_cubic_metre
            #flow_rate_m3_per_s = self.__flow_rate_l_per_min / units.m3_per_s_to_l_per_min
            #demand_per_time_step_kwh = (WATER.specific_heat_capacity_kWh() * units.kJ_per_kWh * water_density_kg_per_m3 * flow_rate_m3_per_s * (outlet_temp_C - temp_output))*time_step_s/units.seconds_per_hour
                                         
            energy_delivered_ts = sum(Q0_delivered)
            if outlet_temp_C > temp_output:
                # In this new method, adjust total energy to make more real with the 6 ts we have configured
                energy_delivered_HB += energy_delivered_ts
            else:
                break
            
            inlet_temp_C = temp_output
            
        if energy_delivered_HB < 0:
            energy_delivered_HB = 0
            
        return energy_delivered_HB * self.__n_units
    
    def __first_call(self):
        timestep: float = self.__simulation_time.timestep()
        current_hour: int = self.__simulation_time.current_hour()
        time_range = (current_hour)*self.__time_unit
        
        """
        charge_level: float = self.__charge_level
        charge_level_qin: float = charge_level
        target_charge: float = self.__charge_control.target_charge()

        # TODO: The following code is very similar in three different sections of the
        # Heat Battery implementation. Consider creating function with relevant arguments
        # and simplify the three instances to just one call
        self.__Q_in_ts = self.__electric_charge(time_range)

        # Calculate max charge level possible in next timestep
        if charge_level_qin < target_charge:
            delta_charge_level = (self.__Q_in_ts) * timestep / self.__heat_storage_capacity
            charge_level_qin += delta_charge_level
            if charge_level_qin > target_charge:
                charge_level_qin = target_charge

        # Estimating output rate at average of capacity in timestep
        max_output = self.__lab_test_rated_output(charge_level_qin)
        delta_charge_level = (max_output) * timestep / self.__heat_storage_capacity
        self.__Q_out_ts = self.__lab_test_rated_output(charge_level_qin - delta_charge_level / 2)
        self.__Q_loss_ts = self.__lab_test_losses(charge_level_qin - delta_charge_level / 2)
        # self.__max_output = max_output
        """
        self.__flag_first_call = False

    def __demand_energy(self,
                        service_name,
                        service_type,
                        energy_output_required,
                        temp_return_feed,
                        temp_output,
                        service_on,
                        time_start=0.0,
                        update_heat_source_state=True
                  ):
        # Return the energy provided by the HB during a HEM time step (assuming
        # an inlet temperature constant) and update the HB state (zones distribution temperatures) 
        # The HEM time step is divided into sub-timesteps. For each sub-timestep the zones temperature are
        # calculated (loop through zones). 
        # Discharging mode
        #if self.__simulation_time.current_hour() == 9:
        #    if update_heat_source_state and energy_output_required > 0:
        #        print("here")
            
            
        timestep: float = self.__simulation_time.timestep()
        time_available = self.__time_available(time_start, timestep)
        # __demand_energy is called for each service in each timestep
        # Some calculations are only required once per timestep
        # Perform these calculations here
        if self.__flag_first_call:
            self.__first_call()
        
        if self.__charge_control.is_on():
            pwr_in = self.__pwr_in
        else:
            pwr_in = 0.0
        
        
        if energy_output_required > self.__pipe_energy:
            energy_output_required -= self.__pipe_energy
            self.__pipe_energy = 0
        else:
            self.__pipe_energy -= energy_output_required
            energy_output_required = 0
        
        # Distributing energy demand through all units
        energy_demand: float = energy_output_required / self.__n_units
        
        # Initial Reynold number
        water_kinematic_viscosity_m2_per_s = self.__calculate_water_kinematic_viscosity_m2_per_s(10, 53)
        reynold_number_at_1_l_per_min = self.__calculate_reynold_number_at_1_l_per_min(water_kinematic_viscosity_m2_per_s, self.__velocity_in_HEX_tube_at_1_l_per_min_m_per_s, self.__diameter_m)
        
        flow_rate_kg_per_s = (self.__flow_rate_l_per_min / units.seconds_per_minute) * WATER.density()
        
        #n_time_steps = int(total_time_s / time_step_s)
        
        energy_delivered_HB = 0
        total_energy_low_temp = 0
        inlet_temp_C = temp_return_feed
        zone_temp_C_dist = self.__zone_temp_C_dist_initial.copy()
        
        if energy_output_required <= 0:
            if update_heat_source_state:
                self.__service_results.append({
                    'service_name': service_name,
                    'service_type': service_type,
                    'service_on': service_on,
                    'energy_output_required': energy_output_required,
                    'temp_output': temp_output,
                    'temp_inlet': temp_return_feed,
                    'time_running': 0,
                    'energy_delivered_HB': 0.0,
                    'energy_delivered_backup': 0.0,
                    'energy_delivered_total': 0.0,
                    'energy_delivered_low_temp': 0.0,
                    'energy_charged_during_service': 0.0,
                    'hb_zone_temperatures': zone_temp_C_dist,
                    'current_hb_power': 0,
                    })
            return energy_delivered_HB
        # iterating through time steps.
        #for j in range(n_time_steps):
        time_step_s = 1
        time_running_current_service = 0
        mode_operation = True # True: supply energy to emitter; False: running water to complete loop 
        
        minimum_time_required_to_run =  0
        energy_charged = 0
        
        while time_step_s > 0:
            # Processing HB zones
            outlet_temp_C, zone_temp_C_dist, Q0_delivered, energy_charged_ts = self.__process_heat_battery_zones(
                inlet_temp_C=inlet_temp_C,
                zone_temp_C_dist=zone_temp_C_dist,
                flow_rate_kg_per_s=flow_rate_kg_per_s,
                time_step_s=time_step_s,
                reynold_number_at_1_l_per_min=reynold_number_at_1_l_per_min,
                pwr_in=pwr_in)
            
            if update_heat_source_state:
                self.__energy_charged += energy_charged_ts
            energy_charged += energy_charged_ts
            
            time_running_current_service += time_step_s
            # RN for next time step.
            water_kinematic_viscosity_m2_per_s = self.__calculate_water_kinematic_viscosity_m2_per_s(temp_return_feed, outlet_temp_C)
            reynold_number_at_1_l_per_min = self.__calculate_reynold_number_at_1_l_per_min(water_kinematic_viscosity_m2_per_s, self.__velocity_in_HEX_tube_at_1_l_per_min_m_per_s, self.__diameter_m)
            
            # This is not necessary now
            #water_density_kg_per_m3 = WATER.density() * units.litres_per_cubic_metre
            #flow_rate_m3_per_s = self.__flow_rate_l_per_min / units.m3_per_s_to_l_per_min
            #demand_per_time_step_kwh = (WATER.specific_heat_capacity_kWh() * units.kJ_per_kWh * water_density_kg_per_m3 * flow_rate_m3_per_s * (outlet_temp_C - temp_return_feed))*time_step_s/units.seconds_per_hour
            #sumQ = sum(Q0_dist) / units.kJ_per_kWh
            
            energy_delivered_ts = sum(Q0_delivered) / units.kJ_per_kWh
            if outlet_temp_C > temp_output:
                if mode_operation:
                    energy_delivered_HB += energy_delivered_ts #demand_per_time_step_kwh
                    #balance = total_energy - energy_charged
                    max_instant_power = energy_delivered_ts / time_step_s
                    if max_instant_power > 0:
                        time_step_s = (energy_demand - energy_delivered_HB) / max_instant_power
                else:
                    self.__pipe_energy += energy_delivered_ts
                    
                if time_step_s > 20:
                    time_step_s = 20
                    
                if (energy_demand - energy_delivered_HB) < 0.0001:
                    #Energy supplied, run to complete water loop
                    if time_running_current_service > minimum_time_required_to_run:
                        break
                    
                    if mode_operation:
                        time_extra = minimum_time_required_to_run - time_running_current_service
                        mode_operation = False
                    else:
                        time_extra -= time_step_s

                    if time_extra > 20:
                        time_step_s = 20
                    else:
                        time_step_s = time_extra
                        
                    
                
                if time_running_current_service + time_step_s >  time_available * units.seconds_per_hour:
                    time_step_s = time_available * units.seconds_per_hour - time_running_current_service

            else:
                total_energy_low_temp += energy_delivered_ts
                if energy_delivered_HB > 0:
                    if time_running_current_service > minimum_time_required_to_run:
                        break
                    
                    if mode_operation:
                        time_extra = minimum_time_required_to_run - time_running_current_service
                        mode_operation = False
                    else:
                        time_extra -= time_step_s

                    if time_extra > 20:
                        time_step_s = 20
                    else:
                        time_step_s = time_extra
                else:
                    break
            
        if update_heat_source_state:
            self.__zone_temp_C_dist_initial = zone_temp_C_dist
            # self.__charge_level is set to updated charge level 
            # self.__charge_level = charge_level
            #
            # self.__energy_supply_conn.demand_energy(E_in * self.__n_units)
            # self.__energy_supply_connections[service_name].energy_out(E_out * self.__n_units)
            #
            self.__total_time_running_current_timestep += time_running_current_service / units.seconds_per_hour
            #
            self.__service_results.append({
                'service_name': service_name,
                'service_type': service_type,
                'service_on': service_on,
                'energy_output_required': energy_output_required,
                'temp_output': temp_output,
                'temp_inlet': temp_return_feed,
                'time_running': time_running_current_service,
                'energy_delivered_HB': energy_delivered_HB * self.__n_units,
                'energy_delivered_backup': 0.0,
                'energy_delivered_total': energy_delivered_HB * self.__n_units + 0.0,
                'energy_delivered_low_temp': total_energy_low_temp * self.__n_units,
                'energy_charged_during_service': energy_charged * self.__n_units,
                'hb_zone_temperatures': zone_temp_C_dist,
                'current_hb_power': 0,
                })
            #if self.__output_detailed_results is not None:
            #    self.__detailed_results.append(self.__service_results)
            
        return energy_delivered_HB * self.__n_units
    
    def __calc_auxiliary_energy(self, timestep, time_remaining_current_timestep):
        """Calculation of heat battery auxilary energy consumption"""

        #Energy used by circulation pump
        energy_aux = self.__total_time_running_current_timestep \
            * self.__power_circ_pump
        
        #Energy used in standby mode
        energy_aux += self.__power_standby * time_remaining_current_timestep

        self.__energy_supply_conn.demand_energy(energy_aux)

    def timestep_end(self):
        """" Calculations to be done at the end of each timestep"""
        timestep: float = self.__simulation_time.timestep()
        time_remaining_current_timestep = timestep - self.__total_time_running_current_timestep
        
        if self.__flag_first_call:
            self.__first_call()
        self.__flag_first_call = True
        
        # Consider how much of self.__pipe_energy is useful in next timestep
        # 1st aprox, only 85% is useful
        self.__pipe_energy *= 1.0

        # Calculatin auxiliary energy to provide services during timestep
        self.__calc_auxiliary_energy(timestep, time_remaining_current_timestep)
        
        """
        self.__Q_in_ts = 0
        self.__Q_out_ts = 0
        self.__Q_loss_ts = 0

        # Completing any charging left in the timestep and removing all losses from the charge level        
        # Calculating heat battery losses in timestep to correct charge level
        # Currently assumed all losses are to the exterior independently of the 
        # heat battery location
        # TODO: Assign thermal losses to relevant zone if heat battery is not outdoors.
        E_loss = self.__Q_loss_ts * time_remaining_current_timestep #kWh 
        E_in = self.__Q_in_ts * time_remaining_current_timestep #kWh 

        charge_level: float = self.__charge_level
        target_charge: float = self.__charge_control.target_charge()
        delta_charge_level = ( E_in - E_loss ) / self.__heat_storage_capacity
        # Calculate new charge level after accounting for energy in and out and cap at target_charge
        charge_level += delta_charge_level
        if charge_level > target_charge:
            E_in -= ( charge_level - target_charge ) * self.__heat_storage_capacity
            if E_in < 0.0:
                E_in = 0.0
                charge_level -= delta_charge_level 
                delta_charge_level = -E_loss / self.__heat_storage_capacity
                charge_level += delta_charge_level
            else:
                charge_level = target_charge
        
        # self.__charge_level is set to updated charge level 
        self.__charge_level = charge_level

        self.__energy_supply_conn.demand_energy(E_in * self.__n_units)

        current_hour: int = self.__simulation_time.current_hour()
        
        # Preparing Heat battery for next time step
        # Variables below need to be reset at the end of each timestep
        # Picking target charge level from control
        time_range = (current_hour + 1)*self.__time_unit

        target_charge: float = self.__charge_control.target_charge()
        charge_level_qin = self.__charge_level
        self.__Q_in_ts = self.__electric_charge(time_range)
        # Calculate max charge level possible in next timestep
        if charge_level_qin < target_charge:
            delta_charge_level = ( self.__Q_in_ts ) * timestep / self.__heat_storage_capacity
            charge_level_qin += delta_charge_level
            if charge_level_qin > target_charge:
                charge_level_qin = target_charge

        # Estimating output rate at average of capacity in timestep
        max_output = 0#self.__lab_test_rated_output(charge_level_qin)
        delta_charge_level = ( max_output ) * timestep / self.__heat_storage_capacity
        self.__Q_out_ts = 0#self.__lab_test_rated_output(charge_level_qin - delta_charge_level / 2)
        self.__Q_loss_ts = 0#self.__lab_test_losses(charge_level_qin - delta_charge_level / 2)
        
#        self.__max_output = max_output
        """
        # Charging battery for the remaining of the timestep. 
        end_of_ts_charge = 0.0
        zone_temp_C_dist = self.__zone_temp_C_dist_initial
        if self.__charge_control.is_on(): 
            end_of_ts_charge, zone_temp_C_dist = self.__charge_battery(self.__temp_of_charge)
            
        #if self.__charge_control.is_on(): 
        #    self.__energy_charged = self.__charge_battery_hidraulic(self.__temp_of_charge)
        
        self.__energy_supply_conn.demand_energy(self.__energy_charged * self.__n_units)


        # If detailed results are to be output, save the results from the current timestep
        
        if self.__detailed_results is not None:
            self.__service_results.append({
                'total_charge': self.__energy_charged * self.__n_units,
                'end_of_timestep_charge': end_of_ts_charge * self.__n_units,
                'hb_after_only_charge_zone_temp': zone_temp_C_dist,
                })
            self.__detailed_results.append(self.__service_results)
        
        # Variables below need to be reset at the end of each timestep.
        self.__total_time_running_current_timestep = 0.0
        self.__service_results = []
        self.__energy_charged = 0.0
        
    def output_detailed_results(self, hot_water_energy_output):
        """ Output detailed results of heat battery calculation """

        # Define parameters to output
        # Second element of each tuple controls whether item is summed for annual total
        
        output_parameters = [
            ('service_name', None, False),
            ('service_type', None, False),
            ('service_on', None, False),
            ('energy_output_required', 'kWh', True),
            ('temp_output', 'degC', False),
            ('temp_inlet', 'degC', False),
            ('time_running', 'secs', True),
            ('energy_delivered_HB', 'kWh', True),
            ('energy_delivered_backup', 'kWh', True),
            ('energy_delivered_total', 'kWh', True),
            ('energy_delivered_low_temp', 'kWh', True),
            ('energy_charged_during_service', 'kWh', True),
            ('hb_zone_temperatures','degC', False),
            ('current_hb_power','kW', False)
            ]
        aux_parameters = [
            ('total_charge', 'kWh', True),
            ('end_of_timestep_charge', 'kWh', True),
            ('hb_after_only_charge_zone_temp','degC', False),
            ]

        results_per_timestep = {'auxiliary': {}}
        # Report auxiliary parameters (not specific to a service)
        for parameter, param_unit, _ in aux_parameters:
            results_per_timestep['auxiliary'][(parameter, param_unit)] = []
            for t_idx, service_results in enumerate(self.__detailed_results):
                result = service_results[-1][parameter]
                results_per_timestep['auxiliary'][(parameter, param_unit)].append(result)
        # For each service, report required output parameters
        for service_idx, service_name in enumerate(self.__energy_supply_connections.keys()):
            results_per_timestep[service_name] = {}
            # Look up each required parameter
            for parameter, param_unit, _ in output_parameters:
                if parameter == "hb_zone_temperatures":
                    labels = [f"{parameter}{i}" for i in range(len(service_results[service_idx][parameter]))]
                    for label, result in zip(labels, service_results[service_idx][parameter]):
                        results_per_timestep[service_name][(label, param_unit)] = []
                else:
                    results_per_timestep[service_name][(parameter, param_unit)] = []
                # Look up value of required parameter in each timestep
                for t_idx, service_results in enumerate(self.__detailed_results):
                    if parameter == "hb_zone_temperatures":
                        labels = [f"{parameter}{i}" for i in range(len(service_results[service_idx][parameter]))]
                        for label, result in zip(labels, service_results[service_idx][parameter]):
                            results_per_timestep[service_name][(label, param_unit)].append(result)

                    else:
                        result = service_results[service_idx][parameter]
                        results_per_timestep[service_name][(parameter, param_unit)].append(result)
            # For water heating service, record hot water energy delivered from tank
            if self.__detailed_results[0][service_idx]['service_type'] == ServiceType.WATER_REGULAR :
                # For DHW, need to include storage and primary circuit losses.
                # Can do this by replacing H4 numerator with total energy
                # draw-off from hot water cylinder.
                # TODO Note that the below assumes that there is only one water
                #      heating service and therefore that all hot water energy
                #      output is assigned to that service. If the model changes in
                #      future to allow more than one hot water system, this code may
                #      need to be revised to handle that scenario.
                results_per_timestep[service_name][('energy_delivered_H4', 'kWh')] \
                    = hot_water_energy_output
            else:
                # TODO Note that the below assumes there is no buffer tank for
                #      space heating, which is not currently included in the
                #      model. If this is included in future, this code will need
                #      to be revised.
                results_per_timestep[service_name][('energy_delivered_H4', 'kWh')] \
                    = results_per_timestep[service_name][('energy_delivered_total', 'kWh')]

        results_annual = {
            'Overall': {
                (parameter, param_units): 0.0
                for parameter, param_units, incl_in_annual in output_parameters
                if incl_in_annual
                },
            'auxiliary': {},
            }
        results_annual['Overall'][('energy_delivered_H4', 'kWh')] = 0.0
        # Report auxiliary parameters (not specific to a service)
        for parameter, param_unit, incl_in_annual in aux_parameters:
            if incl_in_annual:
                results_annual['auxiliary'][(parameter, param_unit)] \
                    = sum(results_per_timestep['auxiliary'][(parameter, param_unit)])
        # For each service, report required output parameters
        for service_idx, service_name in enumerate(self.__energy_supply_connections.keys()):
            results_annual[service_name] = {}
            for parameter, param_unit, incl_in_annual in output_parameters:
                if incl_in_annual:
                    parameter_annual_total \
                        = sum(results_per_timestep[service_name][(parameter, param_unit)])
                    results_annual[service_name][(parameter, param_unit)] = parameter_annual_total
                    results_annual['Overall'][(parameter, param_unit)] += parameter_annual_total
            results_annual[service_name][('energy_delivered_H4', 'kWh')] \
                = sum(results_per_timestep[service_name][('energy_delivered_H4', 'kWh')])
            results_annual['Overall'][('energy_delivered_H4', 'kWh')] \
                += results_annual[service_name][('energy_delivered_H4', 'kWh')]

        return results_per_timestep, results_annual
