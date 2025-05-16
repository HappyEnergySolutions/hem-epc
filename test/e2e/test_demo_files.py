import os
import platform
import sys

import pytest

from hem import CIBSE_weather_data_to_dict, run_project, weather_data_to_dict


def _run_command(cmd: str):
    print(f"executing cmd: {cmd}")
    # TODO: Use subprocess.run
    ret = os.system(cmd)
    assert ret == 0, f"{cmd}"


def _test_demo_file(root: str, file: str, external_conditions_dict: dict):
    # Run HEM on a demo file and check its results against the expected results
    dirs = os.path.normpath(root).split(os.path.sep)
    if len(dirs) <= 2 or dirs[2] not in ["core", "wrappers"]:
        print("Warning: Found file " + str(file) + " in unexpected location " + str(root) + ". Skipping.")
        return
    if dirs[2] == "core" and len(dirs) != 3:
        print("Warning: Found file " + str(file) + " in unexpected location " + str(root) + ". Skipping.")
        return
    if dirs[2] == "wrappers" and (len(dirs) != 4 or dirs[3] not in ["future_homes_standard"]):
        print("Warning: Found file " + str(file) + " in unexpected location " + str(root) + ". Skipping.")
        return
    demo_dir = dirs[2:]
    demo_base = file[:-5]  # Remove the trailing .json
    demo_file = os.path.join(root, f"{file}")

    if dirs[2] == "core":
        tariff_data_filename = os.path.join("test", "demo_files", "tariff_data_demo_files_24timesteps.csv")
    elif dirs[2] == "wrappers" and dirs[3] == "future_homes_standard":
        tariff_data_filename = os.path.join("test", "demo_files", "tariff_data_25-06-2024.csv")

    fhs_assumptions = True if "future_homes_standard" in root else False
    run_project(
        demo_file,
        external_conditions_dict=external_conditions_dict,
        fhs_assumptions=fhs_assumptions,
        tariff_data_filename=tariff_data_filename,
        )

    demo_type = "FHS" if (dirs[2] == "wrappers" and dirs[3] == "future_homes_standard") else dirs[2]
    # Results will be output in test/demo_files/{*demo_dir}/{demo_base}__results/{demo_file}__{demo_type}__results.csv
    results_file = os.path.join(root, f"{demo_base}__results", f"{demo_base}__{demo_type}__results.csv")
    # Expected results are in test/e2e/expected_results/{*demo_dir}/{demo_base}__results/{demo_file}__{demo_type}__results.csv
    expected_results_file = os.path.join(
        "test", "e2e", "expected_results", *demo_dir, f"{demo_base}__results", f"{demo_base}__{demo_type}__results.csv"
    )
    # Compare the 2 files
    # Note: This has not been tested on MacOS (Darwin), but it is included here to avoid putting up
    #       unnecessary barriers to running on MacOS.
    # TODO: Implement the comparison in a way that is platform-independent and produces better
    #       messages about non-matching results
    if platform.system() in ('Linux', 'Darwin'):
        cmd = f"diff {results_file} {expected_results_file}"
    elif platform.system() == 'Windows':
        cmd = f"fc {results_file} {expected_results_file}"
    else:
        sys.exit("Unsupported platform: " + str(platform.system()))
    _run_command(cmd)


@pytest.fixture
def external_conditions_dict():
    weather_file = os.getenv("HEM_WEATHER_FILE")
    if not weather_file:
        print("No weather file defined. Please set its filename using the env var HEM_WEATHER_FILE")
        exit(1)

    if weather_file.endswith(".csv"):
        external_conditions = CIBSE_weather_data_to_dict(weather_file)
    elif weather_file.endswith(".epw"):
        external_conditions = weather_data_to_dict(weather_file)
    else:
        print(f"Unknown format of HEM_WEATHER_FILE '{weather_file}', expected .csv or .epw")
        exit(1)

    return external_conditions


def test_core_demo_files(external_conditions_dict):
    # Run HEM with all the files under the directory test/demo_files/core
    for root, dirs, files in os.walk(os.path.join("test", "demo_files", "core")):
        for file in files:
            if file.endswith(".json"):
                _test_demo_file(root, file, external_conditions_dict)


def test_wrappers_demo_files(external_conditions_dict):
    # Run HEM with all the files under the directory test/demo_files/wrappers
    for root, dirs, files in os.walk(os.path.join("test", "demo_files", "wrappers")):
        for file in files:
            if file.endswith(".json"):
                _test_demo_file(root, file, external_conditions_dict)
