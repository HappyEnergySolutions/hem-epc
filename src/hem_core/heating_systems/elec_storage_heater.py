#!/usr/bin/env python3

"""
This module provides the base class for dry core heat storage systems.
This includes the common functionality for electrical storage and discharge
that is shared between Electric Storage Heaters and Dry Core Heat Batteries.
"""

# Third-party imports
from enum import Enum
from scipy.integrate import solve_ivp
import numpy as np
from copy import deepcopy
from scipy.interpolate import interp1d
from abc import ABC, abstractmethod

# Local imports
import hem_core.units as units
from hem_core.space_heat_demand.zone import Zone
from hem_core.energy_supply.energy_supply import EnergySupplyConnection
from hem_core.simulation_time import SimulationTime
from hem_core.controls.time_control import ChargeControl, SetpointTimeControl
from hem_core.heating_systems import ServiceType
from hem_core.material_properties import WATER
from hem_core.input_output.enums import (
    AirFlowType,
    ControlLogicType,
)

class OutputMode(Enum):
    MIN = 'min'
    MAX = 'max'


class HeatStorageDryCore(ABC):
    """ Base class for dry core heat storage systems """

    def __init__(
        self,
        pwr_in: float,
        storage_capacity: float,
        n_units: int,
        simulation_time: SimulationTime,
        charge_control: ChargeControl,
        ESH_min_output : float,
        ESH_max_output : float,
        ext_cond,
    ):
        """Construct a HeatStorageDryCore object

        Arguments:
        pwr_in               -- in kW (Charging)
        storage_capacity     -- in kWh
        n_units              -- number of units installed
        simulation_time      -- reference to SimulationTime object
        charge_control       -- reference to a ChargeControl object
        ESH_min_output       -- Data from test showing the output from the storage heater when not actively 
                                outputting heat, i.e. case losses only (with units kW)
        ESH_max_output       -- Data from test showing the output from the storage heater when it is actively 
                                outputting heat, e.g. damper open / fan running (with units kW)
        extcond              -- reference to ExternalConditions object
        """

        self.__pwr_in: float = pwr_in
        self.__storage_capacity: float = storage_capacity
        self.__n_units: int = n_units
        self.__simulation_time: SimulationTime = simulation_time
        self.__charge_control: ChargeControl = charge_control

        self.__external_conditions = ext_cond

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
        
        # Convert ESH_max_output to NumPy arrays without sorting
        self.__soc_max_array = np.array([pair[0] for pair in self.__ESH_max_output])
        self.__power_max_array = np.array([pair[1] for pair in self.__ESH_max_output])

        # Convert ESH_min_output to NumPy arrays without sorting
        self.__soc_min_array = np.array([pair[0] for pair in self.__ESH_min_output])
        self.__power_min_array = np.array([pair[1] for pair in self.__ESH_min_output])

        # Validate that both SOC arrays are in strictly increasing order
        if not np.all(self.__soc_max_array[:-1] <= self.__soc_max_array[1:]):
            raise ValueError("ESH_max_output SOC values must be in increasing order (from 0.0 to 1.0).")
        if not np.all(self.__soc_min_array[:-1] <= self.__soc_min_array[1:]):
            raise ValueError("ESH_min_output SOC values must be in increasing order (from 0.0 to 1.0).")
        
        # Validate that both SOC arrays start at 0.0 and end at 1.0
        if not np.isclose(self.__soc_max_array[0], 0.0):
            raise ValueError("The first SOC value in ESH_max_output must be 0.0 (fully discharged).")
        if not np.isclose(self.__soc_max_array[-1], 1.0):
            raise ValueError("The last SOC value in ESH_max_output must be 1.0 (fully charged).")
        
        if not np.isclose(self.__soc_min_array[0], 0.0):
            raise ValueError("The first SOC value in ESH_min_output must be 0.0 (fully discharged).")
        if not np.isclose(self.__soc_min_array[-1], 1.0):
            raise ValueError("The last SOC value in ESH_min_output must be 1.0 (fully charged).")

        # Validate that for any SOC, power_max >= power_min
        # Sample a fine grid of SOCs and ensure power_max >= power_min
        fine_soc = np.linspace(0.0, 1.0, 100)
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
            fill_value=(0, 0),  # Ensures SOC outside bounds returns 0 power
            bounds_error=False,  # No errors for SOC values outside the bounds
            assume_sorted=True   # Assume the SOC array is sorted
        )(fine_soc)

        if not np.all(power_max_fine >= power_min_fine):
            raise ValueError("At all SOC levels, ESH_max_output must be >= ESH_min_output.")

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
        
        self.__heat_retention_ratio = self.__heat_retention_output()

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
        initial_soc = 1.0
        
        # Total time for the simulation (16 hours)
        total_time = 16.0 # This is the value from BS EN 60531 for determining heat retention ability
        
        # Select the SOC and power arrays for OutputMode.MIN
        soc_array = self.__soc_min_array
        power_func = self.__power_min_func
    
        # Set up interpolation function for Power vs SOC
        power_interp = interp1d(
            soc_array,
            power_func(soc_array),  # Ensure power_func(soc_array) is correct
            kind='linear',
            fill_value="extrapolate",  # We still use extrapolate, but let's check the bounds
            bounds_error=False,
            assume_sorted=True
        )
    
        # Define the ODE for SOC and energy delivered (no charging, only discharging)
        def soc_ode(t, y):
            soc = y  # y[0] is SOC, y[1] is total energy delivered
            
            # Ensure SOC stays within bounds
            soc = np.clip(soc, 0, 1)
            
            # Discharging: calculate power used based on SOC
            discharge_rate = -power_interp(soc)
            # Track the total energy delivered (discharged energy)
            ddelivered_dt = -discharge_rate  # Energy delivered (positive value)
            
            # SOC rate of change (discharging), divided by storage capacity
            dsoc_dt = -ddelivered_dt / self.__storage_capacity
    
            return [dsoc_dt]
        
        # Solve the ODE for SOC and cumulative energy delivered
        sol = solve_ivp(soc_ode, [0, total_time], [initial_soc], method='RK45', rtol=1e-1, atol=1e-3)
        
        # Final state of charge after 16 hours
        final_soc = sol.y[0][-1]
        
        # Clip the final SOC to ensure it's between 0 and 1
        final_soc = np.clip(final_soc, 0.0, 1.0)
        
        # Return the final state of charge after 16 hours
        return final_soc

    def __energy_output(self, mode: OutputMode):
        """
        Calculates the energy that can be delivered based on the mode ('min' or 'max'),
        and also returns the energy charged during the same timestep.
        
        :param mode: 'min' for minimum energy delivery, 'max' for maximum energy delivery.
        :return: Tuple containing (energy_delivered in kWh, time_used in hours, energy_charged in kWh).
        """
        if mode == OutputMode.MIN:
            soc_array = self.__soc_min_array
            power_func = self.__power_min_func
        elif mode == OutputMode.MAX:
            soc_array = self.__soc_max_array
            power_func = self.__power_max_func
        else:
            raise ValueError("Invalid mode. Choose Mode.MIN or Mode.MAX.")
        
        # Set up interpolation function for Power vs SOC
        power_interp = interp1d(
            soc_array,
            power_func(soc_array),  # Ensure power_func(soc_array) is correct
            kind='linear',
            fill_value="extrapolate",
            bounds_error=False,
            assume_sorted=True
            )
    
        # Charging: determine the maximum power available for charging
        target_charge = self.__target_electric_charge(self.__simulation_time.current_hour())
        if target_charge > 0:
            charge_rate = self.__pwr_in
            soc_max = target_charge
        else:
            charge_rate = 0
            soc_max = 1.0

        # Define the ODE for SOC, total energy charged, and total energy delivered
        def soc_ode(t, y):
            soc, energy_charged, energy_delivered = y  # y[0] is SOC, y[1] is total energy charged, y[2] is total energy delivered
            
            # Ensure SOC stays within bounds
            soc = np.clip(soc, 0, soc_max)
            
            # Discharging: calculate power used based on SOC
            discharge_rate = -power_interp(soc)
            # Track the total energy delivered (discharged energy)
            ddelivered_dt = -discharge_rate  # Energy delivered (positive value) is tracked separately
            
            # Track the total energy charged
            if soc < soc_max:
                dcharged_dt = charge_rate
            else:
                dcharged_dt = min(ddelivered_dt, self.__pwr_in) if target_charge > 0 else 0.0
    
            # Net SOC rate of change (discharge + charge), divided by storage capacity
            dsoc_dt = (-ddelivered_dt + dcharged_dt) / self.__storage_capacity
            return [dsoc_dt, dcharged_dt, ddelivered_dt]
    
        # Event function to stop the solver when SOC reaches 0
        def soc_zero_event(t, y):
            soc = y[0]
            return soc  # This will trigger when soc reaches 0
    
        # Set the event to terminate the integration when SOC reaches 0
        soc_zero_event.terminal = True
        soc_zero_event.direction = -1  # Detects when SOC is decreasing and crosses zero
    
        # Set initial conditions
        current_soc = self.__state_of_charge
        initial_energy_charged = 0.0  # No energy charged initially
        initial_energy_delivered = 0.0  # No energy delivered initially
        time_remaining = self.__simulation_time.timestep()  # in hours
    
        # Solve the ODE for SOC, cumulative energy charged, and cumulative energy delivered
        sol = solve_ivp(
            soc_ode, 
            [0, time_remaining], 
            [current_soc, initial_energy_charged, initial_energy_delivered], 
            method='RK45', 
            rtol=1e-4, 
            atol=1e-6, 
            events=soc_zero_event  # Add the event function
        )
        
        final_soc = sol.y[0][-1]
        
        # Total energy charged during the timestep
        total_energy_charged = sol.y[1][-1]
        
        # Total energy delivered during the timestep
        total_energy_delivered = sol.y[2][-1]
    
        # Total time used in delivering energy
        time_used = sol.t_events[0][0] if sol.t_events[0].size > 0 else sol.t[-1]  # Use event time if it was triggered

        # Return the total energy delivered, time used, and total energy charged
        print(total_energy_delivered, time_used, total_energy_charged, final_soc)
        return total_energy_delivered, time_used, total_energy_charged, final_soc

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

    def __target_electric_charge(self, time: float) -> float:
        """
        Calculates target charge from potential to charge system
        Arguments
        time -- current time period that we are looking at

        returns -- target charge
        """
        temp_air = self._get_temp_for_charge_control()
        
        if self.__charge_control.logic_type() == ControlLogicType.MANUAL:
            # Implements the "Manual" control logic for ESH
            target_charge: float = self.__charge_control.target_charge()
            
        elif self.__charge_control.logic_type() == ControlLogicType.AUTOMATIC:
            # Implements the "Automatic" control logic for ESH
            # Automatic charge control can be achieved using internal thermostat(s) to
            # control the extent of charging of the heaters. 
            # Availability of electricity to the heaters may be controlled by the electricity 
            # supplier on the basis of daily weather predictions (see 24-hour tariff, 12.4.3); 
            # this should be treated as automatic charge control.
            # This is currently included by the schedule parameter in charge control object
            
            # TODO: Check and implement if external temperature sensors are also used for Automatic controls.
        
            target_charge: float = self.__charge_control.target_charge(temp_air)
            
        elif self.__charge_control.logic_type() == ControlLogicType.CELECT:
            # Implements the "CELECT" control logic for ESH
            # A CELECT-type controller has electronic sensors throughout the dwelling linked 
            # to a central control device. It monitors the individual room sensors and optimises 
            # the charging of all the storage heaters individually (and may select direct acting 
            # heaters in preference to storage heaters).
        
            target_charge = self.__charge_control.target_charge(temp_air)
                        
        elif self.__charge_control.logic_type() == ControlLogicType.HHRSH:
            # Implements the "HHRSH" control logic for ESH
            # A 'high heat retention storage heater' is one with heat retention not less 
            # than 45% measured according to BS EN 60531. It incorporates a timer, electronic 
            # room thermostat and fan to control the heat output. It is also able to estimate 
            # the next day's heating demand based on external temperature, room temperature 
            # settings and heat demand periods. 

            energy_to_store = self.__charge_control.energy_to_store(self.__demand_met + self.__demand_unmet, self._get_zone_setpoint_for_hhrsh())

            # None means not enough past data to do the calculation (Initial 24h of the calculation)
            # We go for a full load of the hhrsh
            if energy_to_store is None:
                energy_to_store = self.__pwr_in * units.hours_per_day
            
            if energy_to_store > 0:
                if self.__heat_retention_ratio is None:
                    raise ValueError("Heat retention ratio is required for HHRSH.")
                    
                energy_stored = self.__state_of_charge * self.__storage_capacity #kWh
                
                if self.__heat_retention_ratio <= 0:
                    energy_to_add = self.__storage_capacity - energy_stored #kWh
                else:
                    energy_to_add = (1.0 / self.__heat_retention_ratio) * ( energy_to_store - energy_stored ) #kWh
                    
                target_charge_hhrsh = self.__state_of_charge + energy_to_add / self.__storage_capacity
                target_charge_hhrsh = np.clip(target_charge_hhrsh,0,1.0)
            else:
                target_charge_hhrsh = 0
            # target_charge (from input file, or zero when control is off) applied here 
            # is treated as an upper limit for target charge
            target_charge: float = min(self.__charge_control.target_charge(None), target_charge_hhrsh)

        else:
            raise ValueError("Invalid logic type for charge control assigned to ElectricStorageHeater.")
    
        return target_charge

    @abstractmethod
    def _get_temp_for_charge_control(self) -> float:
        """Get temperature for charge control calculations.
        
        Subclasses should override this to provide appropriate temperature
        (e.g., zone air temperature for ESH, or None for heat batteries).
        """
        pass

    @abstractmethod
    def _get_zone_setpoint_for_hhrsh(self) -> float:
        """Get zone setpoint for HHRSH calculations.
        
        Subclasses should override this to provide appropriate setpoint.
        """
        pass

    @abstractmethod
    def demand_energy(self, energy_demand: float) -> float:
        """
        Process energy demand. Must be implemented by subclasses.
        """
        pass

    # Accessors for subclasses to use protected attributes
    def _get_state_of_charge(self) -> float:
        return self.__state_of_charge
    
    def _set_state_of_charge(self, soc: float):
        self.__state_of_charge = np.clip(soc, 0.0, 1.0)
    
    def _get_storage_capacity(self) -> float:
        return self.__storage_capacity
    
    def _get_pwr_in(self) -> float:
        return self.__pwr_in
    
    def _get_n_units(self) -> int:
        return self.__n_units
    
    def _get_simulation_time(self) -> SimulationTime:
        return self.__simulation_time
    
    def _get_demand_met(self) -> float:
        return self.__demand_met
    
    def _set_demand_met(self, value: float):
        self.__demand_met = value
    
    def _get_demand_unmet(self) -> float:
        return self.__demand_unmet
    
    def _set_demand_unmet(self, value: float):
        self.__demand_unmet = value

    def _get_power_max_func(self):
        """Protected accessor for maximum power interpolation function"""
        return self.__power_max_func
    
    def _get_power_min_func(self):
        """Protected accessor for minimum power interpolation function"""
        return self.__power_min_func
    
    def _energy_output(self, mode: OutputMode):
        """Protected method for subclasses to access __energy_output"""
        return self.__energy_output(mode)
    
    def _energy_output_max(self):
        """Protected method for subclasses to access __energy_output_max"""
        return self.__energy_output_max()
    
    def _convert_to_kwh(self, power: float, time: float) -> float:
        """Protected version of convert_to_kwh for subclasses"""
        return self.__convert_to_kwh(power, time)

