"""
End to End tests for HEM Core and the Future Homes Standard wrapper.

This file uses fixtures to provide the main test function (test_demo_file) with the
inputs it requires. This simplified the test-function itself and separates out the logic
for determining the inputs.
"""

from collections import defaultdict
import csv
from typing import Any, Iterable
from pathlib import Path
import shlex
import shutil
import subprocess

import numpy as np
import pytest
import pandas.testing

from hem_core import hem
from .config import Tolerance

PATH_ROOT = Path(__file__).parent.parent.parent
PATH_TEST = PATH_ROOT / "test"
PATH_E2E_TEST = PATH_TEST / "e2e"
PATH_DEMO_FILES = PATH_TEST / "demo_files"
PATH_DEMO_FILES_CORE = PATH_DEMO_FILES / "core"
PATH_SRC = PATH_ROOT / "src"
PATH_BUILD = PATH_ROOT / "build_directory"


def test_demo_file(
    demo_file: Path,  # Parameterised fixture for each demo file
    hem_arguments: list[str],
    results_file: Path,
    results_file_static: Path,
    results_file_summary: Path,
    results_file_ventilation: Path,
    expected_results_file: Path,
    expected_results_file_static: Path,
    expected_results_file_summary: Path,
    expected_results_file_ventilation: Path | None,
    expected_results_heat_balance: list[Path],
    expected_results_file_emitters: list[Path],
    expected_results_file_heat_source_wet: list[Path],
    expected_results_file_heat_source_wet_summary: list[Path],
    expected_results_file_hot_water_source_summary: list[Path],
    expected_results_esh: list[Path],
    results_directory: Path,
    tolerance: Tolerance,
    is_pdb_enabled: bool,
):
    """
    Run HEM for each demo file, and check their results against the expected results.
    """
    # Before running HEM, delete the results path, to avoid past results affecting this run.
    if results_directory.exists():
        shutil.rmtree(results_directory)

    _run_hem(
        demo_files=[demo_file],
        arguments=hem_arguments,
        use_subprocess=not is_pdb_enabled,
    )

    # Static results file
    _compare_results_file(
        actual=results_file_static,
        expected=expected_results_file_static,
        tolerance=tolerance,
        read_csv_config={
            "header": None,
            "index_col": 0,
            "dtype": {0: str, 1: str, 2: np.float64},
        },
    )
    # Main results file
    _compare_results_file(
        actual=results_file,
        expected=expected_results_file,
        tolerance=tolerance,
        read_csv_config={
            "header": [0, 1],
            "dtype": np.float64,
        },
    )
    # Compare summary file after full results, to make it easier to track down calculation errors Vs summary errors.
    _compare_results_file_csv_with_varied_structure(
        actual=results_file_summary,
        expected=expected_results_file_summary,
        tolerance=tolerance,
    )
    # Compare detailed output files, if present
    if expected_results_file_ventilation:
        _compare_results_file(
            actual=results_file_ventilation,
            expected=expected_results_file_ventilation,
            tolerance=tolerance,
            read_csv_config={
                "header": [0, 1],
                "dtype": {
                    1: str,
                },
            },
        )
    for expected_path in expected_results_heat_balance:
        results_path = results_directory / expected_path.name
        assert results_path.exists()
        _compare_results_file_csv_with_varied_structure(
            actual=results_path,
            expected=expected_path,
            tolerance=tolerance,
        )
    for expected_path in expected_results_file_heat_source_wet:
        results_path = results_directory / expected_path.name
        assert results_path.exists()
        _compare_results_file_csv_with_varied_structure(
            actual=results_path,
            expected=expected_path,
            tolerance=tolerance,
        )
    for expected_path in expected_results_file_heat_source_wet_summary:
        results_path = results_directory / expected_path.name
        assert results_path.exists()
        _compare_results_file_csv_with_varied_structure(
            actual=results_path,
            expected=expected_path,
            tolerance=tolerance,
        )
    for expected_path in expected_results_file_hot_water_source_summary:
        results_path = results_directory / expected_path.name
        assert results_path.exists()
        _compare_results_file(
            actual=results_path,
            expected=expected_path,
            tolerance=tolerance,
            read_csv_config={
                "header": [0, 1],
                "dtype": {5: str},
            },
        )
    for expected_path in expected_results_file_emitters:
        results_path = results_directory / expected_path.name
        assert results_path.exists()
        _compare_results_file(
            actual=results_path,
            expected=expected_path,
            tolerance=tolerance,
            read_csv_config={
                "header": [0, 1],
                "dtype": np.float64,
            },
        )
    for expected_path in expected_results_esh:
        results_path = results_directory / expected_path.name
        assert results_path.exists()
        _compare_results_file(
            actual=results_path,
            expected=expected_path,
            tolerance=tolerance,
            read_csv_config={
                "header": [0, 1],
                "dtype": np.float64,
            },
        )


