#!/usr/bin/env python3

"""
This module contains unit tests for the tariff_data module
"""

# Standard library imports
import unittest
from pathlib import Path

# Local imports
from hem_core.energy_supply.tariff_data import TariffData


class TestEnergySupply(unittest.TestCase):
    """Unit tests for TariffData class"""

    def setUp(self):
        demo_file = Path(__file__).parent / "../../../demo_files/tariff_data_25-06-2024.csv"
        self.tariff_data = TariffData(str(demo_file))

    def test_get_price(self):
        """Test that the tariff values are read correctly"""
        self.assertEqual(self.tariff_data.get_price(tariff_name="Standard Tariff", t_idx=0), 25.16)
        self.assertEqual(
            self.tariff_data.get_price(tariff_name="7-Hour Off Peak Tariff", t_idx=0), 14.6
        )
        self.assertEqual(
            self.tariff_data.get_price(tariff_name="10-Hour Off Peak Tariff", t_idx=0), 16.04
        )
        self.assertEqual(
            self.tariff_data.get_price(tariff_name="Variable Time of Day Tariff", t_idx=0),
            10.87017271,
        )

        self.assertEqual(
            self.tariff_data.get_price(tariff_name="Standard Tariff", t_idx=17519), 25.16
        )
        self.assertEqual(
            self.tariff_data.get_price(tariff_name="7-Hour Off Peak Tariff", t_idx=17519), 29.8
        )
        self.assertEqual(
            self.tariff_data.get_price(tariff_name="10-Hour Off Peak Tariff", t_idx=17519), 35.01
        )
        self.assertEqual(
            self.tariff_data.get_price(tariff_name="Variable Time of Day Tariff", t_idx=17519),
            17.75781834,
        )

    def test_get_price_out_of_range(self):
        """Test exceptions are thrown with out of range values"""
        with self.assertRaises(ValueError):
            self.tariff_data.get_price(tariff_name="", t_idx=0)
        with self.assertRaises(KeyError):
            self.tariff_data.get_price(tariff_name="Standard Tariff", t_idx=18000)