class ElecStorageHeater(HeatStorageDryCore):
    """ Class to represent electric storage heaters """

    def __init__(
        self,
        pwr_in: float,
        rated_power_instant: float,
        storage_capacity: float,
        air_flow_type: AirFlowType,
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
        output_detailed_results=False,
    ):
        """Construct an ElecStorageHeater object

        Arguments:
        pwr_in               -- in kW (Charging)
        rated_power_instant  -- in kW (Instant backup)
        storage_capacity     -- in kWh
        air_flow_type        -- str enum specifying type of Electric Storage Heater:
                                -- AirFlowType.FAN_ASSISTED
                                -- AirFlowType.DAMPER_ONLY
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
        output_detailed_results -- flag to create detailed emitter output results
        """
        # Initialize base class
        super().__init__(
            pwr_in=pwr_in,
            storage_capacity=storage_capacity,
            n_units=n_units,
            simulation_time=simulation_time,
            charge_control=charge_control,
            ESH_min_output=ESH_min_output,
            ESH_max_output=ESH_max_output,
            ext_cond=ext_cond
        )

        self.__pwr_instant: float = rated_power_instant
        self.__air_flow_type: AirFlowType = air_flow_type
        self.__frac_convective: float = frac_convective
        self.__zone: Zone = zone
        self.__energy_supply_conn: EnergySupplyConnection = energy_supply_conn
        self.__control: SetpointTimeControl = control
        self.__fan_pwr = fan_pwr

        self.__output_detailed_results = output_detailed_results
        self.temp_air: float = self.__zone.temp_internal_air()  # °C Room temperature
        # Power for driving fan
        # TODO: Modify fan energy calculation to SFP
        # self.__sfp: float = 0.0

        # Initialising other variables
        self.__energy_in: float = 0.0
        
        # Zone initial set point
        self.__zone_setpnt_init = self.__zone.setpnt_init()
        
        # Create instance variable for emitter detailed output 
        if self.__output_detailed_results:
            self.__esh_detailed_results = {}
        else:
            self.__esh_detailed_results  = None

    def temp_setpnt(self):
        return self.__control.setpnt()

    def in_required_period(self):
        return self.__control.in_required_period()

    def frac_convective(self):
        return self.__frac_convective

    def _get_temp_for_charge_control(self) -> float:
        """Get temperature for charge control calculations."""
        return self.__zone.temp_internal_air()

    def _get_zone_setpoint_for_hhrsh(self) -> float:
        """Get zone setpoint for HHRSH calculations."""
        return self.__zone_setpnt_init
      
    def demand_energy(self, energy_demand: float) -> float:
        """
        Determines the amount of energy to release based on energy demand, while also handling the
        energy charging and logging fan energy.
        
        :param energy_demand: Energy demand in kWh.
        :return: Total net energy delivered (including instant heating and fan energy).
        """
        timestep = self._get_simulation_time().timestep()
        energy_demand = energy_demand / self._get_n_units()
        self.__energy_instant: float = 0.0
    
        # Initialize time_used_max and energy_charged_max to default values
        time_used_max: float = 0.0
        energy_charged_max: float = 0.0
    
        # Calculate minimum energy that can be delivered
        q_released_min, __, self.__energy_charged, final_soc = self._energy_output(OutputMode.MIN)
    
        if q_released_min > energy_demand:
            # Deliver at least the minimum energy
            self.__energy_delivered = q_released_min
            self._set_demand_met(q_released_min)
            self._set_demand_unmet(0)
        else:
            # Calculate maximum energy that can be delivered
            q_released_max, time_used_max, self.__energy_charged, final_soc = self._energy_output_max()
            
            if q_released_max < energy_demand:
                # Deliver as much as possible up to the maximum energy
                self.__energy_delivered = q_released_max
                self._set_demand_met(q_released_max)
                self._set_demand_unmet(energy_demand - q_released_max)

                # For now, we assume demand not met from storage is topped-up by
                # the direct top-up heater (if applicable). If still some unmet, 
                # this is reported as unmet demand.
                if self.__pwr_instant:
                    self.__energy_instant = min(self._get_demand_unmet(), self.__pwr_instant * timestep)  # kWh
                    time_instant = self.__energy_instant / self.__pwr_instant
                    time_used_max += time_instant
                    time_used_max = min(time_used_max, timestep)
                    
            else:
                # Deliver the demanded energy
                self.__energy_delivered = energy_demand
                if q_released_max > 0:
                    time_used_max *= energy_demand / q_released_max
                self._set_demand_met(energy_demand)
                self._set_demand_unmet(0)
    
        # Ensure energy_delivered does not exceed q_released_max
        self.__energy_delivered = min(self.__energy_delivered, q_released_max if 'q_released_max' in locals() else q_released_min)

        new_state_of_charge = self._get_state_of_charge() + (self.__energy_charged - self.__energy_delivered) / self._get_storage_capacity()
        new_state_of_charge = np.clip(new_state_of_charge, 0.0, 1.0)
        self._set_state_of_charge(new_state_of_charge)
    
        # Calculate fan energy
        self.__energy_for_fan: float = 0.0
        power_for_fan: float = 0.0
        if self.__air_flow_type == AirFlowType.FAN_ASSISTED and 'q_released_max' in locals():
            power_for_fan = self.__fan_pwr
            self.__energy_for_fan = self._convert_to_kwh(power=power_for_fan, time=time_used_max)
    
        # Log the energy charged, fan energy, and total energy delivered
        self.__energy_supply_conn.demand_energy(
            self._get_n_units() * (self.__energy_charged + self.__energy_instant + self.__energy_for_fan)
        )

        #If detailed results flag is set populate dict with values 
        if self.__output_detailed_results:

            dr_list = [self._get_simulation_time().index(), self._get_n_units(), energy_demand, 
                       self.__energy_delivered, self.__energy_instant,
                       self.__energy_charged, self.__energy_for_fan,
                       self._get_state_of_charge(), final_soc, time_used_max ]
        
            self.__esh_detailed_results[self._get_simulation_time().index()] = dr_list

        # Return total net energy delivered (discharged + instant heat + fan energy)
        return self._get_n_units() * (self.__energy_delivered + self.__energy_instant)

    def output_esh_results(self):
        ''' Return the data dictionary containing detailed emitter results'''
        return self.__esh_detailed_results



