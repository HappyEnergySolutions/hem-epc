#!/usr/bin/env python3

import pandas as pd
import json
from .format_dates import convert_timestep_to_datetime


def get_kwh_headings(project_dict, results_df):
    '''
    Creates a dictionary headings_dict where:
        keys   - column headings for a data frame that will report total kWh figures
                 either to sum results broken down per zone, or to sum results broken down per end-use
        values - list of relevant column headings from results CSV that should be added up 
                 to produce the total figure for the relevant heading held in the key.
    
    The dictionary is then used in the function get_total_kWh_results_df to create a data frame 
    where columns are the dictionary keys and the columns are made of the sum of 
    the relevant columns from the results CSV as listed in the list of values.
    
    For example, if we wish for the data frame that will record totals to have a column
    'Total Space heat demand', assuming we are working with a JSON file that has 2 zones
    named Zone 1 and Zone 2, to fill in a column 'Total Space heat demand', we would need
    the sum of each zone's space heat demand from the results CSV file.
    For this variable, the dictionary of headings would be:
        headings_dict['Total Space heat demand'] = ['Zone 1 Space heat demand',
                                                    'Zone 2 Space heat demand']
    
    Args:
        project_dict - dictionary produced from a HEM input JSON file
        results_df   - data frame created from the results CSV (file endng __results.csv)
                       associated with the project_dict.
    
    Returns:
        headings_dict - dictionary as defined above.
    '''
    
    #Initialised the headings_dict
    headings_dict = {}
    
    #collect headings and column names for space and cooling demand
    #TODO add unmet demand for space heat, cool, and hot water
    space_headings = [
        'Space heat demand',
        'Space cool demand',
        ]
    for z_name in project_dict['Zone'].keys():
        headings_dict['Hot water energy demand'] = ['Hot water energy demand']
        for space_heading in space_headings:
            headings_dict[f'{space_heading} {z_name}'] = [f'{space_heading} {z_name}']
            if f'{space_heading} Total' in headings_dict.keys():
                headings_dict[f'{space_heading} Total'].append(f'{space_heading} {z_name}')
            else:
                headings_dict[f'{space_heading} Total'] = [f'{space_heading} {z_name}']
    
    #collect headings and column names for space and cooling system outputs
    headings_dict['Space Heat Output'] = []
    headings_dict['Space Cooling Output'] = []
    if 'SpaceHeatSystem' in project_dict.keys():
        for sys_name in project_dict['SpaceHeatSystem'].keys():
            headings_dict['Space Heat Output'].append(f'Heating system output {sys_name}')
    if 'SpaceCoolSystem' in project_dict.keys():
        for sys_name in project_dict['SpaceCoolSystem'].keys():
            headings_dict['Space Cooling Output'].append(f'Cooling system output {sys_name}')
    
    #collect heading sand column names for energy consumed variables
    headings_dict['Space Heating Energy Use'] = []
    headings_dict['Space Cooling Energy Use'] = []
    headings_dict['DHW Energy Use'] = []
    headings_dict['Pumps and Fans Energy Use'] = []
    headings_dict['Ventilation Energy Use'] = ['Ventilation system']
    headings_dict['Cooking Energy Use'] = []
    headings_dict['Appliances Energy Use'] = []
    headings_dict['Lighting Energy Use'] = []
    
    for app_name, app_dict in project_dict['ApplianceGains'].items():
        if app_dict['type'] == 'cooking':
            headings_dict['Cooking Energy Use'].append(app_name)
        elif app_dict['type'] == 'appliances':
            headings_dict['Appliances Energy Use'].append(app_name)
        elif app_dict['type'] == 'lighting':
            headings_dict['Lighting Energy Use'].append(app_name)
    
    for col in results_df.columns:
        if 'SpaceHeatSystem' in project_dict.keys():
            for sys_name in project_dict['SpaceHeatSystem'].keys():
                if sys_name in col and 'Heating system' not in col:
                    headings_dict['Space Heating Energy Use'].append(col)
        
        if 'SpaceCoolSystem' in project_dict.keys():
            for sys_name in project_dict['SpaceCoolSystem'].keys():
                if sys_name in col and 'Cooling system' not in col:
                    headings_dict['Space Cooling Energy Use'].append(col)
        
        if '_water_heating' in col:
            headings_dict['DHW Energy Use'].append(col)
        
        if '_auxiliary:' in col:
            headings_dict['Pumps and Fans Energy Use'].append(col)
    
    return headings_dict


