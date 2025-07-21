from pathlib import Path

import pytest

from .config import DemoFileConfig, E2EConfig, Tolerance, get_e2e_config

PATH_ROOT = Path(__file__).parent.parent.parent


@pytest.fixture(scope="session")
def e2e_config() -> E2EConfig:
    return get_e2e_config()


@pytest.fixture
def demo_file_config(demo_file: Path, e2e_config: E2EConfig) -> DemoFileConfig:
    relative_path = demo_file.relative_to(PATH_ROOT)
    if relative_path in e2e_config.per_file:
        return e2e_config.per_file[relative_path]
    return DemoFileConfig()  # Default


@pytest.fixture
def hem_arguments(
    demo_file_config: DemoFileConfig,
) -> list[str]:
    return demo_file_config.hem_arguments


@pytest.fixture
def tolerance(demo_file_config: DemoFileConfig) -> Tolerance:
    return demo_file_config.tolerance
