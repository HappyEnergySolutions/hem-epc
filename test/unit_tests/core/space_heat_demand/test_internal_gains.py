#!/usr/bin/env python3

"""
This module contains unit tests for the Instant Electric Heater module
"""

# Standard library imports
import unittest

# Set path to include modules to be tested (must be before local imports)
from unit_tests.common import test_setup
test_setup()

# Local imports
from core.simulation_time import SimulationTime
from core.energy_supply.energy_supply import EnergySupplyConnection, EnergySupply
from core.space_heat_demand.internal_gains import InternalGains,\
         ApplianceGains,EventApplianceGains

class TestInternalGains(unittest.TestCase):
    """ Unit tests for InternalGains class """

    def setUp(self):
        """ Create InternalGains object to be tested """
        self.simtime                = SimulationTime(0, 4, 1)
        self.total_internal_gains   = [3.2, 4.6, 7.3, 5.2]
        self.internalgains          = InternalGains(self.total_internal_gains, self.simtime, 0, 1)

    def test_total_internal_gain(self):
        """ Test that InternalGains object returns correct internal gains and electricity demand"""
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(
                    self.internalgains.total_internal_gain(10.0),
                    [32, 46, 73, 52][t_idx],
                    "incorrect internal gains returned",
                    )


class TestApplianceGains(unittest.TestCase):
    """ Unit tests for ApplianceGains class """

    def setUp(self):
        """ Create ApplianceGains object to be tested """
        self.simtime                = SimulationTime(0, 4, 1)
        self.energysupply           = EnergySupply("electricity", self.simtime)
        energysupplyconn            = self.energysupply.connection("lighting")
        self.total_energy_supply    = [32.0, 46.0, 30.0, 20.0]
        self.appliancegains         = ApplianceGains(self.total_energy_supply, energysupplyconn, 0.5, self.simtime, 0, 1)

    def test_total_internal_gain(self):
        """ Test that ApplianceGains object returns correct internal gains and electricity demand"""
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(
                    self.appliancegains.total_internal_gain(10.0),
                    [160.0, 230.0, 150.0, 100.0][t_idx],
                    "incorrect internal gains for appliances returned",
                    )
                self.assertEqual(
                    self.energysupply.results_by_end_user()["lighting"][t_idx],
                    [0.32, 0.46, 0.30, 0.20][t_idx],
                    "incorrect electricity demand  returned"
                    )