def get_total_kWh_results_df(results_df,project_dict):
    '''
    Creates a dataframe of total kWh figures for the whole dwelling 
    and per end-uses where relevant.
    
    Args:
        project_dict - dictionary produced from a HEM input JSON file
        results_df   - data frame created from the results CSV (file endng __results.csv)
                       associated with the project_dict.
    
    Retruns:
        total_kWh_results_df - data frame as defined above. 
    '''
    columns_dict = get_kwh_headings(project_dict, results_df)
    total_kWh_results_df = pd.DataFrame(columns = columns_dict.keys())
    for column, results_columns in columns_dict.items():
        total_kWh_results_df[column] = [0.0 for i in range(len(results_df.index))]
        for result_column in results_columns:
            total_kWh_results_df[column] = [x+y for x,y in zip(total_kWh_results_df[column],results_df[result_column])]
    return total_kWh_results_df


def get_temperature_headings(project_dict):
    '''
    Creates a dictionary headings_dict where:
        keys - column headings for a data frame that will report volume weighted average
               Operative and Internal Air temperatures.
        Values - list of dictionaries made up of the following keys:
                    column_name - column name in the results CSV file (file ending: __results.csv)
                    that records the temperature data for a given zone
                    volume - volume of the zone associated with the column name
    
    The dictionary is then used to report volume weight average temperatures.
    
    Args:
        project_dict - dictionary produced from a HEM input JSON file
    
    Returns:
        headings_dict - dictionary as defined above.
    '''
    headings = [
        'Operative temp',
        'Internal air temp',
        ]
    headings_dict = {}
    for z_name in project_dict['Zone'].keys():
        volume = project_dict['Zone'][z_name]['volume']
        for heading in headings:
            headings_dict[f'{heading} {z_name}'] = [{'column':f'{heading} {z_name}', 'volume':volume}]
            if f'{heading} Total' in headings_dict.keys():
                headings_dict[f'{heading} Average'].append({'column':f'{heading} {z_name}', 'volume':volume})
            else:
                headings_dict[f'{heading} Average'] = [{'column':f'{heading} {z_name}', 'volume':volume}]
    return headings_dict


def get_temperature_df(results_df,project_dict):
    '''
    Creates a dataframe of volume weight average internal air and operative temperatures.
    
    Args:
        project_dict - dictionary from HEM input JSON file
        results_df   - data frame created from the results CSV (file endng __results.csv)
                       associated with the project_dict.
    
    Retruns:
        temp_results_df - data frame as defined above.
    '''
    columns_dict = get_temperature_headings(project_dict)
    
    temp_results_df = pd.DataFrame(columns = columns_dict.keys())
    for column, columns_volumes_list in columns_dict.items():
        temp_results_df[column] = [0.0 for i in range(len(results_df.index))]
        volume_tot = 0
        for columns_volumes_dict in columns_volumes_list:
            new_list = [i*columns_volumes_dict['volume'] for i in results_df[columns_volumes_dict['column']]]
            temp_results_df[column] = [x+y for x,y in zip (temp_results_df[column],new_list)]
            volume_tot += columns_volumes_dict['volume']
        temp_results_df[column] = [i/volume_tot for i in temp_results_df[column]]
    
    return temp_results_df


