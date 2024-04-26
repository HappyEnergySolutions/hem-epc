#!/usr/bin/env python3

'''
This post-processing scripts performs the following statistical analysis on
a list of test runs (with unique IDs) pairs:
    % change for the following metrics
        Annual_SH_Demand,
        Annual_HW_Demand,
        Annual_Ventilation_kWh,
        Annual_Lighting_kWh,
        Annual_Pump/Fan_kWh,
        Annual_PV_Generation,
    CV(RMSE), NMBE, RMSE, MAE on the following metrics:
        Monthly_Average_Air_Temp 
        week profiles for a typical winter week, spring week 
        and summer week for the following metrics:
            Average_Winter_Week_Op_Temp
            Average_Spring_Week_Op_Temp
            Average_Summer_Week_Op_Temp
            Average_Winter_Week_Air_Temp
            Average_Spring_Week_Air_Temp
            Average_Summer_Week_Air_Temp
            Total_Winter_Week_Heat_Output
            Total_Spring_Week_Heat_Output
            Total_Summer_Week_Heat_Output
            Total_Winter_Week_Cooling_Output
            Total_Spring_Week_Cooling_Output
            Total_Summer_Week_Cooling_Output
'''

import os
import sys
import csv
import json
import pandas as pd
from itertools import combinations, permutations
import numpy as np
from math import sqrt

from .post_processing_tools import expand_results_df
from .format_dates import convert_timestep_to_datetime, \
    typical_winter_week, typical_summer_week, typical_transition_week


