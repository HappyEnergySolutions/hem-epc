#!/usr/bin/env python3

'''
TODO description of the module
'''

import os 
import sys 
import csv 
import json
import pandas as pd
from itertools import combinations
import numpy as np
from math import sqrt

from .post_processing_tools import \
    get_months_start_end_timesteps, get_month_list, \
    get_typ_weeks_start_end_timesteps, \
    get_demand_df, get_temperature_df, get_energy_consumed_df, \
    get_energy_generated_df, heat_balance_total_add_zones


def create_statistical_tests_df(folderpath):
    columns=[
        'RunID',
        'Annual_SH_Demand',
        'Annual_HW_Demand',
        'Annual_Ventilation_kWh',
        'Annual_Lighting_kWh',
        'Annual_Pump/Fan_kWh',
        'Annual_PV_Generation',
        'Monthly_Average_Air_Temp',
        'Average_Winter_Week_Op_Temp',
        'Average_Spring_Week_Op_Temp',
        'Average_Summer_Week_Op_Temp',
        'Average_Winter_Week_Air_Temp',
        'Average_Spring_Week_Air_Temp',
        'Average_Summer_Week_Air_Temp',
        'Total_Winter_Week_Heat_Output',
        'Total_Spring_Week_Heat_Output',
        'Total_Summer_Week_Heat_Output',
        'Total_Winter_Week_Cooling_Output',
        'Total_Spring_Week_Cooling_Output',
        'Total_Summer_Week_Cooling_Output',
        ]
    #loop through runs 
    run_filenames = [f for f in os.listdir(folderpath) if f.endswith('.json')]
    for run_file in run_filenames:
        json_path= os.path.join(folderpath,run_file)
        with open(json_path) as json_file:
            project_dict = json.load(json_file)
        
        for zone_name in project_dict['Zone'].keys():
            extra_columns = [
                f'{zone_name}_Winter_Week_Op_Temp',
                f'{zone_name}_Spring_Week_Op_Temp',
                f'{zone_name}_Summer_Week_Op_Temp',
                f'{zone_name}_Winter_Week_Air_Temp',
                f'{zone_name}_Spring_Week_Air_Temp',
                f'{zone_name}_Summer_Week_Air_Temp',
                f'{zone_name}_Winter_Week_Heat_Output',
                f'{zone_name}_Spring_Week_Heat_Output',
                f'{zone_name}_Summer_Week_Heat_Output',
                f'{zone_name}_Winter_Week_Cooling_Output',
                f'{zone_name}_Spring_Week_Cooling_Output',
                f'{zone_name}_Summer_Week_Cooling_Output'
                ]
            
            existing_items = set(columns)
            columns = columns + [item for item in extra_columns if item not in existing_items]
    
    statistical_test_df = pd.DataFrame(columns = columns)
    
    return statistical_test_df


def statistical_tests_raw_data_df(folderpath):
    statistical_test_df = create_statistical_tests_df(folderpath)
    
    run_filenames = [f for f in os.listdir(folderpath) if f.endswith('.json')]
    
    for run_file in run_filenames:
        json_path= os.path.join(folderpath,run_file)
        with open(json_path) as json_file:
            project_dict = json.load(json_file)
        RunID = run_file.split('.')[0]
        results_folder= os.path.join(folderpath, RunID+'__results')
        
        results_filepath = os.path.join(results_folder, RunID+'__core__results.csv')
        results_df = pd.read_csv(results_filepath,skiprows=[1])
        results_df = results_df.astype(float)
        
        #get summary data frames
        demand_df = get_demand_df(results_df,project_dict)
        temperature_df = get_temperature_df(results_df,project_dict)
        energy_consumed_df = get_energy_consumed_df(results_df,project_dict)
        energy_generated_df = get_energy_generated_df(results_df,project_dict)
        
        stepping = project_dict['SimulationTime']['step']
        months_start_end_timesteps = get_months_start_end_timesteps(stepping)
        months = list(months_start_end_timesteps.keys())
        weeks_start_end_timesteps = get_typ_weeks_start_end_timesteps(stepping)
        weeks = list(weeks_start_end_timesteps.keys())
        
        #create panda series for new row in statistical_test_df
        new_row = pd.Series({key:0 for key in statistical_test_df.columns.tolist()})
        
        #Get annual results
        new_row['RunID'] = RunID
        new_row['Annual_HW_Demand'] = demand_df['Hot water energy demand'].sum()
        new_row['Annual_Ventilation_kWh'] = energy_consumed_df['Ventilation Energy Use'].sum()
        new_row['Annual_Lighting_kWh'] = energy_consumed_df['Lighting Energy Use'].sum()
        new_row['Annual_PV_Generation'] = energy_generated_df['PV Generation'].sum()
        new_row['Annual_SH_Demand'] = demand_df['Space heat demand Total'].sum()
        new_row['Annual_Pump/Fan_kWh'] = energy_consumed_df['Pumps and Fans Energy Use'].sum()
        
        new_row['Monthly_Average_Air_Temp'] = []
        for month in months:
            current_month_temperature_df = temperature_df.loc[months_start_end_timesteps[month][0]:months_start_end_timesteps[month][1]]
            new_row['Monthly_Average_Air_Temp'].append(current_month_temperature_df['Internal air temp Average'].mean())
        
        for week in weeks:
            current_week_temperature_df = temperature_df.loc[weeks_start_end_timesteps[week][0]:weeks_start_end_timesteps[week][1]]
            current_week_demand_df = demand_df.loc[weeks_start_end_timesteps[week][0]:weeks_start_end_timesteps[week][1]]
            
            new_row[f'Average_{week}_Op_Temp'] = current_week_temperature_df['Operative temp Average'].tolist()
            new_row[f'Average_{week}_Air_Temp'] = current_week_temperature_df['Internal air temp Average'].tolist()
            
            new_row[f'Total_{week}_Heat_Output'] = current_week_demand_df['Space Heat Output'].tolist()
            new_row[f'Total_{week}_Cooling_Output'] = current_week_demand_df['Space Cooling Output'].tolist()
            
            for zone_name in project_dict['Zone'].keys():
                new_row[f'{zone_name}_{week}_Op_Temp'] = current_week_temperature_df['Operative temp Average'].tolist()
                new_row[f'{zone_name}_{week}_Air_Temp'] = current_week_temperature_df['Internal air temp Average'].tolist()
            
        statistical_test_df = statistical_test_df.append(new_row, ignore_index = True)

    return statistical_test_df


