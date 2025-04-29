#!/usr/bin/env python3

"""
This module contains unit tests for the tariff_data module
"""

# Standard library imports
import unittest
from pathlib import Path

# Set path to include modules to be tested (must be before local imports)
from unit_tests.common import test_setup
test_setup()

# Local imports
from core.energy_supply.tariff_data import TariffData

class TestEnergySupply(unittest.TestCase):
    """ Unit tests for TariffData class """

    def setUp(self):
        demo_file = Path(__file__).parent / "../../../demo_files/tariff_data_25-06-2024.csv"
        self.tariff_data = TariffData(demo_file)

    def test_get_price(self):
        """ Test that the tariff values are read correctly """
        self.assertEqual(self.tariff_data.get_price("Standard Tariff", 0), 25.16)
        self.assertEqual(self.tariff_data.get_price("7-Hour Off Peak Tariff", 0), 14.6)
        self.assertEqual(self.tariff_data.get_price("10-Hour Off Peak Tariff", 0), 16.04)
        self.assertEqual(self.tariff_data.get_price("Variable Time of Day Tariff", 0), 10.87017271)
        
        self.assertEqual(self.tariff_data.get_price("Standard Tariff", 17519), 25.16)
        self.assertEqual(self.tariff_data.get_price("7-Hour Off Peak Tariff", 17519), 29.8)
        self.assertEqual(self.tariff_data.get_price("10-Hour Off Peak Tariff", 17519), 35.01)
        self.assertEqual(self.tariff_data.get_price("Variable Time of Day Tariff", 17519), 17.75781834)
    
    def test_get_price_out_of_range(self):
        """ Test exceptions are thrown with out of range values """
        with self.assertRaises(ValueError):
            self.tariff_data.get_price("", 0)
        with self.assertRaises(KeyError):
            self.tariff_data.get_price("Standard Tariff", 18000)
    