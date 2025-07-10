"""
End to End tests for HEM Core and the Future Homes Standard wrapper.

This file uses fixtures to provide the main test function (test_demo_file) with the
inputs it requires. This simplified the test-function itself and separates out the logic
for determining the inputs.
"""

import csv
from typing import Iterable, Literal
from pathlib import Path
import shlex
import subprocess

import numpy as np
import pytest
import pandas.testing

from hem_core import hem


PATH_ROOT = Path(__file__).parent.parent.parent
PATH_TEST = PATH_ROOT / "test"
PATH_E2E_TEST = PATH_TEST / "e2e"
PATH_DEMO_FILES = PATH_TEST / "demo_files"
PATH_DEMO_FILES_CORE = PATH_DEMO_FILES / "core"
PATH_SRC = PATH_ROOT / "src"
PATH_BUILD = PATH_ROOT / "build_directory"

# Tolerances for pandas.testing.assert_frame_equal
_PANDAS_TOLERANCE_KEYS = Literal["atol"] | Literal["rtol"]
TOLERANCES: dict[_PANDAS_TOLERANCE_KEYS, float] = {
    "atol": 1e-10,
    "rtol": 1e-6,
}


def test_demo_file(
    demo_file: Path,  # Parameterised fixture for each demo file
    results_file: Path,
    results_file_static: Path,
    results_file_summary: Path,
    expected_results_file: Path,
    expected_results_file_static: Path,
    expected_results_file_summary: Path,
    cibse_weather_file: Path,
    tariff_file: Path,
    is_pdb_enabled: bool,
):
    """
    Run HEM for each demo file, and check their results against the expected results.
    """
    _run_hem(
        demo_file=demo_file,
        arguments=[
            "--CIBSE-weather-file",
            str(cibse_weather_file),
            "--tariff-file",
            str(tariff_file),
        ],
        use_subprocess=not is_pdb_enabled,
    )
    _compare_results_file_static(
        actual=results_file_static,
        expected=expected_results_file_static,
    )
    _compare_results_file(
        actual=results_file,
        expected=expected_results_file,
    )
    # Compare summary file after full results, to make it easier to track down calculation errors Vs summary errors.
    _compare_results_file_summary(
        actual=results_file_summary,
        expected=expected_results_file_summary,
    )


@pytest.fixture(scope="session")
def cibse_weather_file() -> Path:
    return PATH_DEMO_FILES / "London_weather_CIBSE_format.csv"


@pytest.fixture(scope="session")
def tariff_file() -> Path:
    return PATH_DEMO_FILES / "tariff_data_demo_files_24timesteps.csv"


@pytest.fixture
def results_file(demo_name: str) -> Path:
    """
    Path to the calculated main results, for each demo file.
    These are not in a pytest temp directory, so that the files can be inspected on failure.
    """
    # NB: Can't assert the path exists in the future, as the fixture is resolved before execution.
    return PATH_DEMO_FILES_CORE / f"{demo_name}__results" / f"{demo_name}__core__results.csv"


@pytest.fixture
def results_file_static(demo_name: str) -> Path:
    """
    Path to the calculated static results file, for each demo file.
    """
    # NB: Can't assert the path exists in the future, as the fixture is resolved before execution.
    return PATH_DEMO_FILES_CORE / f"{demo_name}__results" / f"{demo_name}__core__results_static.csv"


@pytest.fixture
def results_file_summary(demo_name: str) -> Path:
    """
    Path to the calculated summary results file, for each demo file.
    """
    # NB: Can't assert the path exists in the future, as the fixture is resolved before execution.
    return (
        PATH_DEMO_FILES_CORE / f"{demo_name}__results" / f"{demo_name}__core__results_summary.csv"
    )


@pytest.fixture
def _expected_results_directory(demo_name: str) -> Path:
    path = PATH_E2E_TEST / "expected_results" / "core" / f"{demo_name}__results"
    assert path.is_dir()
    assert path.exists()
    return path


