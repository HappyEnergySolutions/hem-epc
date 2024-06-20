#!/usr/bin/env python3

"""
This module contains unit tests for the external_conditions module
"""

# Standard library imports
import unittest

# Set path to include modules to be tested (must be before local imports)
from unit_tests.common import test_setup
test_setup()

# Local imports
from core.simulation_time import SimulationTime
from core.external_conditions import ExternalConditions

class TestExternalConditions(unittest.TestCase):
    """ Unit tests for ExternalConditions class """

    def setUp(self):
        """ Create ExternalConditions object to be tested """
        self.simtime = SimulationTime(0, 8, 1)

        air_temp_day_Jan = [0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 7.5,
                            10.0, 12.5, 15.0, 19.5, 17.0, 15.0, 12.0, 10.0, 7.0, 5.0, 3.0, 1.0
                           ]
        air_temp_day_Feb = [x + 1.0 for x in air_temp_day_Jan]
        air_temp_day_Mar = [x + 2.0 for x in air_temp_day_Jan]
        air_temp_day_Apr = [x + 3.0 for x in air_temp_day_Jan]
        air_temp_day_May = [x + 4.0 for x in air_temp_day_Jan]
        air_temp_day_Jun = [x + 5.0 for x in air_temp_day_Jan]
        air_temp_day_Jul = [x + 6.0 for x in air_temp_day_Jan]
        air_temp_day_Aug = [x + 6.0 for x in air_temp_day_Jan]
        air_temp_day_Sep = [x + 5.0 for x in air_temp_day_Jan]
        air_temp_day_Oct = [x + 4.0 for x in air_temp_day_Jan]
        air_temp_day_Nov = [x + 3.0 for x in air_temp_day_Jan]
        air_temp_day_Dec = [x + 2.0 for x in air_temp_day_Jan]

        self.airtemp = []
        self.airtemp.extend(air_temp_day_Jan * 31)
        self.airtemp.extend(air_temp_day_Feb * 28)
        self.airtemp.extend(air_temp_day_Mar * 31)
        self.airtemp.extend(air_temp_day_Apr * 30)
        self.airtemp.extend(air_temp_day_May * 31)
        self.airtemp.extend(air_temp_day_Jun * 30)
        self.airtemp.extend(air_temp_day_Jul * 31)
        self.airtemp.extend(air_temp_day_Aug * 31)
        self.airtemp.extend(air_temp_day_Sep * 30)
        self.airtemp.extend(air_temp_day_Oct * 31)
        self.airtemp.extend(air_temp_day_Nov * 30)
        self.airtemp.extend(air_temp_day_Dec * 31)

        wind_speed_day_Jan = [4.7, 4.8, 4.9, 5.0, 5.1, 5.2, 5.3, 5.4, 5.7, 5.4, 5.6, 5.3,
                              5.1, 4.8, 4.7, 4.6, 4.5, 4.2, 4.9, 4.3, 4.4, 4.5, 4.3, 4.6
                           ]
        wind_speed_day_Feb = [x - 0.1 for x in wind_speed_day_Jan]
        wind_speed_day_Mar = [x - 0.2 for x in wind_speed_day_Jan]
        wind_speed_day_Apr = [x - 0.6 for x in wind_speed_day_Jan]
        wind_speed_day_May = [x - 0.8 for x in wind_speed_day_Jan]
        wind_speed_day_Jun = [x - 1.1 for x in wind_speed_day_Jan]
        wind_speed_day_Jul = [x - 1.2 for x in wind_speed_day_Jan]
        wind_speed_day_Aug = [x - 1.2 for x in wind_speed_day_Jan]
        wind_speed_day_Sep = [x - 1.1 for x in wind_speed_day_Jan]
        wind_speed_day_Oct = [x - 0.7 for x in wind_speed_day_Jan]
        wind_speed_day_Nov = [x - 0.5 for x in wind_speed_day_Jan]
        wind_speed_day_Dec = [x - 0.3 for x in wind_speed_day_Jan]

        self.windspeed = []
        self.windspeed.extend(wind_speed_day_Jan * 31)
        self.windspeed.extend(wind_speed_day_Feb * 28)
        self.windspeed.extend(wind_speed_day_Mar * 31)
        self.windspeed.extend(wind_speed_day_Apr * 30)
        self.windspeed.extend(wind_speed_day_May * 31)
        self.windspeed.extend(wind_speed_day_Jun * 30)
        self.windspeed.extend(wind_speed_day_Jul * 31)
        self.windspeed.extend(wind_speed_day_Aug * 31)
        self.windspeed.extend(wind_speed_day_Sep * 30)
        self.windspeed.extend(wind_speed_day_Oct * 31)
        self.windspeed.extend(wind_speed_day_Nov * 30)
        self.windspeed.extend(wind_speed_day_Dec * 31)

        wind_direction_day_Jan = [300, 250, 220, 180, 150, 120, 100, 80, 60, 40, 20, 10,
                              50, 100, 140, 190, 200, 320, 330, 340, 350, 355, 315, 5
                           ]
        wind_direction_day_Feb = [x - 1 for x in wind_direction_day_Jan]
        wind_direction_day_Mar = [x - 2 for x in wind_direction_day_Jan]
        wind_direction_day_Apr = [x - 3 for x in wind_direction_day_Jan]
        wind_direction_day_May = [x - 4 for x in wind_direction_day_Jan]
        wind_direction_day_Jun = [x + 1 for x in wind_direction_day_Jan]
        wind_direction_day_Jul = [x + 2 for x in wind_direction_day_Jan]
        wind_direction_day_Aug = [x + 3 for x in wind_direction_day_Jan]
        wind_direction_day_Sep = [x + 4 for x in wind_direction_day_Jan]
        wind_direction_day_Oct = [x - 5 for x in wind_direction_day_Jan]
        wind_direction_day_Nov = [x + 5 for x in wind_direction_day_Jan]
        wind_direction_day_Dec = [x - 0 for x in wind_direction_day_Jan]

        self.wind_direction = []
        self.wind_direction.extend(wind_direction_day_Jan * 31)
        self.wind_direction.extend(wind_direction_day_Feb * 28)
        self.wind_direction.extend(wind_direction_day_Mar * 31)
        self.wind_direction.extend(wind_direction_day_Apr * 30)
        self.wind_direction.extend(wind_direction_day_May * 31)
        self.wind_direction.extend(wind_direction_day_Jun * 30)
        self.wind_direction.extend(wind_direction_day_Jul * 31)
        self.wind_direction.extend(wind_direction_day_Aug * 31)
        self.wind_direction.extend(wind_direction_day_Sep * 30)
        self.wind_direction.extend(wind_direction_day_Oct * 31)
        self.wind_direction.extend(wind_direction_day_Nov * 30)
        self.wind_direction.extend(wind_direction_day_Dec * 31)
        
        # Test data for 8 hour timestep
        self.diffuse_horizontal_radiation = [333, 610, 572, 420, 0, 10, 90, 275]
        
        # Test data for all year
        diffuse_horizontal_radiation_Jan = [0,0,0,0,0,0,0,0,136,308,365,300,128,
                                            0,0,0,0,0,0,0,0,0,0,0]
        diffuse_horizontal_radiation_Feb = [x - 1 for x in diffuse_horizontal_radiation_Jan]
        diffuse_horizontal_radiation_Mar = [x - 2 for x in diffuse_horizontal_radiation_Jan]
        diffuse_horizontal_radiation_Apr = [x - 3 for x in diffuse_horizontal_radiation_Jan]
        diffuse_horizontal_radiation_May = [x - 4 for x in diffuse_horizontal_radiation_Jan]
        diffuse_horizontal_radiation_Jun = [x + 1 for x in diffuse_horizontal_radiation_Jan]
        diffuse_horizontal_radiation_Jul = [x + 2 for x in diffuse_horizontal_radiation_Jan]
        diffuse_horizontal_radiation_Aug = [x + 3 for x in diffuse_horizontal_radiation_Jan]
        diffuse_horizontal_radiation_Sep = [x + 4 for x in diffuse_horizontal_radiation_Jan]
        diffuse_horizontal_radiation_Oct = [x - 5 for x in diffuse_horizontal_radiation_Jan]
        diffuse_horizontal_radiation_Nov = [x + 5 for x in diffuse_horizontal_radiation_Jan]
        diffuse_horizontal_radiation_Dec = [x - 0 for x in diffuse_horizontal_radiation_Jan]
        
        self.diffuse_horizontal_radiation_year = []
        self.diffuse_horizontal_radiation_year.extend(diffuse_horizontal_radiation_Jan * 31)
        self.diffuse_horizontal_radiation_year.extend(diffuse_horizontal_radiation_Feb * 28)
        self.diffuse_horizontal_radiation_year.extend(diffuse_horizontal_radiation_Mar * 31)
        self.diffuse_horizontal_radiation_year.extend(diffuse_horizontal_radiation_Apr * 30)
        self.diffuse_horizontal_radiation_year.extend(diffuse_horizontal_radiation_May * 31)
        self.diffuse_horizontal_radiation_year.extend(diffuse_horizontal_radiation_Jun * 30)
        self.diffuse_horizontal_radiation_year.extend(diffuse_horizontal_radiation_Jul * 31)
        self.diffuse_horizontal_radiation_year.extend(diffuse_horizontal_radiation_Aug * 31)
        self.diffuse_horizontal_radiation_year.extend(diffuse_horizontal_radiation_Sep * 30)
        self.diffuse_horizontal_radiation_year.extend(diffuse_horizontal_radiation_Oct * 31)
        self.diffuse_horizontal_radiation_year.extend(diffuse_horizontal_radiation_Nov * 30)
        self.diffuse_horizontal_radiation_year.extend(diffuse_horizontal_radiation_Dec * 31)       
        
        # Test data for 8 hour timestep
        self.direct_beam_radiation = [420, 750, 425, 500, 0, 40, 0, 388]
        
        # Test data for all year
        direct_beam_radiation_Jan = [0,0,0,0,0,0,0,0,54,113,148,149,
                                    98,37,10,0,0,0,0,0,0,0,0,0]
        direct_beam_radiation_Feb = [x - 1 for x in direct_beam_radiation_Jan]
        direct_beam_radiation_Mar = [x - 2 for x in direct_beam_radiation_Jan]
        direct_beam_radiation_Apr = [x - 3 for x in direct_beam_radiation_Jan]
        direct_beam_radiation_May = [x - 4 for x in direct_beam_radiation_Jan]
        direct_beam_radiation_Jun = [x + 1 for x in direct_beam_radiation_Jan]
        direct_beam_radiation_Jul = [x + 2 for x in direct_beam_radiation_Jan]
        direct_beam_radiation_Aug = [x + 3 for x in direct_beam_radiation_Jan]
        direct_beam_radiation_Sep = [x + 4 for x in direct_beam_radiation_Jan]
        direct_beam_radiation_Oct = [x - 5 for x in direct_beam_radiation_Jan]
        direct_beam_radiation_Nov = [x + 5 for x in direct_beam_radiation_Jan]
        direct_beam_radiation_Dec = [x - 0 for x in direct_beam_radiation_Jan]
        
        self.direct_beam_radiation_year = []
        self.direct_beam_radiation_year.extend(direct_beam_radiation_Jan * 31)
        self.direct_beam_radiation_year.extend(direct_beam_radiation_Feb * 28)
        self.direct_beam_radiation_year.extend(direct_beam_radiation_Mar * 31)
        self.direct_beam_radiation_year.extend(direct_beam_radiation_Apr * 30)
        self.direct_beam_radiation_year.extend(direct_beam_radiation_May * 31)
        self.direct_beam_radiation_year.extend(direct_beam_radiation_Jun * 30)
        self.direct_beam_radiation_year.extend(direct_beam_radiation_Jul * 31)
        self.direct_beam_radiation_year.extend(direct_beam_radiation_Aug * 31)
        self.direct_beam_radiation_year.extend(direct_beam_radiation_Sep * 30)
        self.direct_beam_radiation_year.extend(direct_beam_radiation_Oct * 31)
        self.direct_beam_radiation_year.extend(direct_beam_radiation_Nov * 30)
        self.direct_beam_radiation_year.extend(direct_beam_radiation_Dec * 31)        

        self.solar_reflectivity_of_ground = [0.2] * 8760

        self.latitude = 51.42
        self.longitude = -0.75
        self.timezone = 0
        self.start_day = 0
        self.end_day = 0
        self.time_series_step = 1
        self.january_first = 1
        self.daylight_savings = "not applicable"
        self.leap_day_included = False
        self.direct_beam_conversion_needed = False
        self.shading_segments = [
            {"number": 1, "start": 180, "end": 135},
            {"number": 2, "start": 135, "end": 90},
            {"number": 3, "start": 90, "end": 45},
            {"number": 4, "start": 45, "end": 0,
            "shading": [
                    {"type": "obstacle", "height": 10.5, "distance": 12}
                ]
            },
            {"number": 5, "start": 0, "end": -45},
            {"number": 6, "start": -45, "end": -90},
            {"number": 7, "start": -90, "end": -135},
            {"number": 8, "start": -135, "end": -180}
        ]

        self.extcond = ExternalConditions(self.simtime,
                                          self.airtemp,
                                          self.windspeed,
                                          self.wind_direction,
                                          self.diffuse_horizontal_radiation,
                                          self.direct_beam_radiation,
                                          self.solar_reflectivity_of_ground,
                                          self.latitude,
                                          self.longitude,
                                          self.timezone,
                                          self.start_day,
                                          self.end_day,
                                          self.time_series_step,
                                          self.january_first,
                                          self.daylight_savings,
                                          self.leap_day_included,
                                          self.direct_beam_conversion_needed,
                                          self.shading_segments
                                        )

    def test_air_temp(self):
        """ Test that ExternalConditions object returns correct air temperatures """
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(
                    self.extcond.air_temp(),
                    self.airtemp[t_idx],
                    "incorrect air temp returned",
                    )
    
    def test_air_temp_annual(self):
        """ Test that ExternalConditions object returns correct annual air temperature """
        self.assertAlmostEqual(
            self.extcond.air_temp_annual(),
            10.1801369863014,
            msg="incorrect annual air temp returned"
            )
    
    def test_air_temp_monthly(self):
        """ Test that ExternalConditions object returns correct monthly air temperature """
        results = []
        for t_idx, _, _ in self.simtime:
            month_idx = self.simtime.current_month()
            with self.subTest(i=t_idx):
                self.assertEqual(
                    self.extcond.air_temp_monthly(),
                    [6.75, 7.75, 8.75, 9.75, 10.75, 11.75,
                     12.75, 12.75, 11.75, 10.75, 9.75, 8.75,
                    ][month_idx],
                    "incorrect monthly air temp returned",
                    )
    
    def test_wind_speed(self):
        """ Test that ExternalConditions object returns correct wind speeds"""
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(
                    self.extcond.wind_speed(),
                    self.windspeed[t_idx],
                    "incorrect wind speed returned",
                    )
    
    def test_wind_speed_annual(self):
        """ Test that ExternalConditions object returns correct annual wind speed """
        self.assertAlmostEqual(
            self.extcond.wind_speed_annual(),
            4.23,
            2,
            msg="incorrect annual wind speed returned"
            )
    
    def test_wind_direction(self):
        """ Test that ExternalConditions object returns correct wind directions"""
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(
                    self.extcond.wind_direction(),
                    self.wind_direction[t_idx],
                    "incorrect wind speed returned",
                    )
    
    def test_diffuse_horizontal_radiation(self):
        """ Test that ExternalConditions object returns correct diffuse_horizontal_radiation """
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(
                    self.extcond.diffuse_horizontal_radiation(),
                    self.diffuse_horizontal_radiation[t_idx],
                    "incorrect diffuse_horizontal_radiation returned",
                    )
    
    def test_direct_beam_radiation(self):
        """ Test that ExternalConditions object returns correct direct_beam_radiation """
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(
                    self.extcond.direct_beam_radiation(),
                    self.direct_beam_radiation[t_idx],
                    "incorrect direct_beam_radiation returned",
                    )
    
    def test_solar_reflectivity_of_ground(self):
        """ Test that ExternalConditions object returns correct solar_reflectivity_of_ground """
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(
                    self.extcond.solar_reflectivity_of_ground(),
                    self.solar_reflectivity_of_ground[t_idx],
                    "incorrect solar_reflectivity_of_ground returned",
                    )
    
    def test_window_shading(self):
        """ Test that using a reveal produces the same results as an equivalent overhang and side fins """
        reveal_depth = 0.1
        reveal_distance = 0.2
        base_height = 0
        height = 2
        width = 2
        tilt = 90
        orientation = 180
    
        # Create shading objects with reveal
        shading_with_reveal = [{"type": "reveal", "depth": reveal_depth, "distance": reveal_distance}]
    
        # Create shading objects with overhang and fins
        shading_with_overhang_fin = [
            {"type": "overhang", "depth": reveal_depth, "distance": reveal_distance},
            {"type": "sidefinright", "depth": reveal_depth, "distance": reveal_distance},
            {"type": "sidefinleft", "depth": reveal_depth, "distance": reveal_distance},
        ]
    
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                # Calculate shading factors with reveal
                shading_factor_reveal = self.extcond.shading_reduction_factor_direct_diffuse(
                    base_height,
                    height,
                    width,
                    tilt,
                    orientation,
                    shading_with_reveal,
                    )
    
                # Calculate shading factors with overhang and fins
                shading_factor_overhang_fin = self.extcond.shading_reduction_factor_direct_diffuse(
                    base_height,
                    height,
                    width,
                    tilt,
                    orientation,
                    shading_with_overhang_fin,
                    )
    
                # Assert that shading factors are equal
                self.assertAlmostEqual(shading_factor_reveal, shading_factor_overhang_fin, places=5)
    
    def test_init_direct_beam_radiation(self):
        # Check with direct_beam_conversion_needed =False
        self.assertEqual(
                    self.extcond._ExternalConditions__init_direct_beam_radiation(
                        raw_value = 100,
                        solar_altitude = 5.0),
                    100.0
                    )
    
        # Check with direct_beam_conversion_needed = True
        self.direct_beam_conversion_needed = True
    
        self.extcond_direct_beam = ExternalConditions(self.simtime,
                                          self.airtemp,
                                          self.windspeed,
                                          self.wind_direction,
                                          self.diffuse_horizontal_radiation,
                                          self.direct_beam_radiation,
                                          self.solar_reflectivity_of_ground,
                                          self.latitude,
                                          self.longitude,
                                          self.timezone,
                                          self.start_day,
                                          self.end_day,
                                          self.time_series_step,
                                          self.january_first,
                                          self.daylight_savings,
                                          self.leap_day_included,
                                          self.direct_beam_conversion_needed,
                                          self.shading_segments
                                        )
    
        self.assertEqual(
                    self.extcond_direct_beam._ExternalConditions__init_direct_beam_radiation(
                        raw_value = 100,
                        solar_altitude = 5.0),
                    1147.3713245669855
                    )
    
        # Check with solar_altitude = 0 
        self.assertEqual(
                    self.extcond_direct_beam._ExternalConditions__init_direct_beam_radiation(
                        raw_value = 10,
                        solar_altitude = 0.0),
                    10
                    )
    def test_init_earth_orbit_deviation(self):
        #Check for non - leap year
        self.assertEqual(
                    self.extcond._ExternalConditions__init_earth_orbit_deviation(
                                current_day = 365),
                    360.986301369863 
                    )
    
        #Check for leap year
        self.assertEqual(
                    self.extcond._ExternalConditions__init_earth_orbit_deviation(
                                current_day = 366),
                    361.972602739726 
                    )
    
    def test_init_solar_declination(self):
    
        self.assertEqual(
                    self.extcond._ExternalConditions__init_solar_declination(
                                earth_orbit_deviation = 100),
                    8.239299094353976 
                    )
    
    def test_init_equation_of_time(self):
    
        self.assertEqual(
                    self.extcond._ExternalConditions__init_equation_of_time(
                                current_day = 1),
                    3.48 
                    )
        self.assertEqual(
                    self.extcond._ExternalConditions__init_equation_of_time(
                                current_day = 22),
                    12.001736328751521 
                    )
        self.assertEqual(
                    self.extcond._ExternalConditions__init_equation_of_time(
                                current_day = 137),
                    -3.5547083185334247  
                    )
        self.assertEqual(
                    self.extcond._ExternalConditions__init_equation_of_time(
                                current_day = 242),
                    0.12076422612546622 
                    )
        self.assertEqual(
                    self.extcond._ExternalConditions__init_equation_of_time(
                                current_day = 365),
                    3.15 
                    )
        with self.assertRaises(SystemExit):
            self.extcond._ExternalConditions__init_equation_of_time(current_day = 366)
    
    def test_init_time_shift(self):
    
        self.assertEqual(self.extcond._ExternalConditions__init_time_shift(),0.05)
    
        #Check for whether station in US
        self.longitude = -73
        self.timezone = -5
        self.extcond_us = ExternalConditions(self.simtime,
                                          self.airtemp,
                                          self.windspeed,
                                          self.wind_direction,
                                          self.diffuse_horizontal_radiation,
                                          self.direct_beam_radiation,
                                          self.solar_reflectivity_of_ground,
                                          self.latitude,
                                          self.longitude,
                                          self.timezone,
                                          self.start_day,
                                          self.end_day,
                                          self.time_series_step,
                                          self.january_first,
                                          self.daylight_savings,
                                          self.leap_day_included,
                                          self.direct_beam_conversion_needed,
                                          self.shading_segments
                                        )
        self.assertAlmostEqual(self.extcond_us._ExternalConditions__init_time_shift(),
                          -0.13333333333333375)
    
    def test_init_solar_time(self):
    
        #Mid day without timeshift
        self.assertEqual(
                    self.extcond._ExternalConditions__init_solar_time(
                                hour_of_day = 12,
                                equation_of_time = 5,
                                time_shift = 0),
                    12.916666666666666 
                    )
            #Mid day with timeshift
        self.assertEqual(
                    self.extcond._ExternalConditions__init_solar_time(
                                hour_of_day = 12,
                                equation_of_time = 5,
                                time_shift = 1),
                    11.916666666666666  
                    )
    
        #End of day with -ve equation and +ve timeshift
        self.assertEqual(
                    self.extcond._ExternalConditions__init_solar_time(
                                hour_of_day = 23,
                                equation_of_time = -2.5,
                                time_shift = 1),
                    23.041666666666668 
                    )
    
    def test_init_solar_hour_angle(self):
    
        self.assertEqual(
                    self.extcond._ExternalConditions__init_solar_hour_angle(
                                solar_time = 23),
                    -157.5 
                    )
        self.assertEqual(
                    self.extcond._ExternalConditions__init_solar_hour_angle(
                                solar_time = 1),
                    172.5 
                    )
    
    def test_init_solar_altitude(self):
    
        self.assertEqual(
                    self.extcond._ExternalConditions__init_solar_altitude(
                                solar_declination = 10, 
                                solar_hour_angle = 50),
                    32.03953794285834
                    )
    
        self.assertEqual(
                    self.extcond._ExternalConditions__init_solar_altitude(
                                solar_declination = -23, 
                                solar_hour_angle = 60),
                    0.0
                    )
    
    def test_init_solar_azimuth_angle(self):
    
        self.assertEqual(
                    self.extcond._ExternalConditions__init_solar_azimuth_angle(
                                solar_declination = 23, 
                                solar_hour_angle = 0,
                                solar_altitude = 45),
                    9.134285141104091e-15 
                    )
    
        #Check for East
        self.assertEqual(
                    self.extcond._ExternalConditions__init_solar_azimuth_angle(
                                solar_declination = 23, 
                                solar_hour_angle = -15,
                                solar_altitude = 45),
                    -19.49201220785029
                    )
    
        #Check for West
        self.assertEqual(
                    self.extcond._ExternalConditions__init_solar_azimuth_angle(
                                solar_declination = 23, 
                                solar_hour_angle = 15,
                                solar_altitude = 45),
                    19.49201220785031 
                    )
    
        # Negative declination        
        self.assertEqual(
                    self.extcond._ExternalConditions__init_solar_azimuth_angle(
                                solar_declination = -23, 
                                solar_hour_angle = 15,
                                solar_altitude = 45),
                    19.49201220785031
                    )
    
    def test_init_air_mass(self):
    
        self.assertEqual(self.extcond._ExternalConditions__init_air_mass(
                                solar_altitude = 5),
                    10.323080326274896
                    )
        self.assertEqual(self.extcond._ExternalConditions__init_air_mass(
                                solar_altitude = 15),
                    3.8637033051562737 
                    )
    
    def test_solar_angle_of_incidence(self):
    
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(self.extcond.solar_angle_of_incidence(
                                tilt = 10,
                                orientation = 10),
                    [160.2592606906075,153.16233008692583,143.15382996447167,132.17371731338977,
                     120.9619142748161,109.88931519285825,99.23386036753473,89.28367858027447][t_idx]
                )
    
        self.simtime.reset()
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(self.extcond.solar_angle_of_incidence(
                                tilt = 0,
                                orientation = 10),
                   [151.27142677002416,147.34841465405347,140.4007887223285,131.86982980110773,
                    122.66644197386645,113.33737723472953,104.2656764234079,95.78366411883604][t_idx]
                )
    
        self.simtime.reset()
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(self.extcond.solar_angle_of_incidence(
                                tilt = 90,
                                orientation = -180),
                    [61.902448142958775,64.71160248461473,70.26848137901032,77.97182417401872,
                     87.23041038238837,97.56768427889175,108.62605637658785,120.13031074122472][t_idx]
                )
    
    def test_sun_surface_azimuth(self):        
    
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):    
                    self.assertEqual(self.extcond.sun_surface_azimuth(
                                orientation = 180),
                        [-5.989999999999981,-20.98999999999998,-35.98999999999998,-50.98999999999998,
                         -65.99000000000001,-80.99000000000001,-95.99000000000001,-110.99000000000001][t_idx]
                    )
        self.simtime.reset()
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx): 
                self.assertEqual(self.extcond.sun_surface_azimuth(
                                orientation = 0),
                    [174.01000000000002,159.01000000000002,144.01000000000002,129.01000000000002,
                     114.00999999999999,99.00999999999999,84.00999999999999,69.00999999999999][t_idx]
                    )
        self.simtime.reset()
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx): 
                self.assertEqual(self.extcond.sun_surface_azimuth(
                                orientation = -180),
                    [-5.990000000000009,-20.99000000000001,-35.99000000000001,-50.99000000000001,
                     -65.99000000000001,-80.99000000000001,-95.99000000000001,-110.99000000000001][t_idx]
                    )
    
    
    def test_sun_surface_tilt(self):        
    
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):    
                    self.assertEqual(self.extcond.sun_surface_tilt(
                                tilt = 0),
                        [-90,-90,-90,-90,-90,-90,-90,-90][t_idx]
                    )
        self.simtime.reset()
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx): 
                self.assertEqual(self.extcond.sun_surface_tilt(
                                tilt = 90),
                    [0,0,0,0,0,0,0,0][t_idx]
                    )
        self.simtime.reset()
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx): 
                self.assertEqual(self.extcond.sun_surface_tilt(
                                tilt = 180),
                    [90,90,90,90,90,90,90,90][t_idx]
                     )
    
    
    def test_direct_irradiance(self):
    
        self.assertEqual(self.extcond.direct_irradiance(
                                tilt = 0,
                                orientation = 180),
                    0.0
                    )
        self.assertEqual(self.extcond.direct_irradiance(
                                tilt = 65,
                                orientation = 180),
                    23.625355048511725
                    )
        self.assertEqual(self.extcond.direct_irradiance(
                                tilt = 65,
                                orientation = -180),
                    23.625355048511725
                    )
        self.assertEqual(self.extcond.direct_irradiance(
                                tilt = 65,
                                orientation = 0),
                    0.0
                    )
    def test_init_extra_terrestrial_radiation(self):
    
    
        self.assertEqual(self.extcond._ExternalConditions__init_extra_terrestrial_radiation(
                                earth_orbit_deviation = 0),
                    1412.1109999999999
                    )
    
        self.assertEqual(self.extcond._ExternalConditions__init_extra_terrestrial_radiation(
                                earth_orbit_deviation = 90),
                    1367.0
                    )
    
        self.assertEqual(self.extcond._ExternalConditions__init_extra_terrestrial_radiation(
                                earth_orbit_deviation = 180),
                    1321.889
                    )
    
    def test_brightness_coefficient(self):
    
        self.assertEqual(self.extcond.brightness_coefficient(E = 1, Fij = 'f11'),-0.008)
        self.assertEqual(self.extcond.brightness_coefficient(E = 1.23, Fij = 'f12'),0.487)
        self.assertEqual(self.extcond.brightness_coefficient(E = 1.6, Fij = 'f13'), -0.295)
        self.assertEqual(self.extcond.brightness_coefficient(E = 2, Fij = 'f21'),0.226)
        self.assertEqual(self.extcond.brightness_coefficient(E = 2.9, Fij = 'f12'), -1.237)
        self.assertEqual(self.extcond.brightness_coefficient(E = 4.5, Fij = 'f22'), -1.127)
        self.assertEqual(self.extcond.brightness_coefficient(E = 7, Fij = 'f23'), 0.251)
    
    def test_init_F1(self):
    
        self.assertEqual(self.extcond._ExternalConditions__init_F1(E = 1.23,
                                                                   delta = 1,
                                                                   solar_zenith_angle = 30),
                        0.7012846705927759)
        self.assertEqual(self.extcond._ExternalConditions__init_F1(E = 3,
                                                                   delta = 1,
                                                                   solar_zenith_angle = 30),
                        0.0)
    
    def test_init_F2(self):
    
        self.assertEqual(self.extcond._ExternalConditions__init_F2(E = 1.23,
                                                                   delta = 1,
                                                                   solar_zenith_angle = 180),
                        -0.09068140899333463)
        self.assertEqual(self.extcond._ExternalConditions__init_F2(E = 3,
                                                                   delta = 0,
                                                                   solar_zenith_angle = 30),
                        0.3173215314335047)
    
    def test_init_dimensionless_clearness_parameter(self):
    
        self.assertEqual(self.extcond._ExternalConditions__init_dimensionless_clearness_parameter(Gsol_d = 0,
                                                                                       Gsol_b = 5,
                                                                                       asol = 15),
                        999) 
    
        self.assertEqual(self.extcond._ExternalConditions__init_dimensionless_clearness_parameter(Gsol_d = 1,
                                                                                       Gsol_b = 5,
                                                                                       asol = 15),
                        5.910652372233723) 
    
    def test_init_dimensionless_sky_brightness_parameter(self):
    
        self.assertEqual(self.extcond._ExternalConditions__init_dimensionless_sky_brightness_parameter(air_mass = 36.0,
                                                                                                  diffuse_horizontal_radiation = 50,
                                                                                                  extra_terrestrial_radiation = 1412),
                        1.274787535410765) 
    
    def test_a_over_b(self):
    
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(self.extcond.a_over_b(tilt = 0, orientation = 0),
                                  [0.0,0,0,0,0,0,0,0][t_idx])
    
        self.simtime.reset()
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(self.extcond.a_over_b(
                                tilt = 90,
                                orientation = 180),
                   [5.403822792256404,4.901280891359318,3.873676056102987, 
                    2.3910378578128504,0.5544056395269038,0.0,0.0,0.0][t_idx]
                )
    
        self.simtime.reset()
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(self.extcond.a_over_b(
                                tilt = 180,
                                orientation = -180),
                   [10.061374511978173,9.660487712628177,8.84074867660528,7.658021264531635 ,
                    6.1929063949906,4.5452492251246,2.8273348681777803,1.156236348588363 ][t_idx]
                )
    
    def test_diffuse_irradiance(self):
    
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(self.extcond.diffuse_irradiance(tilt = 0, orientation = 0),
                                  [(333.0, 333.0, 0.0, -0.0),
                                   (610.0, 610.0, 0.0, -0.0),
                                   (-1069.7527603804758, -1069.7527603804758, 0.0, -0.0),
                                   (420.0, 420.0, 0.0, -0.0),
                                   (0.0, 0.0, 0.0, 0.0),
                                   (9.176000442058411, 9.176000442058411,0.0,0.0), 
                                   (-23.658389683715388, -23.658389683715388, 0.0, 0.0),
                                   (275.0, 275.0, 0.0, -0.0)][t_idx])
    
        self.simtime.reset()
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(self.extcond.diffuse_irradiance(
                                tilt = 90,
                                orientation = 180),
                                [(-1082.3024679421133, 166.5, 0.0, -1248.8024679421133),
                                 (-4000.964762906041, 305.0, 0.0, -4305.964762906041),
                                 (4588.678068828068, -534.8763801902379, 6359.618357926834, -1236.063908908528),
                                 (-1801.5412334131418, 210.0, 0.0, -2011.5412334131418),
                                 (0.0, 0.0, 0.0, 0.0),
                                 (6.371855586798924, 4.588000221029206, 0.0, 1.783855365769719),
                                 (-5.260583831699642, -11.829194841857694, 0.0, 6.568611010158052),
                                 (-703.2685026382418, 137.5, 0.0, -840.7685026382418)][t_idx]
                                )
    
        self.simtime.reset()
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(self.extcond.diffuse_irradiance(
                                tilt = 180,
                                orientation = -180),
                    [(-1.5293419451326241e-13, 0.0, 0.0, -1.5293419451326241e-13),
                     (-5.273285964134175e-13, 0.0, 0.0, -5.273285964134175e-13),
                     (14514.323543646757, -0.0, 14514.323543646757, -1.5137417095863943e-13),
                     (-2.463427532852323e-13, 0.0, 0.0, -2.463427532852323e-13),
                     (0.0, 0.0, 0.0, 0.0),
                     (3.7452833522370215, 0.0, 3.7452833522370215, 2.1845927638317174e-16),
                     (321.35032821370623, -0.0, 321.35032821370623, 8.04422844843412e-16),
                     (-1.0296444555798358e-13, 0.0, 0.0, -1.0296444555798358e-13)][t_idx]
                    )
    
    def test_ground_reflection_irradiance(self):
    
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(self.extcond.ground_reflection_irradiance(tilt = 0),
                                  [0.0,0,0,0,0,0,0,0][t_idx])
    
        self.simtime.reset()
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(self.extcond.ground_reflection_irradiance(
                                tilt = 90),
                    [33.3,60.99999999999999,57.199999999999996,41.99999999999999,0.0,
                     0.9999999999999999,8.999999999999998,27.499999999999996][t_idx]
                )
    
        self.simtime.reset()
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(self.extcond.ground_reflection_irradiance(
                                tilt = 180),
                    [66.60000000000001,122.0,114.4,84.0,0.0,2.0,18.0,55.0][t_idx]
                )
    
    def test_circumsolar_irradiance(self):
    
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(self.extcond.circumsolar_irradiance(
                                tilt = 0, 
                                orientation = 0),
                                    [0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0][t_idx]
                                    )
    
        self.simtime.reset()
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(self.extcond.circumsolar_irradiance(
                                tilt = 90,
                                orientation = 180),
                                [0.0,0.0,6359.618357926834,0.0,0.0,0.0,0.0,0.0][t_idx]
                                )
    
        self.simtime.reset()
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(self.extcond.circumsolar_irradiance(
                                tilt = 180,
                                orientation = -180),
                                [0.0,0.0,14514.323543646757,0.0,0.0,
                                 3.7452833522370215,321.35032821370623,0.0][t_idx]
                                )
    
    def test_calculated_direct_irradiance(self):
    
        self.assertEqual(self.extcond.calculated_direct_irradiance(
                                tilt = 0, 
                                orientation = 0),
                    0.0
                    )
    
        self.assertEqual(self.extcond.calculated_direct_irradiance(
                                tilt = 90,
                                orientation = 180),
                    197.80915943704898
                    )
    
        self.assertEqual(self.extcond.calculated_direct_irradiance(
                                tilt = 180,
                                orientation = -180),
                    368.30075883460194
                    )
    
    def test_calculated_diffuse_irradiance(self):
    
        self.assertEqual(self.extcond.calculated_diffuse_irradiance(
                                tilt = 0, 
                                orientation = 0),
                    333.0
                    )
    
        self.assertEqual(self.extcond.calculated_diffuse_irradiance(
                                tilt = 90,
                                orientation = 180),
                    -1049.0024679421133
                    )
    
        self.assertEqual(self.extcond.calculated_diffuse_irradiance(
                                tilt = 180,
                                orientation = -180),
                     66.59999999999985
                    )
    def test_calculated_total_solar_irradiance(self):
    
        self.assertEqual(self.extcond.calculated_total_solar_irradiance(
                                tilt = 0, 
                                orientation = 0),
                    333.0
                    )
    
        self.assertEqual(self.extcond.calculated_total_solar_irradiance(
                                tilt = 90,
                                orientation = 180),
                    -851.1933085050644
                    )
    
        self.assertEqual(self.extcond.calculated_total_solar_irradiance(
                                tilt = 180,
                                orientation = -180),
                     434.9007588346018
                    )
    
    def test_calculated_direct_diffuse_total_irradiance(self):
    
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(self.extcond.calculated_direct_diffuse_total_irradiance(
                                tilt = 0, 
                                orientation = 0,
                                diffuse_breakdown= True),
                    [(0.0, 333.0, 333.0, {'sky': 333.0, 'circumsolar': 0.0, 'horiz': -0.0, 'ground_refl': 0.0}),
                    (0.0, 610.0, 610.0, {'sky': 610.0, 'circumsolar': 0.0, 'horiz': -0.0, 'ground_refl': 0.0}),
                    (0.0, -1069.7527603804758, -1069.7527603804758, {'sky': -1069.7527603804758, 'circumsolar': 0.0, 'horiz': -0.0, 'ground_refl': 0.0}),
                    (0.0, 420.0, 420.0, {'sky': 420.0, 'circumsolar': 0.0, 'horiz': -0.0, 'ground_refl': 0.0}),
                    (0.0, 0.0, 0.0, {'sky': 0.0, 'circumsolar': 0.0, 'horiz': 0.0, 'ground_refl': 0.0}),
                    (0.0, 9.176000442058411, 9.176000442058411, {'sky': 9.176000442058411, 'circumsolar': 0.0, 'horiz': 0.0, 'ground_refl': 0.0}),
                    (0.0, -23.658389683715388, -23.658389683715388, {'sky': -23.658389683715388, 'circumsolar': 0.0, 'horiz': 0.0, 'ground_refl': 0.0}),
                    (0.0, 275.0, 275.0, {'sky': 275.0, 'circumsolar': 0.0, 'horiz': -0.0, 'ground_refl': 0.0})][t_idx]
                    )
        self.simtime.reset()
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(self.extcond.calculated_direct_diffuse_total_irradiance(
                                tilt = 90,
                                orientation = 180,
                                diffuse_breakdown= True),
                    [(197.80915943704898, -1049.0024679421133, -851.1933085050644,
                            {'sky': 166.5, 'circumsolar': 0.0, 'horiz': -1248.8024679421133, 'ground_refl': 33.3}),
                     (320.38108237599397, -3939.964762906041, -3619.583680530047,
                            {'sky': 305.0, 'circumsolar': 0.0, 'horiz': -4305.964762906041, 'ground_refl': 60.99999999999999}),
                      (6503.10393130606, -1713.7402890987657, 4789.363642207294,
                            {'sky': -534.8763801902379, 'circumsolar': 6359.618357926834, 'horiz': -1236.063908908528, 'ground_refl': 57.199999999999996}),
                      (104.1963402177242, -1759.5412334131418, -1655.3448931954176, 
                            {'sky': 210.0, 'circumsolar': 0.0, 'horiz': -2011.5412334131418, 'ground_refl': 41.99999999999999}),
                      (0.0, 0.0, 0.0, {'sky': 0.0, 'circumsolar': 0.0, 'horiz': 0.0, 'ground_refl': 0.0}),
                      (0.0, 7.371855586798924, 7.371855586798924, 
                            {'sky': 4.588000221029206, 'circumsolar': 0.0, 'horiz': 1.783855365769719, 'ground_refl': 0.9999999999999999}),
                      (0.0, 3.739416168300356, 3.739416168300356,
                             {'sky': -11.829194841857694, 'circumsolar': 0.0, 'horiz': 6.568611010158052, 'ground_refl': 8.999999999999998}),
                      (0.0, -675.7685026382418, -675.7685026382418,
                             {'sky': 137.5, 'circumsolar': 0.0, 'horiz': -840.7685026382418, 'ground_refl': 27.499999999999996})][t_idx]
                    )
        self.simtime.reset()
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(self.extcond.calculated_direct_diffuse_total_irradiance(
                                tilt = 180,
                                orientation = -180,
                                diffuse_breakdown= True),
                     [(368.30075883460194, 66.59999999999985, 434.9007588346018,
                             {'sky': 0.0, 'circumsolar': 0.0, 'horiz': -1.5293419451326241e-13, 'ground_refl': 66.60000000000001}),
                      (631.4752364240503, 121.99999999999947, 753.4752364240497, 
                            {'sky': 0.0, 'circumsolar': 0.0, 'horiz': -5.273285964134175e-13, 'ground_refl': 122.0}),
                      (14841.795401022593, 114.4, 14956.195401022593, 
                            {'sky': -0.0, 'circumsolar': 14514.323543646757, 'horiz': -1.5137417095863943e-13, 'ground_refl': 114.4}),
                      (333.7202656438074, 83.99999999999976, 417.7202656438072, 
                            {'sky': 0.0, 'circumsolar': 0.0, 'horiz': -2.463427532852323e-13, 'ground_refl': 84.0}),
                      (0.0, 0.0, 0.0, {'sky': 0.0, 'circumsolar': 0.0, 'horiz': 0.0, 'ground_refl': 0.0}),
                      (19.591066239795108, 2.0, 21.591066239795108, 
                            {'sky': 0.0, 'circumsolar': 3.7452833522370215, 'horiz': 2.1845927638317174e-16, 'ground_refl': 2.0}),
                      (321.35032821370623, 18.0, 339.35032821370623, 
                            {'sky': -0.0, 'circumsolar': 321.35032821370623, 'horiz': 8.04422844843412e-16, 'ground_refl': 18.0}),
                      (39.09978344818688, 54.9999999999999, 94.09978344818677, 
                            {'sky': 0.0, 'circumsolar': 0.0, 'horiz': -1.0296444555798358e-13, 'ground_refl': 55.0})][t_idx]
                    )
        self.simtime.reset()
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(self.extcond.calculated_direct_diffuse_total_irradiance(
                                tilt = 0, 
                                orientation = 0,
                                diffuse_breakdown= False),
                    [(0.0, 333.0, 333.0),(0.0, 610.0, 610.0),(0.0, -1069.7527603804758, -1069.7527603804758),
                     (0.0, 420.0, 420.0),(0.0, 0.0, 0.0),(0.0, 9.176000442058411, 9.176000442058411),
                     (0.0, -23.658389683715388, -23.658389683715388),(0.0, 275.0, 275.0)][t_idx]
                    )
        self.simtime.reset()
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(self.extcond.calculated_direct_diffuse_total_irradiance(
                                tilt = 90,
                                orientation = 180,
                                diffuse_breakdown= False),
                    [(197.80915943704898, -1049.0024679421133, -851.1933085050644),
                     (320.38108237599397, -3939.964762906041, -3619.583680530047),
                     (6503.10393130606, -1713.7402890987657, 4789.363642207294),
                     (104.1963402177242, -1759.5412334131418, -1655.3448931954176),
                     (0.0, 0.0, 0.0),
                     (0.0, 7.371855586798924, 7.371855586798924),
                     (0.0, 3.739416168300356, 3.739416168300356),
                     (0.0, -675.7685026382418, -675.7685026382418)][t_idx]
                    )
        self.simtime.reset()
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(self.extcond.calculated_direct_diffuse_total_irradiance(
                                tilt = 180,
                                orientation = -180,
                                diffuse_breakdown= False),
                     [(368.30075883460194, 66.59999999999985, 434.9007588346018),
                      (631.4752364240503, 121.99999999999947, 753.4752364240497),
                      (14841.795401022593, 114.4, 14956.195401022593),
                      (333.7202656438074, 83.99999999999976, 417.7202656438072),
                      (0.0, 0.0, 0.0),
                      (19.591066239795108, 2.0, 21.591066239795108),
                      (321.35032821370623, 18.0, 339.35032821370623),
                      (39.09978344818688, 54.9999999999999, 94.09978344818677)][t_idx]
                    )
    
    def test_outside_solar_beam(self):
    
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(self.extcond.outside_solar_beam(
                                tilt = 0, 
                                orientation = 0),
                            [1,1,1,1,1,0,0,0][t_idx]
                            )
    
        self.simtime.reset()
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(self.extcond.outside_solar_beam(
                                tilt = 90,
                                orientation = 180),
                            [0,0,0,0,0,1,1,1][t_idx]
                            )
    
        self.simtime.reset()
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(self.extcond.outside_solar_beam(
                                tilt = 180,
                                orientation = -180),
                                [1,1,1,1,1,1,1,1][t_idx]
                    )
    
    def test_get_segment(self):
    
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(self.extcond.get_segment(),
                      [{'number': 1, 'start': 180, 'end': 135},
                       {'number': 1, 'start': 180, 'end': 135},
                       {'number': 1, 'start': 180, 'end': 135},
                       {'number': 2, 'start': 135, 'end': 90},
                       {'number': 2, 'start': 135, 'end': 90},
                       {'number': 3, 'start': 90, 'end': 45},
                       {'number': 3, 'start': 90, 'end': 45},
                       {'number': 3, 'start': 90, 'end': 45}][t_idx]
                      )
        # For the gap in second shading segment 
        self.shading_segments_gap= [
            {"number": 1, "start": 180, "end": 135},
            {"number": 2, "start": 50, "end": 90},
            {"number": 3, "start": 90, "end": 45},
        ]
    
        self.extcond_shading_gap = ExternalConditions(self.simtime,
                                          self.airtemp,
                                          self.windspeed,
                                          self.wind_direction,
                                          self.diffuse_horizontal_radiation,
                                          self.direct_beam_radiation,
                                          self.solar_reflectivity_of_ground,
                                          self.latitude,
                                          self.longitude,
                                          self.timezone,
                                          self.start_day,
                                          self.end_day,
                                          self.time_series_step,
                                          self.january_first,
                                          self.daylight_savings,
                                          self.leap_day_included,
                                          self.direct_beam_conversion_needed,
                                          self.shading_segments_gap
                                        )
    
        with self.assertRaises(SystemExit):
            self.extcond_shading_gap.get_segment()
    
        # For the value of end > start  in second shading segment 
        self.shading_segments_value= [
            {"number": 1, "start": 180, "end": 135},
            {"number": 2, "start": 135, "end": 140},
            {"number": 3, "start": 90, "end": 45},
        ]
    
        self.extcond_shading_value = ExternalConditions(self.simtime,
                                          self.airtemp,
                                          self.windspeed,
                                          self.wind_direction,
                                          self.diffuse_horizontal_radiation,
                                          self.direct_beam_radiation,
                                          self.solar_reflectivity_of_ground,
                                          self.latitude,
                                          self.longitude,
                                          self.timezone,
                                          self.start_day,
                                          self.end_day,
                                          self.time_series_step,
                                          self.january_first,
                                          self.daylight_savings,
                                          self.leap_day_included,
                                          self.direct_beam_conversion_needed,
                                          self.shading_segments_value
                                        )
    
        with self.assertRaises(SystemExit):
            self.extcond_shading_value.get_segment()
    
    
        # Empty shading segment 
        self.shading_segments_empty= []
    
        self.extcond_shading_empty = ExternalConditions(self.simtime,
                                          self.airtemp,
                                          self.windspeed,
                                          self.wind_direction,
                                          self.diffuse_horizontal_radiation,
                                          self.direct_beam_radiation,
                                          self.solar_reflectivity_of_ground,
                                          self.latitude,
                                          self.longitude,
                                          self.timezone,
                                          self.start_day,
                                          self.end_day,
                                          self.time_series_step,
                                          self.january_first,
                                          self.daylight_savings,
                                          self.leap_day_included,
                                          self.direct_beam_conversion_needed,
                                          self.shading_segments_empty
                                        )
    
        with self.assertRaises(SystemExit):
            self.extcond_shading_empty.get_segment()

    def test_obstacle_shading_height(self):
        
        # Test for peak hours in Jan
        self.simtime = SimulationTime(0, 8, 1)
        self.direct_beam_radiation_peak_Jan = [54,113,148,149,98,37,10,0]  
        self.diffuse_horizontal_radiation_Jan = [136,308,365,300,128,0,0,0]
        self.solar_reflectivity_of_ground_Jan = [0.2] * 8
        
        self.extcond_Jan = ExternalConditions(self.simtime,
                                          self.airtemp,
                                          self.windspeed,
                                          self.wind_direction,
                                          self.diffuse_horizontal_radiation_Jan,
                                          self.direct_beam_radiation_peak_Jan,
                                          self.solar_reflectivity_of_ground_Jan,
                                          self.latitude,
                                          self.longitude,
                                          self.timezone,
                                          self.start_day,
                                          self.end_day,
                                          self.time_series_step,
                                          self.january_first,
                                          self.daylight_savings,
                                          self.leap_day_included,
                                          self.direct_beam_conversion_needed,
                                          self.shading_segments
                                        )
              
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(self.extcond_Jan.obstacle_shading_height(Hkbase = 3,
                                                           Hobst = 5,
                                                           Lkobst = 1),
                [2.0,2.0,2.0,2.0,2.0,2.0,2.0,2.0][t_idx])

        # Test for peak hours in July
        
        self.direct_beam_radiation_peak_Jul = [70,71,39,51,44,26,108,141]  
        self.diffuse_horizontal_radiation_Jul = [232,310,342,393,421,426,466,424,397]
        self.solar_reflectivity_of_ground_Jul = [0.6] * 8
        
        self.extcond_Jul= ExternalConditions(self.simtime,
                                          self.airtemp,
                                          self.windspeed,
                                          self.wind_direction,
                                          self.diffuse_horizontal_radiation_Jul,
                                          self.direct_beam_radiation_peak_Jul,
                                          self.solar_reflectivity_of_ground_Jul,
                                          self.latitude,
                                          self.longitude,
                                          self.timezone,
                                          self.start_day,
                                          self.end_day,
                                          self.time_series_step,
                                          self.january_first,
                                          self.daylight_savings,
                                          self.leap_day_included,
                                          self.direct_beam_conversion_needed,
                                          self.shading_segments
                                        )

        self.simtime.reset()
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(self.extcond_Jul.obstacle_shading_height(Hkbase = 3,
                                                           Hobst = 5,
                                                           Lkobst = 1),
                [2.0,2.0,2.0,2.0,2.0,2.0,2.0,2.0][t_idx])
                
    def test_overhang_shading_height(self):
    
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(self.extcond.overhang_shading_height(Hk = 5, Hkbase = 1, Hovh = 3, Lkovh =2),
                                 [3.0,3.0,3.0,3.0,3.0,3.0,3.0,3.0][t_idx])
    
    
    def test_direct_shading_reduction_factor(self):
    
        # obstacle shading defined in segment and empty window shading 
        base_height = 1
        height =   1.25
        width = 4
        orientation =  90
        window_shading =  []
    
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                    self.assertEqual(self.extcond.direct_shading_reduction_factor(base_height, 
                                                           height, 
                                                           width, 
                                                           orientation, 
                                                           window_shading),
                        [1.0,1.0,1.0,1.0,1.0,1.0,1.0,1.0][t_idx]
                    )
    
        # With window shading
        window_shading_val =  [{'type': 'overhang', 'depth': 0.5, 'distance': 0.5}, 
                          {'type': 'sidefinleft', 'depth': 0.25, 'distance': 0.1}, 
                          {'type': 'sidefinright', 'depth': 0.25, 'distance': 0.1}
                          ]
    
        self.simtime.reset()
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(self.extcond.direct_shading_reduction_factor(base_height, 
                                                           height, 
                                                           width, 
                                                           orientation, 
                                                           window_shading_val),
                [0.3770427284642345,0.8459511394805453,0.9277529703796713,0.9638719003159654,
                 0.9847006906032882,1.0,1.0,1.0][t_idx]
                )
    
        #Test with no orientation and with window shading
        self.simtime.reset()
        orientation =  0
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(self.extcond.direct_shading_reduction_factor(base_height, 
                                                           height, 
                                                           width, 
                                                           orientation, 
                                                           window_shading_val),
                [1.0,1.0,1.0,1.0,1.0,0.8889556103402059,0.8832329083939637,0.9201388647583034][t_idx]
                )
    
        #Test with negative orientation and with window shading
        self.simtime.reset()
        orientation =  -180
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertAlmostEqual(self.extcond.direct_shading_reduction_factor(base_height, 
                                                           height, 
                                                           width, 
                                                           orientation, 
                                                           window_shading_val),
                [1.0,1.0,1.0,1.0,1.0,0.8889556103402059,0.8832329083939637,0.9201388647583034][t_idx]
                )
    
    def test_diffuse_shading_reduction_factor(self):
    
        #With window shading
        diffuse_breakdown = {'sky': 12.0, 'circumsolar': 0.0, 'horiz': -2.0164780331874668, 'ground_refl': 2.4}
        tilt = 90
        height = 1.25
        width = 4 
        window_shading = [{'type': 'overhang', 'depth': 0.5, 'distance': 0.5},
                          {'type': 'sidefinleft', 'depth': 0.25, 'distance': 0.1}, 
                          {'type': 'sidefinright', 'depth': 0.25, 'distance': 0.1}]
    
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                    self.assertEqual(self.extcond.diffuse_shading_reduction_factor(diffuse_breakdown,
                                                                                   tilt,
                                                                                   height,
                                                                                   width,
                                                                                   window_shading),
                        [0.5905238865770632,0.5905238865770632, 0.5905238865770632, 0.5905238865770632,
                         0.5905238865770632,0.5905238865770632,0.5905238865770632,0.5905238865770632][t_idx]
                    )
        #With no window shading
        self.simtime.reset()
        window_shading=[]
    
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(self.extcond.diffuse_shading_reduction_factor(diffuse_breakdown,
                                                                                   tilt,
                                                                                   height,
                                                                                   width,
                                                                                   window_shading),
                        [1.0,1.0,1.0,1.0,1.0,1.0,1.0,1.0][t_idx]
                    )
    def test_shading_reduction_factor_direct_diffuse(self):
    
        # Test without window shading
        base_height = 1
        height =   1.25
        width = 4
        tilt = 0
        orientation =  90
        window_shading =  []
    
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                    self.assertEqual(self.extcond.shading_reduction_factor_direct_diffuse(base_height, 
                                                           height, 
                                                           width, 
                                                           tilt,
                                                           orientation, 
                                                           window_shading),
                        [(1.0, 1.0),(1.0, 1.0),(1.0, 1.0),(1.0, 1.0),
                         (0.0, 0.0),(1.0, 1.0),(1.0, 1.0),(1.0, 1.0)][t_idx]
                    )
        # Test window shading
        window_shading_val =  [{'type': 'overhang', 'depth': 0.5, 'distance': 0.5}, 
                          {'type': 'sidefinleft', 'depth': 0.25, 'distance': 0.1}, 
                          {'type': 'sidefinright', 'depth': 0.25, 'distance': 0.1}
                          ]
    
        self.simtime.reset()
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(self.extcond.shading_reduction_factor_direct_diffuse(base_height, 
                                                           height, 
                                                           width, 
                                                           tilt,
                                                           orientation, 
                                                           window_shading_val),
                [(0.3770427284642345, 0.5905238865770632),(0.8459511394805453, 0.5905238865770632),
                 (0.9277529703796713, 0.5905238865770632),(0.9638719003159654, 0.5905238865770632),
                 (0.0, 0.0),(1.0, 0.5905238865770632),(1.0, 0.5905238865770632),(1.0, 0.5905238865770632)][t_idx]
             )
    
        # Test with different combination of tilt , orientation with and without shading
    
        base_height = 1
        height =   1.25
        width = 4
        tilt = 90
        orientation = 180
        window_shading =  []
        self.simtime.reset()
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                    self.assertEqual(self.extcond.shading_reduction_factor_direct_diffuse(base_height, 
                                                           height, 
                                                           width, 
                                                           tilt,
                                                           orientation, 
                                                           window_shading),
                        [(1.0, 1.0),(1.0, 1.0),(1.0, 1.0),(1.0, 1.0),
                         (0.0, 0.0),(1.0, 1.0),(1.0, 1.0000000000000004),(1.0, 1.0)][t_idx]
                    )
    
        window_shading_val =  [{'type': 'overhang', 'depth': 0.5, 'distance': 0.5}, 
                          {'type': 'sidefinleft', 'depth': 0.25, 'distance': 0.1}, 
                          {'type': 'sidefinright', 'depth': 0.25, 'distance': 0.1}
                          ]
    
        self.simtime.reset()
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(self.extcond.shading_reduction_factor_direct_diffuse(base_height, 
                                                           height, 
                                                           width, 
                                                           tilt,
                                                           orientation, 
                                                           window_shading_val),
                        [(1.0, 0.5905238865770632),(1.0, 0.5905238865770631),(1.0, 0.5905238865770633),
                         (1.0, 0.5905238865770632),(0.0, 0.0),(1.0, 0.5905238865770633),
                         (1.0, 0.5905238865770636),(1.0, 0.5905238865770632)][t_idx]            
                     )
    
        base_height = 1
        height =   1.25
        width = 4
        tilt = 180
        orientation = -180
        window_shading =  []
        self.simtime.reset()
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                    self.assertEqual(self.extcond.shading_reduction_factor_direct_diffuse(base_height, 
                                                           height, 
                                                           width, 
                                                           tilt,
                                                           orientation, 
                                                           window_shading),
                        [(1.0, 1.0),(1.0, 1.0),(1.0, 1.0),(1.0, 1.0),
                         (0.0, 0.0),(1.0, 1.0),(1.0, 1.0),(1.0, 1.0)][t_idx]
                    )
        self.simtime.reset()
        for t_idx, _, _ in self.simtime:
            with self.subTest(i=t_idx):
                self.assertEqual(self.extcond.shading_reduction_factor_direct_diffuse(base_height, 
                                                           height, 
                                                           width, 
                                                           tilt,
                                                           orientation, 
                                                           window_shading_val),
                        [(1.0, 0.5905238865770622),(1.0, 0.5905238865770616),(1.0, 0.5905238865770626),
                         (1.0, 0.5905238865770619),(0.0, 0.0),(1.0, 0.5905238865770633),(1.0, 0.5905238865770632),
                         (1.0, 0.5905238865770626)][t_idx]            
                     )