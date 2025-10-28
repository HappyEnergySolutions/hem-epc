#!/usr/bin/env python3

"""
This module provides objects to model showers of different types.
"""

# Standard library imports
import math

# Local imports
import hem_core.units as units
from hem_core.energy_supply.energy_supply import EnergySupplyConnection
from hem_core.heating_systems.wwhrs import WWHRS_Instantaneous
from hem_core.input_output.enums import WWHRSConfiguration
from hem_core.material_properties import WATER
from hem_core.water_heat_demand.cold_water_source import ColdWaterSource
from hem_core.water_heat_demand.misc import (
    CallableGetHotWaterTemperature,
    volume_hot_water_required,
)
from hem_core.water_heat_demand.types import Event


class MixerShower:
    """An object to model mixer showers i.e. those that mix hot and cold water"""

    def __init__(
        self,
        flowrate: float,
        cold_water_source: ColdWaterSource,
        wwhrs: WWHRS_Instantaneous | None = None,
        wwhrs_configuration: WWHRSConfiguration = WWHRSConfiguration.SHOWER_AND_WATER_HEATING_SYSTEM,
    ):
        """Construct a MixerShower object

        Arguments:
        flowrate            -- shower's flow rate, in litres/minute
        cold_water_source   -- reference to ColdWaterSource object representing the
                              cold water feed attached to the shower
        wwhrs              -- reference to WWHRS object (optional)
        wwhrs_configuration -- WWHRS system configuration ('A', 'B', or 'C') for this shower
        """
        self.__flowrate = flowrate
        self.__cold_water_source = cold_water_source
        self.__wwhrs = wwhrs
        self.__wwhrs_configuration = wwhrs_configuration.upper() if wwhrs else None

    def get_cold_water_source(self) -> ColdWaterSource:
        return self.__cold_water_source

    def hot_water_demand(
        self, event: Event, func_temp_hot_water: CallableGetHotWaterTemperature
    ) -> tuple[float | None, float, float]:
        """Calculate volume of hot water required

        (and volume of warm water draining to WWHRS, if applicable)

        Arguments:
        event                   -- dict containing "temperature" and "duration" keys
                                    - temperature: temperature of warm water delivered at shower head, in Celsius
                                    - duration: cumulative running time of this shower during the current timestep, in minutes
        func_temp_hot_water     -- callable
        """
        total_shower_duration = event["duration"]
        temperature_target = event["temperature"]

        # TODO Account for behavioural variation factor fbeh
        volume_warm_water = self.__flowrate * total_shower_duration
        # ^^^ litres = litres/minute * minutes
        volume_hot_water = volume_hot_water_required(
            volume_warm_water=volume_warm_water,
            temperature_target=temperature_target,
            func_temperature_hot_water=func_temp_hot_water,
            func_temperature_cold_water=self.__cold_water_source.get_temp_cold_water,
        )
        # first calculate the volume of hot water needed if heating from cold water source

        if volume_hot_water is None:
            # Unmet demand
            return None, volume_warm_water, total_shower_duration

        volume_cold_water = volume_warm_water - volume_hot_water

        if self.__wwhrs is not None:
            temperature_hot_water = func_temp_hot_water(
                volume_hot_water
            )  # temperature of hot water supply, in Celsius

            # Use the unified WWHRS interface
            wwhrs_result = self.__wwhrs.calculate_performance(
                system_type=self.__wwhrs_configuration,
                temp_target=temperature_target,
                flowrate_waste_water=self.__flowrate,
                volume_cold_water=volume_cold_water,
                temp_hot=temperature_hot_water,
            )
            wwhrs_cyl_feed_temperature = wwhrs_result["T_cyl_feed"]
            volume_hot_water = wwhrs_result["flowrate_hot"] * total_shower_duration

            # Set the actual return temperature given the temperature and flowrate of the waste water.
            if self.__wwhrs_configuration == "B":
                pass
            elif self.__wwhrs_configuration == "C" or self.__wwhrs_configuration == "A":
                self.__wwhrs.set_temperature_for_return(
                    water_temperature=wwhrs_cyl_feed_temperature
                )
            else:
                raise ValueError(
                    f"Invalid WWHRS configuration: {self.__wwhrs_configuration}"
                )  # pragma: nocover

        volume_cold_water = volume_warm_water - volume_hot_water

        if self.__wwhrs is not None and self.__wwhrs_configuration != "B":
            self.__wwhrs.draw_off_water(volume_needed=volume_cold_water)
        else:
            self.__cold_water_source.draw_off_water(volume_needed=volume_cold_water)

        return volume_hot_water, volume_warm_water, total_shower_duration


