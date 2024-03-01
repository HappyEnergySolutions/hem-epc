#!/usr/bin/env python3

"""
This script creates a JSON file using the packages from the batch processing tool 
"""

import sys
import json
import os
import subprocess
import argparse

# Add src folder to path so that packages can be imported into tests
this_dir = os.getcwd()
proj_path = this_dir.split('test')[0]
src_path = os.path.join(proj_path, 'src')
sys.path.append(os.path.abspath(src_path))

# Local imports
from read_weather_file import weather_data_to_dict
from read_CIBSE_weather_file import CIBSE_weather_data_to_dict
import hem


def batch_package_folder(package,batch_package): #specifies which folder within the packages to use
    for r in os.listdir(package):
        if r == batch_package:
            folder = os.path.join(package,r)
            return folder
        
def json_package(folder,run,variable):
    for f in os.listdir(folder):
        elem = f.split('.')[0]
        if run[variable] == elem: #identify the correct JSON file using the config JSON file
            json_1= os.path.join(folder,f)
            with open(json_1) as json_file:
                json_dict = json.load(json_file)
                    
            return json_dict

def create_json(run, packages, filepath):
    #find the data from each package to merge all packages and create a JSON file
    geom_path = batch_package_folder(packages,'geometry')
    geom_dict = json_package(geom_path + '/',run,'geometry')

    vent_path = batch_package_folder(packages,'ventilation')
    vent_dict = json_package(vent_path + '/',run,'ventilation')
        
    fab_path = batch_package_folder(packages,'fabric')
    fab_dict = json_package(fab_path + '/',run,'fabric')
        
    power_path = batch_package_folder(packages,'power')
    power_dict = json_package(power_path + '/',run,'power')
        
    assumptions_path = batch_package_folder(packages,'assumptions')
    assumptions_dict = json_package(assumptions_path + '/',run,'assumptions')
        
    sys_path = batch_package_folder(packages,'heating_system')
    sys_dict = json_package(sys_path + '/',run,'heating_system')
        
    hw_path = batch_package_folder(packages,'hot_water')
    hw_dict = json_package(hw_path + '/',run,'hot_water')
        
    dist_path = batch_package_folder(packages,'distribution')
    dist_dict = json_package(dist_path + '/',run,'distribution')
        
    hp_path = batch_package_folder(packages,'heat_pump')
    hp_dict = json_package(hp_path + '/',run,'heat_pump')
        
    boiler_path = batch_package_folder(packages,'boiler')
    boiler_dict = json_package(boiler_path + '/',run,'boiler')
        
    electric_path = batch_package_folder(packages,'direct_electric')
    electric_dict = json_package(electric_path + '/',run,'direct_electric')
        
    cooling_path = batch_package_folder(packages,'cooling')
    cooling_dict = json_package(cooling_path + '/',run,'cooling')
        
    network_path = batch_package_folder(packages,'heat_network')
    network_dict = json_package(network_path + '/',run,'heat_network')
        
    storage_path = batch_package_folder(packages,'storage_heaters')
    storage_dict = json_package(storage_path + '/',run,'storage_heaters')
        
        
    #merge the data so that the packages are combined to create a single JSON file
        
    #move over the additional ventilation and infiltration inputs from vent package to base case
    geom_dict["Ventilation"].update(vent_dict["Ventilation"])
    geom_dict["Infiltration"].update(vent_dict["Infiltration"])
        
    #move lighting into zones
    geom_dict["Zone"]["zone 1"]["Lighting"] = power_dict["Lighting"]
    geom_dict["Zone"]["zone 2"]["Lighting"] = power_dict["Lighting"]
        
    geom_dict["OnSiteGeneration"] = power_dict["OnSiteGeneration"]
        
    #move thermal bridging into zones
    geom_dict["Zone"]["zone 1"]["ThermalBridging"] = fab_dict["ThermalBridging"]
    geom_dict["Zone"]["zone 2"]["ThermalBridging"] = fab_dict["ThermalBridging"]
        
    #move thermal properties of elements into each element within the zones
    for i in geom_dict['Zone']:
        for name, data in geom_dict['Zone'][i]["BuildingElement"].items():
            if data["type"] == "BuildingElementOpaque" and data["pitch"] == 90: #walls
                data.update(fab_dict["wall"])
            if data["type"] == "BuildingElementTransparent": #windows
                data.update(fab_dict["window"])
            if data["type"] == "BuildingElementOpaque" and data["pitch"] == 0: #ceiling
                data.update(fab_dict["roof"])    
            if data["type"] == "BuildingElementGround": #ground
                data.update(fab_dict["ground"])  
            if 'door' in name and data["type"] == "BuildingElementOpaque": #door
                data.update(fab_dict["door"])
            if data["type"] == "BuildingElementAdjacentZTC" and data["pitch"] == 90: #party walls
                data.update(fab_dict["party_wall"])

    all_data = {}
    json_dict_list = [geom_dict,assumptions_dict,
                        sys_dict,hw_dict,dist_dict,hp_dict,boiler_dict,electric_dict,
                        cooling_dict,network_dict,storage_dict]
    for d in json_dict_list:
        if d is not None:
            all_data.update(d)
    
    with open(filepath, 'w') as json_file:
        json.dump(all_data, json_file, indent=4)


