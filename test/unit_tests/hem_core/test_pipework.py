#!/usr/bin/env python3

"""
This module contains unit tests for the pipework module
"""

# Standard library imports
import unittest

# Set path to include modules to be tested (must be before local imports)
from unit_tests.common import test_setup
test_setup()

# Local imports
from math import pi
from hem_core import material_properties
from hem_core.ductwork import EXTERNAL_REFLECTIVE_HTC, EXTERNAL_NONREFLECTIVE_HTC
from hem_core.simulation_time import SimulationTime
from hem_core.pipework import Pipework,Pipework_Simple, INTERNAL_HTC_WATER,\
    INTERNAL_HTC_GLYCOL25, INTERNAL_HTC_AIR
from hem_core.input_output.enums import WaterPipeworkLocation


class TestLocation(unittest.TestCase):
    
    def test_from_string(self):
        """ Test that from_string function returns correct Enum values """
        for strval, result in [
            ['external', WaterPipeworkLocation.EXTERNAL],
            ['internal', WaterPipeworkLocation.INTERNAL],
            ]:
            self.assertEqual(
                WaterPipeworkLocation(strval),
                result,
                "incorrect location returned",
                )
    
    def test_invalid_string(self):
        with self.assertRaises(ValueError):
            WaterPipeworkLocation("invalid")

class TestPipework(unittest.TestCase):
    """ Unit tests for Pipework class """

    def setUp(self):
        """ Create Pipework object to be tested """
        self.simtime = SimulationTime(0, 8, 1)
        self.pipework = Pipework("internal", 0.025, 0.027, 1.0, 0.035, 0.038, False, 'water')

    def test_interior_surface_resistance(self):
        """ Test that correct interior surface resistance is returned when queried """
        self.assertAlmostEqual(self.pipework._Pipework__interior_surface_resistance, 0.00849, 5, msg="incorrect R1 returned")

    def test_insulation_resistance(self):
        """ Test that correct insulation resistance is returned when queried """
        self.assertAlmostEqual(self.pipework._Pipework__insulation_resistance, 6.43829, 5, msg="incorrect R2 returned")

    def test_external_surface_resistance(self):
        """ Test that correct external surface resistance is returned when queried """
        self.assertAlmostEqual(self.pipework._Pipework__external_surface_resistance, 0.30904, 5, msg="incorrect R3 returned")

    def test_heat_loss(self):
        """ Test that correct heat_loss is returned when queried """
        T_i = [50.0, 51.0, 52.0, 52.0, 51.0, 50.0, 51.0, 52.0]
        T_o = [15.0, 16.0, 17.0, 18.0, 19.0, 20.0, 21.0, 21.0]
        for t_idx, _, _ in self.simtime:
            with self.subTest(i = t_idx):
                self.assertAlmostEqual(self.pipework.heat_loss(T_i[t_idx], T_o[t_idx]),
                                 [5.18072, 5.18072, 5.18072, 5.03270, 4.73666, 4.44062, 4.44062, 4.58864][t_idx],
                                 5,
                                 msg="incorrect heat loss returned")

    def test_temp_drop(self):
        """ Test that correct temperature drop is returned when queried """
        T_i = [50.0, 51.0, 52.0, 52.0, 51.0, 50.0, 51.0, 52.0]
        T_o = [15.0, 16.0, 17.0, 18.0, 19.0, 20.0, 21.0, 21.0]
        for t_idx, _, _ in self.simtime:
            with self.subTest(i = t_idx):
                self.assertAlmostEqual(self.pipework.temperature_drop(T_i[t_idx], T_o[t_idx]),
                                 [35.0, 35.0, 35.0, 34.0, 32.0, 30.0, 30.0, 31.0][t_idx],
                                 5,
                                 msg="incorrect temperature drop returned")

    def test_cool_down_loss(self):
        """ Test that correct cool down loss is returned when queried """
        T_i = [50.0, 51.0, 52.0, 52.0, 51.0, 50.0, 51.0, 52.0]
        T_o = [15.0, 16.0, 17.0, 18.0, 19.0, 20.0, 21.0, 21.0]
        for t_idx, _, _ in self.simtime:
            with self.subTest(i = t_idx):
                self.assertAlmostEqual(self.pipework.cool_down_loss(T_i[t_idx], T_o[t_idx]),
                                 [0.01997, 0.01997, 0.01997, 0.01940, 0.01826, 0.01712, 0.01712, 0.01769][t_idx],
                                 5,
                                 msg="incorrect cool down loss returned")
                
    def test_invalid_diameter(self):
        with self.assertRaises(ValueError):
            Pipework("internal", 2, 1, 1.0, 0.035, 0.038, False, 'water')
            
    def test_invalid_contents(self):
        with self.assertRaises(ValueError):
            Pipework("internal", 1, 2, 1.0, 0.035, 0.038, False, 'invalid')
            
    def test_interior_surface_resistance_from_contents(self):
        pipework = Pipework("internal", 1, 2, 1, 1, 1, False, 'water')
        self.assertEqual(pipework._Pipework__interior_surface_resistance, 1 / (INTERNAL_HTC_WATER * pi))
        
        pipework = Pipework("internal", 1, 2, 1, 1, 1, False, 'glycol25')
        self.assertEqual(pipework._Pipework__interior_surface_resistance, 1 / (INTERNAL_HTC_GLYCOL25 * pi))
        
        pipework = Pipework("internal", 1, 2, 1, 1, 1, False, 'air')
        self.assertEqual(pipework._Pipework__interior_surface_resistance, 1 / (INTERNAL_HTC_AIR * pi))
        
    def test_external_surface_resistance_from_reflective(self):
        pipework = Pipework("internal", 1, 2, 1, 1, 1, False, 'water')
        self.assertEqual(pipework._Pipework__external_surface_resistance, 1 / (EXTERNAL_NONREFLECTIVE_HTC * pi * 4))
        
        pipework = Pipework("internal", 1, 2, 1, 1, 1, True, 'water')
        self.assertEqual(pipework._Pipework__external_surface_resistance, 1 / (EXTERNAL_REFLECTIVE_HTC * pi * 4))
                       