def test_demo_files_in_parallel(
    demo_files: list[Path],  # Parameterised fixture for all demo files
    parallel_results_files: list[Path],
    parallel_expected_results_files: list[Path],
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
        "2",
    ]
    _run_hem(
        demo_files=demo_files,
        arguments=arguments,
        use_subprocess=not is_pdb_enabled,
    )
    for actual, expected in zip(
        parallel_results_files, parallel_expected_results_files, strict=False
    ):
        _compare_results_file(
            actual=actual,
            expected=expected,
            tolerance=Tolerance(),
            read_csv_config={
                "header": [0, 1],
                "dtype": np.float64,
            },
        )


@pytest.fixture(scope="session")
def cibse_weather_file() -> Path:
    return PATH_DEMO_FILES / "London_weather_CIBSE_format.csv"


@pytest.fixture(scope="session")
def tariff_file() -> Path:
    return PATH_DEMO_FILES / "tariff_data_demo_files_24timesteps.csv"


@pytest.fixture
def results_directory(demo_name: str) -> Path:
    return PATH_DEMO_FILES_CORE / f"{demo_name}__results"


@pytest.fixture
def results_file(demo_name: str, results_directory: Path) -> Path:
    """
    Path to the calculated main results, for each demo file.
    These are not in a pytest temp directory, so that the files can be inspected on failure.
    """
    # NB: Can't assert the path exists in the future, as the fixture is resolved before execution.
    return results_directory / f"{demo_name}__core__results.csv"


@pytest.fixture
def results_file_static(demo_name: str, results_directory: Path) -> Path:
    """
    Path to the calculated static results file, for each demo file.
    """
    # NB: Can't assert the path exists in the future, as the fixture is resolved before execution.
    return results_directory / f"{demo_name}__core__results_static.csv"


@pytest.fixture
def results_file_summary(demo_name: str, results_directory: Path) -> Path:
    """
    Path to the calculated summary results file, for each demo file.
    """
    # NB: Can't assert the path exists in the future, as the fixture is resolved before execution.
    return results_directory / f"{demo_name}__core__results_summary.csv"


@pytest.fixture
def results_file_ventilation(
    demo_name: str,
    results_directory: Path,
) -> Path | None:
    """
    Path to the calculated ventilation detailed results file, for each demo file.
    """
    # NB: Can't assert the path exists in the future, as the fixture is resolved before execution.
    return results_directory / f"{demo_name}__core__ventilation_results.csv"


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
    assert path.exists()
    assert path.is_file()
    return path


@pytest.fixture
def expected_results_file_static(demo_name: str, _expected_results_directory: Path) -> Path:
    """
    Path to the expected static results file, for each demo file.
    These are version-controlled and set the expectation of what each demo file should produce.
    """
    path = _expected_results_directory / f"{demo_name}__core__results_static.csv"
    assert path.exists()
    assert path.is_file()
    return path


@pytest.fixture
def expected_results_file_summary(demo_name: str, _expected_results_directory: Path) -> Path:
    """
    Path to the expected summary results file, for each demo file.
    These are version-controlled and set the expectation of what each demo file should produce.
    """
    path = _expected_results_directory / f"{demo_name}__core__results_summary.csv"
    assert path.exists()
    assert path.is_file()
    return path


@pytest.fixture
def expected_results_file_ventilation(
    demo_name: str,
    _expected_results_directory: Path,
) -> Path | None:
    """
    Path to the expected detailed ventilation results file.
    These are version-controlled and set the expectation of what each demo file should produce.
    """
    path = _expected_results_directory / f"{demo_name}__core__ventilation_results.csv"
    if not path.exists():
        return None  # Not expected
    assert path.is_file()
    return path


@pytest.fixture
def expected_results_file_hot_water_source_summary(
    demo_name: str,
    _expected_results_directory: Path,
) -> list[Path]:
    """
    Path to the expected hot water source summary results file(s), if any (not all demos output them).
    These are version-controlled and set the expectation of what each demo file should produce.
    """
    paths = [
        Path(match)
        for match in _expected_results_directory.glob(
            f"{demo_name}__core__results_hot_water_source_summary__*.csv"
        )
    ]
    if not paths:
        return []  # None expected
    for path in paths:
        assert path.exists()
        assert path.is_file()
    return paths


@pytest.fixture
def expected_results_file_heat_source_wet(
    demo_name: str,
    _expected_results_directory: Path,
) -> list[Path]:
    """
    Path to the expected heat source wet detailed results file(s), if any (not all demos output them).
    These are version-controlled and set the expectation of what each demo file should produce.
    """
    paths = [
        Path(match)
        for match in _expected_results_directory.glob(
            f"{demo_name}__core__results_heat_source_wet__*.csv"
        )
    ]
    if not paths:
        return []  # None expected
    for path in paths:
        assert path.exists()
        assert path.is_file()
    return paths


