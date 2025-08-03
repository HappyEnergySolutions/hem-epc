#!/usr/bin/env python3

"""
This module contains unit tests for the Ductwork module
"""

# Standard library imports
from math import pi
import unittest

# Local imports
from hem_core.simulation_time import SimulationTime
from hem_core.ductwork import Ductwork, EXTERNAL_REFLECTIVE_HTC, EXTERNAL_NONREFLECTIVE_HTC
from hem_core.input_output.enums import DuctShape, DuctType, MVHRLocation


class TestDuctworkCircular(unittest.TestCase):
    """Unit tests for Ductwork class"""

    def setUp(self):
        """Create Ductwork objects to be tested"""
        self.ductwork = Ductwork(
            DuctShape.CIRCULAR,
            None,
            0.025,
            0.027,
            0.4,
            0.02,
            0.022,
            False,
            DuctType.EXHAUST,
            MVHRLocation.INSIDE,
            0.4,
        )
        self.ductwork2 = Ductwork(
            DuctShape.CIRCULAR,
            None,
            0.025,
            0.027,
            0.4,
            0.02,
            0.022,
            False,
            DuctType.INTAKE,
            MVHRLocation.INSIDE,
            0.4,
        )
        self.ductwork3 = Ductwork(
            DuctShape.CIRCULAR,
            None,
            0.025,
            0.027,
            0.4,
            0.02,
            0.022,
            False,
            DuctType.SUPPLY,
            MVHRLocation.INSIDE,
            0.4,
        )
        self.ductwork4 = Ductwork(
            DuctShape.CIRCULAR,
            None,
            0.025,
            0.027,
            0.4,
            0.02,
            0.022,
            False,
            DuctType.EXTRACT,
            MVHRLocation.INSIDE,
            0.4,
        )
        self.ductwork5 = Ductwork(
            DuctShape.CIRCULAR,
            None,
            0.025,
            0.027,
            0.4,
            0.02,
            0.022,
            False,
            DuctType.EXHAUST,
            MVHRLocation.OUTSIDE,
            0.4,
        )
        self.ductwork6 = Ductwork(
            DuctShape.CIRCULAR,
            None,
            0.025,
            0.027,
            0.4,
            0.02,
            0.022,
            False,
            DuctType.INTAKE,
            MVHRLocation.OUTSIDE,
            0.4,
        )
        self.ductwork7 = Ductwork(
            DuctShape.CIRCULAR,
            None,
            0.025,
            0.027,
            0.4,
            0.02,
            0.022,
            False,
            DuctType.SUPPLY,
            MVHRLocation.OUTSIDE,
            0.4,
        )
        self.ductwork8 = Ductwork(
            DuctShape.CIRCULAR,
            None,
            0.025,
            0.027,
            0.4,
            0.02,
            0.022,
            False,
            DuctType.EXTRACT,
            MVHRLocation.OUTSIDE,
            0.4,
        )
        self.simtime = SimulationTime(0, 8, 1)

    def test_external_htc_based_on_reflective(self):
        """Test that the reflective parameter changes the variable used for the external surface resistance"""
        ductworkReflective = Ductwork(
            DuctShape.CIRCULAR, None, 1, 1, 1, 1, 1, True, DuctType.EXHAUST, MVHRLocation.INSIDE, 1
        )
        ductworkNonReflective = Ductwork(
            DuctShape.CIRCULAR, None, 1, 1, 1, 1, 1, False, DuctType.EXHAUST, MVHRLocation.INSIDE, 1
        )

        self.assertAlmostEqual(
            ductworkReflective._Ductwork__external_surface_resistance,
            1 / (EXTERNAL_REFLECTIVE_HTC * pi * 3),
        )
        self.assertAlmostEqual(
            ductworkNonReflective._Ductwork__external_surface_resistance,
            1 / (EXTERNAL_NONREFLECTIVE_HTC * pi * 3),
        )

    def test_invalid_cross_section_shape(self):
        """Test that the constructor throws on an invalid cross section shape"""
        with self.assertRaises(ValueError):
            Ductwork("invalid", None, 1, 1, 1, 1, 1, True, DuctType.EXHAUST, MVHRLocation.INSIDE, 1)

    def test_get_duct_type(self):
        """Test that the correct duct type is returned from get_duct_type"""
        self.assertEqual(self.ductwork.get_duct_type(), DuctType.EXHAUST)
        self.assertEqual(self.ductwork2.get_duct_type(), DuctType.INTAKE)
        self.assertEqual(self.ductwork3.get_duct_type(), DuctType.SUPPLY)
        self.assertEqual(self.ductwork4.get_duct_type(), DuctType.EXTRACT)

    def test_total_duct_heat_loss_invalid_location(self):
        """Test that total_duct_heat_loss throws on invalid location"""
        with self.assertRaises(ValueError):
            ductwork = Ductwork(
                DuctShape.CIRCULAR, None, 1, 1, 1, 1, 1, True, DuctType.EXHAUST, "invalid", 1
            )
            ductwork.total_duct_heat_loss(20, 10)

    def test_total_duct_heat_loss_invalid_duct_type(self):
        """Test that total_duct_heat_loss throws on invalid duct type"""
        with self.assertRaises(ValueError):
            ductwork = Ductwork(
                DuctShape.CIRCULAR,
                None,
                1,
                1,
                1,
                1,
                1,
                True,
                DuctType.EXHAUST,
                MVHRLocation.INSIDE,
                1,
            )
            ductwork._Ductwork__duct_type = None
            ductwork.total_duct_heat_loss(20, 10)
        with self.assertRaises(ValueError):
            ductwork = Ductwork(
                DuctShape.CIRCULAR,
                None,
                1,
                1,
                1,
                1,
                1,
                True,
                DuctType.EXHAUST,
                MVHRLocation.OUTSIDE,
                1,
            )
            ductwork._Ductwork__duct_type = None
            ductwork.total_duct_heat_loss(20, 10)

    def test_D_ins(self):
        """Test that correct D_ins value is returned when queried"""
        self.assertAlmostEqual(self.ductwork._Ductwork__D_ins, 0.071, 3, "incorrect D_ins returned")

    def test_internal_surface_resistance(self):
        """Test that correct internal surface resistance value is returned when queried"""
        self.assertAlmostEqual(
            self.ductwork._Ductwork__internal_surface_resistance,
            0.82144,
            5,
            "incorrect internal surface resistance returned",
        )

    def test_insulation_resistance(self):
        """Test that correct insulation resistance value is returned when queried"""
        self.assertAlmostEqual(
            self.ductwork._Ductwork__insulation_resistance,
            7.69389,
            5,
            "incorrect insulation resistance returned",
        )

    def test_external_surface_resistance(self):
        """Test that correct external surface resistance value is returned when queried"""
        self.assertAlmostEqual(
            self.ductwork._Ductwork__external_surface_resistance,
            0.44832,
            5,
            "incorrect external surface resistance returned",
        )

    def test_duct_heat_loss(self):
        """Test that correct heat loss is returned when queried"""
        outside_temp = [20.0, 19.5, 19.0, 18.5, 19.0, 19.5, 20.0, 20.5]
        inside_temp = [5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0, 12.0]
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(
                    self.ductwork.duct_heat_loss(inside_temp[t_idx], outside_temp[t_idx]),
                    [
                        -0.669369,
                        -0.602432,
                        -0.535495,
                        -0.468558,
                        -0.446246,
                        -0.423933,
                        -0.401621,
                        -0.379309,
                    ][t_idx],
                    5,
                    "incorrect heat loss returned",
                )

    def test_total_duct_heat_loss(self):
        """Test that correct total duct heat loss is returned when queried"""
        outside_temp = [10.0] * 4 + [5.0] * 4
        inside_temp = [20.0, 19.5, 19.0, 18.5, 19.0, 19.5, 20.0, 20.5]
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(
                    self.ductwork.total_duct_heat_loss(inside_temp[t_idx], outside_temp[t_idx]),
                    [
                        -0.17849849777179205,
                        -0.16957357288320246,
                        -0.1606486479946129,
                        -0.15172372310602325,
                        -0.24989789688050884,
                        -0.2588228217690985,
                        -0.267747746657688,
                        -0.27667267154627767,
                    ][t_idx],
                    msg="incorrect total heat loss returned (ductwork1)",
                )
                self.assertAlmostEqual(
                    self.ductwork2.total_duct_heat_loss(inside_temp[t_idx], outside_temp[t_idx]),
                    [
                        -0.17849849777179205,
                        -0.16957357288320246,
                        -0.1606486479946129,
                        -0.15172372310602325,
                        -0.24989789688050884,
                        -0.2588228217690985,
                        -0.267747746657688,
                        -0.27667267154627767,
                    ][t_idx],
                    msg="incorrect total heat loss returned (ductwork2)",
                )
                self.assertAlmostEqual(
                    self.ductwork3.total_duct_heat_loss(inside_temp[t_idx], outside_temp[t_idx]),
                    0.0,
                    msg="incorrect total heat loss returned (ductwork3)",
                )
                self.assertAlmostEqual(
                    self.ductwork4.total_duct_heat_loss(inside_temp[t_idx], outside_temp[t_idx]),
                    0.0,
                    msg="incorrect total heat loss returned (ductwork4)",
                )
                self.assertAlmostEqual(
                    self.ductwork5.total_duct_heat_loss(inside_temp[t_idx], outside_temp[t_idx]),
                    0.0,
                    msg="incorrect total heat loss returned (ductwork5)",
                )
                self.assertAlmostEqual(
                    self.ductwork6.total_duct_heat_loss(inside_temp[t_idx], outside_temp[t_idx]),
                    0.0,
                    msg="incorrect total heat loss returned (ductwork6)",
                )
                self.assertAlmostEqual(
                    self.ductwork7.total_duct_heat_loss(inside_temp[t_idx], outside_temp[t_idx]),
                    [
                        0.17849849777179205,
                        0.16957357288320246,
                        0.16064864799461281,
                        0.15172372310602325,
                        0.24989789688050892,
                        0.2588228217690985,
                        0.267747746657688,
                        0.2766726715462776,
                    ][t_idx],
                    msg="incorrect total heat loss returned (ductwork7)",
                )
                self.assertAlmostEqual(
                    self.ductwork8.total_duct_heat_loss(inside_temp[t_idx], outside_temp[t_idx]),
                    [
                        0.17849849777179205,
                        0.16957357288320246,
                        0.16064864799461281,
                        0.15172372310602325,
                        0.24989789688050892,
                        0.2588228217690985,
                        0.267747746657688,
                        0.2766726715462776,
                    ][t_idx],
                    msg="incorrect total heat loss returned (ductwork8)",
                )