class TestEventApplianceGains(unittest.TestCase):
    def setUp(self):
        """ Create EventApplianceGains object to be tested """
        self.simtime                = SimulationTime(0, 8, 1)
        self.energy_supply          = EnergySupply("electricity", self.simtime)
        self.energy_supply_conn     = self.energy_supply.connection('new_connection')
        self.appliance_data         = {
                                       'type': 'Clothes_drying', 
                                       'EnergySupply': 'mains elec', 
                                       'start_day': 0, 
                                       'time_series_step': 1, 
                                       'gains_fraction': 0.7, 
                                       'Events': [{'start': 5, 'duration': 1.75, 'demand_W': 2976.205828947046},
                                                  {'start': 6, 'duration': 1.50, 'demand_W': 2976.205828947046}
                                                  ],
                                        'Standby': 0.7852328048336227, 
                                        'loadshifting':
                                                 {'demand_limit_weighted': 1000, 
                                                  'demand_timeseries': [79.3885376242767, 71.75740749939976,
                                                                        67.94184096916018,64.12627443892062,
                                                                        60.31071084428323,67.94184096916018,
                                                                        83.20410415451624,874.4096800609589,], 
                                                  'max_shift_hrs': 2, 
                                                  'weight': 'Tariff',
                                                  'weight_timeseries': [9.4,9.4,9.4,9.4,19.6,19.6,19.6,19.6,]
                                                  }
                                        }
        self.TFA                    = 400.0
        self.event_app_gains        = EventApplianceGains(self.energy_supply_conn, 
                                                          self.simtime, 
                                                          self.appliance_data,
                                                          self.TFA)
        
    
    def test_total_power_supply(self):
    
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(
                    self.event_app_gains._EventApplianceGains__total_power_supply,
                    [[0.7852328048336227, 0.7852328048336227, 0.7852328048336227, 0.7852328048336227,
                      0.7852328048336227, 2976.205828947046, 5207.771276053705, 1488.49553087594],
                    [0.7852328048336227, 0.7852328048336227, 0.7852328048336227, 0.7852328048336227,
                      0.7852328048336227, 2976.205828947046, 5207.771276053705, 1488.49553087594],
                    [0.7852328048336227, 0.7852328048336227, 0.7852328048336227, 0.7852328048336227,
                      0.7852328048336227, 2976.205828947046, 5207.771276053705, 1488.49553087594],
                    [0.7852328048336227, 0.7852328048336227, 0.7852328048336227, 0.7852328048336227,
                      0.7852328048336227, 2976.205828947046, 5207.771276053705, 1488.49553087594],
                    [0.7852328048336227, 0.7852328048336227, 0.7852328048336227, 0.7852328048336227,
                      0.7852328048336227, 2976.205828947046, 5207.771276053705, 1488.49553087594],
                    [0.7852328048336227, 0.7852328048336227, 0.7852328048336227, 0.7852328048336227,
                      0.7852328048336227, 2976.205828947046, 5207.771276053705, 1488.49553087594],
                    [0.7852328048336227, 0.7852328048336227, 0.7852328048336227, 0.7852328048336227,
                      0.7852328048336227, 2976.205828947046, 5207.771276053705, 1488.49553087594],
                    [0.7852328048336227, 0.7852328048336227, 0.7852328048336227, 0.7852328048336227,
                      0.7852328048336227, 2976.205828947046, 5207.771276053705, 1488.49553087594]][t_idx]
                    )
                                
    def test_shift_event(self):
 
        eventdict = {'start': 3, 'duration': 1.75, 'demand_W': 2976.205828947046}
        demand_timeseries = [79.3885376242767, 71.75740749939976, 67.94184096916018,64.12627443892062,
                            60.31071084428323,67.94184096916018, 83.20410415451624,874.4096800609589,]
        weight_timeseries  = [9.4,9.4,9.4,9.4,19.6,19.6,19.6,19.6,]
    
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(
                    self.event_app_gains.shift_event(eventdict,demand_timeseries,weight_timeseries),
                    [(11, [2975.4205961422126, 2231.5654471066596]),
                     (11, [2975.4205961422126, 2231.5654471066596]),
                     (11, [2975.4205961422126, 2231.5654471066596]),
                     (11, [2975.4205961422126, 2231.5654471066596]),
                     (11, [2975.4205961422126, 2231.5654471066596]),
                     (11, [2975.4205961422126, 2231.5654471066596]),
                     (11, [2975.4205961422126, 2231.5654471066596]),
                     (11, [2975.4205961422126, 2231.5654471066596])][t_idx]
                    )
                
    def test_event_to_schedule(self):
        
        eventdict = {'start': 2, 'duration': 1.75, 'demand_W': 2976.205828947046}
        self.assertEqual(self.event_app_gains.event_to_schedule(eventdict),
                          (2, [2975.4205961422126, 2231.5654471066596]))
        
    def test_total_internal_gain(self):
    
        zone_area = 400.0
        self.assertEqual(self.event_app_gains.total_internal_gain(zone_area),0.5496629633835358) 
    
    def test_shift_recursive(self):
        
        s,a = 5 ,[600, 300]
        demand_timeseries = [79.3885376242767, 71.75740749939976, 67.94184096916018,64.12627443892062,
                            60.31071084428323,67.94184096916018, 83.20410415451624,874.4096800609589,]
        weight_timeseries  = [9.4,9.4,9.4,9.4,19.6,19.6,19.6,19.6,]
        demandlimit = 200
        max_shift = 3
        pos_list = []
        start_shift = 0        

        self.assertEqual(self.event_app_gains.shift_recursive(s,a,demand_timeseries,weight_timeseries,
                                                             demandlimit,max_shift,pos_list,start_shift),
                        8.0)
    
        
