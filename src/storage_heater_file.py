
"""
This module reads in weather data from lab_tests_losses,lab_tests_rated_output csv file.
"""

import csv

def storage_heater_test_data(filespath):
    # Read heat_battery test data from given files
    
    filename_400  = filespath + '/labs_tests_400.csv'
    filename_fan  = filespath + '/labs_tests_400_fan.csv'
    filename_mod  = filespath + '/labs_tests_400_mod.csv'
    filename_temp_charge_cut_delta  = filespath + '/temp_charge_cut_delta.csv'
    
    
    storage_heater_test_data = { 
                              "labs_tests_400" : read_csv(filename_400),
                              "labs_tests_400_fan" :read_csv(filename_fan),
                              "labs_tests_400_mod" : read_csv(filename_mod),
                              "temp_charge_cut_delta" : read_csv(filename_temp_charge_cut_delta)                                      
                              }
    #print(storage_heater_test_data)
    return storage_heater_test_data

def read_csv(filename):
        
    data = []
    with open(filename, newline='') as file:
        reader = csv.reader(file)
        next(reader)  # Skip the header row
        for row in reader:
            if filename.find('temp_charge_cut_delta') != -1:
                data.append(float(row[0]))
            else:
                data.append([float(row[0]), float(row[1])])    
    return data