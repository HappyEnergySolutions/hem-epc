import os
from pathlib import Path
import pytest
import numpy as np
import pandas

from hem import CIBSE_weather_data_to_dict, run_project


PATH_ROOT = Path(__file__).parent.parent.parent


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
    results_file = Path(os.path.abspath(root)).joinpath(f"{demo_base}__results", f"{demo_base}__{demo_type}__results.csv")
    # Expected results are in test/e2e/expected_results/{*demo_dir}/{demo_base}__results/{demo_file}__{demo_type}__results.csv
    expected_results_file = Path(PATH_ROOT).joinpath(
        "test", "e2e", "expected_results", *demo_dir, f"{demo_base}__results", f"{demo_base}__{demo_type}__results.csv"
    )

    _compare_results_files(
        actual=results_file,
        expected=expected_results_file,
    )



@pytest.fixture
def external_conditions_dict():
    weather_file = Path(__file__).resolve().parents[1] / "demo_files" / "London_weather_CIBSE_format.csv"
    external_conditions_dict = CIBSE_weather_data_to_dict(weather_file)
    return external_conditions_dict


def _demo_files(path):
    return [(str(file.parent), file.name) for file in path.rglob("*.json")]


@pytest.mark.parametrize("root,file", _demo_files(Path("test", "demo_files", "core")))
def test_core_demo_file(root, file, external_conditions_dict):
    _test_demo_file(root, file, external_conditions_dict)


@pytest.mark.parametrize("root,file", _demo_files(Path("test", "demo_files", "wrappers", "future_homes_standard")))
def test_fhs_demo_file(root, file, external_conditions_dict):
    _test_demo_file(root, file, external_conditions_dict)


def _compare_results_files(
    actual: Path, expected: Path
):
    header = [0, 1]
    actual_df = pandas.read_csv(actual, header=header, dtype=np.float64)
    expected_df = pandas.read_csv(expected, header=header, dtype=np.float64)

    try:
        pandas.testing.assert_frame_equal(
            actual_df, expected_df, atol=1e-10, rtol=1e-6
        )
    except AssertionError as ex:
        ex.add_note(f"Actual file: {actual.relative_to(PATH_ROOT)}")
        ex.add_note(f"Expected file: {expected.relative_to(PATH_ROOT)}")
        raise ex
