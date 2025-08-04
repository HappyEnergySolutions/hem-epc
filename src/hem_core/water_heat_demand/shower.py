#!/usr/bin/env python3

"""
This module provides objects to model showers of different types.
"""

# Standard library imports
import math

# Local imports
import hem_core.units as units
from hem_core.material_properties import WATER
from hem_core.water_heat_demand.misc import frac_hot_water, volume_hot_water_required
import hem_core.heating_systems.wwhrs as wwhrs


class MixerShower:
    """An object to model mixer showers i.e. those that mix hot and cold water"""

    def __init__(self, flowrate, cold_water_source, wwhrs=None, wwhrs_configuration="A"):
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

    def get_cold_water_source(self):
        return self.__cold_water_source

    def hot_water_demand(self, temp_target, func_temp_hot_water, total_shower_duration):
        """Calculate volume of hot water required

        (and volume of warm water draining to WWHRS, if applicable)

        Arguments:
        temp_target           -- temperature of warm water delivered at shower head, in Celcius
        temp_hot_water        -- temperature of hot water supply, in Celcius
        total_shower_duration -- cumulative running time of this shower during the current
                                timestep, in minutes
        """
        # TODO Account for behavioural variation factor fbeh
        vol_warm_water = self.__flowrate * total_shower_duration
        # ^^^ litres = litres/minute * minutes
        vol_hot_water = volume_hot_water_required(
            vol_warm_water,
            temp_target,
            func_temp_hot_water,
            self.__cold_water_source.get_temp_cold_water,
        )
        # first calculate the volume of hot water needed if heating from cold water source

        if vol_hot_water is None:
            # Unmet demand
            return None, vol_warm_water
        vol_cold_water = vol_warm_water - vol_hot_water

        if self.__wwhrs is not None:
            temp_hot_water = func_temp_hot_water(vol_hot_water)

            # Use the unified WWHRS interface
            wwhrs_result = self.__wwhrs.calculate_performance(
                system_type=self.__wwhrs_configuration,
                temp_target=temp_target,
                flowrate_waste_water=self.__flowrate,
                volume_cold_water=vol_cold_water,
                temp_hot=temp_hot_water,
            )
            wwhrs_return_temperature = wwhrs_result["T_pre"]
            wwhrs_cyl_feed_temperature = wwhrs_result["T_cyl_feed"]

            # Calculate hot water demand based on WWHRS configuration
            if self.__wwhrs_configuration == "B":
                func_temp_cold_water = lambda v: [(wwhrs_return_temperature, v)]
                # return the required volume of hot water once the recovered heat has been accounted for.
                vol_hot_water = volume_hot_water_required(
                    vol_warm_water, temp_target, func_temp_hot_water, func_temp_cold_water
                )

            elif self.__wwhrs_configuration == "C":
                # Set the actual return temperature given the temperature and flowrate of the waste water.
                self.__wwhrs.set_temperature_for_return(wwhrs_cyl_feed_temperature)

            elif self.__wwhrs_configuration == "A":
                # System A: both shower and cylinder get pre-heated water
                self.__wwhrs.set_temperature_for_return(wwhrs_cyl_feed_temperature)
                vol_hot_water = volume_hot_water_required(
                    vol_warm_water,
                    temp_target,
                    func_temp_hot_water,
                    self.__wwhrs.get_temp_cold_water,
                )
            else:
                raise ValueError(f"Invalid WWHRS configuration: {self.__wwhrs_configuration}")

        vol_cold_water = vol_warm_water - vol_hot_water

        if self.__wwhrs is not None and self.__wwhrs_configuration != "B":
            self.__wwhrs.draw_off_water(vol_cold_water)
        else:
            self.__cold_water_source.draw_off_water(vol_cold_water)

        return vol_hot_water, vol_warm_water


class InstantElecShower:
    """An object to model instantaneous electric showers

    i.e. those with an electric heating element that heats cold water to the
    desired temperature on-demand
    """

    def __init__(self, rated_power, cold_water_source, elec_supply_conn):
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

    def get_cold_water_source(self):
        return self.__cold_water_source

    def hot_water_demand(self, temp_target, func_temp_hot_water, total_shower_duration):
        """Calculate electrical energy required

        (and volume of warm water draining to WWHRS, if applicable)

        Arguments:
        temp_target           -- temperature of warm water delivered at shower head, in Celcius
        total_shower_duration -- cumulative running time of this shower during
                                 the current timestep, in minutes
        """

        # TODO Account for behavioural variation factor fbeh
        elec_demand = self.__pwr * (total_shower_duration / units.minutes_per_hour)
        # ^^^ kWh = kW * hours
        vol_warm_water = total_shower_duration * 6.0
        vol_warm_water_prev = 0.0
        while not math.isclose(vol_warm_water, vol_warm_water_prev, abs_tol=1e-10):
            list_temp_vol = self.__cold_water_source.get_temp_cold_water(vol_warm_water)
            temp_cold = sum(t * v for t, v in list_temp_vol) / sum(v for _, v in list_temp_vol)
            vol_warm_water_prev = vol_warm_water
            vol_warm_water = elec_demand / WATER.volumetric_energy_content_kWh_per_litre(
                temp_target, temp_cold
            )

        self.__elec_supply_conn.demand_energy(elec_demand)

        # Instantaneous electric shower heats its own water, so no demand on
        # the water heating system.
        return 0.0, vol_warm_water
        # TODO Should this return hot water demand or send message to HW system?
        #      The latter would allow for different showers to be connected to
        #      different HW systems, but complicates the implementation of the
        #      HW system as it will have to deal with calls from several
        #      different objects and work out when to amalgamate the figures to
        #      do its own calculation, rather than being given a single overall
        #      figure for each timestep.
        # TODO Also send vol_warm_water to connected WWHRS object? Account for
        #      heat loss between shower head and drain?
