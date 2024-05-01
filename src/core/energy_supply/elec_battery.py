#!/usr/bin/env python3

"""
This module contains objects that represent electric battery systems.
"""

# Standard library imports

# Local imports


class ElectricBattery:
    """ An object to represent an electric battery system """

    def __init__(self, capacity, charge_discharge_efficiency, battery_age,
                 minimum_charge_rate, maximum_charge_rate, maximum_discharge_rate, battery_location,
                 simulation_time, external_conditions):
        """ Construct an ElectricBattery object

        Arguments:
        capacity                    -- the maximum capacity of the battery (kWh)
        charge_discharge_efficiency -- charge/discharge round trip efficiency of battery
                                       system (between 0 & 1)
        battery_age                 -- the starting age of the battery in (years)
        minimum_charge_rate         -- the minimum charge rate one way trip the battery allows (kW)
        maximum_charge_rate         -- the maximum charge rate one way trip the battery allows (kW)
        maximum_discharge_rate      -- the maximum discharge rate one way trip the battery allows (kW)
        charge_rate_soc             -- The charge rates associcated to the State of Charge of the battery
        discharge_rate_soc          -- The discharge rates associcated to the State of Charge of the battery
        battery_location            -- Location of battery (outside or inside)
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
        self.__maximum_discharge_rate = maximum_discharge_rate #* -1
        self.__battery_location = battery_location
        self.__simulation_time = simulation_time
        self.__external_conditions = external_conditions
        self.__current_energy_stored = 0

    # Equation for State of Charge against the Charge ratio (allows for calculating the maximum charge)
    def __charge_rate_soc_equ(self, x): 
        return -1/90 * x**2 + 25/18 * x + 515/9

    # Equation for State of Charge against the Discharge ratio (allows for calculating the maximum discharge)
    def __discharge_rate_soc_equ(self, x): 
        return -2/300 * x ** 2 + 19/30 * x + 85

    # Equation for air temperature battery is in against the efficiency of the battery
    def __efficiency_temp_equ(self, x): 
        return 1/30 * x + 0.5

    # Equation for the Age of the battery to calculate State of Health
    def __state_of_health_equ(self, x): 
        return -0.04 * x + 1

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

        # Calulate state of Health (SoH) of battery, equation defined from average
        # degredation of lithium batteries over time (battery degrades by 40% over 10 years)
        state_of_health = max(self.__state_of_health_equ(self.__battery_age), 0)

        # Calulate max capacity based of battery original specifications * State of Health
        max_capacity = self.__capacity * state_of_health

        # Calculate the efficiency of the battery based off air temperature
        efficiency_due_to_temp = self.__calculate_efficiency_from_temp()

        # Calculate State of Charge (SoC)
        state_of_charge = self.__current_energy_stored / max_capacity * 100

        # Derive Elec Demand in kW by dividing energy by length of current timestep (in hours)
        elec_demand_power = elec_demand / self.__simulation_time.timestep()
        if elec_demand < 0:  # Charging battery
            # If supply is less than minimum charge rate, then we do not add charge to the battery
            if -elec_demand_power < self.__minimum_charge_rate:
                energy_available_to_charge_battery = 0
            else:
                max_charge = self.__calculate_max_charge(state_of_charge)
                energy_available_to_charge_battery = \
                    min(-elec_demand, max_charge)*((self.__charge_discharge_efficiency) ** 0.5) \
                    * state_of_health * efficiency_due_to_temp

        else:  # Discharging battery
            max_discharge = self.__calculate_max_discharge(state_of_charge)
            energy_available_to_charge_battery = \
                max(-elec_demand, max_discharge)/((self.__charge_discharge_efficiency) ** 0.5) \
                * state_of_health * efficiency_due_to_temp

        # Charge/discharge the battery by the amount available
        current_energy_stored_unconstrained = self.__current_energy_stored + energy_available_to_charge_battery

        prev_energy_stored = self.__current_energy_stored
        # Energy stored cannot be > battery capacity or < 0
        self.__current_energy_stored = min(max_capacity, max(0, current_energy_stored_unconstrained))
        energy_accepted_by_battery = self.__current_energy_stored - prev_energy_stored
        # Return the supply/demand energy the battery can accept (including charging/discharging losses)
        if elec_demand < 0:  # Charging battery
            return -energy_accepted_by_battery/((self.__charge_discharge_efficiency) ** 0.5)
        else:  # Discharging battery
            return -energy_accepted_by_battery*((self.__charge_discharge_efficiency) ** 0.5)

    def __calculate_efficiency_from_temp(self):
        """ Calulate efficiency of charging based of air temperature.
            Equation based of following figures
            - 100% at 15 degrees
            - 50%  at 0 degrees
            - 20%  at -10 degrees
        Arguments:
        """
        if self.__battery_location == "outside":
            efficiency_due_to_temp = self.__efficiency_temp_equ(self.__external_conditions.air_temp())

            # If equation returns value above 1 then assign efficiency_due_to_temp to 1
            if efficiency_due_to_temp >= 1:
                efficiency_due_to_temp = 1

            # If equation returns value below 0 then assign efficiency_due_to_temp to 0
            if efficiency_due_to_temp < 0:
                efficiency_due_to_temp = 0
        else:
            efficiency_due_to_temp = 1

        return efficiency_due_to_temp

    def __calculate_max_charge(self, state_of_charge):
        """ Calculate the maximum rate of charge rate based off the current state of charge of the battery
        Arguments:
        state_of_charge -- the current state of charge (0 - 100) of the battery
        """
        # Ensuring state_of_charge is between 0 - 100
        state_of_charge = min(state_of_charge, 100)
        state_of_charge = max(state_of_charge, 0)

        # Equation does not repesent state_of_charge < 70
        # If state_of_charge is anything below 70, the charge rate efficiency is at 100%
        if state_of_charge <= 70:
            charge_factor_for_soc = 100
        else:
            charge_factor_for_soc = self.__charge_rate_soc_equ(state_of_charge)

        # Converting from percentage to decimal
        charge_factor_for_soc = charge_factor_for_soc / 100

        max_charge = self.__maximum_charge_rate * charge_factor_for_soc * self.__simulation_time.timestep()

        return max_charge

    def __calculate_max_discharge(self, state_of_charge):
        """ Calculate the maximum rate of discharge rate based off the current state of charge of the battery
        Arguments:
        state_of_charge -- the current state of charge (0 - 100) of the battery
        """
        # Ensuring state_of_charge is between 0 - 100
        state_of_charge = min(state_of_charge, 100)
        state_of_charge = max(state_of_charge, 0)

        # Equation does not repesent state_of_charge >= 70
        # If state_of_charge is anything >= 50, the discharge rate efficiency is at 100%
        if state_of_charge >= 50:
            discharge_factor_for_soc = 100
        else:
            discharge_factor_for_soc = self.__discharge_rate_soc_equ(state_of_charge)

        # Converting from percentage to decimal
        discharge_factor_for_soc = discharge_factor_for_soc / 100

        max_discharge = \
            (self.__maximum_discharge_rate * discharge_factor_for_soc * self.__simulation_time.timestep()) * -1

        return max_discharge