@pytest.fixture
def expected_results_file_heat_source_wet_summary(
    demo_name: str,
    _expected_results_directory: Path,
) -> list[Path]:
    """
    Path to the expected heat source wet summary results file(s), if any (not all demos output them).
    These are version-controlled and set the expectation of what each demo file should produce.
    """
    paths = [
        Path(match)
        for match in _expected_results_directory.glob(
            f"{demo_name}__core__results_heat_source_wet_summary__*.csv"
        )
    ]
    if not paths:
        return []  # None expected
    for path in paths:
        assert path.exists()
        assert path.is_file()
    return paths


@pytest.fixture
def expected_results_file_emitters(
    demo_name: str,
    _expected_results_directory: Path,
) -> list[Path]:
    """
    Path to the expected detailed emitters results file(s), if any (not all demos output them).
    These are version-controlled and set the expectation of what each demo file should produce.
    """
    paths = [
        Path(match)
        for match in _expected_results_directory.glob(f"{demo_name}__core__results_emitters__*.csv")
    ]
    if not paths:
        return []  # None expected
    for path in paths:
        assert path.exists()
        assert path.is_file()
    return paths


@pytest.fixture
def expected_results_heat_balance(
    demo_name: str,
    _expected_results_directory: Path,
) -> list[Path]:
    """
    Path to the expected hot water source summary results files.
    These are version-controlled and set the expectation of what each demo file should produce.
    """
    prefix = f"{demo_name}__core__results_heat_balance_"
    paths = [
        _expected_results_directory / f"{prefix}air_node.csv",
        _expected_results_directory / f"{prefix}external_boundary.csv",
        _expected_results_directory / f"{prefix}internal_boundary.csv",
    ]
    return [path for path in paths if path.exists()]


@pytest.fixture
def expected_results_esh(
    demo_name: str,
    _expected_results_directory: Path,
) -> list[Path]:
    """
    Path to the expected detailed ESH results file(s), if any (not all demos output them).
    These are version-controlled and set the expectation of what each demo file should produce.
    """
    paths = [
        Path(match)
        for match in _expected_results_directory.glob(f"{demo_name}__core__results_esh__*.csv")
    ]
    if not paths:
        return []  # None expected
    for path in paths:
        assert path.exists()
        assert path.is_file()
    return paths


@pytest.fixture
def parallel_results_files(demo_names: list[str]) -> list[Path]:
    """
    Path to the calculated results for each demo file.
    These are not in a pytest temp directory, so that the files can be inspected on failure.
    """

    return [
        (PATH_DEMO_FILES_CORE / f"{demo_name}__results" / f"{demo_name}__core__results.csv")
        for demo_name in demo_names
    ]


@pytest.fixture
def parallel_expected_results_files(demo_names: str) -> list[Path]:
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
        command = shlex.join(["hem-core"] + files + arguments)
        pytest.fail(
            f"HEM subprocess exited with non-zero status code: {return_code}\n"
            f"Command:\n{command}\n\n"
        )


def _compare_results_file(
    actual: Path,
    expected: Path,
    tolerance: Tolerance,
    read_csv_config: dict[str, Any] | None = None,
):
    if read_csv_config is None:
        read_csv_config = {}
    if "dtype" in read_csv_config and isinstance(read_csv_config["dtype"], dict):
        dtype_with_default = defaultdict(lambda: np.float64)
        for key, value in read_csv_config["dtype"].items():
            dtype_with_default[key] = value
        read_csv_config["dtype"] = dtype_with_default

    try:
        actual_df = pandas.read_csv(actual, **read_csv_config)
    except Exception as ex:
        ex.add_note(f"Actual results file: {actual}")
        raise ex
    try:
        expected_df = pandas.read_csv(expected, **read_csv_config)
    except Exception as ex:
        ex.add_note(f"Expected results file: {expected}")
        raise ex

    try:
        pandas.testing.assert_frame_equal(
            actual_df, expected_df, atol=tolerance.atol, rtol=tolerance.rtol
        )
    except AssertionError as ex:
        ex.add_note(f"Actual file: {actual.relative_to(PATH_ROOT)}")
        ex.add_note(f"Expected file: {expected.relative_to(PATH_ROOT)}")
        raise ex


def _compare_results_file_csv_with_varied_structure(
    actual: Path, expected: Path, tolerance: Tolerance
):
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
                expected_rows[index], abs=tolerance.atol, rel=tolerance.rtol
            ), f"Row {index} different to expected"
    except AssertionError as ex:
        ex.add_note(f"Actual file: {actual.relative_to(PATH_ROOT)}")
        ex.add_note(f"Expected file: {expected.relative_to(PATH_ROOT)}")
        raise ex