def get_energy_generated_df(results_df,project_dict):
    '''
    Creates a data frame that collects Total energy geenerated per
    Renewable heat source category.
    
    For example output from all PV array will be collected under
    a column named PV Generation.
    
    Args:
        project_dict - dictionary from HEM input JSON file
        results_df   - data frame created from the results CSV (file endng __results.csv)
                       associated with the project_dict.
    Returns:
        energy_generated_df - data frame as defined above.
    '''
    
    #TODO include other reneable energy sources
    energy_generated_df = pd.DataFrame(columns = ['PV Generation'])
    energy_generated_df['PV Generation'] = [0.0 for i in range(len(results_df.index))]
    
    if 'OnSiteGeneration' in project_dict.keys():
        for source_name, source_data in project_dict['OnSiteGeneration'].items():
            if source_data['type'] == 'PhotovoltaicSystem':
                energy_generated_df['PV Generation'] = \
                    [x+y for x,y in zip(energy_generated_df['PV Generation'],results_df[source_name])]
    return energy_generated_df


def expand_results_df(results_df, project_dict):
    '''
    This function takes the results dataframe created from 
    the main results csv file produced by the HEM engine,
    and adds summary columns for whole dwelling totals and averages.
    It also adds extra columns for formating timesteps into date and time.
    '''
    #get summary data frames
    total_kWh_results = get_total_kWh_results_df(results_df,project_dict)
    temperature_df = get_temperature_df(results_df,project_dict)
    energy_generated_df = get_energy_generated_df(results_df,project_dict)
    
    #concatenate summary data frames with results_df
    expanded_results_df = pd.concat([results_df, total_kWh_results], axis = 1)
    expanded_results_df = pd.concat([expanded_results_df, temperature_df], axis = 1)
    expanded_results_df = pd.concat([expanded_results_df, energy_generated_df], axis = 1)
    
    #convert timesteps to date and time format
    expanded_results_df['datetime'] = convert_timestep_to_datetime(
                                        timestep = expanded_results_df['Timestep'],
                                        start_timestep = project_dict['SimulationTime']['start'],
                                        step_size = project_dict['SimulationTime']['step'])
    
    return expanded_results_df


def expand_heat_balance_df(heat_balance_df, project_dict):
    '''
    For a given heat_balance_df, that is a dataframe created from
    a heat balance output CSV file that is a file ending with either:
        _heat_balance_air_node.csv
        __heat_balance_external_boundary.csv
        __heat_balance_internal_boundarycsv
    The function:
        - Converts data in every column from W to kWh.
        - Adds up zone breakdowns for whole dwelling totals.
    
    Args:
        project_dict      - dictionary from HEM input JSON file
        heat_balance_df   - data frame created from a heat balance results CSV
                            associated with the project_dict.
    Returns:
        energy_generated_df - data frame.
    '''
    
    #Convert all columns to kWh
    stepping = project_dict['SimulationTime']['step']
    for column in heat_balance_df.columns.tolist():
        if column != 'Timestep':
            heat_balance_df[column] = heat_balance_df[column] * stepping / 1000
    
    #create whole dwelling total columns
    variables = []
    zone_ref = list(project_dict['Zone'].keys())[0]
    for column in heat_balance_df.columns.tolist():
        if zone_ref in column:
            #collect relevant variable name for each column
            variable = column.replace(f'{zone_ref}: ', '')
            #create a Total column for the variable
            heat_balance_df[f'Total {variable}'] = [0.0] * len(heat_balance_df)
            #sum the zone columns for the variable to populate the relevant totla column
            for zone_name in project_dict['Zone'].keys():
                heat_balance_df[f'Total {variable}'] += heat_balance_df[f'{zone_name}: {variable}']
    
    #add a date time column
    heat_balance_df['datetime'] = convert_timestep_to_datetime(
                                        timestep = heat_balance_df['Timestep'],
                                        start_timestep = project_dict['SimulationTime']['start'],
                                        step_size = project_dict['SimulationTime']['step'])
    
    return heat_balance_df