def statistical_analysis(folderpath, config_dict):
    
    raw_data_df = statistical_tests_raw_data_df(folderpath)
    #perform statistical tests on data frame
    stat_analysis_df = pd.DataFrame()
    
    # Define the column pairs to compare
    #TODO the pairing of runs for the statistical analysis
    #will compare two runs of same variation code
    #for example the config is set up as:
    #run1 : {package: [var1, var2]},
    #run2 : {package: [var1, var2]}
    #the code will compare run1_0 with run2_0, and run1_1 with run2_1
    #this is bespoke for the zone tests
    #it is reliant on having runs specified with a same number of variations
    #and with variations specified in an order that is coherent for all runs
    #we should think of other combinations we may want in future
    #and set them up as optional flags
    row_pairs = []
    run_names = [run_name for run_name in config_dict.keys()]
    
    config_ids = ['_'+str(run_id.split('_')[-1]) for run_id in raw_data_df['RunID'].tolist()]
    config_ids = list(dict.fromkeys(config_ids))
    run_name_pairs = list(combinations(run_names,2))
    for config_id in config_ids:
        for run_name_pair in run_name_pairs:
            row_pairs.append([i+config_id for i in run_name_pair])
    
    for row_pair in row_pairs:
        #initialise the new row that will collect the stats results
        stat_analysis_new_row = {}
        #from the row data, collect the indexes of the relevant runs to compare
        #i.e. which lines of raw data we will compare
        index_1 = raw_data_df[raw_data_df['RunID']==row_pair[0]].index[0]
        index_2 = raw_data_df[raw_data_df['RunID']==row_pair[1]].index[0]
        #loop through each column of the raw data data frame (i.e. through each run results)
        for col in raw_data_df.columns.tolist():
            if col == 'RunID':
                #first populate the RunID column with the RunIDs that are compared
                stat_analysis_new_row['RunID'] = row_pair[0]+' and '+row_pair[1]
            elif not isinstance(raw_data_df.at[0,col],list):
                #for other columns, check if the data is not a list
                #in which case we do a simple comparison of what has changes between the two runs
                if raw_data_df.at[index_1,col] != 0.0:
                    stat_analysis_new_row[f'{col} % change'] = \
                        (raw_data_df.at[index_1,col] - raw_data_df.at[index_2,col]) \
                        /raw_data_df.at[index_1,col]
                else:
                    stat_analysis_new_row[f'{col} % change'] = 'Nan'
            else:
                #otherwise, if the column contains a list i.e. a weekly or monthly profile
                #we calculate the following metrics CV(RMSE), NMBE, RMSE, MAE
                profile_1 = raw_data_df.at[index_1,col]
                profile_2 = raw_data_df.at[index_2,col]
                
                if np.mean(profile_2) != 0.0 and np.mean(profile_1) != 0.0:
                    diff_list = [item1 - item2 for item1, item2 in zip(profile_1, profile_2)]
                    diff_squared_list = [item**2 for item in diff_list]
                    #CV(RMSE)
                    cv_RMSE = sqrt(np.mean(diff_squared_list))/((np.mean(profile_1)+np.mean(profile_2))/2)
                    stat_analysis_new_row[f'{col} CV(RMSE)'] = cv_RMSE
                    #NMBE
                    NMBE = np.mean(diff_list)/((np.mean(profile_1)+np.mean(profile_2))/2)
                    stat_analysis_new_row[f'{col} NMBE'] = NMBE
                    #RMSE
                    RMSE = sqrt(np.mean(diff_squared_list))
                    stat_analysis_new_row[f'{col} RMSE'] = RMSE
                    #MAE
                    MAE = np.mean(diff_list)
                    stat_analysis_new_row[f'{col} MAE'] = MAE
                else:
                    stat_analysis_new_row[f'{col} CV(RMSE)'] = 'Nan'
                    stat_analysis_new_row[f'{col} NMBE'] = 'Nan'
                    stat_analysis_new_row[f'{col} RMSE'] = 'Nan'
                    stat_analysis_new_row[f'{col} MAE'] = 'Nan'
        
        new_row_df = pd.DataFrame([stat_analysis_new_row]) #convert new row to pandas dataframe
        if stat_analysis_df.empty:
            stat_analysis_df = pd.DataFrame(columns = list(stat_analysis_new_row.keys()))
        stat_analysis_df = pd.concat([stat_analysis_df,new_row_df], axis=0, ignore_index=True) #concat new row to end of results output data frame
    
    data_frame_csv = stat_analysis_df.transpose()
    data_frame_csv.to_csv(os.path.join(folderpath,'statistical_results.csv'))
    
    #write full results data frame to csv
    temp_df =  create_statistical_tests_df(folderpath)
    columns_order = temp_df.columns.tolist()
    raw_data_df = raw_data_df.reindex(columns = columns_order)
    data_frame_csv = raw_data_df.transpose()
    data_frame_csv.to_csv(os.path.join(folderpath,'statistical_raw_dataframe.csv'))



