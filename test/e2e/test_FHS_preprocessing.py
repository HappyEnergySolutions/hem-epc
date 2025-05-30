import json
import os
import shutil
import subprocess
import sys

import pytest


this_dir = os.path.dirname(os.path.abspath(__file__))
root_dir = os.path.dirname(os.path.dirname(this_dir))
hem_path = os.path.join(root_dir, "src", "hem.py")
demo_files_dir = os.path.join(root_dir, "test", "demo_files")
cibse_path = os.path.join(demo_files_dir, "London_weather_CIBSE_format.csv")
tariff_path = os.path.join(demo_files_dir, "tariff_data_25-06-2024.csv")
fhs_demo_files_dir = os.path.join(demo_files_dir, "wrappers", "future_homes_standard")

fhs_demo_files = [
    "demo_FHS.json",
    "demo_FHS_with_setback.json",
    "demo_FHS_U_values.json",
    "demo_FHS_heat_battery.json",
    "demo_FHS_storage_tank_held_at_setpnt.json",
    "demo_FHS_smart_hot_water_tank.json",
    "demo_FHS_point_of_use_water_heating.json",
    "demo_FHS_multiple_intermittent_MEV.json",
    "demo_FHS_hp_with_buffer_tank.json",
    "demo_FHS_hp_with_advancedstart.json",
    "demo_FHS_default_hw_sched_heatinghours.json",
    "demo_FHS_default_hw_sched_allday.json",
    "demo_FHS_bottomup.json",
    "demo_FHS_bottomup_loadshifting.json",
]


@pytest.mark.parametrize("filename", fhs_demo_files)
def test_demo_file_passes(filename: str):
    fhs_demo_file_path = os.path.join(fhs_demo_files_dir, filename)
    temp_dir = os.path.join(this_dir, "test_FHS_preprocessing_outputs")
    os.makedirs(temp_dir, exist_ok=True)
    shutil.copy(fhs_demo_file_path, temp_dir)
    try:
        input_path = os.path.join(temp_dir, filename)
        result = subprocess.run(
            [
                sys.executable,
                hem_path,
                input_path,
                "--tariff-file",
                tariff_path,
                "--CIBSE-weather-file",
                cibse_path,
                "--future-homes-standard",
                "--preprocess-only",
            ],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, result.stderr
    finally:
        shutil.rmtree(temp_dir)


def test_invalid_file_errors():
    fhs_demo_file_path = os.path.join(fhs_demo_files_dir, "demo_FHS.json")
    temp_dir = os.path.join(this_dir, "test_FHS_preprocessing_outputs")
    os.makedirs(temp_dir, exist_ok=True)
    try:
        with open(fhs_demo_file_path, "r") as demo_file:
            project_dict = json.load(demo_file)
        project_dict.pop("NumberOfBedrooms")
        input_path = os.path.join(temp_dir, "invalid_FHS.json")
        with open(input_path, "w") as invalid_file:
            json.dump(project_dict, invalid_file, indent=2)
        result = subprocess.run(
            [
                sys.executable,
                hem_path,
                input_path,
                "--tariff-file",
                tariff_path,
                "--CIBSE-weather-file",
                cibse_path,
                "--future-homes-standard",
                "--preprocess-only",
            ],
            capture_output=True,
            text=True,
        )
        assert result.returncode != 0, "Expected schema to fail validation"
    finally:
        shutil.rmtree(temp_dir)
