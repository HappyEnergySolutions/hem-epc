#!/usr/bin/env python3

"""
This module provides objects to model time controls.
"""

# Standard library imports
import sys
from heapq import nsmallest
from math import ceil
from collections import deque
from enum import Enum, auto

# Local imports
import core.units as units


class LogicType(Enum):
    MANUAL = auto()
    AUTOMATIC = auto()
    CELECT = auto()
    HHRSH = auto()

    @classmethod
    def from_string(cls, strval):
        strval = strval.lower()
        if strval == 'manual':
            return cls.MANUAL
        elif strval == 'automatic':
            return cls.AUTOMATIC
        elif strval == 'celect':
            return cls.CELECT
        elif strval == 'hhrsh':
            return cls.HHRSH
        else:
            sys.exit(f'LogicType ({strval}) not valid.')
            # TODO Exit just the current case instead of whole program entirely?

class OnOffTimeControl:
    """ An object to model a time-only control with on/off (not modulating) operation """

    def __init__(self, schedule, simulation_time, start_day, time_series_step):
        """ Construct an OnOffTimeControl object

        Arguments:
        schedule         -- list of boolean values where true means "on" (one entry per hour)
        simulation_time  -- reference to SimulationTime object
        start_day        -- first day of the time series, day of the year, 0 to 365 (single value)
        time_series_step -- timestep of the time series data, in hours
        """
        self.__schedule        = schedule
        self.__simulation_time = simulation_time
        self.__start_day = start_day
        self.__time_series_step = time_series_step

    def is_on(self):
        """ Return true if control will allow system to run """
        return self.__schedule[self.__simulation_time.time_series_idx(self.__start_day, self.__time_series_step)]