def create_statistical_tests_df(folderpath):
    '''
    This function creates an empty data frame where columns are organised
    to collect data for relevant key metrics of the statistical analysis script.

    Args:
        folderpath - folder path to the input JSON and results folder created
                     via the batch_tool script.
    '''
    # FIXME: change this function to create column names only (or MultiIndex object)
    columns = [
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
    # loop through runs to collect all zone names available
    run_filenames = [f for f in os.listdir(folderpath) if f.endswith('.json')]
    for run_file in run_filenames:
        json_path = os.path.join(folderpath, run_file)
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

    statistical_test_df = pd.DataFrame(columns=columns)

    return statistical_test_df


def create_statistical_tests_dfs(folderpath, months=12, ts_in_week=336):
    """
    Creates empty MultiIndex DataFrames that will hold data for relevant key
    metrics of the statistical analysis script.

    Args:
        folderpath - folder path to the input JSON and results folder created
                     via the batch_tool script.
        months - number of months needed for monthly average air temp
    """
    annual_mi, month_mi, week_mi, zone_mi = \
        create_statistical_tests_df_columns(folderpath=folderpath, months=months)

    annual_arr, month_arr, week_arr, zone_arr = \
        create_statistical_tests_arrays(annual_mi, week_mi, month_mi, zone_mi, ts_in_week=ts_in_week)

    annual_df = pd.DataFrame([annual_arr], columns=annual_mi)
    month_df = pd.DataFrame([month_arr], columns=month_mi)
    week_df = pd.DataFrame(week_arr, columns=week_mi, index=np.arange(ts_in_week))
    zone_df = pd.DataFrame(zone_arr, columns=zone_mi, index=np.arange(ts_in_week))

    return annual_df, month_df, week_df, zone_df


def create_statistical_tests_df_columns(folderpath, months=12):
    """
    This function creates MultiIndex column names for DataFrames that will hold
    data for relevant key metrics of the statistical analysis script.

    Args:
        folderpath - folder path to the input JSON and results folder created
                     via the batch_tool script.
        months - number of months needed for monthly average air temp
    """

    all_vars = get_statistical_df_vars(folderpath=folderpath, months=months)

    annual_cols = list(zip(np.repeat(all_vars['run_ids'], len(all_vars['annual_vars'])),
                           np.tile(all_vars['annual_vars'], len(all_vars['run_ids']))))
    annual_mi = pd.MultiIndex.from_tuples(annual_cols, names=['RunID', 'Variable'])

    monthly_cols = list(zip(np.repeat(all_vars['run_ids'], len(all_vars['month_vars'])),
                            np.tile(all_vars['month_vars'], len(all_vars['run_ids']))))
    month_mi = pd.MultiIndex.from_tuples(monthly_cols, names=['RunID', 'Month'])

    week_cols = []
    for run in all_vars['run_ids']:
        for var in all_vars['week_vars']:
            for week in all_vars['weeks']:
                week_cols.append((run, var, week))
    week_mi = pd.MultiIndex.from_tuples(week_cols, names=['RunID', 'Variable', 'Week'])

    # loop through runs to collect all zone names available
    zone_cols = []
    for run_id in all_vars['run_ids']:
        json_path = os.path.join(folderpath, run_id + '.json')
        with open(json_path) as json_file:
            project_dict = json.load(json_file)
        for var in all_vars['zone_vars']:
            for zone_name in list(project_dict['Zone'].keys()):
                for week in all_vars['weeks']:
                    zone_cols.append((run_id, var, zone_name, week))
    zone_mi = pd.MultiIndex.from_tuples(zone_cols, names=['RunID', 'Variable', 'Zone', 'Week'])

    return annual_mi, month_mi, week_mi, zone_mi


def create_statistical_tests_arrays(annual_mi, week_mi, month_mi, zone_mi, ts_in_week=336):
    """
    This function creates empty arrays to hold data for relevant key metrics of
    the statistical analysis script.

    Args:
        folderpath - folder path to the input JSON and results folder created
                     via the batch_tool script.
        months - number of months needed for monthly average air temp
    """
    annual_arr = np.full(annual_mi.shape, fill_value=np.nan)
    month_arr = np.full(month_mi.shape, fill_value=np.nan)
    week_arr = np.full((ts_in_week, week_mi.shape[0]), fill_value=np.nan)
    zone_arr = np.full((ts_in_week, zone_mi.shape[0]), fill_value=np.nan)

    return annual_arr, month_arr, week_arr, zone_arr


def get_statistical_df_vars(folderpath, months):
    """

    """
    run_filepaths = [f for f in os.listdir(folderpath) if f.endswith('.json')]
    run_ids = [f.split('.')[0] for f in run_filepaths]

    annual_vars = ['Annual_SH_Demand', 'Annual_HW_Demand',
                   'Annual_Ventilation_kWh', 'Annual_Lighting_kWh',
                   'Annual_Pump/Fan_kWh', 'Annual_PV_Generation']

    month_vars = [f'Month{m}_Average_Air_Temp' for m in np.arange(1, months + 1)]

    week_vars = ['Average_Op_Temp', 'Average_Air_Temp',
                 'Total_Heat_Output', 'Total_Cooling_Output']
    weeks = ['Winter_Week', 'Spring_Week',
             'Summer_Week']

    zone_vars = ['Op_Temp', 'Air_Temp']

    all_vars = {'run_filepaths': run_filepaths,
                'run_ids': run_ids,
                'annual_vars': annual_vars,
                'month_vars': month_vars,
                'week_vars': week_vars,
                'weeks': weeks,
                'zone_vars': zone_vars}

    return all_vars


def variable_maps():
    """

    """
    annual_map = {'Annual_SH_Demand': 'Space heat demand Total',
                  'Annual_HW_Demand': 'Hot water energy demand',
                  'Annual_Ventilation_kWh': 'Ventilation system',
                  'Annual_Lighting_kWh': 'Lighting Energy Use',
                  'Annual_Pump/Fan_kWh': 'Pumps and Fans Energy Use',
                  'Annual_PV_Generation': 'PV Generation'}

    month_map = {'_Average_Air_Temp': 'Internal air temp Average'}

    week_map = {'Average_Op_Temp': 'Operative temp Average',
                'Average_Air_Temp': 'Internal air temp Average',
                'Total_Heat_Output': 'Space Heat Output',
                'Total_Cooling_Output': 'Space Cooling Output'}

    zone_map = {'Op_Temp': 'Operative temp ',
                'Air_Temp': 'Internal air temp '}

    return annual_map, month_map, week_map, zone_map


def statistical_tests_raw_data_df(folderpath):
    '''
    Collects output data for relevant metrics from each test run
    to perform statistical analysis.

    Args:
        folderpath - folder path to the input JSON and results folder created
                     via the batch_tool script.
    '''
    idx = pd.IndexSlice
    statistical_df_vars = get_statistical_df_vars(folderpath=folderpath, months=12)
    annual_df, monthly_df, week_df, zone_df = \
        create_statistical_tests_dfs(folderpath=folderpath)
    annual_map, month_map, week_map, zone_map = variable_maps()
    run_filenames = [f for f in os.listdir(folderpath) if f.endswith('.json')]

    for run_file in run_filenames:
        json_path = os.path.join(folderpath, run_file)
        with open(json_path) as json_file:
            project_dict = json.load(json_file)
        RunID = run_file.split('.')[0]
        results_folder = os.path.join(folderpath, RunID + '__results')

        results_filepath = os.path.join(results_folder, RunID + '__core__results.csv')
        results_df = pd.read_csv(results_filepath, skiprows=[1])
        results_df = results_df.astype(float)
        # expand results df with additional summary columns such as whole dwelling totals etc.
        results_df = expand_results_df(results_df, project_dict)
        results_df.to_csv(os.path.join(folderpath, 'all_results_dataframe.csv'))

        # Get annual results
        annual_df.loc[:, (RunID, list(annual_map.keys()))] = \
            results_df.loc[:, list(annual_map.values())].sum(axis=0).values

        # Get month results
        # Over-engineered for just one variable but works if you want to add another
        monthly_df.loc[:, idx[RunID,
        [f'Month{m}' + '_Average_Air_Temp'
         for m in range(1, 13)
         for k in list(month_map.keys())]]] = \
            np.vstack(
                results_df.groupby(
                    by=results_df['datetime'].dt.month).agg('mean')[list(month_map.values())].loc[range(1, 13)].values.T
            ).flatten()

        # Get typical weeks profiles
        weeks = {
            "Winter_Week": typical_winter_week,
            "Spring_Week": typical_transition_week,
            "Summer_Week": typical_summer_week
        }
        for week_name, week_number in weeks.items():
            week_df.loc[:, idx[RunID, list(week_map.keys()), week_name]] = \
                results_df[results_df['datetime'].dt.isocalendar().week == week_number][list(week_map.values())].values

            # Get weekly profiles by zone
            for zone_name in project_dict['Zone'].keys():
                zone_df.loc[:, idx[RunID, list(zone_map.keys()), zone_name, week_name]] = \
                    results_df[results_df['datetime'].dt.isocalendar().week == week_number][
                        [z + zone_name for z in list(zone_map.values())]].values

    return annual_df, monthly_df, week_df, zone_df


def get_row_pairs(config_dict, raw_data_df):
    '''
    Creates a list of test run pairs to perform statistical analysis.
    It will compare two runs of same variation code
    for example, if the config is set up as:
        run1 : {package: [var1, var2]},
        run2 : {package: [var1, var2]}
    The function will pair run1_0 with run2_0 and run1_1 with run2_1.

    WARNING: This function is reliant on having test runs specified
    with a same number of variations and with variations specified
    in an order that is coherent for all runs.

    Args:
        config_dict - dictionary created from batch_tool input
                      configuration JSON file.
        raw_data_df - dataframe holding output data for
                      relevant metrics from each test run.

    Returns:
        row_pairs - list of test run pairs
    '''
    # TODO the pairing of runs for the statistical analysis
    # was designed for the zone tests. We should think of other
    # combinations we may want in future and set them up as optional flags.
    row_pairs = []
    run_names = [run_name for run_name in config_dict.keys()]
    config_ids = ['_' + str(run_id.split('_')[-1]) for run_id in raw_data_df['RunID'].tolist()]
    # convert to list to a dict and back to a list to avoid storing duplicates
    config_ids = list(dict.fromkeys(config_ids))
    run_name_pairs = list(combinations(run_names, 2))
    for config_id in config_ids:
        for run_name_pair in run_name_pairs:
            row_pairs.append([i + config_id for i in run_name_pair])
    return row_pairs


def get_run_comparison_pairs(config_dict):
    '''
    Creates a list of test run pairs to perform statistical analysis.
    It will compare two runs of same variation code
    for example, if the config is set up as:
        run1 : {package: [var1, var2]},
        run2 : {package: [var1, var2]}
    The function will pair run1_0 with run2_0 and run1_1 with run2_1.

    WARNING: This function is reliant on having test runs specified
    with a same number of variations and with variations specified
    in an order that is coherent for all runs.

    Args:
        config_dict - dictionary created from batch_tool input
                      configuration JSON file.
        raw_data_df - dataframe holding output data for
                      relevant metrics from each test run.

    Returns:
        row_pairs - list of test run pairs
    '''
    # TODO the pairing of runs for the statistical analysis
    # was designed for the zone tests. We should think of other
    # combinations we may want in future and set them up as optional flags.
    row_pairs = []
    run_names = [run_name for run_name in config_dict.keys()]
    row_pairs = list(permutations(run_names))
    return row_pairs


def populate_statistical_tests_df(raw_data_df, row_pairs):
    """
    Performs statistical analysis on a set of test run results,
    given a list of test runs pairs to compare.

    Args:
        raw_data_df - dataframe holding raw output results for key metrics
                      on which to perform statistical tests.
        row_pairs   - list of test run pairs on which to perform
                      statistical analysis.

    Returns:
        stat_analysis_df - dataframe with same structure as raw_data_df
                           but which holds statistical test results.
    """

    idx = pd.IndexSlice

    if raw_data_df.shape[0] == 1:
        stat_analysis_sers = []

        for row_pair in row_pairs:
            # from the row data, collect the indexes of the relevant runs to compare
            # i.e. which lines of raw data we will compare
            index_0 = raw_data_df.loc[0, idx[row_pair[0], :, :]].index
            index_1 = raw_data_df.loc[0, idx[row_pair[1], :, :]].index
            # loop through each column of the raw data data frame (i.e. through each run results)

            perc_change = (raw_data_df.loc[:, index_0].droplevel(0, axis=1) -
                           raw_data_df.loc[:, index_1].droplevel(0, axis=1)) \
                          / raw_data_df.loc[:, index_0].droplevel(0, axis=1)
            perc_change = perc_change.rename(columns={var: var + ' % change' for var in perc_change.columns},
                                             index={perc_change.index.values[0]: row_pair[0] + ' and ' + row_pair[1]})
            # Turn into a series
            perc_change = perc_change.squeeze(axis=0)

            stat_analysis_sers.append(perc_change)

        stat_analysis_df = pd.concat(stat_analysis_sers, axis=1)

        return stat_analysis_df

    elif raw_data_df.shape[0] > 1:
        # empty list for collecting stats dfs for each comparison
        comp_dfs = []

        for row_pair in row_pairs:
            if raw_data_df.columns.nlevels == 3:
                prof_0 = raw_data_df.loc[:, idx[row_pair[0], :, :]].droplevel(0, axis=1)
                prof_1 = raw_data_df.loc[:, idx[row_pair[1], :, :]].droplevel(0, axis=1)
            elif raw_data_df.columns.nlevels == 4:
                prof_0 = raw_data_df.loc[:, idx[row_pair[0], :, :, :]].droplevel(0, axis=1)
                prof_1 = raw_data_df.loc[:, idx[row_pair[1], :, :, :]].droplevel(0, axis=1)

            prof_diff = prof_0 - prof_1
            prof_diff_squared = prof_diff ** 2

            # CV(RMSE)
            cv_RMSE = np.sqrt(prof_diff_squared.mean(axis=0)) / ((prof_0.mean(axis=0) + prof_1.mean(axis=0)) / 2)
            cv_RMSE.index = pd.MultiIndex.from_product(cv_RMSE.index.levels + [['CV(RMSE)']],
                                                         names=list(cv_RMSE.index.names) + ['Stat'])
            # NMBE
            NMBE = prof_diff.mean(axis=0) / ((prof_0.mean(axis=0) + prof_1.mean(axis=0)) / 2)
            NMBE.index = pd.MultiIndex.from_product(NMBE.index.levels + [['NMBE']],
                                                      names=list(NMBE.index.names) + ['Stat'])
            # RMSE
            RMSE = np.sqrt(prof_diff_squared.mean(axis=0))
            RMSE.index = pd.MultiIndex.from_product(RMSE.index.levels + [['RMSE']],
                                                      names=list(RMSE.index.names) + ['Stat'])
            # MAE - I added the np.abs here to absolute it, please check.
            MAE = np.abs(prof_diff.mean(axis=0))
            MAE.index = pd.MultiIndex.from_product(MAE.index.levels + [['MAE']],
                                                     names=list(MAE.index.names) + ['Stat'])

            all_row_pair_stat = \
                pd.concat(objs=[cv_RMSE, NMBE, RMSE, MAE], axis=0)

            all_row_pair_stat = all_row_pair_stat.rename(row_pair[0] + ' and ' + row_pair[1])

            comp_dfs.append(all_row_pair_stat)

        stats_analysis_df = pd.concat(comp_dfs, axis=1)

        return stats_analysis_df


def statistical_analysis(folderpath,
                         config_dict):
    """
    Calls upon relevant functions from the module to
    perform statistical analysis and publish results and
    raw data in CSV files.

    Args:
        folderpath  - folder path to the input JSON and results folder created
                      via the batch_tool script.
        config_dict - dictionary created from batch_tool input
                      configuration JSON file.
    """
    annual_df, month_df, week_df, zone_df = statistical_tests_raw_data_df(folderpath)
    # Define the column pairs to compare
    # raw_data_df = pd.DataFrame(data = [["DE_SH_bi_z1_21_z2_off_0", 1,3],["DE_SH_bi_z1_21_z2_16_0",2,4]],
    #                            columns=['RunID', 'A', 'B'])
    # row_pairs = get_row_pairs(config_dict, raw_data_df)
    row_pairs = get_run_comparison_pairs(config_dict=config_dict)

    annual_stat_analysis_df = populate_statistical_tests_df(annual_df, row_pairs)
    month_stat_analysis_df = populate_statistical_tests_df(month_df, row_pairs)
    week_stat_analysis_df = populate_statistical_tests_df(week_df, row_pairs)
    zone_stat_analysis_df = populate_statistical_tests_df(zone_df, row_pairs)

    # saved transposed dfs to CSV
    print(folderpath+'/annual_statistical_results.csv')
    annual_stat_analysis_df.T.to_csv(folderpath+'/annual_statistical_results.csv')
    month_stat_analysis_df.T.to_csv(folderpath+'/month_statistical_results.csv')
    week_stat_analysis_df.T.to_csv(folderpath+'/week_statistical_results.csv')
    zone_stat_analysis_df.T.to_csv(folderpath+'/zone_statistical_results.csv')

    # write full results data frame to csv
    # temp_df = create_statistical_tests_df(folderpath)
    # columns_order = temp_df.columns.tolist()
    # raw_data_df = raw_data_df.reindex(columns=columns_order)
    # data_frame_csv = raw_data_df.transpose()
    # data_frame_csv.to_csv(os.path.join(folderpath, 'statistical_raw_dataframe.csv'))