class InstantElecShower:
    """An object to model instantaneous electric showers

    i.e. those with an electric heating element that heats cold water to the
    desired temperature on-demand
    """

    def __init__(
        self,
        rated_power: float,
        cold_water_source: ColdWaterSource,
        elec_supply_conn: EnergySupplyConnection,
    ):
        """Construct an InstantElecShower object

        Arguments:
        rated_power      -- shower's rated electrical power, in kW
        cold_water_feed  -- reference to ColdWaterSource object representing
                            the cold water feed attached to the shower
        elec_supply_conn -- reference to EnergySupplyConnection object representing
                            the electricity supply attached to the shower
        """
        self.__pwr = rated_power
        # TODO Does the above account for target temperature? Presumably pwr
        #      stays constant while flow rate changes? Is this how modern
        #      electric showers work, or do they modulate their power output?
        self.__cold_water_source = cold_water_source
        self.__elec_supply_conn = elec_supply_conn

    def get_cold_water_source(self) -> ColdWaterSource:
        return self.__cold_water_source

    def hot_water_demand(
        self, event: Event, func_temp_hot_water: CallableGetHotWaterTemperature | None = None
    ) -> tuple[float, float, float]:
        """Calculate electrical energy required

        (and volume of warm water draining to WWHRS, if applicable)

        Arguments:
        event                   -- dict containing "temperature" and "duration" keys
                                    - temperature: temperature of warm water delivered at shower head, in Celsius
                                    - duration: cumulative running time of this shower during the current timestep, in minutes
        """
        total_shower_duration = event["duration"]
        temperature_target = event["temperature"]

        # TODO Account for behavioural variation factor fbeh
        electricity_demand = self.__pwr * (total_shower_duration / units.minutes_per_hour)
        # ^^^ kWh = kW * hours
        volume_warm_water = total_shower_duration * 6.0
        volume_warm_water_prev = 0.0
        while not math.isclose(volume_warm_water, volume_warm_water_prev, abs_tol=1e-10):
            list_temperature_volume = self.__cold_water_source.get_temp_cold_water(
                volume_needed=volume_warm_water
            )
            temperature_cold = sum(t * v for t, v in list_temperature_volume) / sum(
                v for _, v in list_temperature_volume
            )
            volume_warm_water_prev = volume_warm_water
            volume_warm_water = electricity_demand / WATER.volumetric_energy_content_kWh_per_litre(
                temp_high=temperature_target, temp_base=temperature_cold
            )

        self.__elec_supply_conn.demand_energy(amount_demanded=electricity_demand)

        # Instantaneous electric shower heats its own water, so no demand on
        # the water heating system.
        return 0.0, volume_warm_water, total_shower_duration
        # TODO Should this return hot water demand or send message to HW system?
        #      The latter would allow for different showers to be connected to
        #      different HW systems, but complicates the implementation of the
        #      HW system as it will have to deal with calls from several
        #      different objects and work out when to amalgamate the figures to
        #      do its own calculation, rather than being given a single overall
        #      figure for each timestep.
        # TODO Also send volume_warm_water to connected WWHRS object? Account for
        #      heat loss between shower head and drain?
