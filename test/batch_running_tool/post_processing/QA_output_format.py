#!/usr/bin/env python3

'''
This script processes output files and produces a csv file
with results formated to populate the QA team phase 1 excel spreadsheet.
'''

import os 
import sys 
import csv 
import json
import pandas as pd

from .post_processing_tools import \
    get_months_start_end_timesteps, get_month_list, \
    get_demand_df, get_temperature_df, get_energy_consumed_df, \
    get_energy_generated_df, heat_balance_total_add_zones


def create_QA_output_format_dataframe():
    columns = ['Run_id','Mean Internal Temperature','Opaque Fabric Element Losses',
                    'Transparent Fabric Element Losses','Ground Fabric Element Losses',
                    'Thermally Controlled Element Losses','Non-Thermally Controlled Element Losses',
                    'Thermal Bridge Losses','Infiltration Losses','Ventilation Losses','Solar Gains',
                    'Internal Gains','Space Heating Demand','Space Heating Energy Use','Unmet Demand',
                    '','Distribution Losses','Primary Pipework Losses', 'Heat Source Output','DHW Demand',
                    'Total DHW Energy Use','','Window Hours Open','Space Cooling Demand','Space Cooling Use',
                    '','Ventilation System','Space/DHW Pumping Energy','Appliances','Cooking','Lighting','',
                    'Ductwork','','','PV Generation','','','','']

    monthly_headers = ['Mean Internal Temperature','Opaque Fabric Element Losses',
                'Transparent Fabric Element Losses','Ground Fabric Element Losses',
                'Thermally Controlled Element Losses','Non-Thermally Controlled Element Losses',
                'Thermal Bridge Losses','Infiltration Losses','Ventilation Losses','Solar Gains',
                'Internal Gains','Space Heating Demand','Space Heating Energy Use']
    
    monthly_columns = []
    for month in get_month_list():
        monthly_columns += [month + ' ' + item for item in monthly_headers]
    columns = columns + monthly_columns
    
    data_frame = pd.DataFrame(columns = columns)
    return data_frame


