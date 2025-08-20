#!/usr/bin/env python3

"""
This module provides object(s) to model the behaviour of point of use heaters
"""

import math
import hem_core.water_heat_demand.misc as misc
from hem_core.water_heat_demand.misc import WaterEventResult


class PointOfUse:
    """Class to represent point of use water heaters"""

    def __init__(self, efficiency, energy_supply_conn, simulation_time, cold_feed, temp_hot_water):
        """Construct an InstantElecHeater object

        Arguments:
        efficiency         -- efficiency of the heater, between 0 and 1
        energy_supply_conn -- reference to EnergySupplyConnection object
        simulation_time    -- reference to SimulationTime object
        cold_feed            -- reference to ColdWaterSource object
        """
        self.__efficiency = efficiency
        self.__energy_supply_conn = energy_supply_conn
        self.__simulation_time = simulation_time
        self.__cold_feed = cold_feed
        self.__temp_hot_water = temp_hot_water

    def get_cold_water_source(self):
        return self.__cold_feed

    def get_temp_hot_water(self, volume_req, volume_req_already=0.0):
        # Always supplies the whole volume at the same temperature, so list has a single element
        return [(self.__temp_hot_water, volume_req)]

    def demand_hot_water(self, usage_events: list[WaterEventResult]):
        water_energy_demand = 0.0
        for event in usage_events:
            if math.isclose(event.volume_hot, 0.0, abs_tol=1e-10):
                continue
            list_temp_vol = self.__cold_feed.draw_off_water(event.volume_hot)
            temp_cold_water = sum(t * v for t, v in list_temp_vol) / sum(
                v for _, v in list_temp_vol
            )

            water_energy_demand += misc.water_demand_to_kWh(
                event.volume_hot,
                self.__temp_hot_water,
                temp_cold_water,
            )

        energy_used = self.demand_energy(water_energy_demand)

        # Assumption is that system specified has sufficient capacity to meet any realistic demand
        return energy_used

    def demand_energy(self, energy_demand):
        """Demand energy (in kWh) from the heater"""
        # Energy that heater is able to supply is limited by power rating
        fuel_demand = energy_demand * (1 / self.__efficiency)

        self.__energy_supply_conn.demand_energy(fuel_demand)
        return fuel_demand