class ChargeControl:
    """ An object to model a control that governs electrical charging of a heat storage device 
        that can respond to signals from the grid, for example when carbon intensity is low """

    def __init__(self, 
                 logic_type, 
                 schedule, 
                 simulation_time, 
                 start_day, 
                 time_series_step, 
                 charge_level,
                 temp_charge_cut,
                 temp_charge_cut_delta,
                 min_target_charge_factor,
                 full_charge_temp_diff,
                 extcond,
                 external_sensor,
                 ):
        """ Construct a ChargeControl object

        Arguments:
        logic_type       -- Logic type: manual, automatic, celect, hhrsh
        schedule         -- list of boolean values where true means "on" (one entry per hour)
        simulation_time  -- reference to SimulationTime object
        start_day        -- first day of the time series, day of the year, 0 to 365 (single value)
        time_series_step -- timestep of the time series data, in hours__get_heat_cool_systems_for_zone
        charge_level     -- Proportion of the charge targeted for each day
        temp_charge_cut  -- Room temperature at which, if sensed during a charging hour, the control stops charging
        temp_charge_cut_delta -- array with values for a temperature adjustment which is applied 
                                 to the nominal internal air temperature above which the control stops 
                                 charging the device with heat.
        min_target_charge_factor --
        full_charge_temp_diff    --
        extcond               -- reference to ExternalConditions object
        external_sensor       -- external weather sensor that acts as a limiting device to prevent storage
                                 heaters from overcharging.
        """
        self.__logic_type      = logic_type
        self.__schedule        = schedule
        self.__simulation_time = simulation_time
        self.__start_day = start_day
        self.__time_series_step = time_series_step
        self.__charge_level = charge_level
        self.__temp_charge_cut = temp_charge_cut
        self.__temp_charge_cut_delta = temp_charge_cut_delta
        self.__min_target_charge_factor = min_target_charge_factor
        self.__full_charge_temp_diff = full_charge_temp_diff
        
        self.__external_conditions = extcond
        self.__external_sensor = external_sensor

        # Check definition is complete for chosen control logic
        logic_type = LogicType.from_string(self.__logic_type)
        if logic_type == LogicType.MANUAL:
            pass
        elif logic_type == LogicType.AUTOMATIC:
            if self.__temp_charge_cut is None:
                sys.exit("automatic ChargeControl definition is missing input parameters.")
                
        elif logic_type == LogicType.CELECT:
            if self.__temp_charge_cut is None \
            or self.__min_target_charge_factor is None \
            or self.__full_charge_temp_diff is None:
                sys.exit("celect ChargeControl definition is missing input parameters.")
                
        elif logic_type == LogicType.HHRSH:
            if self.__temp_charge_cut is None:
                sys.exit("hhrsh ChargeControl definition is missing input parameters.")
                
            self.__steps_day = int(units.hours_per_day / self.__simulation_time.timestep())
            self.__demand   = deque([None] * self.__steps_day, maxlen=self.__steps_day)
            self.__past_ext_temp     = deque([None] * self.__steps_day, maxlen=self.__steps_day)
            self.__future_ext_temp     = deque([0.0] * self.__steps_day, maxlen=self.__steps_day)
            for i in range(self.__steps_day):
                self.__future_ext_temp.append(self.__external_conditions.air_temp(i))
            self.__energy_to_store = 0.0

            # TODO: Consider adding solar data for HHRSH logic in addition to heating degree hours.
        else:
            sys.exit("Invalid logic type for charge control.")

    def logic_type(self):
        """ Return the logic type for this control """
        return self.__logic_type

    def is_on(self):
        """ Return true if control will allow system to run """
        return self.__schedule[self.__simulation_time.time_series_idx(self.__start_day, self.__time_series_step)]

    def target_charge(self, temp_air=None):
        """ Return the charge level value from the list given in inputs; one value per day """

        # Calculate target charge nominal when unit is on
        if self.is_on():
            target_charge_nominal = self.__charge_level[
                self.__simulation_time.time_series_idx_days(self.__start_day, self.__time_series_step)
            ]
        else:
            # If unit is off send 0.0 for target charge
            target_charge_nominal = 0.0
        
        logic_type = LogicType.from_string(self.__logic_type)
        
        if logic_type == LogicType.MANUAL:
            target_charge = target_charge_nominal
        else:
            """ automatic, celect and hhrsh control include temperature charge cut logic """
            temp_charge_cut = self.temp_charge_cut_corr()
        
        if temp_air is not None and \
           temp_air >= temp_charge_cut:
            # Control logic cut when temp_air is over temp_charge cut
            target_charge_nominal = 0.0
        
        if logic_type == LogicType.AUTOMATIC:
            # Automatic charge control can be achieved using internal thermostat(s) to
            # control the extent of charging of the heaters. All or nothing approach 
            
            # Controls can also be supplemented by an external weather sensor,
            # which tends to act as a limiting device to prevent the storage heaters from overcharging.
            if self.__external_sensor is not None:
                limit = self.__get_limit_factor(self.__external_conditions.air_temp())
                target_charge = target_charge_nominal * limit
            else:
                target_charge = target_charge_nominal
            
        
        elif logic_type == LogicType.CELECT:
            # A CELECT-type controller has electronic sensors throughout the dwelling linked 
            # to a central control device. It monitors the individual room sensors and optimises 
            # the charging of all the storage heaters individually (and may select direct acting 
            # heaters in preference to storage heaters).
        
            # Initial CELECT-type logic based on a reduction of the target charge inversely 
            # proportional to the room temperature to emulate more sophisticated central control
            # with room sensors. Experimental.
            
            # Modulate the target charge based on room temperature
            min_target_charge = self.__min_target_charge_factor * target_charge_nominal
            target_charge = min_target_charge + (target_charge_nominal - min_target_charge) \
                            * min((temp_charge_cut - temp_air) / self.__full_charge_temp_diff, 1.0)
        
        elif logic_type == LogicType.HHRSH:
            # A ‘high heat retention storage heater’ is one with heat retention not less 
            # than 45% measured according to BS EN 60531. It incorporates a timer, electronic 
            # room thermostat and fan to control the heat output. It is also able to estimate 
            # the next day’s heating demand based on external temperature, room temperature 
            # settings and heat demand periods. 

            target_charge = target_charge_nominal

        return target_charge
    
    def energy_to_store(self, energy_demand):
        """
        Returns energy estimated to be stored for HHRSH in each timestep
        """
        self.__demand.append(energy_demand)
        self.__future_ext_temp.append(self.__external_conditions.air_temp(self.__steps_day))
        self.__past_ext_temp.append(self.__external_conditions.air_temp())

        future_hdh = self.__calculate_heating_degree_hours(self.__future_ext_temp)
        past_hdh = self.__calculate_heating_degree_hours(self.__past_ext_temp)
        
        if future_hdh is None or past_hdh is None:
            self.__energy_to_store = None
        else:
            self.__energy_to_store = future_hdh / past_hdh * sum(self.__demand)
        
        # No energy can be added when control is off
        if not self.is_on():
            self.__energy_to_store = 0.0

        return self.__energy_to_store

    def temp_charge_cut_corr(self):
        """
        Correct nominal/json temp_charge_cut with monthly table 
        Arguments

        returns -- temp_charge_cut (corrected)
        """
        if self.__temp_charge_cut_delta is not None:
            temp_charge_cut_delta = self.__temp_charge_cut_delta[self.__simulation_time.time_series_idx(self.__start_day, self.__time_series_step)]
        else:
            temp_charge_cut_delta = 0.0
            
        temp_charge_cut = self.__temp_charge_cut + temp_charge_cut_delta

        return temp_charge_cut

    def __calculate_heating_degree_hours(self, temps):
        total_hdh = 0
        for temp in temps:
            if temp is None:
                return None
            # Note 18.0 degC hardcoded for degree hours calculation
            hdh = max(18.0 - temp, 0)
            total_hdh += hdh
        return total_hdh

    def __get_limit_factor(self, external_temp):
        correlation = self.__external_sensor["correlation"]

        # Edge cases: If temperature is below the first point or above the last point
        if external_temp <= correlation[0]["temperature"]:
            return correlation[0]["max_charge"]
        elif external_temp >= correlation[-1]["temperature"]:
            return correlation[-1]["max_charge"]

        # Linear interpolation
        for i in range(1, len(correlation)):
            temp_1 = correlation[i - 1]["temperature"]
            max_charge_1 = correlation[i - 1]["max_charge"]
            temp_2 = correlation[i]["temperature"]
            max_charge_2 = correlation[i]["max_charge"]

            if temp_1 <= external_temp <= temp_2 and \
               temp_1 != temp_2:
                # Perform linear interpolation
                slope = (max_charge_2 - max_charge_1) / (temp_2 - temp_1)
                limit = max_charge_1 + slope * (external_temp - temp_1)
                return limit

        # Default return if something goes wrong
        #return 1.0
        sys.exit("Calculation of limiting factor linked to external sensor for automatic control failed.")
    
