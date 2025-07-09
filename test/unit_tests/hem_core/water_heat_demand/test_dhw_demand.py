#!/usr/bin/env python3

"""
This module contains unit tests for the shower module
"""

# Standard library imports
import unittest
from unittest.mock import MagicMock

# Local imports
from hem_core.energy_supply.energy_supply import EnergySupply
from hem_core.heating_systems.wwhrs import WWHRS_InstantaneousSystemB
from hem_core.simulation_time import SimulationTime
from hem_core.water_heat_demand.cold_water_source import ColdWaterSource
from hem_core.water_heat_demand.dhw_demand import DHWDemand

from hem_core.input_output.enums import (
    FuelType
)

class TestDHWDemand(unittest.TestCase):
    """ Unit tests for DHWDemand class """

    def setUp(self):
        """ Create DHWDemand object to be tested """
        self.simtime                = SimulationTime(0, 24, 1)
        coldwatertemps              = [2.0, 3.0 ,4.0,2.0, 3.0 ,4.0,2.0, 3.0 ,4.0,2.0, 3.0 ,4.0,2.0, 3.0 ,4.0,2.0, 3.0 ,4.0,2.0, 3.0 ,4.0,2.0, 3.0 ,4.0]
        self.coldwatersource        = ColdWaterSource(coldwatertemps, self.simtime, 0, 1)
        self.shower_dict            = {
                                        'mixer':  {'type': 'MixerShower', 'flowrate': 8.0, 'ColdWaterSource': 'mains water',  'WWHRS': 'Example_Inst_WWHRS'}, 
                                        'IES': {'type': 'InstantElecShower', 'rated_power': 9.0, 'ColdWaterSource': 'mains water', 'EnergySupply': 'mains elec'}
                                        }
        self.baths_dict             = {
                                         'medium': {'size': 100, 'ColdWaterSource': 'mains water', 'flowrate': 8.0}
                                       }
        self.other_hw_users_dict    = {
                                        'other': {'flowrate': 8.0, 'ColdWaterSource': 'mains water'}
                                        }
        self.hw_pipework_list       = [
                                        {'location': 'internal', 'internal_diameter_mm': 30, 'length': 10.0}, 
                                        {'location': 'internal', 'internal_diameter_mm': 28, 'length': 9.0}, 
                                        {'location': 'external', 'internal_diameter_mm': 32, 'length': 5.0}, 
                                        {'location': 'external', 'internal_diameter_mm': 31, 'length': 8.0}
                                      ]
        
        self.cold_water_sources     = {'mains water': self.coldwatersource }
        
        self.flow_rates             = [5, 7, 9, 11, 13]
        self.efficiencies           = [44.8, 39.1, 34.8, 31.4, 28.6]
        self.utilisation_factor     = 0.7        
        self.wwhrsb                 = WWHRS_InstantaneousSystemB(self.flow_rates, 
                                                                 self.efficiencies,
                                                                 self.coldwatersource, 
                                                                 self.utilisation_factor)
        self.wwhrs                  = {'Example_Inst_WWHRS': self.wwhrsb}
        self.energy_supplies        = {
                                        '_unmet_demand': EnergySupply(FuelType.UNMET_DEMAND, self.simtime),
                                        'mains elec': EnergySupply(FuelType.ELECTRICITY, self.simtime)
                                      }
        self.event_schedules        = {0: None, 1: None, 2: None, 3: None, 
                                       4: [{'start': 4.1, 'duration': 6, 'temperature': 41.0, 'type': 'Shower', 'name': 'IES'}, 
                                           {'start': 4.5, 'duration': 6, 'temperature': 41.0, 'type': 'Shower', 'name': 'IES'}], 
                                       5: None, 
                                       6: [{'start': 6, 'duration': 6, 'temperature': 41.0, 'type': 'Shower', 'name': 'IES'}, 
                                           {'start': 6, 'volume': 100.0, 'temperature': 41.0, 'type': 'Bath', 'name': 'medium'}], 
                                       7: [{'start': 7, 'duration': 6, 'temperature': 41.0, 'type': 'Shower', 'name': 'mixer'}, 
                                           {'start': 7, 'duration': 1, 'temperature': 41.0, 'type': 'Other', 'name': 'other'}], 
                                       8: [{'start': 8, 'duration': 6, 'temperature': 41.0, 'type': 'Shower', 'name': 'mixer'}, 
                                           {'start': 8, 'duration': 3, 'temperature': 41.0, 'type': 'Bath', 'name': 'medium'}], 
                                       9: None, 10: None, 11: None, 12: None, 13: None, 14: None, 15: None, 16: None, 
                                       17: None, 18: None, 19: None, 20: None, 21: None, 22: None, 23: None} 
        
        self.dhw_demand             =   DHWDemand(self.shower_dict,
                                                  self.baths_dict,
                                                  self.other_hw_users_dict,
                                                  self.hw_pipework_list,
                                                  self.cold_water_sources,
                                                  self.wwhrs,
                                                  self.energy_supplies,
                                                  self.event_schedules)   
        
        
    def test_hot_water_demand(self):            
            for t_idx, _, _ in self.simtime:
                with self.subTest(i=t_idx):
                    self.assertEqual(self.dhw_demand.hot_water_demand(t_idx,55.0),
                                    [(0.0, {}, 0.0, 0.0, 0.0, 0.0, None, 0.0),
                                     (0.0, {}, 0.0, 0.0, 0.0, 0.0, None, 0.0),
                                     (0.0, {}, 0.0, 0.0, 0.0, 0.0, None, 0.0),
                                     (0.0, {}, 0.0, 0.0, 0.0, 0.0, None, 0.0),
                                     (0.0, {}, 29.783791734078537, 0.0, 0.0, 0.0,
                                         [
                                             {'start': 4.1, 'duration': 6, 'temperature': 41.0, 'type': 'Shower', 'name': 'IES'},
                                             {'type': 'PipeFlush', 'warm_volume': 7.556577529434648},
                                             {'start': 4.5, 'duration': 6, 'temperature': 41.0, 'type': 'Shower', 'name': 'IES'},
                                             {'type': 'PipeFlush', 'warm_volume': 7.556577529434648}
                                         ],
                                         29.783791734078537),
                                     (0.0, {}, 0.0, 0.0, 0.0, 0.0, None, 0.0),
                                     (81.141483189812, {'41.0': {'warm_temp': 41.0, 'warm_vol': 100},
                                         'temp_hot_water': {'warm_temp': 55.0, 'warm_vol': 81.141483189812}}, 
                                         88.195822360114, 12.5, 1.0, 4.532666666666667,
                                         [
                                             {'start': 6, 'duration': 6, 'temperature': 41.0, 'type': 'Shower', 'name': 'IES'},
                                             {'type': 'PipeFlush', 'warm_volume': 7.556577529434648},
                                             {'start': 6, 'volume': 100.0, 'temperature': 41.0, 'type': 'Bath', 'name': 'medium', 'warm_volume': 100, 'duration': 12.5},
                                             {'type': 'PipeFlush', 'warm_volume': 7.556577529434648}
                                         ], 14.610916699736642),
                                     (53.58989404060333, {'41.0': {'warm_temp': 41.0, 'warm_vol': 56.0}, 
                                        'temp_hot_water': {'warm_temp': 55.0, 'warm_vol': 53.58989404060333}},
                                        38.47673898173404, 7.0, 2.0, 2.325363096327197, 
                                         [
                                             {'start': 7, 'duration': 6, 'temperature': 41.0, 'type': 'Shower',  'name': 'mixer', 'warm_volume': 48.0},
                                             {'type': 'PipeFlush', 'warm_volume': 7.556577529434648},
                                             {'start': 7, 'duration': 1, 'temperature': 41.0, 'type': 'Other', 'name': 'other', 'warm_volume': 8.0},
                                             {'type': 'PipeFlush', 'warm_volume': 7.556577529434648}
                                         ], 0.0),
                                     (64.89041357202146,
                                         {'41.0': {'warm_temp': 41.0, 'warm_vol': 72.0}, 'temp_hot_water': {'warm_temp': 55.0, 'warm_vol': 64.89041357202146}},
                                         49.77725851315216, 9.0, 2.0, 2.9504640362695724,
                                         [
                                             {'start': 8, 'duration': 6, 'temperature': 41.0, 'type': 'Shower', 'name': 'mixer', 'warm_volume': 48.0},
                                             {'type': 'PipeFlush', 'warm_volume': 7.556577529434648},
                                             {'start': 8, 'duration': 3, 'temperature': 41.0, 'type': 'Bath', 'name': 'medium', 'warm_volume': 24.0},
                                             {'type': 'PipeFlush', 'warm_volume': 7.556577529434648}
                                         ],
                                         0.0),
                                     (0.0, {}, 0.0, 0.0, 0.0, 0.0, None, 0.0),
                                     (0.0, {}, 0.0, 0.0, 0.0, 0.0, None, 0.0),
                                     (0.0, {}, 0.0, 0.0, 0.0, 0.0, None, 0.0),
                                     (0.0, {}, 0.0, 0.0, 0.0, 0.0, None, 0.0),
                                     (0.0, {}, 0.0, 0.0, 0.0, 0.0, None, 0.0),
                                     (0.0, {}, 0.0, 0.0, 0.0, 0.0, None, 0.0),
                                     (0.0, {}, 0.0, 0.0, 0.0, 0.0, None, 0.0),
                                     (0.0, {}, 0.0, 0.0, 0.0, 0.0, None, 0.0),
                                     (0.0, {}, 0.0, 0.0, 0.0, 0.0, None, 0.0),
                                     (0.0, {}, 0.0, 0.0, 0.0, 0.0, None, 0.0),
                                     (0.0, {}, 0.0, 0.0, 0.0, 0.0, None, 0.0),
                                     (0.0, {}, 0.0, 0.0, 0.0, 0.0, None, 0.0),
                                     (0.0, {}, 0.0, 0.0, 0.0, 0.0, None, 0.0),
                                     (0.0, {}, 0.0, 0.0, 0.0, 0.0, None, 0.0),
                                     (0.0, {}, 0.0, 0.0, 0.0, 0.0, None, 0.0)][t_idx]
                                     )
                    
    def test_calc_pipework_losses(self):
        for t_idx, _, _ in self.simtime:
                with self.subTest(i=t_idx):
                    self.assertEqual(self.dhw_demand.calc_pipework_losses(
                                delta_t_h = 1,
                                hw_duration = 0,
                                no_of_hw_events = [0,0,0,2,0,2,2,2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0][t_idx],
                                demand_water_temperature = [55.0,55.0,55.0,57.0,55.0,58.0,60.0,40.0,55.0,55.0,
                                                            55.0,55.0,55.0,55.0,55.0,55.0,55.0,55.0,55.0,55.0,
                                                            55.0,55.0,55.0,55.0][t_idx],
                                internal_air_temperature = 20.0,
                                external_air_temperature = 5.0),
                    [(0.0, 0.0),
                    (0.0, 0.0),
                    (0.0, 0.0),
                    (0.3615154654675836, 0.4052961328742277),
                    (0.0, 0.0),
                    (0.3712861537234643, 0.41309028927565516),
                    (0.3908275302352256, 0.42867860207851005),
                    (0.1954137651176128, 0.27279547404996096),
                    (0.0, 0.0),
                    (0.0, 0.0),
                    (0.0, 0.0),
                    (0.0, 0.0),
                    (0.0, 0.0),
                    (0.0, 0.0),
                    (0.0, 0.0),
                    (0.0, 0.0),
                    (0.0, 0.0),
                    (0.0, 0.0),
                    (0.0, 0.0),
                    (0.0, 0.0),
                    (0.0, 0.0),
                    (0.0, 0.0),
                    (0.0, 0.0),
                    (0.0, 0.0)][t_idx])
    
    def test_calc_pipework_losses_with_no_pipework(self):
        self.energy_supplies = {
            '_unmet_demand': EnergySupply(FuelType.UNMET_DEMAND, self.simtime),
            'mains elec': EnergySupply(FuelType.ELECTRICITY, self.simtime)
            }
        hw_pipework_list = []
        
        dhw_demand = DHWDemand(self.shower_dict,
                               self.baths_dict,
                               self.other_hw_users_dict,
                               hw_pipework_list,
                               self.cold_water_sources,
                               self.wwhrs,
                               self.energy_supplies,
                               self.event_schedules)
        
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(dhw_demand.calc_pipework_losses(delta_t_h = 1,
                                                                 hw_duration = 0,
                                                                 no_of_hw_events = 0,
                                                                 demand_water_temperature = 55.0,
                                                                 internal_air_temperature = 20.0,
                                                                 external_air_temperature = 5.0), (0.0, 0.0))
        
    def test_calc_pipework_losses_with_invalid_location(self):
        pipework = MagicMock()
        pipework.get_location.return_value = "UNKNOWN_LOCATION"
        pipework._Pipework_Simple__location = "UNKNOWN_LOCATION"
        self.dhw_demand._DHWDemand__hw_distribution_pipework = [pipework]
        
        with self.assertRaises(ValueError):
            self.dhw_demand.calc_pipework_losses(delta_t_h = 1,
                                                 hw_duration = 0,
                                                 no_of_hw_events = 0,
                                                 demand_water_temperature = 55.0,
                                                 internal_air_temperature = 20.0,
                                                 external_air_temperature = 5.0)

    def test_init_invalid_shower_type(self):
        self.energy_supplies = {
            '_unmet_demand': EnergySupply(FuelType.UNMET_DEMAND, self.simtime),
            'mains elec': EnergySupply(FuelType.ELECTRICITY, self.simtime)
            }
        
        shower_dict = {
            'mixer':  {'type': 'InvalidType', 'flowrate': 8.0, 'ColdWaterSource': 'mains water', 'WWHRS': 'Example_Inst_WWHRS'} 
            }
        
        with self.assertRaises(ValueError):
            DHWDemand(shower_dict,
                      self.baths_dict,
                      self.other_hw_users_dict,
                      self.hw_pipework_list,
                      self.cold_water_sources,
                      self.wwhrs,
                      self.energy_supplies,
                      self.event_schedules)
