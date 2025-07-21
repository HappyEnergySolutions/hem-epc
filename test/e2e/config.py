from pathlib import Path
from typing import Annotated, Self

import pydantic


PATH_ROOT = Path(__file__).parent.parent.parent
PATH_TEST = PATH_ROOT / "test"
PATH_DEMO_FILES = PATH_TEST / "demo_files"
PATH_TEST_E2E = PATH_TEST / "e2e"


class Tolerance(pydantic.BaseModel):
    atol: Annotated[float, pydantic.Field(gt=0)] = 1e-10
    rtol: Annotated[float, pydantic.Field(gt=0)] = 1e-6


class DemoFileConfig(pydantic.BaseModel):
    hem_arguments: list[str] = [
        "--CIBSE-weather-file",
        "test/demo_files/London_weather_CIBSE_format.csv",
        "--tariff-file",
        "test/demo_files/tariff_data_demo_files_24timesteps.csv",
        "--detailed-output-heating-cooling",
        "--heat-balance",
    ]
    tolerance: Tolerance = Tolerance()
    note: str | None = None


class E2EConfig(pydantic.BaseModel):
    """
    Model for demo_files_config.json to load in per-demo-file customisations
    """

    per_file: dict[Path, DemoFileConfig]

    @pydantic.model_validator(mode="after")
    def validate_per_file_paths(self) -> Self:
        for path in self.per_file.keys():
            if path.is_absolute():
                raise ValueError(f"Demo file path should be relative to project root: {path}")
            if not (PATH_ROOT / path).exists():
                raise ValueError(f"Demo file path not found: {path}")
        return self


def get_e2e_config() -> E2EConfig:
    with open(PATH_TEST_E2E / "config.json") as file:
        return E2EConfig.model_validate_json(file.read())