class OnOffCostMinimisingTimeControl:

    def __init__(
            self,
            schedule,
            simulation_time,
            start_day,
            time_series_step,
            time_on_daily,
            ):
        """ Construct an OnOffCostMinimisingControl object

        Arguments:
        schedule         -- list of cost values (one entry per time_series_step)
        simulation_time  -- reference to SimulationTime object
        start_day        -- first day of the time series, day of the year, 0 to 365 (single value)
        time_series_step -- timestep of the time series data, in hours
        time_on_daily    -- number of "on" hours to be set per day
        """
        self.__simulation_time = simulation_time
        self.__start_day = start_day
        self.__time_series_step = time_series_step
        self.__time_on_daily = time_on_daily

        timesteps_per_day = int(units.hours_per_day / time_series_step)
        timesteps_on_daily = int(time_on_daily / time_series_step)
        time_series_len_days = ceil(len(schedule) * time_series_step / units.hours_per_day)

        # For each day of schedule, find the specified number of hours with the lowest cost
        self.__schedule = []
        for day in range(0, time_series_len_days):
            # Get part of the schedule for current day
            schedule_day_start = day * timesteps_per_day
            schedule_day_end = schedule_day_start + timesteps_per_day
            schedule_day = schedule[schedule_day_start : schedule_day_end]

            # Find required number of timesteps with lowest costs
            schedule_day_cost_lowest = sorted(set(nsmallest(timesteps_on_daily, schedule_day)))

            # Initialise boolean schedule for day
            schedule_onoff_day = [False] * timesteps_per_day

            # Set lowest cost times to True, then next lowest etc. until required
            # number of timesteps have been set to True
            assert len(schedule_onoff_day) == len(schedule_day)
            timesteps_to_be_allocated = timesteps_on_daily
            for cost in schedule_day_cost_lowest:
                for idx, entry in enumerate(schedule_day):
                    if timesteps_to_be_allocated < 1:
                        break
                    if entry == cost:
                        schedule_onoff_day[idx] = True
                        timesteps_to_be_allocated -= 1

            # Add day of schedule to overall
            self.__schedule.extend(schedule_onoff_day)

    def is_on(self):
        """ Return true if control will allow system to run """
        return self.__schedule[self.__simulation_time.time_series_idx(self.__start_day, self.__time_series_step)]