def postproc_QA_output_format(folderpath):
    postproc_df = create_QA_output_format_dataframe()
    
    run_filenames = [f for f in os.listdir(folderpath) if f.endswith('.json')]
    
    for run_file in run_filenames:
        json_path= os.path.join(folderpath,run_file)
        with open(json_path) as json_file:
            project_dict = json.load(json_file)
        run_id = run_file.split('.')[0]
        results_folder= os.path.join(folderpath, run_id+'__results')
        
        results_filepath = os.path.join(results_folder, run_id+'__core__results.csv')
        results_df = pd.read_csv(results_filepath,skiprows=[1])
        results_df = results_df.astype(float)
        
        #get summary data frames
        demand_df = get_demand_df(results_df,project_dict)
        temperature_df = get_temperature_df(results_df,project_dict)
        energy_consumed_df = get_energy_consumed_df(results_df,project_dict)
        energy_generated_df = get_energy_generated_df(results_df,project_dict)
        
        heat_balance_filepath = os.path.join(results_folder, run_id+'__core__results_heat_balance_external_boundary.csv')
        heat_balance_df = pd.read_csv(heat_balance_filepath,skiprows=[0,1,2,3,5,6])
        heat_balance_df = heat_balance_df.astype(float)
        
        stepping = project_dict['SimulationTime']['step']
        #TODO get that from simulation time module
        months_start_end_timesteps = get_months_start_end_timesteps(stepping)
        
        #create panda series for new row in postproc_df
        new_row = pd.Series({key:0 for key in postproc_df.columns.tolist()})
        #Get annual results
        new_row['Run_id'] = run_id
        
        new_row['Space Heating Energy Use'] = energy_consumed_df['Space Heating Energy Use'].sum()
        new_row['Total DHW Energy Use'] = energy_consumed_df['DHW Energy Use'].sum()
        new_row['Space/DHW Pumping Energy'] = energy_consumed_df['Pumps and Fans Energy Use'].sum()
        new_row['Ventilation System'] = energy_consumed_df['Ventilation Energy Use'].sum()
        new_row['Cooking'] = energy_consumed_df['Cooking Energy Use'].sum()
        new_row['Appliances'] = energy_consumed_df['Appliances Energy Use'].sum()
        new_row['Lighting'] = energy_consumed_df['Lighting Energy Use'].sum()
        
        new_row['Space Heating Demand'] = demand_df['Space heat demand Total'].sum()
        new_row['Heat Source Output'] = demand_df['Space Heat Output'].sum()
        new_row['Space Cooling Demand'] = demand_df['Space cool demand Total'].sum()
        new_row['DHW Demand'] = demand_df['Hot water energy demand'].sum()
        
        new_row['Unmet Demand'] = results_df['_unmet_demand total'].sum()
        new_row['Ductwork'] = results_df['Ductwork gains'].sum()
        
        new_row['PV Generation'] = energy_generated_df['PV Generation'].sum()
        
        new_row['Mean Internal Temperature'] = temperature_df['Internal air temp Average'].mean()
        for month in months_start_end_timesteps.keys():
            current_month_temperature_df = temperature_df.loc[months_start_end_timesteps[month][0]:months_start_end_timesteps[month][1]]
            current_month_demand_df = demand_df.loc[months_start_end_timesteps[month][0]:months_start_end_timesteps[month][1]]
            current_month_energy_use_df = energy_consumed_df.loc[months_start_end_timesteps[month][0]:months_start_end_timesteps[month][1]]
            
            new_row[f'{month} Mean Internal Temperature'] = current_month_temperature_df['Internal air temp Average'].mean()
            new_row[f'{month} Space Heating Demand'] = current_month_demand_df['Space cool demand Total'].sum()
            new_row[f'{month} Space Heating Energy Use'] = current_month_energy_use_df['Space Heating Energy Use'].sum()
        
        
        new_row['Opaque Fabric Element Losses'] = heat_balance_total_add_zones(project_dict, 'opaque_fabric_ext', heat_balance_df) * stepping /1000
        new_row['Transparent Fabric Element Losses'] = heat_balance_total_add_zones(project_dict, 'transparent_fabric_ext', heat_balance_df) * stepping /1000
        new_row['Ground Fabric Element Losses'] = heat_balance_total_add_zones(project_dict, 'ground_fabric_ext', heat_balance_df) * stepping /1000
        new_row['Thermally Controlled Element Losses'] = heat_balance_total_add_zones(project_dict, 'ZTC_fabric_ext', heat_balance_df) * stepping /1000
        new_row['Non-Thermally Controlled Element Losses'] = heat_balance_total_add_zones(project_dict, 'ZTU_fabric_ext', heat_balance_df) * stepping /1000
        new_row['Thermal Bridge Losses'] = heat_balance_total_add_zones(project_dict, 'thermal_bridges', heat_balance_df) * stepping /1000
        new_row['Infiltration Losses'] = heat_balance_total_add_zones(project_dict, 'infiltration', heat_balance_df) * stepping /1000
        new_row['Ventilation Losses'] = heat_balance_total_add_zones(project_dict, 'ventilation', heat_balance_df) * stepping /1000
        new_row['Solar Gains'] = heat_balance_total_add_zones(project_dict, 'solar gains', heat_balance_df) * stepping /1000 
        new_row['Internal Gains'] = heat_balance_total_add_zones(project_dict, 'internal gains', heat_balance_df) * stepping /1000
        
        for month in months_start_end_timesteps.keys():
            current_month_heat_balance_df = heat_balance_df.loc[months_start_end_timesteps[month][0]:months_start_end_timesteps[month][1]]
            #get monthly heat balance results
            new_row[f'{month} Solar Gains'] = \
                heat_balance_total_add_zones(project_dict, 'solar gains', current_month_heat_balance_df) * stepping /1000 
            new_row[f'{month} Internal Gains'] = \
                heat_balance_total_add_zones(project_dict, 'internal gains', current_month_heat_balance_df) * stepping /1000
            #new_row[month + ' ' + ]        = heat_balance_total_add_zones(project_dict, 'heating or cooling system gains', current_month_df) / 2000
            new_row[f'{month} Thermal Bridge Losses'] = \
                heat_balance_total_add_zones(project_dict, 'thermal_bridges', current_month_heat_balance_df) * stepping /1000
            new_row[f'{month} Ventilation Losses'] = \
                heat_balance_total_add_zones(project_dict, 'ventilation', current_month_heat_balance_df) * stepping /1000
            new_row[f'{month} Infiltration Losses'] = \
                heat_balance_total_add_zones(project_dict, 'infiltration', current_month_heat_balance_df) * stepping /1000
            new_row[f'{month} Opaque Fabric Element Losses'] = \
                heat_balance_total_add_zones(project_dict, 'opaque_fabric_ext', current_month_heat_balance_df) * stepping /1000
            new_row[f'{month} Transparent Fabric Element Losses'] = \
                heat_balance_total_add_zones(project_dict, 'transparent_fabric_ext', current_month_heat_balance_df) * stepping /1000
            new_row[f'{month} Ground Fabric Element Losses'] = \
                heat_balance_total_add_zones(project_dict, 'ground_fabric_ext', current_month_heat_balance_df) * stepping /1000
            new_row[f'{month} Thermally Controlled Element Losses'] = \
                heat_balance_total_add_zones(project_dict, 'ZTC_fabric_ext', current_month_heat_balance_df) * stepping /1000
            new_row[f'{month} Non-Thermally Controlled Element Losses'] = \
                heat_balance_total_add_zones(project_dict, 'ZTU_fabric_ext', current_month_heat_balance_df) * stepping /1000
        
        postproc_df = postproc_df.append(new_row, ignore_index = True)
    
    csv_out_filepath = os.path.join(folderpath,'results_QA_format.csv')
    columns_order = create_QA_output_format_dataframe().columns.tolist()
    postproc_df = postproc_df.reindex(columns = columns_order)
    postproc_df.to_csv(csv_out_filepath, index=True)
