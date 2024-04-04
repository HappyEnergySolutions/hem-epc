#!/usr/bin/env python3

import pandas as pd
import json

def get_months_start_end_timesteps(stepping):
    #TODO this should be replaced with relevant functions from simulation_time module
    HOURS_TO_END_JAN = 744
    HOURS_TO_END_FEB = 1416
    HOURS_TO_END_MAR = 2160
    HOURS_TO_END_APR = 2880
    HOURS_TO_END_MAY = 3624
    HOURS_TO_END_JUN = 4344
    HOURS_TO_END_JUL = 5088
    HOURS_TO_END_AUG = 5832
    HOURS_TO_END_SEP = 6552
    HOURS_TO_END_OCT = 7296
    HOURS_TO_END_NOV = 8016
    HOURS_TO_END_DEC = 8760

    months_start_end_timesteps = {'JAN':(0,HOURS_TO_END_JAN/stepping-1),
                                'FEB':(HOURS_TO_END_JAN/stepping,HOURS_TO_END_FEB/stepping-1),
                                'MAR':(HOURS_TO_END_FEB/stepping,HOURS_TO_END_MAR/stepping-1),
                                'APR':(HOURS_TO_END_MAR/stepping,HOURS_TO_END_APR/stepping-1),
                                'MAY':(HOURS_TO_END_APR/stepping,HOURS_TO_END_MAY/stepping-1),
                                'JUN':(HOURS_TO_END_MAY/stepping,HOURS_TO_END_JUN/stepping-1),
                                'JUL':(HOURS_TO_END_JUN/stepping,HOURS_TO_END_JUL/stepping-1),
                                'AUG':(HOURS_TO_END_JUL/stepping,HOURS_TO_END_AUG/stepping-1),
                                'SEP':(HOURS_TO_END_AUG/stepping,HOURS_TO_END_SEP/stepping-1),
                                'OCT':(HOURS_TO_END_SEP/stepping,HOURS_TO_END_OCT/stepping-1),
                                'NOV':(HOURS_TO_END_OCT/stepping,HOURS_TO_END_NOV/stepping-1),
                                'DEC':(HOURS_TO_END_NOV/stepping,HOURS_TO_END_DEC/stepping-1)}
    months_start_end_timesteps = { key: (int(val[0]), int(val[1])) for key, val in months_start_end_timesteps.items() }
    
    return months_start_end_timesteps

def get_month_list():
    month_list = ['JAN','FEB','MAR',
                    'APR','MAY','JUN',
                    'JUL','AUG','SEP',
                    'OCT','NOV','DEC']
    return month_list

def get_typ_weeks_start_end_timesteps(stepping):
    weeks_start_end_timesteps = {
            'Winter_Week':[1680,1680+(7*24/stepping)], # week 6, year 1994
                                            #24 hours, 7 days a week, 6th week
                                            #starts at 00:15 of the 5th of Feb 1994
            'Summer_Week':[9408,9408+(7*24/stepping)], # week 29, 16th July 1994
            'Spring_Week':[6144,6144+(7*24/stepping)]# week 15, year 1994, 9th april
            }
    return weeks_start_end_timesteps

def get_demand_headings(project_dict):
    '''
    Creates a dictionary with:
        keys - column headings for a data frame that will report demand related outputs
        values - list of relevant column headings from results CSV
    for example a total Space heat demand column to be reported in a demand related data frame
    is made up of the sum of each zone's space heat demand from the results CSV file
    
    Args:
        project_dict - dictionary produced from a HEM input JSON file
    '''
    #TODO add unmet demand for space heat, cool, and hot water
    space_headings = [
        'Space heat demand',
        'Space cool demand',
        ]
    headings_dict = {'Space Heat Output': [],
                     'Space Cooling Output': []}
    for z_name in project_dict['Zone'].keys():
        headings_dict['Hot water energy demand'] = ['Hot water energy demand']
        for space_heading in space_headings:
            headings_dict[f'{space_heading} {z_name}'] = [f'{space_heading} {z_name}']
            if f'{space_heading} Total' in headings_dict.keys():
                headings_dict[f'{space_heading} Total'].append(f'{space_heading} {z_name}')
            else:
                headings_dict[f'{space_heading} Total'] = [f'{space_heading} {z_name}']
    if 'SpaceHeatSystem' in project_dict.keys():
        for sys_name in project_dict['SpaceHeatSystem'].keys():
            headings_dict['Space Heat Output'].append(f'Heating system output {sys_name}')
    if 'SpaceCoolSystem' in project_dict.keys():
        for sys_name in project_dict['SpaceCoolSystem'].keys():
            headings_dict['Space Cooling Output'].append(f'Cooling system output {sys_name}')
    
    return headings_dict

