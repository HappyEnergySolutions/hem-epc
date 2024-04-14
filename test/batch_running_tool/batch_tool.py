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
from post_processing.QA_output_format import postproc_QA_output_format
from post_processing.statistical_analysis import statistical_analysis


def batch_package_folder(packages_folder_path, package_header):
    '''
    Identifies the right folder path for the relevant package.
    
    Args:
        packages_folder_path - path to packages folder
        package_header       - name of relevant package folder
    
    Returns:
        package_folder_path - path of the relevant package folder (string)
    '''
    for folder in os.listdir(packages_folder_path):
        if folder == package_header:
            package_folder_path = os.path.join(packages_folder_path,package_header)
            return package_folder_path
    sys.exit(f'There is no relevant package folder for: {package_header}')


def json_package(package_folder_path,package_name):
    '''
    Identifies the relevant package JSON file
    
    Args:
        package_folder_path - path to the folder containing the relevant packages
        package_name        - name of the relevant package aka JSON file
    
    Returns:
        json_dict - dictionary of the JSON snippet for the relevant package
    '''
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
    '''
    Collects the description for a specified package JSON
    
    Args:
        package_folder_path - path to the folder containing the relevant packages
        package_name        - name of the relevant package aka JSON file
    
    Return:
        description - string containing the package description
    '''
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
    '''
    The function merges dictionary 'dict2' into  dictionary 'dict1'.
    By only overwriting key-value pairs that exist in both dictionaries,
    and appending any key-value pair 1from 'dict2' not present in 'dict1'.
    '''
    for key, value in dict2.items():
        if key in dict1:
            if isinstance(value, dict) and isinstance(dict1[key], dict):
                merge_dicts(dict1[key], value)
            else:
                dict1[key] = value
        else:
            dict1[key] = value
    return dict1

