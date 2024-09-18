#!/usr/bin/env python3

"""
This module provides object(s) to model the behaviour of electric storage heaters.
"""

# Third-party imports
import sys
from enum import Enum, auto
from scipy.integrate import solve_ivp
import numpy as np
from scipy.integrate._ivp.ivp import OdeResult
import types
from typing import Union
from collections import deque
from copy import deepcopy
from scipy.interpolate import interp1d

# Local imports
import core.units as units
from core.space_heat_demand.zone import Zone
from core.energy_supply.energy_supply import EnergySupplyConnection
from core.simulation_time import SimulationTime
from core.controls.time_control import LogicType, ChargeControl, SetpointTimeControl

class OutputMode(Enum):
    MIN = 'min'
    MAX = 'max'

class AirFlowType(Enum):
    FAN_ASSISTED = auto()
    DAMPER_ONLY = auto()

    @classmethod
    def from_string(cls, strval):
        if strval == 'fan-assisted':
            return cls.FAN_ASSISTED
        elif strval == 'damper-only':
            return cls.DAMPER_ONLY
        else:
            sys.exit('AirFlowType (' + str(strval) + ') not valid.')
            # TODO Exit just the current case instead of whole program entirely?

class ElecStorageHeater:
    """ Class to represent electric storage heaters """

    def __init__(
        self,
        pwr_in: float,
        rated_power_instant: float,
        storage_capacity: float,
        air_flow_type: str,
        frac_convective: float,
        fan_pwr: float,
        n_units: int,
        zone: Zone,
        energy_supply_conn: EnergySupplyConnection,
        simulation_time: SimulationTime,
        control: SetpointTimeControl,
        charge_control: ChargeControl,
        ESH_min_output : float,
        ESH_max_output : float,
        ext_cond,
    ):
        """Construct an ElecStorageHeater object

        Arguments:
        pwr_in               -- in kW (Charging)
        rated_power_instant  -- in kW (Instant backup)
        storage_capacity     -- in kWh
        air_flow_type        -- string specifying type of Electric Storage Heater:
                             -- fan-assisted
                             -- damper-only
        frac_convective      -- convective fraction for heating (TODO: Check if necessary)
        fan_pwr              -- Fan power [W]
        n_units              -- number of units install in zone
        zone                 -- zone where the unit(s) is/are installed
        energy_supply_conn   -- reference to EnergySupplyConnection object
        simulation_time      -- reference to SimulationTime object
        control              -- reference to a control object which must implement is_on() and setpnt() funcs
        charge_control       -- reference to a ChargeControl object which must implement different logic types
                                for charging the Electric Storage Heaters. 
        ESH_min_output       -- Data from test showing the output from the storage heater when not actively 
                                outputting heat, i.e. case losses only (with units kW)
        ESH_max_output       -- Data from test showing the output from the storage heater when it is actively 
                                outputting heat, e.g. damper open / fan running (with units kW)
        extcond              -- reference to ExternalConditions object
        """

        self.__pwr_in: float = pwr_in
        self.__pwr_instant: float = rated_power_instant
        self.__storage_capacity: float = storage_capacity
        self.__air_flow_type: str = AirFlowType.from_string(air_flow_type)
        self.__frac_convective: float = frac_convective
        self.__n_units: int = n_units
        self.__zone: Zone = zone
        self.__energy_supply_conn: EnergySupplyConnection = energy_supply_conn
        self.__simulation_time: SimulationTime = simulation_time
        self.__control: SetpointTimeControl = control
        self.__charge_control: ChargeControl = charge_control
        self.__fan_pwr = fan_pwr

        self.__external_conditions = ext_cond
        self.temp_air: float = self.__zone.temp_internal_air()  # °C Room temperature
        # Power for driving fan
        # TODO: Modify fan energy calculation to SFP
        # self.__sfp: float = 0.0

        # Initialising other variables
        # Parameters
        self.__state_of_charge = 0
        # This represents the temperature difference between the core and the room on the first column
        # and the fraction of air flow relating to the nominal as defined above on the second column
        self.__ESH_min_output = ESH_min_output
        self.__ESH_max_output = ESH_max_output
        self.__energy_in: float = 0.0
        
        # Relevant for HHRSH
        self.__demand_met   = 0.0
        self.__demand_unmet = 0.0
        self.__prev_timestep = -1
        
        # Zone initial set point
        self.__zone_setpnt_init = self.__zone.setpnt_init()
        
        # Convert ESH_max_output to NumPy arrays without sorting
        self.__soc_max_array = np.array([pair[0] for pair in self.__ESH_max_output])
        self.__power_max_array = np.array([pair[1] for pair in self.__ESH_max_output])

        # Convert ESH_min_output to NumPy arrays without sorting
        self.__soc_min_array = np.array([pair[0] for pair in self.__ESH_min_output])
        self.__power_min_array = np.array([pair[1] for pair in self.__ESH_min_output])

        # Validate that both SOC arrays are in strictly decreasing order
        if not np.all(self.__soc_max_array[:-1] >= self.__soc_max_array[1:]):
            raise ValueError("ESH_max_output SOC values must be in decreasing order (from 1.0 to 0.0).")
        if not np.all(self.__soc_min_array[:-1] >= self.__soc_min_array[1:]):
            raise ValueError("ESH_min_output SOC values must be in decreasing order (from 1.0 to 0.0).")

        # Validate that both SOC arrays start at 1.0 and end at 0.0
        if not np.isclose(self.__soc_max_array[0], 1.0):
            raise ValueError("The first SOC value in ESH_max_output must be 1.0 (fully charged).")
        if not np.isclose(self.__soc_max_array[-1], 0.0):
            raise ValueError("The last SOC value in ESH_max_output must be 0.0 (fully discharged).")

        if not np.isclose(self.__soc_min_array[0], 1.0):
            raise ValueError("The first SOC value in ESH_min_output must be 1.0 (fully charged).")
        if not np.isclose(self.__soc_min_array[-1], 0.0):
            raise ValueError("The last SOC value in ESH_min_output must be 0.0 (fully discharged).")

        # Validate that for any SOC, power_max >= power_min
        # Sample a fine grid of SOCs and ensure power_max >= power_min
        fine_soc = np.linspace(0.0, 1.0, 1000)
        power_max_fine = interp1d(
            self.__soc_max_array,
            self.__power_max_array,
            kind='linear',
            fill_value="extrapolate",
            bounds_error=False,
            assume_sorted=True
        )(fine_soc)
        power_min_fine = interp1d(
            self.__soc_min_array,
            self.__power_min_array,
            kind='linear',
            fill_value="extrapolate",
            bounds_error=False,
            assume_sorted=True
        )(fine_soc)

        if not np.all(power_max_fine >= power_min_fine):
            raise ValueError("At all SOC levels, ESH_max_output must be >= ESH_min_output.")
        
        self.__heat_retention_ratio = self.__heat_retention_output()

        # Create interpolation functions for Power(SOC)
        self.__power_max_func = interp1d(
            self.__soc_max_array,
            self.__power_max_array,
            kind='linear',
            fill_value=(self.__power_max_array[0], self.__power_max_array[-1]),
            bounds_error=False,
            assume_sorted=True
        )

        self.__power_min_func = interp1d(
            self.__soc_min_array,
            self.__power_min_array,
            kind='linear',
            fill_value=(self.__power_min_array[0], self.__power_min_array[-1]),
            bounds_error=False,
            assume_sorted=True
        )

    def temp_setpnt(self):
        return self.__control.setpnt()

    def in_required_period(self):
        return self.__control.in_required_period()

    def frac_convective(self):
        return self.__frac_convective

    def __convert_to_kwh(self, power: float, time: float) -> float:
        """
        Converts power value supplied to the correct energy unit
        Arguments
        power -- Power value in watts
        time -- length of the time active

        returns -- Energy in kWh
        """
        return power / units.W_per_kW * time

    def __heat_retention_output(self):
        """
        Simulates the heat retention over 16 hours in OutputMode.MIN.
        
        Starts with a SOC of 1.0 and calculates the SOC after 16 hours.
        This is a self-contained function, and the SOC is not stored in self.__state_of_charge.
    
        :return: Final SOC after 16 hours.
        """
        # Set initial state of charge to 1.0 (fully charged)
        state_of_charge = 1.0
        capacity = self.__storage_capacity
    
        # Total time for the simulation (16 hours)
        total_time = 16.0
        time_remaining = total_time
    
        # Select the SOC and power arrays for OutputMode.MIN
        soc_array = self.__soc_min_array
        power_array = self.__power_min_array
    
        energy_delivered = 0.0
        time_used = 0.0
    
        # Loop through until time runs out or the SOC reaches 0
        while time_remaining > 0 and state_of_charge > 0:
            # Find the current SOC index
            current_index = np.searchsorted(-soc_array, -state_of_charge, side='right') - 1
            current_index = np.clip(current_index, 0, len(soc_array) - 2)
    
            current_power = power_array[current_index]
            next_soc = soc_array[current_index + 1]
            soc_diff = state_of_charge - next_soc
            # Energy that can be delivered to reach the next SOC level
            energy_to_next_soc = soc_diff * capacity  # in kWh
            # Time required to deliver this energy at current_power
            if current_power > 0:
                time_to_next_soc = energy_to_next_soc / current_power  # in hours
            else:
                # If power is zero, cannot deliver any energy
                break
    
            if time_remaining >= time_to_next_soc:
                # Deliver energy_to_next_soc
                energy_delivered += energy_to_next_soc
                time_used += time_to_next_soc
                time_remaining -= time_to_next_soc
                state_of_charge = next_soc  # Move to the next SOC level
            else:
                # Deliver as much as possible within the remaining time
                energy_delivered += current_power * time_remaining
                time_used += time_remaining
                state_of_charge -= (current_power * time_remaining) / capacity
                state_of_charge = max(state_of_charge, 0)
                time_remaining = 0  # No time left
    
        # Return the final state of charge after 16 hours
        return state_of_charge

    def __energy_output(self, mode: OutputMode):
        """
        Calculates the energy that can be delivered based on the mode ('min' or 'max').

        :param mode: 'min' for minimum energy delivery, 'max' for maximum energy delivery.
        :return: Tuple containing (energy_delivered in kWh, time_used in hours).
        """
        if mode == OutputMode.MIN:
            soc_array = self.__soc_min_array
            power_array = self.__power_min_array
        elif mode == OutputMode.MAX:
            soc_array = self.__soc_max_array
            power_array = self.__power_max_array
        else:
            raise ValueError("Invalid mode. Choose Mode.MIN or Mode.MAX.")

        energy_delivered = 0.0
        time_used = 0.0
        time_remaining = self.__simulation_time.timestep()  # Obtain timestep from simulation_time
        current_soc = self.__state_of_charge
        capacity = self.__storage_capacity

        while time_remaining > 0 and current_soc > 0:
            # Find the current SOC index
            current_index = np.searchsorted(-soc_array, -current_soc, side='right') - 1
            current_index = np.clip(current_index, 0, len(soc_array) - 2)

            current_power = power_array[current_index]
            next_soc = soc_array[current_index + 1]
            soc_diff = current_soc - next_soc
            # Energy that can be delivered to reach the next SOC level
            energy_to_next_soc = soc_diff * capacity  # in kWh
            # Time required to deliver this energy at current_power
            if current_power > 0:
                time_to_next_soc = energy_to_next_soc / current_power  # in hours
            else:
                # If power is zero, cannot deliver any energy
                break

            if time_remaining >= time_to_next_soc:
                # Deliver energy_to_next_soc
                energy_delivered += energy_to_next_soc
                time_used += time_to_next_soc
                time_remaining -= time_to_next_soc
                current_soc = next_soc  # Move to the next SOC level
            else:
                # Deliver as much as possible within the remaining time
                energy_delivered += current_power * time_remaining
                time_used += time_remaining
                current_soc -= (current_power * time_remaining) / capacity
                current_soc = max(current_soc, 0)
                time_remaining = 0  # No time left

        return energy_delivered, time_used

    def energy_output_min(self):
        """
        Calculates the minimum energy that must be delivered based on ESH_min_output.

        :return: Tuple containing (minimum energy deliverable in kWh, time used in hours).
        """
        return self.__energy_output(OutputMode.MIN)[0] * self.__n_units # called externally, factoring in all units

    def __energy_output_max(self):
        """
        Calculates the maximum energy that can be delivered based on ESH_max_output.

        :return: Tuple containing (maximum energy deliverable in kWh, time used in hours).
        """
        return self.__energy_output(OutputMode.MAX) # called internally, per unit

    def __electric_charge(self, time: float) -> float:
        """
        Calculates power required for unit
        Arguments
        time -- current time period that we are looking at

        returns -- Power required in watts
        """
        # Run this funciton only once per timestep
        current_timestep = self.__simulation_time.index()
        if current_timestep > self.__prev_timestep:
            # Reset values for next timestep
            self.__prev_timestep = deepcopy(current_timestep)
        
            # Initialising variables
            self.__pwr_required = 0.0
            
            logic_type = LogicType.from_string(self.__charge_control.logic_type())
            
            if logic_type == LogicType.MANUAL:
                # Implements the "Manual" control logic for ESH
                target_charge: float = self.__charge_control.target_charge()
                
            elif logic_type == LogicType.AUTOMATIC:
                # Implements the "Automatic" control logic for ESH
                # Automatic charge control can be achieved using internal thermostat(s) to
                # control the extent of charging of the heaters. 
                # Availability of electricity to the heaters may be controlled by the electricity 
                # supplier on the basis of daily weather predictions (see 24-hour tariff, 12.4.3); 
                # this should be treated as automatic charge control.
                # This is currently included by the schedule parameter in ToU object
                
                # TODO: Check and implement if external temperature sensors are also used for Automatic controls.
            
                target_charge: float = self.__charge_control.target_charge(self.temp_air)
                
            elif logic_type == LogicType.CELECT:
                # Implements the "CELECT" control logic for ESH
                # A CELECT-type controller has electronic sensors throughout the dwelling linked 
                # to a central control device. It monitors the individual room sensors and optimises 
                # the charging of all the storage heaters individually (and may select direct acting 
                # heaters in preference to storage heaters).
            
                target_charge = self.__charge_control.target_charge(self.temp_air)
                            
            elif logic_type == LogicType.HHRSH:
                # Implements the "HHRSH" control logic for ESH
                # A ‘high heat retention storage heater’ is one with heat retention not less 
                # than 45% measured according to BS EN 60531. It incorporates a timer, electronic 
                # room thermostat and fan to control the heat output. It is also able to estimate 
                # the next day’s heating demand based on external temperature, room temperature 
                # settings and heat demand periods. 
    
                energy_to_store = self.__charge_control.energy_to_store(self.__demand_met + self.__demand_unmet, self.__zone_setpnt_init)

                # None means not enough past data to do the calculation (Initial 24h of the calculation)
                # We go for a full load of the hhrsh
                if energy_to_store is None:
                    energy_to_store = self.__pwr_in * units.hours_per_day
                
                if energy_to_store > 0:
                    if self.__heat_retention_ratio is None:
                        sys.exit("Heat retention ratio is required for HHRSH.")
                        
                    energy_stored = self.__state_of_charge * self.__storage_capacity #kWh
                    
                    if self.__heat_retention_ratio <= 0:
                        energy_to_add = self.__storage_capacity - energy_stored #kWh
                    else:
                        energy_to_add = (1.0 / self.__heat_retention_ratio) * ( energy_to_store - energy_stored ) #kWh
                        
                    pwr_to_add = energy_to_add / self.__simulation_time.timestep() #kW
                    pwr_max_add = (1 - self.__state_of_charge) * self.__storage_capacity / self.__simulation_time.timestep() #kW
                    pwr_to_add = max(0,min(pwr_to_add,pwr_max_add))
        
                    # Activate if decided that HHRSH has a room temperature cut off sensor for charging
                    #target_charge: float = self.__charge_control.target_charge(self.temp_air)
                    # Activate if decided that HHRSH does NOT have a room temperature cut off sensor for charging
                    target_charge: float = self.__charge_control.target_charge(None)
                    
                    self.__pwr_required = pwr_to_add * target_charge
    
            else:
                sys.exit("Invalid logic type for ToU control assigned to ElectricStorageHeater.")
    
            if logic_type != LogicType.HHRSH and self.__state_of_charge <= target_charge:
                self.__pwr_required = (target_charge - self.__state_of_charge) * self.__storage_capacity / self.__simulation_time.timestep() #kW
                                      
            self.__pwr_required = min(self.__pwr_required, self.__pwr_in)
        
        return self.__pwr_required
      
    def demand_energy(self, energy_demand: float) -> float:
        """
        Determines the amount of energy to release based on energy demand and optionally charge
        the ESH (Electric Storage Heater). Handles charging based on a ratio during discharging,
        where the ratio defines the proportion of the maximum charging rate allowed during discharging.

        :param energy_demand: Energy demand in kWh.
        :return: Tuple containing (net_energy_delivered in kWh, energy_charged in kWh).
        """
        timestep = self.__simulation_time.timestep()
        energy_demand = energy_demand / self.__n_units
        energy_instant: float = 0.0
        # Calculate minimum energy that can be delivered
        q_released_min, __ = self.__energy_output(OutputMode.MIN)

        if q_released_min > energy_demand:
            # Deliver at least the minimum energy
            energy_delivered = q_released_min
            time_used = 0
            self.__demand_met = q_released_min
            self.__demand_unmet = 0
        else:
            # Calculate maximum energy that can be delivered only when needed
            q_released_max, time_used_max = self.__energy_output_max()

            if q_released_max < energy_demand:
                # Deliver as much as possible up to the maximum energy
                energy_delivered = q_released_max
                time_used = time_used_max
                self.__demand_met = q_released_max
                self.__demand_unmet = energy_demand - q_released_max
                # For now, we assume demand not met from storage is topped-up by
                # the direct top-up heater (if applicable). If still some unmet, 
                # this is reported as unmet demand. 
                energy_instant = min(self.__demand_unmet, self.__pwr_instant * timestep) #kWh
            else:
                # Deliver the demanded energy
                energy_delivered = energy_demand
                time_used = (energy_demand / q_released_max) * time_used_max if q_released_max > 0 else 0.0
                self.__demand_met = energy_demand
                self.__demand_unmet = 0

        # Ensure energy_delivered does not exceed q_released_max
        energy_delivered = min(energy_delivered, q_released_max if 'q_released_max' in locals() else q_released_min)

        # Update SOC (state of charge) based on energy_delivered
        self.__state_of_charge -= energy_delivered / self.__storage_capacity
        self.__state_of_charge = max(self.__state_of_charge, 0.0)

        # If charging is allowed, calculate the energy that can be charged in the total available time
        energy_charged = self.__electric_charge(self.__simulation_time.current_hour()) * self.__simulation_time.timestep()
        
        # the purpose of this calculation is to calculate fan energy required by the device
        energy_for_fan: float = 0.0
        power_for_fan: float = 0.0
        if self.__air_flow_type == AirFlowType.FAN_ASSISTED and time_used > 0:
            power_for_fan: float = self.__fan_pwr
            energy_for_fan = self.__convert_to_kwh(power=power_for_fan, time=time_used)

        self.__energy_supply_conn.demand_energy(self.__n_units * (energy_charged + energy_for_fan + energy_instant) )

        # Update state of charge again to account for charging
        self.__state_of_charge += energy_charged / self.__storage_capacity
        self.__state_of_charge = np.clip(self.__state_of_charge, 0.0, 1.0)  # Ensure SOC is within bounds

        return self.__n_units * (energy_delivered + energy_instant)
