import os
from pathlib import Path

import pytest

PATH_ROOT = Path(__file__).parent.parent
PATH_TEST = PATH_ROOT / "test"
PATH_DEMO_FILES = PATH_TEST / "demo_files"
PATH_DEMO_FILES_CORE = PATH_DEMO_FILES / "core"
PATH_DEMO_FILES_FHS_PREPROC = PATH_DEMO_FILES / "preproc"


@pytest.fixture(scope="session")
def path_root() -> Path:
    return PATH_ROOT


def _demo_file_parameters(*args: Path) -> list[Path]:
    # Generate each JSON demo file in one or more paths
    return [
        file
        # Only JSON files directly within these directories will be run.
        for dir in args
        for file in dir.iterdir()
        if file.is_file() and file.suffix == ".json"
    ]


def _demo_file_label(demo_file: Path) -> Path:
    # Generate a pytest id/label for each demo file using the relative path from the ROOT directory
    return str(demo_file.relative_to(PATH_ROOT))


@pytest.fixture(
    scope="function",
    params=_demo_file_parameters(PATH_DEMO_FILES_CORE, PATH_DEMO_FILES_FHS_PREPROC),
    ids=_demo_file_label,
)
def demo_file(request: pytest.FixtureRequest) -> Path:
    """
    This fixture provides all .json files from PATH_DEMO_FILES.
    Pytest params are used, so that pytest can report on each individual test case
    passing/failing, and so that xdist can run them in parallel.
    """
    return request.param


@pytest.fixture(
    scope="function", params=_demo_file_parameters(PATH_DEMO_FILES_CORE), ids=_demo_file_label
)
def demo_file_core(request: pytest.FixtureRequest) -> Path:
    return request.param


@pytest.fixture(
    scope="function", params=_demo_file_parameters(PATH_DEMO_FILES_FHS_PREPROC), ids=_demo_file_label
)
def demo_file_fhs_preproc(request: pytest.FixtureRequest) -> Path:
    return request.param


def _get_baseline_demo_file() -> Path:
    """
    Helper function to get a single, consistent demo file for use as a baseline in tests.
    
    Can be configured via BASELINE_DEMO_FILE environment variable.
    Defaults to demo.json, falls back to first available JSON file.
    """
    # Allow override via environment variable
    env_filename = os.getenv("BASELINE_DEMO_FILE")
    if env_filename:
        env_path = PATH_DEMO_FILES_CORE / env_filename
        if env_path.exists():
            return env_path
        else:
            # Try case-insensitive lookup for cross-platform compatibility
            env_filename_lower = env_filename.lower()
            for json_file in PATH_DEMO_FILES_CORE.glob("*.json"):
                if json_file.name.lower() == env_filename_lower:
                    return json_file
            raise FileNotFoundError(
                f"Specified baseline demo file not found: {env_path}\n"
                f"Available files: {[f.name for f in PATH_DEMO_FILES_CORE.glob('*.json')]}"
            )
    
    # Try preferred default file first
    preferred = PATH_DEMO_FILES_CORE / "demo.json"
    if preferred.exists():
        return preferred
    
    # Fall back to first available JSON file (deterministic order)
    json_files = sorted(PATH_DEMO_FILES_CORE.glob("*.json"), key=lambda p: p.name.lower())
    if json_files:
        return json_files[0]
    
    raise FileNotFoundError(f"No JSON demo files found in {PATH_DEMO_FILES_CORE}")


@pytest.fixture(scope="session")
def baseline_demo_file_core() -> Path:
    """
    Returns a single, consistent demo file for use as a baseline in tests.
    
    Can be configured via BASELINE_DEMO_FILE environment variable.
    Defaults to demo.json, falls back to first available JSON file.
    """
    return _get_baseline_demo_file()


# Backwards compatibility alias - can be removed later
@pytest.fixture(scope="session")
def single_demo_file_core() -> Path:
    """
    DEPRECATED: Use baseline_demo_file_core instead.
    This fixture will be removed in a future version.
    """
    import warnings
    warnings.warn(
        "single_demo_file_core is deprecated, use baseline_demo_file_core instead",
        DeprecationWarning,
        stacklevel=2
    )
    return _get_baseline_demo_file()
