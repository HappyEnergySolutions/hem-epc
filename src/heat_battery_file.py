#!/usr/bin/env python3

"""
This module reads in weather data from lab_tests_losses,lab_tests_rated_output csv file.
"""

import csv

def heat_battery_test_data(filespath):
    # Read heat_battery test data from given files
    
    filename_losses  = filespath + '/labs_tests_losses.csv'
    filename_enhaced = filespath + '/labs_tests_rated_output_enhanced.csv'
    filename_output  = filespath + '/labs_tests_rated_output.csv'
    heat_battery_test_data = { 
                              "labs_tests_losses" : read_csv(filename_losses),
                              "labs_tests_rated_output_enhanced" :read_csv(filename_losses),
                              "labs_tests_rated_output" : read_csv(filename_output)        
                              }
    return heat_battery_test_data

def read_csv(filename):
        
    data = []
    with open(filename, newline='') as file:
        reader = csv.reader(file)
        next(reader)  # Skip the header row
        for row in reader:
            data.append([float(row[0]), float(row[1])])    
    return data


    
    