def get_demand_df(results_df,project_dict):
    '''
    
    '''
    #TODO-include extra columns for
    #month, day, time, day of week
    columns_dict = get_demand_headings(project_dict)
    demand_results_df = pd.DataFrame(columns = columns_dict.keys())
    for column, results_columns in columns_dict.items():
        demand_results_df[column] = [0.0 for i in range(len(results_df.index))]
        for result_column in results_columns:
            demand_results_df[column] = [x+y for x,y in zip(demand_results_df[column],results_df[result_column])]
    return demand_results_df

def get_temperature_headings(project_dict):
    '''
    returns:
        headings_dict = {
            column name : [ list of dict with keys {column_name, volume} to perform volume weight average from results CSV
                {column_name: ,
                volume: } 
            ]
        }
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
    #TODO- include extra columns for
    #month, day, time, day of week
    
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

def get_energy_consumed_headings(project_dict, results_df):
    '''
    headings_dict = { summary name : [list of columns to sum up from results CSV]}
    '''
    headings_dict = {}
    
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

def get_energy_consumed_df(results_df,project_dict):
    #TODO include extra columns for
    #month, day, time, day of week
    
    columns_dict = get_energy_consumed_headings(project_dict, results_df)
    
    energy_consumed_df = pd.DataFrame(columns = columns_dict.keys())
    for column, results_columns in columns_dict.items():
        energy_consumed_df[column] = [0.0 for i in range(len(results_df.index))]
        for result_column in results_columns:
            energy_consumed_df[column] = [x+y for x,y in zip(energy_consumed_df[column],results_df[result_column])]
    
    return energy_consumed_df

def get_energy_generated_headings(project_dict):
    headings_dict = {'PV Generation':[]}
    if 'OnSiteGeneration' in project_dict.keys():
        for source_name, source_data in project_dict['OnSiteGeneration'].items():
            if source_data['type'] == 'PhotovoltaicSystem':
                headings_dict['PV Generation'].append(source_name)
    return headings_dict

def get_energy_generated_df(results_df,project_dict):
    energy_generated_df = pd.DataFrame(columns = ['PV Generation'])
    energy_generated_df['PV Generation'] = [0.0 for i in range(len(results_df.index))]
    
    if 'OnSiteGeneration' in project_dict.keys():
        for source_name, source_data in project_dict['OnSiteGeneration'].items():
            if source_data['type'] == 'PhotovoltaicSystem':
                energy_generated_df['PV Generation'] = [x+y for x,y in zip(energy_generated_df['PV Generation'],results_df[source_name])]
    return energy_generated_df

def heat_balance_total_add_zones(project_dict, variable, results_df):
    #TODO add error catch if variable doesn't exist
    total = 0
    for zone_name in project_dict['Zone'].keys():
        column = f'{zone_name}: {variable}'
        total += results_df[column].sum()
    return total

def list_heading_options(project_dict):
    headings = []
    headings += list(get_demand_headings(project_dict).keys())
    headings += list(get_temperature_headings(project_dict).keys())
    headings += list(get_energy_consumed_headings(project_dict).keys())
    headings += list(get_energy_generated_headings(project_dict).keys())
    return headings