class SetpointTimeControl:
    """ An object to model a control with a setpoint which varies per timestep """

    def __init__(
            self,
            schedule,
            simulation_time,
            start_day,
            time_series_step,
            setpoint_min=None,
            setpoint_max=None,
            default_to_max=None,
            duration_advanced_start=0.0,
            ):
        """ Construct a SetpointTimeControl object

        Arguments:
        schedule         -- list of float values (one entry per hour)
        simulation_time  -- reference to SimulationTime object
        start_day        -- first day of the time series, day of the year, 0 to 365 (single value)
        time_series_step -- timestep of the time series data, in hours
        setpoint_min -- min setpoint allowed
        setpoint_max -- max setpoint allowed
        default_to_max -- if both min and max limits are set but setpoint isn't,
                          whether to default to min (False) or max (True) 
        duration_advanced_start -- how long before heating period the system
                                   should switch on, in hours
        """
        self.__schedule        = schedule
        self.__simulation_time = simulation_time
        self.__start_day = start_day
        self.__time_series_step = time_series_step
        self.__setpoint_min = setpoint_min
        self.__setpoint_max = setpoint_max
        self.__default_to_max = default_to_max
        self.__timesteps_advstart \
            = round(duration_advanced_start / self.__simulation_time.timestep())

    def in_required_period(self):
        """ Return true if current time is inside specified time for heating/cooling
        
        (not including timesteps where system is only on due to min or max
        setpoint or advanced start)
        """
        schedule_idx = self.__simulation_time.time_series_idx(
            self.__start_day,
            self.__time_series_step,
            )
        setpnt = self.__schedule[schedule_idx]
        return (setpnt is not None)

    def is_on(self):
        """ Return true if control will allow system to run """
        schedule_idx = self.__simulation_time.time_series_idx(
            self.__start_day,
            self.__time_series_step,
            )
        setpnt = self.__schedule[schedule_idx]

        if setpnt is None:
            # Look ahead for duration of warmup period: system is on if setpoint
            # is not None heating period if found
            for timesteps_ahead in range(1, 1 + self.__timesteps_advstart):
                if len(self.__schedule) <= schedule_idx + timesteps_ahead:
                    # Stop looking ahead if we have reached the end of the schedule
                    break
                if self.__schedule[schedule_idx + timesteps_ahead] is not None:
                    # If heating period starts within duration of warmup period
                    # from now, system is on
                    return True

        # For this type of control, system is always on if min or max are set
        if setpnt is None and self.__setpoint_min is None and self.__setpoint_max is None:
            return False
        else:
            return True

    def setpnt(self):
        """ Return setpoint for the current timestep """
        schedule_idx = self.__simulation_time.time_series_idx(
            self.__start_day,
            self.__time_series_step,
            )
        setpnt = self.__schedule[schedule_idx]

        if setpnt is None:
            # Look ahead for duration of warmup period and use setpoint from
            # start of heating period if found
            for timesteps_ahead in range(1, 1 + self.__timesteps_advstart):
                if len(self.__schedule) <= schedule_idx + timesteps_ahead:
                    # Stop looking ahead if we have reached the end of the schedule
                    break
                if self.__schedule[schedule_idx + timesteps_ahead] is not None:
                    # If heating period starts within duration of warmup period
                    # from now, use setpoint from start of heating period
                    setpnt = self.__schedule[schedule_idx + timesteps_ahead]
                    break

        if setpnt is None:
            # If no setpoint value is in the schedule, use the min/max if set
            if self.__setpoint_max is None and self.__setpoint_min is None:
                pass # Use setpnt None
            elif self.__setpoint_max is not None and self.__setpoint_min is None:
                setpnt = self.__setpoint_max
            elif self.__setpoint_min is not None and self.__setpoint_max is None:
                setpnt = self.__setpoint_min
            else: # min and max both set
                if self.__default_to_max is None:
                    sys.exit('ERROR: Setpoint not set but min and max both set, '
                             'and which to use by default not specified')
                elif self.__default_to_max:
                    setpnt = self.__setpoint_max
                else:
                    setpnt = self.__setpoint_min
        else:
            # If there is a maximum limit, take the lower of this and the schedule value
            if self.__setpoint_max is not None:
                setpnt = min(self.__setpoint_max, setpnt)
            # If there is a minimum limit, take the higher of this and the schedule value
            if self.__setpoint_min is not None:
                setpnt = max(self.__setpoint_min, setpnt)
        return setpnt