def process_config(config_filepath,
                   packages,
                   results_path,
                   external_conditions_dict,
                   ):
    
    with open(config_filepath) as json_file:
        inp_dict = json.load(json_file)
    
    for run_name in inp_dict: #run through each variant specified in the config JSON file
        print(run_name)
        filepath = os.path.join(results_path, f"{run_name}.json")
        
        create_json(inp_dict[run_name], packages, filepath)
        
        #TODO wrappers shouldn't be specified in flags - they should be specified under the wrapper element
        #get flags
        flag_options = [
            "preprocess-only",
            "future-homes-standard",
            "future-homes-standard-FEE",
            "future-homes-standard-notA",
            "future-homes-standard-notB",
            "future-homes-standard-FEE-notA",
            "future-homes-standard-FEE-notB",
            "heat-balance",
            "detailed-output-heating-cooling"
            ]
        if inp_dict[run_name]["flags"] != None:
            for flag in inp_dict[run_name]["flags"]:
                preproc_only             = "preprocess-only" in inp_dict[run_name]["flags"]
                fhs_assumptions          = "future-homes-standard" in inp_dict[run_name]["flags"]
                fhs_FEE_assumptions      = "future-homes-standard-FEE" in inp_dict[run_name]["flags"]
                fhs_notA_assumptions     = "future-homes-standard-notA" in inp_dict[run_name]["flags"]
                fhs_notB_assumptions     = "future-homes-standard-notB" in inp_dict[run_name]["flags"]
                fhs_FEE_notA_assumptions = "future-homes-standard-FEE-notA" in inp_dict[run_name]["flags"]
                fhs_FEE_notB_assumptions = "future-homes-standard-FEE-notB" in inp_dict[run_name]["flags"]
                heat_balance             = "heat-balance" in inp_dict[run_name]["flags"]
                detailed_output_heating_cooling = "detailed-output-heating-cooling" in inp_dict[run_name]["flags"]
                if flag not in flag_options:
                    sys.exit(f'the flag {flag} is not an option.')
        else:
            preproc_only             = False
            fhs_assumptions          = False
            fhs_FEE_assumptions      = False
            fhs_notA_assumptions     = False
            fhs_notB_assumptions     = False
            fhs_FEE_notA_assumptions = False
            fhs_FEE_notB_assumptions = False
            heat_balance             = False
            detailed_output_heating_cooling = False
        
        hem.run_project(
            filepath,
            external_conditions_dict,
            preproc_only,
            fhs_assumptions,
            fhs_FEE_assumptions,
            fhs_notA_assumptions,
            fhs_notB_assumptions,
            fhs_FEE_notA_assumptions,
            fhs_FEE_notB_assumptions,
            heat_balance,
            detailed_output_heating_cooling,
            )

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='HEM batch running tool')
    #TODO revise description
    #TODO should accept multiple paths
    parser.add_argument(
        'config_file',
        type = str,
        help='path(s) to config file(s)',
        )
    #TODO make packages path an option
    #if not provided assume in same path as config
    parser.add_argument(
        'packages',
        type = str,
        help='path(s) to folder containing packages',
        )
    parser.add_argument(
        '--epw-file', '-w',
        action='store',
        default=None,
        help=('path to weather file in .epw format'),
        )
    parser.add_argument(
        '--CIBSE-weather-file',
        action='store',
        default=None,
        help=('path to CIBSE weather file in .csv format'),
        )
    
    #TODO allow user to specify an output path
    
    cli_args = parser.parse_args()
    
    config_filepath = cli_args.config_file
    packages_path = cli_args.packages
    epw_filename = cli_args.epw_file
    cibse_weather_filename = cli_args.CIBSE_weather_file
    
    if epw_filename is not None:
        external_conditions_dict = weather_data_to_dict(epw_filename)
    elif cibse_weather_filename is not None:
        external_conditions_dict = CIBSE_weather_data_to_dict(cibse_weather_filename)
    else:
        external_conditions_dict = None
    
    #the results will be stored in the same location as the input config file
    config_filename = os.path.basename(config_filepath).split('.')[0]
    results_path = os.path.join(os.path.dirname(config_filepath),config_filename)
    if not os.path.exists(results_path):
        os.mkdir(results_path)
    
    process_config(config_filepath,
                   packages_path,
                   results_path,
                   external_conditions_dict,
                   )
    
    #TODO post-process scripts
    

