from pathlib import Path

import pytest

PATH_ROOT = Path(__file__).parent.parent
PATH_TEST = PATH_ROOT / "test"
PATH_DEMO_FILES = PATH_TEST / "demo_files"
PATH_DEMO_FILES_CORE = PATH_DEMO_FILES / "core"
PATH_DEMO_FILES_FHS = PATH_DEMO_FILES / "wrappers" / "future_homes_standard"


@pytest.fixture(scope="session")
def path_root() -> Path:
    return PATH_ROOT


@pytest.fixture(scope="session")
def path_demo_files() -> Path:
    return PATH_DEMO_FILES


@pytest.fixture(
    scope="function",
    params=[
        file
        # Only JSON files directly within these directories will be run.
        for demo_dir in [PATH_DEMO_FILES_CORE, PATH_DEMO_FILES_FHS]
        for file in demo_dir.iterdir()
        if file.is_file() and file.suffix == ".json"
    ],
    ids=lambda demo_file: str(
        demo_file.relative_to(PATH_ROOT)
    ),  # Labels each test-case by the relative file-path
)
def demo_file(request: pytest.FixtureRequest) -> Path:
    """
    This fixture provides all .json files from PATH_DEMO_FILES.
    Pytest params are used, so that pytest can report on each individual test case
    passing/failing, and so that xdist can run them in parallel.
    """
    return request.param