@pytest.fixture
def expected_results_file(demo_name: str, _expected_results_directory: Path) -> Path:
    """
    Path to the expected results file for each demo file.
    These are version-controlled and set the expectation of what each demo file should produce.
    """
    path = _expected_results_directory / f"{demo_name}__core__results.csv"
    assert path.is_file()
    assert path.exists()
    return path


@pytest.fixture
def expected_results_file_static(demo_name: str, _expected_results_directory: Path) -> Path:
    """
    Path to the expected static results file, for each demo file.
    These are version-controlled and set the expectation of what each demo file should produce.
    """
    path = _expected_results_directory / f"{demo_name}__core__results_static.csv"
    assert path.is_file()
    assert path.exists()
    return path


@pytest.fixture
def expected_results_file_summary(demo_name: str, _expected_results_directory: Path) -> Path:
    """
    Path to the expected summary results file, for each demo file.
    These are version-controlled and set the expectation of what each demo file should produce.
    """
    path = _expected_results_directory / f"{demo_name}__core__results_summary.csv"
    assert path.is_file()
    assert path.exists()
    return path


def _run_hem(
    demo_file: Path,
    arguments: list[str],
    use_subprocess: bool,
):
    """Run HEM in a sub-process"""
    if use_subprocess:
        process = subprocess.Popen(
            args=["hem-core", f"{demo_file}"] + arguments,  # Use arguments to get string escaping.
        )
        return_code = process.wait()
    else:
        # Run the HEM main() function without a subprocess, to allow debugging.
        return_code = hem.main([f"{demo_file}"] + arguments)

    if return_code != 0:
        if isinstance(process.args, Iterable):
            args = [str(arg) for arg in process.args]
        else:
            # Technically there might only be on arg, even though we know that we pass several.
            args = [str(process.args)]
        command = shlex.join(args)
        pytest.fail(
            f"HEM subprocess exited with non-zero status code: {return_code}\n"
            f"Command:\n{command}\n\n"
        )


def _compare_results_file(actual: Path, expected: Path):
    header = [0, 1]
    actual_df = pandas.read_csv(actual, header=header, dtype=np.float64)
    expected_df = pandas.read_csv(expected, header=header, dtype=np.float64)

    try:
        pandas.testing.assert_frame_equal(actual_df, expected_df, **TOLERANCES)
    except AssertionError as ex:
        ex.add_note(f"Actual file: {actual.relative_to(PATH_ROOT)}")
        ex.add_note(f"Expected file: {expected.relative_to(PATH_ROOT)}")
        raise ex


def _compare_results_file_static(actual: Path, expected: Path):
    config = {
        "header": None,
        "index_col": 0,
        "dtype": {0: str, 1: str, 2: np.float64},
    }
    actual_df = pandas.read_csv(actual, **config)
    expected_df = pandas.read_csv(expected, **config)
    try:
        pandas.testing.assert_frame_equal(actual_df, expected_df, **TOLERANCES)
    except AssertionError as ex:
        ex.add_note(f"Actual file: {actual.relative_to(PATH_ROOT)}")
        ex.add_note(f"Expected file: {expected.relative_to(PATH_ROOT)}")
        raise ex


def _compare_results_file_summary(actual: Path, expected: Path):
    def _parse_numbers(rows: Iterable[list[str]]) -> list[list[str | float]]:
        parsed: list[list] = []
        for row_idx, row in enumerate(rows):
            parsed.append(row)
            for item_idx, item in enumerate(row):
                try:
                    parsed[row_idx][item_idx] = float(item)
                except ValueError:
                    pass

        return parsed

    with (
        open(actual) as actual_file,
        open(expected) as expected_file,
    ):
        actual_rows = _parse_numbers(csv.reader(actual_file))
        expected_rows = _parse_numbers(csv.reader(expected_file))

    try:
        for index, row in enumerate(actual_rows):
            assert row == pytest.approx(
                expected_rows[index], abs=TOLERANCES["atol"], rel=TOLERANCES["rtol"]
            ), f"Summary file row {index} different to expected"
    except AssertionError as ex:
        ex.add_note(f"Actual file: {actual.relative_to(PATH_ROOT)}")
        ex.add_note(f"Expected file: {expected.relative_to(PATH_ROOT)}")
        raise ex
