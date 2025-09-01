#!/usr/bin/env python3

"""
This module provides objects to model other hot water uses (any draw from the tap)
"""

from typing import TypedDict

from hem_core.water_heat_demand.cold_water_source import ColdWaterSource

# Local imports
from hem_core.water_heat_demand.misc import (
    CallableGetHotWaterTemperature,
    volume_hot_water_required,
)


class Event(TypedDict):
    temperature: float
    duration: float


class OtherHotWater:
    """An object to model all other hot water use"""

    def __init__(self, flowrate: float, cold_water_source: ColdWaterSource):
        """Construct a OtherHotWater object

        Arguments:
        flowrate        -- tap/outlet flow rate, in litres/minute
        cold_water_feed -- reference to ColdWaterSource object representing the
                           cold water feed attached to the shower
        """
        self.__flowrate = flowrate
        self.__cold_water_source = cold_water_source

    def get_cold_water_source(self) -> ColdWaterSource:
        return self.__cold_water_source

    def hot_water_demand(
        self, event: Event, func_temp_hot_water: CallableGetHotWaterTemperature
    ) -> tuple[float | None, float]:
        """Calculate volume of hot water required

        (and volume of warm water draining to WWHRS, if applicable)

        Arguments:
        temp_target           -- temperature of warm water delivered at tap/outlet head, in Celcius
        total_demand_duration -- cumulative running time of this event during the current
                                 timestep, in minutes
        """
        total_demand_duration = event["duration"]
        temp_target = event["temperature"]

        # TODO Account for behavioural variation factor fbeh
        vol_warm_water = self.__flowrate * total_demand_duration
        # ^^^ litres = litres/minute * minutes
        vol_hot_water = volume_hot_water_required(
            vol_warm_water=vol_warm_water,
            temp_target=temp_target,
            func_temp_hot_water=func_temp_hot_water,
            func_temp_cold_water=self.__cold_water_source.get_temp_cold_water,
        )
        if vol_hot_water is not None:
            vol_cold_water = vol_warm_water - vol_hot_water
            self.__cold_water_source.draw_off_water(volume_needed=vol_cold_water)

        return vol_hot_water, vol_warm_water
