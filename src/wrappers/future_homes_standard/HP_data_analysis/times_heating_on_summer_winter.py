import pandas as pd
import numpy as np
import os
from datetime import datetime
import sys
from concurrent.futures import ProcessPoolExecutor
import platform

def get_half_hour_period(timestamp):
    """
    Calculates the half-hour period of the day from a timestamp.

    Parameters:
    - timestamp (str): A datetime string in the format "%Y-%m-%d %H:%M:%S".

    Returns:
    - int: Index of the half-hour period within the day (0 to 47).
    """
    timestamp = datetime.strptime(timestamp, "%Y-%m-%d %H:%M:%S")
    return timestamp.hour * 2 + (timestamp.minute >= 30)

def analyse_file(filepath):
    """
    Processes a CSV file to analyse water heating patterns across summer and winter.

    The function separates data based on predefined summer and winter months,
    calculating the heating on/off status by half-hour period.

    Parameters:
    - filepath (str): Path to the CSV file containing heating data.

    Returns:
    - dict: Contains DataFrames for summer and winter with heating status summaries.
            Returns None if 'Hot_Water_Flow_Temperature' column is missing.
    """
    try:
        with open(filepath, 'r') as file:
            if 'Hot_Water_Flow_Temperature' not in file.readline().strip().split(','):
                print(f"Skipped: {os.path.basename(filepath)} due to missing data")
                return None

        summer_months, winter_months = [5, 6, 7, 9], [11, 12, 1, 2]
        data = pd.read_csv(filepath, usecols=['Timestamp', 'Hot_Water_Flow_Temperature'], dtype={'Timestamp': str, 'Hot_Water_Flow_Temperature': float})
        data['Timestamp'] = pd.to_datetime(data['Timestamp'])

        # Analyse heating patterns for summer and winter
        return {
            'summer': _summarise_heating(data, summer_months),
            'winter': _summarise_heating(data, winter_months)
        }
    except Exception as e:
        print(f"Error in {filepath}: {e}")
        return None

def _summarise_heating(data, months):
    """
    Summarises heating data for given months, calculating on/off status per period.

    Parameters:
    - data (DataFrame): Heating data.
    - months (list): Months to include in the analysis.

    Returns:
    - DataFrame: Summary of heating on/off status by period.
    """
    seasonal_data = data[data['Timestamp'].dt.month.isin(months)]
    seasonal_data['Heating'] = np.where(seasonal_data['Hot_Water_Flow_Temperature'] > 0, 1, 0)
    summary = seasonal_data.groupby('Period')['Heating'].agg(['sum', 'count'])
    summary['HeatingOn'] = (summary['sum'] / summary['count'] > 0.005).astype(int)
    return summary.reset_index()

def check_file_availability(filepath):
    """
    Verifies if a file is accessible and not currently in use.

    Parameters:
    - filepath (str): Path to check.

    Returns:
    - bool: True if accessible, False otherwise.
    """
    try:
        with open(filepath, 'a'):
            return True
    except IOError as e:
        print(f"Access issue with {filepath}: {e}")
        return False

def process_file(filepath):
    """
    Manages the processing of a single CSV file, parallelising the task for efficiency.

    Parameters:
    - filepath (str): File path to process.

    Returns:
    - tuple: Property ID and analysis results, or None if processing fails.
    """
    result = analyse_file(filepath)
    return (os.path.basename(filepath).split('=')[1].split('.')[0], result) if result else None

def append_heating_count_row(df):
    """
    Adds a summary row to the DataFrame with counts of heating on periods.

    Parameters:
    - df (DataFrame): DataFrame to append summary to.

    Returns:
    - DataFrame: Enhanced DataFrame with summary row.
    """
    df_with_count = df.copy()
    df_with_count.loc['HeatingCount'] = df.sum(axis=0)
    return df_with_count

def main(directory_src, directory_output):
    """
    Orchestrates the analysis of heating patterns for summer and winter, saving results.

    Parameters:
    - directory_src (str): Source directory with CSV files.
    - directory_output (str): Destination directory for result CSV files.
    """
    # Setup file paths for output
    summer_output, winter_output = 'summer_heating_times.csv', 'winter_heating_times.csv'
    process_season_data(directory_src, directory_output, summer_output, winter_months)
    process_season_data(directory_src, directory_output, winter_output, summer_months)

def process_season_data(src_dir, output_dir, output_file, months):
    """
    Processes and saves heating data for a specific season.

    Parameters:
    - src_dir (str): Directory with source CSV files.
    - output_dir (str): Directory for saving output.
    - output_file (str): Filename for the season's output.
    - months (list): Months defining the season.
    """
    output_path = os.path.join(output_dir, output_file)
    files = [os.path.join(src_dir, f) for f in os.listdir(src_dir) if f.endswith('.csv')]
    
    results = []
    with ProcessPoolExecutor() as executor:
        for file in files:
            results.append(executor.submit(process_file, file).result())
    
    if results:
        season_df = pd.concat([r[1][season] for r in results if r])
        season_df.to_csv(output_path, index_label='Time period')
        print(f"Data for {season} saved to {output_path}.")

if __name__ == "__main__":
    script_usage = "Usage: python script.py <source_directory> <output_directory>" if platform.system() == "Windows" else "Usage: python3 script.py <source_directory> <output_directory>"
    print(script_usage) if len(sys.argv) != 3 else main(sys.argv[1], sys.argv[2])
