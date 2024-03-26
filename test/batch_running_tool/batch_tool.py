#!/usr/bin/env python3

"""
This script creates a JSON file using the packages from the batch processing tool 
"""

import sys
import json
import os
import subprocess
import argparse
import pandas as pd

# Add src folder to path so that packages can be imported into tests
this_dir = os.getcwd()
proj_path = this_dir.split('test')[0]
src_path = os.path.join(proj_path, 'src')
sys.path.append(os.path.abspath(src_path))

# Local imports
from read_weather_file import weather_data_to_dict
from read_CIBSE_weather_file import CIBSE_weather_data_to_dict
from wrappers.future_homes_standard.future_homes_standard import \
    apply_fhs_preprocessing, apply_fhs_postprocessing
from wrappers.future_homes_standard.future_homes_standard_notional import \
    apply_fhs_not_preprocessing
from wrappers.future_homes_standard.future_homes_standard_FEE import \
    apply_fhs_FEE_preprocessing, apply_fhs_FEE_postprocessing
import hem


def batch_package_folder(packages_folder_path, package_header): #specifies which folder within the packages to use
    for folder in os.listdir(packages_folder_path):
        if folder == package_header:
            package_folder_path = os.path.join(packages_folder_path,package_header)
            return package_folder_path
    sys.exit(f'There is no relevant package folder for: {package_header}')


def json_package(package_folder_path,package_name):
    for f in os.listdir(package_folder_path):
        if f.endswith('.json'):
            f_name = f.split('.')[0]
            if package_name == f_name: #identify the correct JSON file using the config JSON file
                package_json= os.path.join(package_folder_path,f)
                with open(package_json) as json_file:
                    json_dict = json.load(json_file)
                return json_dict
    sys.exit(f'Missing package "{package_name}" in {package_folder_path}.')


def description_package(package_folder_path,package_name):
    for f in os.listdir(package_folder_path):
        if f.endswith('.md'):
            f_name = f.split('.')[0]
            if package_name == f_name: #identify the correct JSON file using the config JSON file
                txt_file = os.path.join(package_folder_path,f)
                with open(txt_file) as file:
                    description = file.read()
                return description
    sys.exit(f'Missing description .md file for package "{package_name}" in {package_folder_path}.')


def merge_dicts(dict1, dict2):
    for key, value in dict2.items():
        if key in dict1:
            if isinstance(value, dict) and isinstance(dict1[key], dict):
                merge_dicts(dict1[key], value)
            else:
                dict1[key] = value
        else:
            dict1[key] = value
    return dict1

def generate_configs(dict_configs, current = {}, configs=[]):
    if not dict_configs:
        configs.append(current)
        return
    
    key, values = dict_configs.popitem()
    for value in values:
        new_current = current.copy()
        new_current[key] = value
        generate_configs(dict_configs.copy(), new_current, configs)
    return configs


def collect_summary(packages_folder_path, run):
    summary = {}
    for package_header in run.keys():
        package_name = run[package_header]
        if package_header == 'wrapper':
            summary[package_header] = package_name
        else:
            package_folder_path = os.path.join(packages_folder_path,package_header)
            summary[package_header] = description_package(package_folder_path, package_name)
    return summary


