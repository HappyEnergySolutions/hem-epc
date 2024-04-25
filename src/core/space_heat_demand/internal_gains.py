#!/usr/bin/env python3

"""
This module provides objects to represent the internal gains.
"""
# Standard library imports
from math import ceil, floor

# Local imports
import core.units as units
from core.schedule import expand_schedule, expand_events


class InternalGains:
    """ An object to represent internal gains """

    def __init__(self, total_internal_gains, simulation_time, start_day, time_series_step):
        """ Construct a InternalGains object

        Arguments:
        total_internal_gains -- list of internal gains, in W/m2 (one entry per hour)
        simulation_time      -- reference to SimulationTime object
        start_day            -- first day of the time series, day of the year, 0 to 365 (single value)
        time_series_step     -- timestep of the time series data, in hours
        """
        self.__total_internal_gains = total_internal_gains
        self.__simulation_time  = simulation_time
        self.__start_day = start_day
        self.__time_series_step = time_series_step

    def total_internal_gain(self, zone_area):
        """ Return the total internal gain for the current timestep in W"""
        return self.__total_internal_gains[self.__simulation_time.time_series_idx(self.__start_day, self.__time_series_step)] * zone_area


class ApplianceGains:
    """ An object to represent internal gains and energy consumption from appliances"""

    def __init__(self, total_energy_supply, energy_supply_conn, gains_fraction, simulation_time, start_day, time_series_step):
        """ Construct a InternalGains object

        Arguments:
        total_energy_supply      -- list of energy supply from appliances, in W / m2 (one entry per hour)
        energy_supply_connection -- reference to EnergySupplyConnection object representing
                                    the electricity supply attached to the appliance
        gains_fraction           -- fraction of energy supply which is counted as an internal gain
        simulation_time          -- reference to SimulationTime object
        start_day                -- first day of the time series, day of the year, 0 to 365 (single value)
        time_series_step         -- timestep of the time series data, in hours
        """
        self.__total_energy_supply = total_energy_supply
        self.__energy_supply_conn = energy_supply_conn
        self.__gains_fraction = gains_fraction
        self.__simulation_time  = simulation_time
        self.__start_day = start_day
        self.__time_series_step = time_series_step

    def total_internal_gain(self, zone_area):
        """ Return the total internal gain for the current timestep, in W """
        # Forward elctricity demand (in kWh) to relevant EnergySupply object
        total_energy_supplied = self.__total_energy_supply[self.__simulation_time.time_series_idx(self.__start_day, self.__time_series_step)] 
        total_energy_supplied_W = total_energy_supplied * zone_area # convert to W
        total_energy_supplied_kWh = total_energy_supplied_W / units.W_per_kW * self.__simulation_time.timestep() # convert to kWh

        self.__energy_supply_conn.demand_energy(total_energy_supplied_kWh)

        return total_energy_supplied_W * self.__gains_fraction


class EventApplianceGains:
    """ An object to represent internal gains and energy consumption from appliances"""

    def __init__(self, energy_supply_conn, simulation_time, appliance_data, TFA):
        """ Construct a InternalGains object

        Arguments:
        energy_supply_connection -- reference to EnergySupplyConnection object representing
                                    the electricity supply attached to the appliance
        simulation_time          -- reference to SimulationTime object
        appliance_data           -- dictionary of appliance gains data from project dict, including:
                                    gains_fraction    -- proportion of appliance demand turned into heat gains
                                    start_day         -- first day of the time series, day of the year, 0 to 365 (single value)
                                    time_series_step  -- timestep of the time series data, in hours
                                    Standby           -- appliance power consumption when not in use in Watts
                                    Events            -- list of appliance usage events, which are dictionaries,
                                                         containing demand_W, start and duration, 
                                                         with start and duration in hours
        TFA                      -- total floor area of dwelling
        """

        self.__energy_supply_conn = energy_supply_conn
        self.__gains_fraction = appliance_data["gains_fraction"]
        self.__simulation_time  = simulation_time
        self.__start_day = appliance_data["start_day"]
        self.__time_series_step = appliance_data["time_series_step"]
        self.__total_floor_area = TFA
        self.__standby_power = appliance_data["Standby"]
        self.__usage_events = appliance_data["Events"]
        self.__total_power_supply = self.__total_power_supply()
        
    def __total_power_supply(self):
        #initialize list with standby power on all timesteps
        total_power_supply = [self.__standby_power for x in range(\
                                ceil(self.__simulation_time.total_steps()
                                     * self.__simulation_time.timestep()
                                     / self.__time_series_step))]
        #todo - this loop could be adapted to only add events within a particular window
        #in order to implement load shifting
        #we need an time series telling us the peak hours (ie 7 hour tariff?)
        #and to be aware of the other demand present in the dwelling at a given timestep
        #and then if the demand of a particular appliance event would put us over a limit, shift the load?
        
        
        
        for eventdict in self.__usage_events:
            self.event_to_schedule(eventdict, total_power_supply)
        return total_power_supply
    
    def event_to_schedule(self, eventdict, total_power_supply, start_shift = 0):
        demand_W_event = eventdict["demand_W"]
        start = eventdict["start"] + start_shift
        duration = eventdict["duration"]
        startoffset = start % self.__time_series_step
        
        #if the event overruns the end of the timestep it starts in,
        #power needs to be allocated to two (or more) timesteps
        #according to the length of time within each timestep the appliance is being used for
        integralx = 0.0
        while integralx < duration:
            segment = min(self.__time_series_step - startoffset, duration - integralx)
            idx = floor((start + integralx) 
                         / self.__time_series_step)\
                        % len(total_power_supply)
            #subtract standby power from the added event power
            #as it is already accounted for when the list is initialised
            total_power_supply[idx] += (demand_W_event - self.__standby_power) * segment
            integralx += segment

    def total_internal_gain(self, zone_area):
        """ Return the total internal gain for the current timestep, in W """
        # Forward elctricity demand (in kWh) to relevant EnergySupply object
        total_power_supplied = self.__total_power_supply[self.__simulation_time.time_series_idx(self.__start_day, self.__time_series_step)] 
        total_power_supplied_zone = total_power_supplied * zone_area / self.__total_floor_area 
        total_energy_supplied_kWh = total_power_supplied_zone / units.W_per_kW * self.__simulation_time.timestep() # convert to kWh

        self.__energy_supply_conn.demand_energy(total_energy_supplied_kWh)

        return total_power_supplied_zone * self.__gains_fraction