class TestDuctworkRectangular(unittest.TestCase):
    """Unit tests for Ductwork class"""

    def setUp(self):
        """Create Ductwork objects to be tested"""
        self.ductwork = Ductwork(
            DuctShape.RECTANGULAR,
            0.1,
            None,
            None,
            0.4,
            0.02,
            0.022,
            False,
            DuctType.EXHAUST,
            MVHRLocation.INSIDE,
            0.4,
        )
        self.simtime = SimulationTime(0, 8, 1)

    def test_internal_surface_resistance(self):
        """Test that correct internal surface resistance value is returned when queried"""
        self.assertAlmostEqual(
            self.ductwork._Ductwork__internal_surface_resistance,
            0.64516,
            5,
            "incorrect internal surface resistance returned",
        )

    def test_insulation_resistance(self):
        """Test that correct insulation resistance value is returned when queried"""
        self.assertAlmostEqual(
            self.ductwork._Ductwork__insulation_resistance,
            5.85106,
            5,
            "incorrect insulation resistance returned",
        )

    def test_external_surface_resistance(self):
        """Test that correct external surface resistance value is returned when queried"""
        self.assertAlmostEqual(
            self.ductwork._Ductwork__external_surface_resistance,
            0.36232,
            5,
            "incorrect external surface resistance returned",
        )

    def test_duct_heat_loss(self):
        """Test that correct heat loss is returned when queried"""
        outside_temp = [20.0, 19.5, 19.0, 18.5, 19.0, 19.5, 20.0, 20.5]
        inside_temp = [5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0, 12.0]
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(
                    self.ductwork.duct_heat_loss(inside_temp[t_idx], outside_temp[t_idx]),
                    [
                        -0.87482,
                        -0.787339,
                        -0.69986,
                        -0.61237,
                        -0.58321,
                        -0.55405,
                        -0.52489,
                        -0.49573,
                    ][t_idx],
                    5,
                    "incorrect heat loss returned",
                )

    def test_total_duct_heat_loss(self):
        """Test that correct total duct heat loss is returned when queried"""
        inside_temp = [20.0, 19.5, 19.0, 18.5, 19.0, 19.5, 20.0, 20.5]
        outside_temp = [5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0, 12.0]
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(
                    self.ductwork.total_duct_heat_loss(inside_temp[t_idx], outside_temp[t_idx]),
                    [
                        -0.349928,
                        -0.314936,
                        -0.279943,
                        -0.244950,
                        -0.233286,
                        -0.221621,
                        -0.209957,
                        -0.198293,
                    ][t_idx],
                    5,
                    "incorrect total heat loss returned",
                )