def generate_configs(dict_configs, current = None, configs = None):
    '''
    Generate dictionary of configurations for a given dictionary of configurations.
    
    Args:
        dict_configs - dictionary of configurations extracted from the input JSON config file.
    
    Returns:
        configs - dictionary of configurations where keys are run IDs 
                  and values are associated input configurations for the specific run ID.
    '''
    if current == None:
        current = {}
    if configs == None:
        configs = []
    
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
    '''
    For a given run configuration, this function collects the description 
    for each relevant package into a summary dictionary.
    
    Args:
        packages_folder_path - path to packages folder
        run                  - dictionary describing a single run configuration
    
    Returns:
        summary - dictionary where keys are relevant packages names for the run, 
                  and values are package descriptions
    '''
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
    '''
    Create JSON input file for a single run
    
    Args:
        run -                - dictionary describing a single run configuration
                               where keys are package headers (folder name) and values are package names (JSON package name).
        packages_folder_path - path to packages folder.
        filepath             - filepath for collecting the JSON file for the run.
    '''
    #find the data from each package to merge all packages and create a JSON file
    all_data = {}
    
    #There are two routes for creating a test case, as illustrated by the two example files
    # 1 - Where all components of the json are specified with packages (example_config.json).
    #     In this case the following packages are compulsory:#
    #        geometry (which will essentially form the parent dictionary in which all other packages will slot into)
    #        fabric
    #        ventilation
    #        power
    #        assumptions
    #        heating_system
    #        hot_water
    #        distribution
    # 2 - Where the base_json is provided directly (example2_config.json).
    #     In this case the geometry package is obsolete and all other packages are optional.
    if 'base_json' in run.keys():
        geom_path = batch_package_folder(packages_folder_path,'base_json')
        geom_dict = json_package(geom_path + '/',run['base_json'])
    elif 'geometry' in run.keys():
        geom_path = batch_package_folder(packages_folder_path,'geometry')
        geom_dict = json_package(geom_path + '/',run['geometry'])
    else:
        sys.exit('The config file must have either a base_json or a geometry package specified.')
    
    if 'base_json' in run.keys() and 'geometry' in run.keys():
        print('Warning: Packages base_json and geometry are mutually exclusive. ' + \
              'The batch tool will give priority to the base_json package, '+ \
              'the geometry package will be ignored.')
    
    all_data.update(geom_dict)
    
    if 'ventilation' in run.keys():
        vent_path = batch_package_folder(packages_folder_path,'ventilation')
        vent_dict = json_package(vent_path + '/',run['ventilation'])
        #move over the additional ventilation and infiltration inputs from vent package to base case
        all_data["Ventilation"].update(vent_dict["Ventilation"])
        all_data["Infiltration"].update(vent_dict["Infiltration"])
    
    #TODO the approach below is a simplified approach which applies a single 
    #heat loss paramter for a given fabric component type to all components of the type
    #for example all walls will get the same u-value
    #future improvement should allow for more precise editing of fabric parameters 
    #for example with reference to specific component names.
    if 'fabric' in run.keys():
        print('Warning: The fabric package will apply heat loss paramters ' + \
              'for a given fabric component type to all components of the type. ' + \
              'For example all walls will be edited with the same U-value. ' + \
              'Further development is needed to allow for more bespoke fabric packages.'
              )
        fab_path = batch_package_folder(packages_folder_path,'fabric')
        fab_dict = json_package(fab_path + '/',run['fabric'])
        
        for zone_name in all_data["Zone"].keys():
            for tb_name, tb_dict in all_data["Zone"][zone_name]["ThermalBridging"].items():
                if tb_dict["type"] == "ThermalBridgeLinear":
                    tb_dict["linear_thermal_transmittance"] = \
                        fab_dict["ThermalBridging"]["TB_linear"]["linear_thermal_transmittance"]
                elif tb_dict["type"] == "ThermalBridgePoint":
                    tb_dict["heat_transfer_coeff"] = \
                        fab_dict["ThermalBridging"]["TB_point"]["heat_transfer_coeff"]
        
        #Identify element type and amend heat loss properties for the relevant type.
        #    Element types are identified from their type and pitch
        #    for example an external wall is a vertical opaque element.
        #    To distinguish between external doors and walls, 
        #    the script looks for the word 'door' in the element name.
        for zone_name in all_data['Zone'].keys():
            for name, data in all_data['Zone'][zone_name]["BuildingElement"].items():
                if data["type"] == "BuildingElementOpaque" and data["pitch"] == 90: #external walls
                    data.update(fab_dict["wall"])
                if data["type"] == "BuildingElementTransparent": #windows
                    data.update(fab_dict["window"])
                if data["type"] == "BuildingElementOpaque" and data["pitch"] == 0: #roof
                    data.update(fab_dict["roof"])    
                if data["type"] == "BuildingElementGround": #ground
                    data.update(fab_dict["ground"])  
                if 'door' in name.lower() and data["type"] == "BuildingElementOpaque": #door
                    data.update(fab_dict["door"])
                if data["type"] == "BuildingElementAdjacentZTC" and data["pitch"] == 90: #party walls
                    data.update(fab_dict["party_wall"])
    
    if 'power' in run.keys():
        power_path = batch_package_folder(packages_folder_path,'power')
        power_dict = json_package(power_path + '/',run['power'])
        
        #move lighting into zones
        all_data["Zone"]["zone 1"]["Lighting"] = power_dict["Lighting"]
        all_data["Zone"]["zone 2"]["Lighting"] = power_dict["Lighting"]
        
        all_data["OnSiteGeneration"] = power_dict["OnSiteGeneration"]
    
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
                merge_dicts(all_data, dict)
    
    #TODO instead call the run_project function instead of copy pasting things from that function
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
            merge_dicts(all_data, dict)
    
    
    with open(filepath, 'w') as json_file:
        json.dump(all_data, json_file, sort_keys=True, indent=4)


def process_config(config_filepath,
                   packages_folder_path,
                   results_path,
                   external_conditions_dict,
                   ):
    '''
    Creates test variations described in a config file and runs them through hem.
    
    Args:
        config_filepath          - path to the JSON config file
        packages_folder_path     - path to packages folder.
        results_path             - path to a results folder meant to collect 
                                   all test variations JSON files and their results.
        external_conditions_dict - dictionary describing the content of a weather file.
    '''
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
    
    return inp_dict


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
    parser.add_argument(
        '--QA-output-format',
        action='store_true',
        default=False,
        help='formats outputs in QA spreadsheet format',
        )
    parser.add_argument(
        '--statistical-analysis',
        action='store_true',
        default=False,
        help='report statistical analysis for key metrics, comparing runs of similar variation',
        )
    #TODO allow user to specify an output path
    #TODO for compatibility with git add __results to results filepath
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
    
    config_dict = process_config(config_filepath,
                   packages_folder_path,
                   results_path,
                   external_conditions_dict,
                   )
    
    if cli_args.QA_output_format:
        postproc_QA_output_format(results_path)
    if cli_args.statistical_analysis:
        statistical_analysis(results_path,config_dict)
