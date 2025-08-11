#!/usr/bin/env python3

"""
This module contains unit tests for the pipework module
"""

# Standard library imports
import unittest

# Local imports
from math import pi, log
from hem_core import material_properties, units
from hem_core.ductwork import EXTERNAL_REFLECTIVE_HTC, EXTERNAL_NONREFLECTIVE_HTC
from hem_core.simulation_time import SimulationTime
from hem_core.pipework import Pipework, PipeworkSimple, INTERNAL_HTC_WATER, INTERNAL_HTC_GLYCOL25
from hem_core.input_output.enums import WaterPipeworkLocation, PipeworkContents


class TestPipework(unittest.TestCase):
    """Unit tests for Pipework class"""

    def setUp(self):
        """Create Pipework object to be tested"""
        self.simtime = SimulationTime(0, 8, 1)
        self.pipework = Pipework(
            WaterPipeworkLocation.INTERNAL,
            0.025,
            0.027,
            1.0,
            0.035,
            0.038,
            False,
            PipeworkContents.WATER,
        )

    def test_interior_surface_resistance(self):
        """Test that correct interior surface resistance is returned when queried"""
        self.assertAlmostEqual(
            self.pipework._Pipework__interior_surface_resistance,
            0.00849,
            5,
            msg="incorrect R1 returned",
        )

    def test_insulation_resistance(self):
        """Test that correct insulation resistance is returned when queried"""
        self.assertAlmostEqual(
            self.pipework._Pipework__insulation_resistance, 6.08832, 5, msg="incorrect R2 returned"
        )

    def test_external_surface_resistance(self):
        """Test that correct external surface resistance is returned when queried"""
        self.assertAlmostEqual(
            self.pipework._Pipework__external_surface_resistance,
            0.30904,
            5,
            msg="incorrect R3 returned",
        )

    def test_heat_loss(self):
        """Test that correct heat_loss is returned when queried"""
        T_i = [50.0, 51.0, 52.0, 52.0, 51.0, 50.0, 51.0, 52.0]
        T_o = [15.0, 16.0, 17.0, 18.0, 19.0, 20.0, 21.0, 21.0]
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(
                    self.pipework.calculate_steady_state_heat_loss(T_i[t_idx], T_o[t_idx]),
                    [
                        5.463755,
                        5.463755,
                        5.463755,
                        5.307648,
                        4.995433,
                        4.683219,
                        4.683219,
                        4.839326,
                    ][t_idx],
                    5,
                    msg="incorrect heat loss returned",
                )

    def test_temp_drop(self):
        """Test that correct temperature drop is returned when queried"""
        T_i = [50.0, 51.0, 52.0, 52.0, 51.0, 50.0, 51.0, 52.0]
        T_o = [15.0, 16.0, 17.0, 18.0, 19.0, 20.0, 21.0, 21.0]
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(
                    self.pipework.calculate_temperature_drop(T_i[t_idx], T_o[t_idx]),
                    [35.0, 35.0, 35.0, 34.0, 32.0, 30.0, 30.0, 31.0][t_idx],
                    5,
                    msg="incorrect temperature drop returned",
                )

    def test_cool_down_loss(self):
        """Test that correct cool down loss is returned when queried"""
        T_i = [50.0, 51.0, 52.0, 52.0, 51.0, 50.0, 51.0, 52.0]
        T_o = [15.0, 16.0, 17.0, 18.0, 19.0, 20.0, 21.0, 21.0]
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(
                    self.pipework.calculate_cool_down_loss(T_i[t_idx], T_o[t_idx]),
                    [0.01997, 0.01997, 0.01997, 0.01940, 0.01826, 0.01712, 0.01712, 0.01769][t_idx],
                    5,
                    msg="incorrect cool down loss returned",
                )

    def test_invalid_diameter(self):
        with self.assertRaises(ValueError):
            Pipework(
                WaterPipeworkLocation.INTERNAL,
                2,
                1,
                1.0,
                0.035,
                0.038,
                False,
                PipeworkContents.WATER,
            )

    def test_invalid_contents(self):
        with self.assertRaises(ValueError):
            Pipework(WaterPipeworkLocation.INTERNAL, 1, 2, 1.0, 0.035, 0.038, False, "invalid")

    def test_interior_surface_resistance_from_contents(self):
        pipework = Pipework(
            WaterPipeworkLocation.INTERNAL, 1, 2, 1, 1, 1, False, PipeworkContents.WATER
        )
        self.assertEqual(
            pipework._Pipework__interior_surface_resistance, 1 / (INTERNAL_HTC_WATER * pi)
        )

        pipework = Pipework(
            WaterPipeworkLocation.INTERNAL, 1, 2, 1, 1, 1, False, PipeworkContents.GLYCOL25
        )
        self.assertEqual(
            pipework._Pipework__interior_surface_resistance, 1 / (INTERNAL_HTC_GLYCOL25 * pi)
        )

    def test_external_surface_resistance_from_reflective(self):
        pipework = Pipework(
            WaterPipeworkLocation.INTERNAL, 1, 2, 1, 1, 1, False, PipeworkContents.WATER
        )
        self.assertEqual(
            pipework._Pipework__external_surface_resistance,
            1 / (EXTERNAL_NONREFLECTIVE_HTC * pi * 4),
        )

        pipework = Pipework(
            WaterPipeworkLocation.INTERNAL, 1, 2, 1, 1, 1, True, PipeworkContents.WATER
        )
        self.assertEqual(
            pipework._Pipework__external_surface_resistance, 1 / (EXTERNAL_REFLECTIVE_HTC * pi * 4)
        )

    def test_c_n_equivalence(self):
        """Test that c_n_equivalence returns correct values for emitter equivalent calculations"""

        # Test with the standard pipework object
        c, n, thermal_mass = self.pipework.c_n_equivalence()

        # Expected calculations based on the formula in the code:
        # c = length * 0.02716 * (external_diameter ** 0.8254)
        # n = -0.001793 * log(external_diameter) + 1.245135
        # thermal_mass = volume_litres * WATER.specific_heat_capacity() / units.J_per_kWh

        expected_c = 1.0 * 0.02716 * (0.027**0.8254)
        expected_n = -0.001793 * log(0.027) + 1.245135
        # Volume calculation: pi * (internal_diameter/2)^2 * length * litres_per_cubic_metre
        volume_litres = pi * (0.025 / 2) * (0.025 / 2) * 1.0 * units.litres_per_cubic_metre
        expected_thermal_mass = (
            volume_litres * material_properties.WATER.specific_heat_capacity() / units.J_per_kWh
        )

        self.assertAlmostEqual(c, expected_c, 5, msg="incorrect c value returned")
        self.assertAlmostEqual(n, expected_n, 5, msg="incorrect n value returned")
        self.assertAlmostEqual(
            thermal_mass, expected_thermal_mass, 5, msg="incorrect thermal mass returned"
        )

        # Test with a different pipework configuration to ensure formula works correctly
        pipework2 = Pipework("external", 0.050, 0.055, 2.0, 0.040, 0.025, True, "water")
        c2, n2, thermal_mass2 = pipework2.c_n_equivalence()

        expected_c2 = 2.0 * 0.02716 * (0.055**0.8254)
        expected_n2 = -0.001793 * log(0.055) + 1.245135
        volume_litres2 = pi * (0.050 / 2) * (0.050 / 2) * 2.0 * units.litres_per_cubic_metre
        expected_thermal_mass2 = (
            volume_litres2 * material_properties.WATER.specific_heat_capacity() / units.J_per_kWh
        )

        self.assertAlmostEqual(c2, expected_c2, 5, msg="incorrect c value returned for pipework2")
        self.assertAlmostEqual(n2, expected_n2, 5, msg="incorrect n value returned for pipework2")
        self.assertAlmostEqual(
            thermal_mass2,
            expected_thermal_mass2,
            5,
            msg="incorrect thermal mass returned for pipework2",
        )


