#!/usr/bin/env python3

"""
This module contains miscellaneous free functions related to water heat demand.
"""

# Standard library imports
import math
from collections.abc import Callable
from dataclasses import dataclass

# Local imports
import hem_core.material_properties as material_properties

# Fraction of domestic hot water energy that becomes internal gains
# This applies to both hot water usage and combi boiler losses
FRAC_DHW_ENERGY_INTERNAL_GAINS = 0.25


@dataclass(frozen=True)
class WaterEventResult:
    """Result of processing a single water use event."""

    # Type of event
    type: str  # TODO Convert to enum: Shower, Bath, Other, PipeFlush

    # Temperature of water at outlet (Celsius)
    temp_warm: float

    # Volume of water at outlet (litres)
    volume_warm: float

    # Hot water demand volume (litres)
    volume_hot: float

    def format_event(self) -> str:
        # Map event types to abbreviations
        abbreviations = {"Shower": "S", "Bath": "B", "Other": "O", "PipeFlush": "P"}

        hot_volume = self.volume_hot
        warm_volume = self.volume_warm
        temperature = self.temp_warm
        abbrev = abbreviations.get(self.type, "?")
        # TODO Consolidate rounding to 10 significant figures below with rounding of other values
        #      in hem.py CsvWriter class. Requires wider refactoring to avoid circular imports.
        return f"{abbrev}: {hot_volume:.10g} ({warm_volume:.10g} @ {temperature:.10g})"


def summarise_events(events: list[WaterEventResult]) -> str:
    if events is None:
        return ""

    # Generate the summary in the desired format
    condensed = " | ".join([e.format_event() for e in events])

    return condensed


def frac_hot_water(temp_target: float, temp_hot: float, temp_cold: float) -> float:
    """Calculate the fraction of hot water required when mixing hot and cold
    water to achieve a target temperature

    Arguments:
    temp_target -- temperature to be achieved, in any units
    temp_hot    -- temperature of hot water to be mixed, in same units as temp_target
    temp_cold   -- temperature of cold water to be mixed, in same units as temp_target
    """
    fraction = (temp_target - temp_cold) / (temp_hot - temp_cold)
    if (fraction < 0.0 and not math.isclose(fraction, 0.0, abs_tol=1e-10)) or (
        fraction > 1.0 and not math.isclose(fraction, 1.0, abs_tol=1e-10)
    ):
        raise ValueError(
            f"Cannot achieve temperature {temp_target} by mixing "
            f"water at {temp_cold} and {temp_hot}"
        )
    return fraction


def water_demand_to_kWh(litres_demand: float, demand_temp: float, cold_temp: float) -> float:
    """
    Calculates the kWh energy content of the hot water demand.

    Arguments:
    litres_demand  -- hot water demand in litres
    demand_temp    -- temperature of hot water inside the pipe, in degrees C
    cold_temp      -- temperature outside the pipe, in degrees C
    """
    kWh_demand = (
        material_properties.WATER.volumetric_energy_content_kWh_per_litre(
            temp_high=demand_temp, temp_base=cold_temp
        )
        * litres_demand
    )

    return kWh_demand


def volume_hot_water_required(
    vol_warm_water: float,
    temp_target: float,
    func_temp_hot_water: Callable[[float], float],
    func_temp_cold_water: Callable[[float], list[tuple[float, float]]],
) -> float | None:
    temp_hot_water = func_temp_hot_water(vol_warm_water * 0.5)
    list_temp_vol = func_temp_cold_water(vol_warm_water * 0.5)
    temp_cold_water = sum(t * v for t, v in list_temp_vol) / sum(v for _, v in list_temp_vol)
    temp_warm_water = temp_hot_water
    vol_hot_water = None
    while not math.isclose(temp_warm_water, temp_target, abs_tol=1e-10):
        # Calculate the volume of hot/cold water needed if heating from cold water source
        if temp_target > temp_hot_water:
            return None
        vol_hot_water = vol_warm_water * frac_hot_water(
            temp_target=temp_target, temp_hot=temp_hot_water, temp_cold=temp_cold_water
        )
        vol_cold_water = vol_warm_water - vol_hot_water
        # Calculate the temperature of hot and warm (mixed) water given the volumes calculated
        temp_hot_water = func_temp_hot_water(vol_hot_water)
        list_temp_vol = func_temp_cold_water(vol_cold_water)
        temp_cold_water = sum(t * v for t, v in list_temp_vol) / sum(v for _, v in list_temp_vol)
        temp_warm_water = (
            vol_hot_water * temp_hot_water + vol_cold_water * temp_cold_water
        ) / vol_warm_water
    return vol_hot_water
