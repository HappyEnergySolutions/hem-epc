"""
End to End tests for HEM Core and the Future Homes Standard wrapper.

This file uses fixtures to provide the main test function (test_demo_file) with the
inputs it requires. This simplified the test-function itself and separates out the logic
for determining the inputs.
"""

from pathlib import Path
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


def test_demo_file(
    demo_file: Path,  # Parameterised fixture for each demo file
    results_file: Path,
    expected_results_file: Path,
    cibse_weather_file: Path,
    tariff_file: Path,
    is_pdb_enabled: bool,
):
    """
    Run HEM for each demo file, and check their results against the expected results.
    """
    _run_hem(
        demo_files=[demo_file],
        arguments=[
            "--CIBSE-weather-file",
            str(cibse_weather_file),
            "--tariff-file",
            str(tariff_file),
        ],
        use_subprocess=not is_pdb_enabled,
    )
    _compare_results_files(
        actual_files=[results_file],
        expected_files=[expected_results_file],
    )


def test_parallel_demo_files(
    demo_files: list[Path],  # Parameterised fixture for all demo files
    results_files: list[Path],
    expected_results_files: list[Path],
    cibse_weather_file: Path,
    tariff_file: Path,
    is_pdb_enabled: bool,
):
    """
    Run HEM for all demo files in parallel mode,
    and check their results against the expected results.
    """
    arguments = [
        "--CIBSE-weather-file",
        str(cibse_weather_file),
        "--tariff-file",
        str(tariff_file),
        "-p",
        "4",
    ]
    _run_hem(
        demo_files=demo_files,
        arguments=arguments,
        use_subprocess=not is_pdb_enabled,
    )
    _compare_results_files(
        actual_files=results_files,
        expected_files=expected_results_files,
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
    Path to the calculated results for each demo file.
    These are not in a pytest temp directory, so that the files can be inspected on failure.
    """
    return PATH_DEMO_FILES_CORE / f"{demo_name}__results" / f"{demo_name}__core__results.csv"


@pytest.fixture
def results_files(demo_names: list[str]) -> list[Path]:
    """
    Path to the calculated results for each demo file.
    These are not in a pytest temp directory, so that the files can be inspected on failure.
    """

    return [
        (PATH_DEMO_FILES_CORE / f"{demo_name}__results" / f"{demo_name}__core__results.csv")
        for demo_name in demo_names
    ]


@pytest.fixture
def expected_results_file(demo_name: str) -> Path:
    """
    Path to the expected results file for each demo file.
    These are version-controlled and set the expectation of what each demo file should produce.
    """
    path = (
        PATH_E2E_TEST
        / "expected_results"
        / "core"
        / f"{demo_name}__results"
        / f"{demo_name}__core__results.csv"
    )
    assert path.is_file()
    assert path.exists()
    return path


@pytest.fixture
def expected_results_files(demo_names: str) -> list[Path]:
    """
    Path to the expected results file for each demo file.
    These are version-controlled and set the expectation of what each demo file should produce.
    """
    paths = []
    for demo_name in demo_names:
        path = (
            PATH_E2E_TEST
            / "expected_results"
            / "core"
            / f"{demo_name}__results"
            / f"{demo_name}__core__results.csv"
        )
        assert path.is_file()
        assert path.exists()
        paths.append(path)
    return paths


def _run_hem(
    demo_files: list[Path],
    arguments: list[str],
    use_subprocess: bool,
):
    files = [str(file) for file in demo_files]
    if use_subprocess:
        process = subprocess.Popen(
            args=["hem-core"] + files + arguments,  # Use arguments to get string escaping.
        )
        return_code = process.wait()
    else:
        return_code = hem.main(files + arguments)
    if return_code != 0:
        pytest.fail(
            f"HEM subprocess exited with non-zero status code: {return_code}\n"
            f"Command:\n{' '.join(process.args)}\n\n"
        )


def _compare_results_files(actual_files: list[Path], expected_files: list[Path]):
    """Compare the actual results files with the expected results files. Order of files must match."""
    for actual, expected in zip(actual_files, expected_files, strict=False):
        header = [0, 1]
        actual_df = pandas.read_csv(actual, header=header, dtype=np.float64)
        expected_df = pandas.read_csv(expected, header=header, dtype=np.float64)

        try:
            pandas.testing.assert_frame_equal(actual_df, expected_df, atol=1e-10, rtol=1e-6)
        except AssertionError as ex:
            ex.add_note(f"Actual file: {actual.relative_to(PATH_ROOT)}")
            ex.add_note(f"Expected file: {expected.relative_to(PATH_ROOT)}")
            raise ex