# Base class for dry core heat battery services
class HeatBatteryDryCoreService:
    """Base class for services provided by dry core heat battery."""
    
    def __init__(self, heat_battery, service_name, control=None):
        """Construct a HeatBatteryDryCoreService object
        
        Arguments:
        heat_battery -- reference to the HeatBatteryDryCore object providing the service
        service_name -- name of the service demanding energy from the heat battery
        control -- reference to a control object which must implement is_on() func
        """
        self._heat_battery = heat_battery
        self._service_name = service_name
        self._control = control

    def is_on(self):
        if self._control is not None:
            return self._control.is_on()
        else:
            return True


# Updated service classes inheriting from base
class HeatBatteryDryCoreServiceWaterRegular(HeatBatteryDryCoreService):
    """Wrapper for DHW service from dry core heat battery."""
    
    def __init__(self, heat_battery, heat_battery_data, service_name, 
                 cold_feed, simulation_time, controlmin, controlmax):
        super().__init__(heat_battery, service_name, controlmin)
        self._cold_feed = cold_feed
        self._simulation_time = simulation_time
        self._controlmin = controlmin
        self._controlmax = controlmax
    
    def get_cold_water_source(self):
        return self._cold_feed
    
    def get_temp_hot_water(self):
        volume = 20 # Nominal volumen to calculate water temperature from battery
        inlet_temp = self._cold_feed.temperature()
        return self._heat_battery._HeatBatteryDryCore__get_temp_hot_water(
                            inlet_temp,
                            volume)
    
    def demand_hot_water(self, usage_events):
        """Process hot water demand through dry core heat battery."""
        energy_demand = 0.0
        temp_hot_water = 0.0
        
        if usage_events is not None:
            filtered_events = filter(lambda e: 'warm_volume' in e, usage_events)
            for event in filtered_events:
                warm_temp = event['temperature']
                warm_volume = event['warm_volume']
                
                if warm_temp > temp_hot_water:
                    temp_hot_water = warm_temp
                
                energy_content = WATER.volumetric_energy_content_kWh_per_litre(
                    warm_temp,
                    self._cold_feed.temperature()
                )
                energy_demand += warm_volume * energy_content
        
        service_on = self.is_on()
        if not service_on:
            energy_demand = 0.0
        
        return self._heat_battery._HeatBatteryDryCore__demand_energy(
            self._service_name,
            ServiceType.DOMESTIC_HOT_WATER_REGULAR,
            energy_demand,
            self._cold_feed.temperature(),
            temp_hot_water,
            service_on,
            update_heat_source_state=True
        )


