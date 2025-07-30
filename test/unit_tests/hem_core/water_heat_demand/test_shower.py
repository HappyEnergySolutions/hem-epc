#!/usr/bin/env python3

"""
This module contains unit tests for the shower module
"""

# Standard library imports
import unittest

# Local imports
from hem_core.heating_systems.wwhrs import WWHRS_InstantaneousSystemB, WWHRS_InstantaneousSystemA, WWHRS_InstantaneousSystemC
from hem_core.simulation_time import SimulationTime
from hem_core.energy_supply.energy_supply import EnergySupplyConnection, EnergySupply
from hem_core.water_heat_demand.cold_water_source import ColdWaterSource
from hem_core.water_heat_demand.shower import MixerShower, InstantElecShower

from hem_core.input_output.enums import (
    FuelType
)

func_temp_hot_water_fixed = lambda f: 52.0

class TestMixerShower(unittest.TestCase):
    """ Unit tests for MixerShower class """
    def setUp(self):
        """ Create MixerShower object to be tested """
        self.simtime         = SimulationTime(0, 3, 1)
        coldwatertemps       = [2.0, 3.0, 4.0]
        self.coldwatersource = ColdWaterSource(coldwatertemps, self.simtime, 0, 1)
        self.mixershower     = MixerShower(6.5, self.coldwatersource)

    def test_hot_water_demand(self):
        """ Test that MixerShower object returns correct volume of hot water """
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(
                    self.mixershower.hot_water_demand(40.0, func_temp_hot_water_fixed, 5.0)[0],
                    [24.7, 24.54081632653061, 24.375][t_idx],
                    msg="incorrect volume of hot water returned"
                    )
    
    def test_get_cold_water_source(self):
        self.assertTrue(isinstance(self.mixershower.get_cold_water_source(),ColdWaterSource))
        
    def test_vol_warm_water(self):
        """ Test that MixerShower object returns correct volume of warm water """
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(
                    self.mixershower.hot_water_demand(40.0, func_temp_hot_water_fixed, 5.0)[1],
                    [32.5, 32.5, 32.5][t_idx],
                    msg="incorrect volume of warm water returned"
                    )

    def test_wwhrs_instantaneousSystemB(self):
        flow_rates = [5, 7, 9, 11, 13]
        efficiencies = [44.8, 39.1, 34.8, 31.4, 28.6]
        wwhrs = WWHRS_InstantaneousSystemB(flow_rates, efficiencies, self.coldwatersource, 0.7)
        self.mixershower = MixerShower(6.5, self.coldwatersource, wwhrs)
        
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(
                    self.mixershower.hot_water_demand(40.0, func_temp_hot_water_fixed, 5.0)[0],
                    [22.903242227702766, 22.731048233573134, 22.552562007290966][t_idx],
                    msg="incorrect volume of hot water returned"
                    )

    def test_wwhrs_instantaneousSystemC(self):
        flow_rates = [5, 7, 9, 11, 13]
        efficiencies = [44.8, 39.1, 34.8, 31.4, 28.6]
        wwhrs = WWHRS_InstantaneousSystemC(flow_rates, efficiencies, self.coldwatersource, 0.7)
        self.mixershower = MixerShower(6.5, self.coldwatersource, wwhrs)
        
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(
                    self.mixershower.hot_water_demand(40.0, func_temp_hot_water_fixed, 5.0)[0],
                    [24.7, 24.54081632653061, 24.375][t_idx],
                    msg="incorrect volume of hot water returned"
                    )

    def test_wwhrs_instantaneousSystemA(self):
        flow_rates = [5, 7, 9, 11, 13]
        efficiencies = [44.8, 39.1, 34.8, 31.4, 28.6]
        wwhrs = WWHRS_InstantaneousSystemA(flow_rates, efficiencies, self.coldwatersource, 0.7)
        self.mixershower = MixerShower(6.5, self.coldwatersource, wwhrs)
        
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(
                    self.mixershower.hot_water_demand(40.0, func_temp_hot_water_fixed, 5.0)[0],
                    [22.903242227702766, 22.731048233573134, 22.552562007290966][t_idx],
                    msg="incorrect volume of hot water returned"
                    )

class TestInstantElecShower(unittest.TestCase):
    """ Unit tests for InstantElecShower class """

    def setUp(self):
        """ Create InstantElecShower object to be tested """
        self.simtime           = SimulationTime(0, 3, 1)
        coldwatertemps         = [2.0, 3.0, 4.0]
        coldwatersource        = ColdWaterSource(coldwatertemps, self.simtime, 0, 1)
        self.energysupply      = EnergySupply(FuelType.ELECTRICITY, self.simtime)
        energysupplyconn       = self.energysupply.connection("shower")
        self.instantelecshower = InstantElecShower(50, coldwatersource, energysupplyconn)

    def test_hot_water_demand(self):
        """Test that there is a demand on the energy supply connection but that
        that no demand on the water heating system is returned
        """
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                demand = self.instantelecshower.hot_water_demand(40.0, func_temp_hot_water_fixed, ((t_idx+1)*6))[0]
                self.assertEqual(
                    self.energysupply.results_by_end_user()["shower"][t_idx],
                    [5.0, 10.0, 15.0][t_idx],
                    "correct electricity demand not returned"
                    )
                self.assertEqual(
                    self.instantelecshower.hot_water_demand(40.0, func_temp_hot_water_fixed, ((t_idx+1)*6))[0],
                    [0.0, 0.0, 0.0][t_idx],
                    "correct hot water demand not returned"
                    )
    
    def test_get_cold_water_source(self):
        self.assertTrue(isinstance(self.instantelecshower.get_cold_water_source(),ColdWaterSource))