class TestPipework_Simple(unittest.TestCase):
    """ Unit tests for Pipework_Simple class """
    
    def setUp(self):
        self.internal_pipe = Pipework_Simple(WaterPipeworkLocation.INTERNAL,0.025, 2.5, 'water')
        self.external_pipe = Pipework_Simple(WaterPipeworkLocation.EXTERNAL,0.05, 7, 'water')
    
    def test_glycol(self):
        pipe = Pipework_Simple(WaterPipeworkLocation.INTERNAL, 0.05, 7, 'glycol25')
        self.assertEqual(pipe._Pipework_Simple__contents_properties, material_properties.GLYCOL25)
        
    def test_invalid_contents(self):
        '''Check system exits if contents are not valid'''
        with self.assertRaises(ValueError):
            self.pipe = Pipework_Simple(WaterPipeworkLocation.EXTERNAL,0.05, 7, 'invalid')
        
    def test_get_location(self):
        
        self.assertAlmostEqual(self.internal_pipe.get_location(), WaterPipeworkLocation.INTERNAL)
        self.assertAlmostEqual(self.external_pipe.get_location(), WaterPipeworkLocation.EXTERNAL)
        
    def test_volume_litres(self):
        
        self.assertAlmostEqual(self.internal_pipe.volume_litres(), 1.227184630308513)
        self.assertAlmostEqual(self.external_pipe.volume_litres(), 13.744467859455346)
        
    def test_cool_down_loss(self):
        '''Check the total heat loss from a full pipe from demand temp to ambient'''
        
        self.assertAlmostEqual(self.internal_pipe.cool_down_loss(20.0,10.0), 0.014262612481141163)
        self.assertAlmostEqual(self.internal_pipe.cool_down_loss(25.0,30.0), -0.007131306240570581)