class HeatBatteryDryCoreServiceSpace(HeatBatteryDryCoreService):
    """Wrapper for space heating service from dry core heat battery."""
    
    def __init__(self, heat_battery, service_name, control):
        super().__init__(heat_battery, service_name, control)
    
    def temp_setpnt(self):
        return self._control.setpnt()
    
    def in_required_period(self):
        return self._control.in_required_period()
    
    def demand_energy(self, energy_demand, temp_flow, temp_return, 
                     time_start=0.0, update_heat_source_state=True):
        """Process space heating demand through dry core heat battery."""
        service_on = self.is_on()
        if not service_on:
            energy_demand = 0.0

        return self._heat_battery._HeatBatteryDryCore__demand_energy(
            self._service_name,
            ServiceType.SPACE,
            energy_demand,
            temp_return,
            temp_flow,
            service_on,
            update_heat_source_state=update_heat_source_state,
        )
    
    def energy_output_max(self, temp_output, temp_return_feed, time_start=0.0):
        """Calculate maximum energy output for space heating."""
        if not self.is_on():
            return 0.0
        
        return self._heat_battery._HeatBatteryDryCore__energy_output_max(
            temp_output, 
            time_start
        )


class HeatBatteryDryCore(HeatStorageDryCore):
    """Class to represent dry core heat batteries.
    
    These batteries use electrical storage similar to ESH but provide
    heating through water services (space heating via (e.g.) radiators and DHW).
    """

    def __init__(
        self,
        heat_battery_dict,
        charge_control,
        energy_supply,
        energy_supply_conn,
        simulation_time,
        ext_cond,
        n_units=1,
        output_detailed_results=False,
    ):
        """Construct a HeatBatteryDryCore object

        Arguments:
        heat_battery_dict     -- dict with heat battery properties
        charge_control        -- reference to ChargeControl object
        energy_supply         -- reference to EnergySupply object
        energy_supply_conn    -- reference to EnergySupplyConnection object
        simulation_time       -- reference to SimulationTime object
        ext_cond             -- reference to ExternalConditions object
        n_units              -- number of units installed
        output_detailed_results -- flag for detailed output
        """
        # Extract parameters from dict
        pwr_in = heat_battery_dict["rated_charge_power"]
        storage_capacity = heat_battery_dict["heat_storage_capacity"]
        ESH_min_output = heat_battery_dict["dry_core_min_output"]
        ESH_max_output = heat_battery_dict["dry_core_max_output"]
        
        # Initialize base class
        super().__init__(
            pwr_in=pwr_in,
            storage_capacity=storage_capacity,
            n_units=n_units,
            simulation_time=simulation_time,
            charge_control=charge_control,
            ESH_min_output=ESH_min_output,
            ESH_max_output=ESH_max_output,
            ext_cond=ext_cond
        )
        
        # Dry core specific attributes
        self.__energy_supply = energy_supply
        self.__energy_supply_conn = energy_supply_conn
        self.__energy_supply_connections = {}
        
        # Heat transfer parameters
        self.__flow_rate_l_per_min = heat_battery_dict.get("flow_rate_l_per_min", 10)
        self.__max_flow_temp = heat_battery_dict.get("max_flow_temperature", 80)
        self.__power_circ_pump = heat_battery_dict.get("electricity_circ_pump", 0.06)
        self.__power_standby = heat_battery_dict.get("electricity_standby", 0.024)
        
        # Temperature setpoint for water services
        self.__setpoint_temp_water = heat_battery_dict.get("setpoint_temp_water", 65)
        
        # Service tracking
        self.__service_results = []
        self.__total_time_running_current_timestep = 0.0
        self.__flag_first_call = True
        
        # Zone temperature initialization (for HHRSH control)
        self.__zone_temp_init = 21.0  # Default, will be updated if needed
        
        # Detailed results
        self.__output_detailed_results = output_detailed_results
        if output_detailed_results:
            self.__detailed_results = []
        else:
            self.__detailed_results = None

    def _get_temp_for_charge_control(self) -> float:
        """Get temperature for charge control calculations."""
        # For heat batteries, return None as they don't have direct zone temperature sensing
        return None

    def _get_zone_setpoint_for_hhrsh(self) -> float:
        """Get zone setpoint for HHRSH calculations."""
        return self.__zone_temp_init

    def __create_service_connection(self, service_name):
        """Create an EnergySupplyConnection for the service."""
        if service_name in self.__energy_supply_connections.keys():
            raise ValueError(f"Service name already used: {service_name}")
        
        self.__energy_supply_connections[service_name] = \
            self.__energy_supply.connection(service_name)

    def create_service_hot_water_regular(
            self,
            heat_battery_data,
            service_name,
            cold_feed,
            controlmin,
            controlmax,
    ):
        """Return a HeatBatteryServiceWaterRegular object for DHW."""
        self.__create_service_connection(service_name)
        
        return HeatBatteryDryCoreServiceWaterRegular(
            self,
            heat_battery_data,
            service_name,
            cold_feed,
            self._get_simulation_time(),
            controlmin,
            controlmax,
        )

    def create_service_space_heating(
            self,
            service_name,
            control,
    ):
        """Return a HeatBatteryServiceSpace object for space heating."""
        self.__create_service_connection(service_name)
        
        return HeatBatteryDryCoreServiceSpace(
            self,
            service_name,
            control,
        )

    def demand_energy(self, energy_demand: float) -> float:
        """This should not be called directly for heat battery services."""
        raise NotImplementedError("Use service-specific demand methods instead")

    def __demand_energy(
            self,
            service_name,
            service_type,
            energy_output_required,
            temp_return_feed,
            temp_output,
            service_on,
            time_start=0.0,
            update_heat_source_state=True
    ):
        """Process energy demand from a specific service."""
        # Debug logging
        #print(f"DryCore demand_energy called:")
        #print(f"  - service_name: {service_name}")
        #print(f"  - service_type: {service_type}")
        #print(f"  - service_on: {service_on}")
        #print(f"  - energy_output_required: {energy_output_required}")
        #print(f"  - temp_return_feed: {temp_return_feed}")
        #print(f"  - temp_output: {temp_output}")
        # Check if this is being called through a service
        #if hasattr(self, '_debug_service_call'):
        #    print(f"Service call debug: {self._debug_service_call}")
        
        if not service_on or energy_output_required <= 0:
            if update_heat_source_state:
                self.__service_results.append({
                    'service_name': service_name,
                    'service_type': service_type,
                    'service_on': service_on,
                    'energy_output_required': energy_output_required,
                    'energy_delivered': 0.0,
                })
            return 0.0
        
        # Calculate how much energy can be delivered based on SOC
        timestep = self._get_simulation_time().timestep()
        time_available = timestep - self.__total_time_running_current_timestep

        # For dry core, we need to consider the temperature requirements
        # If we can't meet the temperature, we can't deliver the energy
        current_max_temp = self.__calculate_max_deliverable_temp(temp_return_feed)
        
        if temp_output is not None and current_max_temp < temp_output:
            # Can't meet temperature requirement
            energy_delivered = 0.0
        else:
            # Calculate based on available energy in storage
            q_released_max, time_used, energy_charged, final_soc = self._energy_output_max()
            
            if q_released_max >= energy_output_required:
                energy_delivered = energy_output_required
                actual_time_used = time_used * (energy_output_required / q_released_max)
            else:
                energy_delivered = q_released_max
                actual_time_used = time_used
            
            # Update state of charge
            energy_net = energy_charged - energy_delivered
            new_soc = self._get_state_of_charge() + energy_net / self._get_storage_capacity()
            self._set_state_of_charge(new_soc)
            
            # Update demand tracking
            self._set_demand_met(energy_delivered)
            self._set_demand_unmet(max(0, energy_output_required - energy_delivered))
            
            # Track time running
            self.__total_time_running_current_timestep += actual_time_used
        
        if update_heat_source_state:
            self.__service_results.append({
                'service_name': service_name,
                'service_type': service_type,
                'service_on': service_on,
                'energy_output_required': energy_output_required,
                'energy_delivered': energy_delivered * self._get_n_units(),
            })
        
        return energy_delivered * self._get_n_units()

    def __calculate_max_deliverable_temp(self, inlet_temp: float) -> float:
        """Calculate maximum temperature that can be delivered based on SOC and inlet conditions.
        
        This method calculates the maximum outlet temperature achievable based on:
        - Current state of charge (SOC)
        - Inlet water temperature
        - Flow rate through the system
        - Maximum power output at current SOC
        
        Args:
            inlet_temp: Inlet water temperature (°C)
            
        Returns:
            Maximum outlet temperature achievable (°C)
        """
        # Get maximum power output at current SOC using the accessor method
        max_power_kw = self._get_power_max_func()(self._get_state_of_charge())
        print(self._get_state_of_charge())
        # Convert flow rate to mass flow rate (kg/s)
        flow_rate_kg_per_s = (self.__flow_rate_l_per_min / units.seconds_per_minute) * WATER.density()
        
        # Calculate maximum temperature rise using heat transfer equation
        # Q = ṁ × c_p × ΔT
        # Rearranged: ΔT = Q / (ṁ × c_p)
        # Note: specific_heat_capacity_kWh() gives kWh/(kg·K), multiply by 3600 to get kJ/(kg·K)
        if flow_rate_kg_per_s > 0:
            specific_heat_kj_per_kg_k = WATER.specific_heat_capacity_kWh() * units.kJ_per_kWh
            max_temp_rise = max_power_kw / (flow_rate_kg_per_s * specific_heat_kj_per_kg_k / units.W_per_kW)  # kW = kJ/s
            max_outlet_temp = inlet_temp + max_temp_rise
        else:
            # No flow means no heat transfer possible
            max_outlet_temp = inlet_temp
        
        # Cap at maximum design temperature to prevent unrealistic values
        # and ensure system safety limits are respected
        return min(max_outlet_temp, self.__max_flow_temp)

    def __energy_output_max(self, temp_output: float, time_start=0.0) -> float:
        """Calculate maximum energy output for current SOC and temperature requirements.
        
        Args:
            temp_output: Required output temperature (°C)
            time_start: Start time within timestep (unused currently)
            
        Returns:
            Maximum energy output (kWh)
        """
        # First, get the base class calculation which includes charging logic
        q_released_max, time_used, energy_charged, final_soc = self._energy_output_max()
        
        # Then check if we can meet the temperature requirement
        temp_return = 30  # Assume reasonable return temperature
        max_deliverable_temp = self.__calculate_max_deliverable_temp(temp_return)
        
        # Can only provide energy if we can achieve the required output temperature
        if max_deliverable_temp >= temp_output:
            return q_released_max * self._get_n_units()
        else:
            return 0.0
    
    def __get_temp_hot_water(self, inlet_temp: float, volume: float) -> float:
        """Calculate hot water temperature achievable."""
        return min(self.__calculate_max_deliverable_temp(15), self.__setpoint_temp_water)

    def timestep_end(self):
        """Calculations to be done at the end of each timestep."""
        timestep = self._get_simulation_time().timestep()
        time_remaining = timestep - self.__total_time_running_current_timestep
        
        # Calculate auxiliary energy
        energy_aux = self.__total_time_running_current_timestep * self.__power_circ_pump
        energy_aux += self.__power_standby * time_remaining
        self.__energy_supply_conn.demand_energy(energy_aux)
        
        # Handle charging at end of timestep if needed
        # The base class _energy_output handles simultaneous charging during discharge,
        # but we may need additional charging at the end of timestep
        if time_remaining > 0:
            # Use the base class method to calculate charging
            # This will respect the charge control logic
            initial_soc = self._get_state_of_charge()
            _, _, energy_charged, final_soc = self._energy_output(OutputMode.MIN)
            
            # If SOC increased, we charged
            if final_soc > initial_soc:
                charge_energy = (final_soc - initial_soc) * self._get_storage_capacity()
                self.__energy_supply_conn.demand_energy(charge_energy * self._get_n_units())
                self._set_state_of_charge(final_soc)
        
        # Save detailed results if required
        if self.__detailed_results is not None:
            self.__detailed_results.append({
                'timestep': self._get_simulation_time().index(),
                'services': self.__service_results,
                'soc': self._get_state_of_charge(),
                'energy_aux': energy_aux,
            })
        
        # Reset for next timestep
        self.__total_time_running_current_timestep = 0.0
        self.__service_results = []
        self.__flag_first_call = True

    def output_detailed_results(self, hot_water_energy_output):
        """Output detailed results of heat battery calculation."""
        # Similar structure to PCM heat battery but adapted for dry core
        results_per_timestep = {}
        results_annual = {}
        
        # Process results...
        # This is a simplified version - you'd want to match the PCM structure
        
        return results_per_timestep, results_annual