def create_json(run, packages_folder_path, filepath):
    #find the data from each package to merge all packages and create a JSON file
    all_data = {}
    
    if 'base_json' in run.keys():
        geom_path = batch_package_folder(packages_folder_path,'base_json')
        geom_dict = json_package(geom_path + '/',run['base_json'])
    elif 'geometry' in run.keys():
        geom_path = batch_package_folder(packages_folder_path,'geometry')
        geom_dict = json_package(geom_path + '/',run['geometry'])
    else:
        sys.exit('The config file must have either a base_json or a geometry package specified.')
    
    if 'ventilation' in run.keys():
        vent_path = batch_package_folder(packages_folder_path,'ventilation')
        vent_dict = json_package(vent_path + '/',run['ventilation'])
        #move over the additional ventilation and infiltration inputs from vent package to base case
        geom_dict["Ventilation"].update(vent_dict["Ventilation"])
        geom_dict["Infiltration"].update(vent_dict["Infiltration"])
    
    if 'fabric' in run.keys():
        fab_path = batch_package_folder(packages_folder_path,'fabric')
        fab_dict = json_package(fab_path + '/',run['fabric'])
        #move thermal bridging into zones
        #note the same thermal bridging object is assigned to all zones 
        #TODO we probably want an option to edit zones more precisely
        for zone_name in geom_dict["Zone"].keys():
            geom_dict["Zone"][zone_name]["ThermalBridging"] = fab_dict["ThermalBridging"]
        
        #move thermal properties of elements into each element within the zones
        for zone_name in geom_dict['Zone'].keys():
            for name, data in geom_dict['Zone'][zone_name]["BuildingElement"].items():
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
    
    if 'power' in run.keys():
        power_path = batch_package_folder(packages_folder_path,'power')
        power_dict = json_package(power_path + '/',run['power'])
        
        #move lighting into zones
        geom_dict["Zone"]["zone 1"]["Lighting"] = power_dict["Lighting"]
        geom_dict["Zone"]["zone 2"]["Lighting"] = power_dict["Lighting"]
        
        geom_dict["OnSiteGeneration"] = power_dict["OnSiteGeneration"]
    
    all_data.update(geom_dict)
    
    other_packages = [
        'assumptions',
        'heating_system',
        'hot_water',
        'distribution',
        'heat_pump',
        'boiler',
        'direct_electric',
        'cooling',
        'heat_network',
        'storage_heaters'
        ]
    for package in run.keys():
        if package in other_packages:
            path = batch_package_folder(packages_folder_path,package)
            dict = json_package(path + '/',run[package])
            if dict is not None:
                all_data.update(dict)
    
    #create and overwrite any assumptions with given wrapper
    if 'wrapper' in run.keys():
        wrapper = run['wrapper']
        options = [
            "future-homes-standard",
            "future-homes-standard-FEE",
            "future-homes-standard-notA",
            "future-homes-standard-notB",
            "future-homes-standard-FEE-notA",
            "future-homes-standard-FEE-notB",
            ]
        fhs_assumptions          = "future-homes-standard" == wrapper
        fhs_FEE_assumptions      = "future-homes-standard-FEE" == wrapper
        fhs_notA_assumptions     = "future-homes-standard-notA" == wrapper
        fhs_notB_assumptions     = "future-homes-standard-notB" == wrapper
        fhs_FEE_notA_assumptions = "future-homes-standard-FEE-notA" == wrapper
        fhs_FEE_notB_assumptions = "future-homes-standard-FEE-notB" == wrapper
        if wrapper not in options:
            sys.exit(f'The wrapper {wrapper} is not an option.')
        
        if fhs_notA_assumptions or fhs_notB_assumptions \
        or fhs_FEE_notA_assumptions or fhs_FEE_notB_assumptions:
            all_data = apply_fhs_not_preprocessing(all_data, 
                                                       fhs_notA_assumptions, 
                                                       fhs_notB_assumptions,
                                                       fhs_FEE_notA_assumptions,
                                                       fhs_FEE_notB_assumptions)
        if fhs_assumptions or fhs_notA_assumptions or fhs_notB_assumptions:
            all_data = apply_fhs_preprocessing(all_data)
        elif fhs_FEE_assumptions or fhs_FEE_notA_assumptions or fhs_FEE_notB_assumptions:
            all_data = apply_fhs_FEE_preprocessing(all_data)
    
    #overwite wrapper assumptions with wrapper packages
    wrapper_packages = [
        'heating_schedule'
        ]
    
    for wrapper_package in wrapper_packages:
        if wrapper_package in run.keys():
            path = batch_package_folder(packages_folder_path,wrapper_package)
            dict = json_package(path + '/',run[wrapper_package])
            if dict is not None:
                merge_dicts(all_data, dict)
    
    
    with open(filepath, 'w') as json_file:
        json.dump(all_data, json_file, sort_keys=True, indent=4)


def process_config(config_filepath,
                   packages_folder_path,
                   results_path,
                   external_conditions_dict,
                   ):
    
    with open(config_filepath) as json_file:
        inp_dict = json.load(json_file)
    
    summary = {} # this dictionary will collect package descriptions for each run
    for run_name in inp_dict: #run through each variant specified in the config JSON file
        config_count = 0
        for run in generate_configs(inp_dict[run_name]):
            f_name = f"{run_name}_{str(config_count)}"
            print(f_name)
            
            summary[f_name] = collect_summary(packages_folder_path, run)
            
            filepath = os.path.join(results_path, f"{f_name}.json")
            create_json(run, packages_folder_path, filepath)
            config_count += 1
            
            #wrappers are be specified in flags,
            #they are specified under the wrapper element in the config file
            #and the json variations get created with wrapper assumptions separately.
            hem.run_project(
                filepath,
                external_conditions_dict,
                preproc_only = False,
                fhs_assumptions = False,
                fhs_FEE_assumptions = False,
                fhs_notA_assumptions = False,
                fhs_notB_assumptions = False,
                fhs_FEE_notA_assumptions = False,
                fhs_FEE_notB_assumptions = False,
                heat_balance = True,
                detailed_output_heating_cooling = True,
                )
    
    #write summary to csv
    directory_path, file_name = os.path.split(config_filepath)
    summary_filename = file_name.split('.')[0]+'_summary.csv'
    summary_filepath = os.path.join(directory_path,summary_filename)
    df = pd.DataFrame(summary)
    df.to_csv(summary_filepath, index=True)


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
    packages_folder_path = cli_args.packages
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
                   packages_folder_path,
                   results_path,
                   external_conditions_dict,
                   )
    
    #TODO post-process scripts
    

