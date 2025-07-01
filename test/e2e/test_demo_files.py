import os
from pathlib import Path
import subprocess

import pytest
import numpy as np
import pandas


PATH_ROOT = Path(__file__).parent.parent.parent


def _test_demo_file(root: str, file: str, cibse_weather_file: Path):
    # Run HEM on a demo file and check its results against the expected results
    dirs = os.path.normpath(root).split(os.path.sep)
    if len(dirs) <= 2 or dirs[2] not in ["core"]:
        print("Warning: Found file " + str(file) + " in unexpected location " + str(root) + ". Skipping.")
        return
    if dirs[2] == "core" and len(dirs) != 3:
        print("Warning: Found file " + str(file) + " in unexpected location " + str(root) + ". Skipping.")
        return
    demo_dir = dirs[2:]
    demo_base = file[:-5]  # Remove the trailing .json
    demo_file = os.path.join(root, f"{file}")

    tariff_data_filename = os.path.join("test", "demo_files", "tariff_data_demo_files_24timesteps.csv")

    _run_hem(
        demo_file=demo_file,
        arguments=[
            "--CIBSE-weather-file",
            str(cibse_weather_file),
            "--tariff-file",
            str(tariff_data_filename),
        ]
    )

    demo_type = dirs[2]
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


def _run_hem(
    demo_file: Path,
    arguments: list[str],
):
    """Run HEM in a sub-process"""
    args = ["hem-core", f"{demo_file}"] + arguments
    process = subprocess.Popen(
        args=args,  # Use arguments to get string escaping.
    )
    return_code = process.wait()
    if return_code != 0:
        pytest.fail(
            f"HEM subprocess exited with non-zero status code: {return_code}\n"
            f"Command:\n{' '.join(process.args)}\n\n"
        )

@pytest.fixture(scope="session")
def cibse_weather_file() -> Path:
    return PATH_ROOT / "test" / "demo_files" / "London_weather_CIBSE_format.csv"


def _demo_files(path):
    return [(str(file.parent), file.name) for file in path.rglob("*.json")]


@pytest.mark.parametrize("root,file", _demo_files(Path("test", "demo_files", "core")))
def test_demo_file(root, file, cibse_weather_file: Path):
    _test_demo_file(root, file, cibse_weather_file)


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
