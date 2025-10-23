#!/usr/bin/env python3

"""
This module contains unit tests for the Ductwork module
"""

# Standard library imports
import unittest

from hem_core.ductwork import Ductwork
from hem_core.input_output.enums import DuctShape, DuctType, MVHRLocation

# Local imports
from hem_core.simulation_time import SimulationTime


class TestDuctworkCircular(unittest.TestCase):
    """Unit tests for Ductwork class"""

    def setUp(self) -> None:
        """Create Ductwork objects to be tested"""
        duct_perimeter = None
        internal_diameter = 0.025
        external_diameter = 0.027
        length = 0.4
        k_insulation = 0.02
        thickness_insulation = 0.022
        reflective = False
        mvhr_eff = 0.4
        self.ductwork = Ductwork(
            cross_section_shape=DuctShape.CIRCULAR,
            duct_perimeter=duct_perimeter,
            internal_diameter=internal_diameter,
            external_diameter=external_diameter,
            length=length,
            k_insulation=k_insulation,
            thickness_insulation=thickness_insulation,
            reflective=reflective,
            duct_type=DuctType.EXHAUST,
            MVHR_location=MVHRLocation.INSIDE,
            mvhr_eff=mvhr_eff,
        )
        self.ductwork2 = Ductwork(
            cross_section_shape=DuctShape.CIRCULAR,
            duct_perimeter=duct_perimeter,
            internal_diameter=internal_diameter,
            external_diameter=external_diameter,
            length=length,
            k_insulation=k_insulation,
            thickness_insulation=thickness_insulation,
            reflective=reflective,
            duct_type=DuctType.INTAKE,
            MVHR_location=MVHRLocation.INSIDE,
            mvhr_eff=mvhr_eff,
        )
        self.ductwork3 = Ductwork(
            cross_section_shape=DuctShape.CIRCULAR,
            duct_perimeter=duct_perimeter,
            internal_diameter=internal_diameter,
            external_diameter=external_diameter,
            length=length,
            k_insulation=k_insulation,
            thickness_insulation=thickness_insulation,
            reflective=reflective,
            duct_type=DuctType.SUPPLY,
            MVHR_location=MVHRLocation.INSIDE,
            mvhr_eff=mvhr_eff,
        )
        self.ductwork4 = Ductwork(
            cross_section_shape=DuctShape.CIRCULAR,
            duct_perimeter=duct_perimeter,
            internal_diameter=internal_diameter,
            external_diameter=external_diameter,
            length=length,
            k_insulation=k_insulation,
            thickness_insulation=thickness_insulation,
            reflective=reflective,
            duct_type=DuctType.EXTRACT,
            MVHR_location=MVHRLocation.INSIDE,
            mvhr_eff=mvhr_eff,
        )
        self.ductwork5 = Ductwork(
            cross_section_shape=DuctShape.CIRCULAR,
            duct_perimeter=duct_perimeter,
            internal_diameter=internal_diameter,
            external_diameter=external_diameter,
            length=length,
            k_insulation=k_insulation,
            thickness_insulation=thickness_insulation,
            reflective=reflective,
            duct_type=DuctType.EXHAUST,
            MVHR_location=MVHRLocation.OUTSIDE,
            mvhr_eff=mvhr_eff,
        )
        self.ductwork6 = Ductwork(
            cross_section_shape=DuctShape.CIRCULAR,
            duct_perimeter=duct_perimeter,
            internal_diameter=internal_diameter,
            external_diameter=external_diameter,
            length=length,
            k_insulation=k_insulation,
            thickness_insulation=thickness_insulation,
            reflective=reflective,
            duct_type=DuctType.INTAKE,
            MVHR_location=MVHRLocation.OUTSIDE,
            mvhr_eff=mvhr_eff,
        )
        self.ductwork7 = Ductwork(
            cross_section_shape=DuctShape.CIRCULAR,
            duct_perimeter=duct_perimeter,
            internal_diameter=internal_diameter,
            external_diameter=external_diameter,
            length=length,
            k_insulation=k_insulation,
            thickness_insulation=thickness_insulation,
            reflective=reflective,
            duct_type=DuctType.SUPPLY,
            MVHR_location=MVHRLocation.OUTSIDE,
            mvhr_eff=mvhr_eff,
        )
        self.ductwork8 = Ductwork(
            cross_section_shape=DuctShape.CIRCULAR,
            duct_perimeter=duct_perimeter,
            internal_diameter=internal_diameter,
            external_diameter=external_diameter,
            length=length,
            k_insulation=k_insulation,
            thickness_insulation=thickness_insulation,
            reflective=reflective,
            duct_type=DuctType.EXTRACT,
            MVHR_location=MVHRLocation.OUTSIDE,
            mvhr_eff=mvhr_eff,
        )
        self.simtime = SimulationTime(0, 8, 1)

    def test_invalid_cross_section_shape(self) -> None:
        """Test that the constructor throws on an invalid cross section shape"""
        with self.assertRaises(ValueError):
            Ductwork(
                cross_section_shape="invalid",  # type: ignore [arg-type] # Is used to test error handling when invalid cross section shape is passed
                duct_perimeter=None,
                internal_diameter=1,
                external_diameter=1,
                length=1,
                k_insulation=1,
                thickness_insulation=1,
                reflective=True,
                duct_type=DuctType.EXHAUST,
                MVHR_location=MVHRLocation.INSIDE,
                mvhr_eff=1,
            )

    def test_get_duct_type(self) -> None:
        """Test that the correct duct type is returned from get_duct_type"""
        self.assertEqual(self.ductwork.get_duct_type(), DuctType.EXHAUST)
        self.assertEqual(self.ductwork2.get_duct_type(), DuctType.INTAKE)
        self.assertEqual(self.ductwork3.get_duct_type(), DuctType.SUPPLY)
        self.assertEqual(self.ductwork4.get_duct_type(), DuctType.EXTRACT)

    def test_total_duct_heat_loss_invalid_location(self) -> None:
        """Test that total_duct_heat_loss throws on invalid location"""
        with self.assertRaises(ValueError):
            ductwork = Ductwork(
                cross_section_shape=DuctShape.CIRCULAR,
                duct_perimeter=None,
                internal_diameter=1,
                external_diameter=1,
                length=1,
                k_insulation=1,
                thickness_insulation=1,
                reflective=True,
                duct_type=DuctType.EXHAUST,
                MVHR_location="invalid",  # type: ignore [arg-type] # Is used to test error handling when invalid location is passed
                mvhr_eff=1,
            )
            ductwork.total_duct_heat_loss(20, 10)

    def test_total_duct_heat_loss_invalid_duct_type(self) -> None:
        """Test that total_duct_heat_loss throws on invalid duct type"""
        with self.assertRaises(ValueError):
            ductwork = Ductwork(
                cross_section_shape=DuctShape.CIRCULAR,
                duct_perimeter=None,
                internal_diameter=1,
                external_diameter=1,
                length=1,
                k_insulation=1,
                thickness_insulation=1,
                reflective=True,
                duct_type=None,  # type: ignore [arg-type] # Is used to test error handling when not DuctType is passed
                MVHR_location=MVHRLocation.INSIDE,
                mvhr_eff=1,
            )
            ductwork.total_duct_heat_loss(20, 10)
        with self.assertRaises(ValueError):
            ductwork = Ductwork(
                cross_section_shape=DuctShape.CIRCULAR,
                duct_perimeter=None,
                internal_diameter=1,
                external_diameter=1,
                length=1,
                k_insulation=1,
                thickness_insulation=1,
                reflective=True,
                duct_type=None,  # type: ignore [arg-type] # Is used to test error handling when not DuctType is passed
                MVHR_location=MVHRLocation.OUTSIDE,
                mvhr_eff=1,
            )
            ductwork.total_duct_heat_loss(20, 10)

    def test_duct_heat_loss(self) -> None:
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

    def test_total_duct_heat_loss(self) -> None:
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

    def setUp(self) -> None:
        """Create Ductwork objects to be tested"""
        self.ductwork = Ductwork(
            cross_section_shape=DuctShape.RECTANGULAR,
            duct_perimeter=0.1,
            internal_diameter=None,
            external_diameter=None,
            length=0.4,
            k_insulation=0.02,
            thickness_insulation=0.022,
            reflective=False,
            duct_type=DuctType.EXHAUST,
            MVHR_location=MVHRLocation.INSIDE,
            mvhr_eff=0.4,
        )
        self.simtime = SimulationTime(0, 8, 1)

    def test_duct_heat_loss(self) -> None:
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

    def test_total_duct_heat_loss(self) -> None:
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
