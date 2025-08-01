#!/usr/bin/env python3

"""
This module contains unit tests for the other water uses module
"""

# Standard library imports
import unittest

# Local imports
from hem_core.simulation_time import SimulationTime
from hem_core.water_heat_demand.cold_water_source import ColdWaterSource
from hem_core.water_heat_demand.other_hot_water_uses import OtherHotWater

func_temp_hot_water_fixed = lambda f: 52.0

class TestOtherHotWater(unittest.TestCase):
    """ Unit tests for OtherHotWater class """

    def setUp(self):
        """ Create OtherWaterUses object to be tested """
        self.simtime         = SimulationTime(0, 3, 1)
        coldwatertemps       = [2.0, 3.0, 4.0]
        self.coldwatersource = ColdWaterSource(coldwatertemps, self.simtime, 0, 1)
        self.otherhotwater   = OtherHotWater(5.0, self.coldwatersource)

    def test_get_flowrate(self):
        """ Test that OtherWaterUses object returns correct flow rate """
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(
                    self.otherhotwater.get_flowrate(),
                    5.0,
                    "incorrect flow rate returned"
                    )

    def test_get_cold_water_source(self):
        """ Test the cold water source is created as expected """
        self.assertIs(
            self.coldwatersource,
            self.otherhotwater.get_cold_water_source(),
            "cold water source not returned"
            )

    def test_hot_water_demand(self):
        """ Test that OtherWaterUses object returns correct hot water demand """
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(
                    self.otherhotwater.hot_water_demand(40.0, func_temp_hot_water_fixed, 4.0)[0],
                    [15.2, 15.102, 15.0][t_idx],
                    3,
                    "incorrect hot water demand returned"
                    )
