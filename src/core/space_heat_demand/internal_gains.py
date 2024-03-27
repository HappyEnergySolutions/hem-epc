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

    def __init__(self, energy_supply_conn, simulation_time, appliance_data, TFA):
        """ Construct a InternalGains object

        Arguments:
        todo - rewrite. also rewrite unit test.
        """

        self.__energy_supply_conn = energy_supply_conn
        self.__gains_fraction = appliance_data["gains_fraction"]
        self.__simulation_time  = simulation_time
        self.__start_day = appliance_data["start_day"]
        self.__time_series_step = appliance_data["time_series_step"]
        self.__total_floor_area = TFA
        self.__total_power_supply = self.total_power_supply(appliance_data)
        
    def total_power_supply(self, appliance_data):
        if "Events" in appliance_data.keys() and "Standby" in appliance_data.keys():
            self.__standby_power = appliance_data["Standby"]
            total_power_supply = [self.__standby_power for x in range(ceil(self.__simulation_time.total_steps() * self.__simulation_time.timestep() / self.__time_series_step))]
            for eventdict in appliance_data["Events"]:
                self.event_to_schedule(eventdict, total_power_supply)
        else:
            total_power_supply = expand_schedule(float, appliance_data['schedule'], "main", False)
        return total_power_supply
    
    def event_to_schedule(self, eventdict, total_power_supply):
        convolution = 0.0
        demand_W_event = eventdict["demand_W"]
        duration = eventdict["duration"]
        startoffset = eventdict["start"] % self.__time_series_step
        while convolution < duration:
            segment = min(self.__time_series_step - startoffset, duration - convolution)
            total_power_supply[floor((eventdict["start"] + convolution) / self.__time_series_step) % len(total_power_supply)] += (demand_W_event - self.__standby_power) * segment
            convolution += segment

    def total_internal_gain(self, zone_area):
        """ Return the total internal gain for the current timestep, in W """
        # Forward elctricity demand (in kWh) to relevant EnergySupply object
        total_power_supplied = self.__total_power_supply[self.__simulation_time.time_series_idx(self.__start_day, self.__time_series_step)] 
        total_power_supplied_zone = total_power_supplied * zone_area / self.__total_floor_area 
        total_energy_supplied_kWh = total_power_supplied_zone / units.W_per_kW * self.__simulation_time.timestep() # convert to kWh

        self.__energy_supply_conn.demand_energy(total_energy_supplied_kWh)

        return total_power_supplied_zone * self.__gains_fraction