class TestPipeworkSimple(unittest.TestCase):
    """Unit tests for PipeworkSimple class"""

    def setUp(self):
        self.internal_pipe = PipeworkSimple(
            WaterPipeworkLocation.INTERNAL, 0.025, 2.5, PipeworkContents.WATER
        )
        self.external_pipe = PipeworkSimple(
            WaterPipeworkLocation.EXTERNAL, 0.05, 7, PipeworkContents.WATER
        )

    def test_glycol(self):
        pipe = PipeworkSimple(WaterPipeworkLocation.INTERNAL, 0.05, 7, PipeworkContents.GLYCOL25)
        self.assertEqual(pipe._PipeworkSimple__contents_properties, material_properties.GLYCOL25)

    def test_invalid_contents(self):
        """Check system exits if contents are not valid"""
        with self.assertRaises(ValueError):
            self.pipe = PipeworkSimple(WaterPipeworkLocation.EXTERNAL, 0.05, 7, "invalid")

    def test_get_location(self):
        self.assertEqual(self.internal_pipe.location, WaterPipeworkLocation.INTERNAL)
        self.assertEqual(self.external_pipe.location, WaterPipeworkLocation.EXTERNAL)

    def test_volume_litres(self):
        self.assertAlmostEqual(self.internal_pipe.volume, 1.227184630308513)
        self.assertAlmostEqual(self.external_pipe.volume, 13.744467859455346)

    def test_cool_down_loss(self):
        """Check the total heat loss from a full pipe from demand temp to ambient"""

        self.assertAlmostEqual(
            self.internal_pipe.calculate_cool_down_loss(20.0, 10.0), 0.014262612481141163
        )
        self.assertAlmostEqual(
            self.internal_pipe.calculate_cool_down_loss(25.0, 30.0), -0.007131306240570581
        )
