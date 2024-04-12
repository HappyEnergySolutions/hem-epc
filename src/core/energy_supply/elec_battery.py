#!/usr/bin/env python3

"""
This module contains objects that represent electric battery systems.
"""

# Standard library imports

# Local imports

class ElectricBattery:
    """ An object to represent an electric battery system """

    def __init__(self, capacity, charge_discharge_efficiency, battery_age, 
                 minimum_charge_rate, maximum_charge_rate, maximum_discharge_rate, 
                 charge_rate_soc, discharge_rate_soc,
                 simulation_time, external_conditions):
        """ Construct an ElectricBattery object

        Arguments:
        capacity                    -- the maximum capacity of the battery (kWh)
        charge_discharge_efficiency -- charge/discharge round trip efficiency of battery
                                       system (between 0 & 1)
        battery_age                 -- the starting age of the battery in (years)
        minimum_charge_rate         -- the minimum charge rate the battery allows (kW)
        maximum_charge_rate         -- the maximum charge rate the battery allows (kW)
        maximum_discharge_rate      -- the maximum discharge rate the battery allows (kW)
        charge_rate_soc             -- The charge rates associcated to the State of Charge of the battery
        discharge_rate_soc          -- The discharge rates associcated to the State of Charge of the battery
        simulation_time             -- reference to SimulationTime object        
        external_conditions         -- reference to ExternalConditions object

        Other variables:
        current_energy_stored -- the current energy stored in the battery at the
                                 end of hour (kWh)
        """
        self.__capacity = capacity
        self.__charge_discharge_efficiency = charge_discharge_efficiency
        self.__battery_age = battery_age
        self.__minimum_charge_rate = minimum_charge_rate
        self.__maximum_charge_rate = maximum_charge_rate
        self.__maximum_discharge_rate = maximum_discharge_rate * -1
        self.__charge_rate_soc = charge_rate_soc
        self.__discharge_rate_soc = discharge_rate_soc
        self.__simulation_time = simulation_time
        self.__external_conditions = external_conditions
        self.__current_energy_stored = 0

    def charge_discharge_battery(self, elec_demand):
        """
        Arguments:
        elec_demand -- the supply (-ve) or demand (+ve) to/on the electric battery (kWh)

        Other variables:
        energy_available_to_charge_battery -- the total energy that would charge/discharge the battery
                                              including losses from charging efficiency (kWh)
        current_energy_stored_unconstrained -- Current energy stored in battery + the total energy that
                                               would charge/discharge the battery without minimum/maximum
                                               constraints of the battery (kWh)
        energy_accepted_by_battery -- The total energy the battery is able to supply or charge (kWh)
        """

        # Calulate current age of battery depending on current timestep
        current_battery_age = self.__battery_age + (self.__simulation_time.current_day() / 365)

        # Calulate state of Health (SoH) of battery, equation defined from average 
        # degredation of lithium batteries over time (battery degrades by 40% over 10 years)
        soh = max((-0.04 * current_battery_age) + 1, 0)

        # Calulate max capacity based of battery original specifications * State of Health
        max_capacity = self.__capacity * soh

        # Calulate efficiency of charging based of air temperature.
        # Equation based of following figures
        # - 100% at 15 degrees
        # - 50%  at 0 degrees
        # - 20%  at -10 degrees
        efficiency_due_to_temp = min(1/30 * self.__external_conditions.air_temp() + 0.5, 1)

        # Calulate State of Charge (Soc)
        soc = self.__current_energy_stored / max_capacity * 100
        

        charge_rate_for_soc = 1
        if elec_demand < 0: #Charging battery
            # If supply is less than minimum charge rate, then we do not add charge to the battery
            if -elec_demand < self.__minimum_charge_rate:
                energy_available_to_charge_battery = 0
            else:
                charge_rate_for_soc = [x['rate'] for x in self.__charge_rate_soc if soc >= x['start'] and soc < x['end']][0]
                energy_available_to_charge_battery = min(-elec_demand, self.__maximum_charge_rate)*((self.__charge_discharge_efficiency) ** 0.5) * soh * efficiency_due_to_temp * charge_rate_for_soc

        else: #Discharging battery
            discharge_rate_for_soc = [x['rate'] for x in self.__discharge_rate_soc if soc < x['start'] and soc >= x['end']][0]
            energy_available_to_charge_battery = max(-elec_demand, self.__maximum_discharge_rate)/((self.__charge_discharge_efficiency) ** 0.5) * soh * efficiency_due_to_temp * discharge_rate_for_soc

        #Charge/discharge the battery by the amount available
        current_energy_stored_unconstrained = self.__current_energy_stored + energy_available_to_charge_battery

        prev_energy_stored = self.__current_energy_stored
        #Energy stored cannot be > battery capacity or < 0
        self.__current_energy_stored = min(max_capacity, max(0, current_energy_stored_unconstrained))
        energy_accepted_by_battery = self.__current_energy_stored - prev_energy_stored
        #Return the supply/demand energy the battery can accept (including charging/discharging losses)
        if elec_demand < 0: #Charging battery
            return -energy_accepted_by_battery/((self.__charge_discharge_efficiency) ** 0.5) * soh * efficiency_due_to_temp * charge_rate_for_soc
        else: #Discharging battery
            return -energy_accepted_by_battery*((self.__charge_discharge_efficiency) ** 0.5) * soh * efficiency_due_to_temp * discharge_rate_for_soc
