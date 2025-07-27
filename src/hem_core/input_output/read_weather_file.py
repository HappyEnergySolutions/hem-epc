#!/usr/bin/env python3

"""
This module reads in an energy + weather file.
"""

import csv
import hem_core.units as units

def epw_weather_data_to_dict(weather_file):
    """ Read in weather file, return dictionary"""

    # Column indices for the weather epw file
    column_longitude = 7
    column_latitude = 6
    column_air_temp = 6  # dry bulb temp in degrees
    column_wind_speed = 21  # wind speed in m/sec
    column_wind_direction = 20  # wind direction in degrees
    column_dni_rad = 14  # direct beam normal irradiation in Wh/m2
    column_dif_rad = 15  # diffuse irradiation (horizantal plane) in Wh/m2
    # column_ground_reflect = 32

    air_temperatures = []
    wind_speeds = []
    wind_directions = []
    diff_hor_rad = []
    dir_beam_rad = []
    ground_solar_reflc = []

    with open(weather_file) as csv_file:
        csv_reader = csv.reader(csv_file, delimiter = ',')
        line_count = 0
        for row in csv_reader:
            if line_count == 0:
                longitude = float(row[column_longitude])
                latitude = float(row[column_latitude])
            elif line_count >= 8:
                air_temperatures.append(float(row[column_air_temp]))
                wind_speeds.append(float(row[column_wind_speed]))
                wind_directions.append(float(row[column_wind_direction]))
                dir_beam_rad.append(float(row[column_dni_rad]))
                diff_hor_rad.append(float(row[column_dif_rad]))
                ground_solar_reflc.append(0.2)
            line_count = line_count + 1

    external_conditions = {
        "air_temperatures": air_temperatures,
        "wind_speeds": wind_speeds,
        "wind_directions": wind_directions,
        "diffuse_horizontal_radiation": diff_hor_rad,
        "direct_beam_radiation": dir_beam_rad,
        "solar_reflectivity_of_ground": ground_solar_reflc,
        "longitude": longitude,
        "latitude": latitude,
        #conversion is not needed as direct irradiation will be normal plane from this file
        "direct_beam_conversion_needed": False 
        }

    return external_conditions


def CIBSE_weather_data_to_dict(weather_file):
    """ Read in weather file, return dictionary"""
    # Column indices for the CIBSE weather file
    column_longitude = 3
    column_latitude = 1
    column_air_temp = 6  # dry bulb temp in degrees
    column_wind_speed = 11  # in knots
    column_wind_direction = 10  # in degrees
    column_ghi_rad = 12  # global irradiation (horizantal plane) in Wh/m2
    # COLUMN_DNI_RAD = # direct beam normal irradiation in Wh/m2 NOT IN FILE
    # COLUMN_DIR_RAD = # direct beam (horizontal plane) irradiation in Wh/m2 NOT IN FILE
    column_dif_rad = 13  # diffuse irradiation (horizantal plane) in Wh/m2
    # COLUMN_GROUND_REFLECT = # NOT IN FILE. Using 0.2 default

    air_temperatures = []
    wind_speeds = []
    wind_directions = []
    diff_hor_rad = []
    dir_beam_rad = []
    ground_solar_reflc = []

    with open(weather_file) as csv_file:
        csv_reader = csv.reader(csv_file, delimiter=',')
        line_count = 0
        for row in csv_reader:
            if line_count == 5:
                longitude = float(row[column_longitude])
                latitude = float(row[column_latitude])
            elif line_count >= 32:
                air_temperatures.append(float(row[column_air_temp]))
                wind_speeds.append(float(row[column_wind_speed]) / units.knots_per_m_per_sec)
                wind_directions.append(float(row[column_wind_direction]))  # CHECK ORDER
                # no DNI direct irradiation in file need to extract from global and diffuse values
                global_horiz_irr = float(row[column_ghi_rad])
                diffuse_horiz_irr = float(row[column_dif_rad])
                dir_beam_rad.append(global_horiz_irr - diffuse_horiz_irr)
                diff_hor_rad.append(float(row[column_dif_rad]))
                ground_solar_reflc.append(float(0.2))
            line_count = line_count + 1

    external_conditions = {
        "air_temperatures": air_temperatures,
        "wind_speeds": wind_speeds,
        "wind_directions": wind_directions,
        "diffuse_horizontal_radiation": diff_hor_rad,
        "direct_beam_radiation": dir_beam_rad,
        "solar_reflectivity_of_ground": ground_solar_reflc,
        "longitude": longitude,
        "latitude": latitude,
        # conversion is needed as direct irradiation will be horizontal not normal from this file
        "direct_beam_conversion_needed": True
    }

    return external_conditions