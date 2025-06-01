from pathlib import Path
from core.input_allowing_future_homes_standard_input import InputFHS


def test_demo_file(demo_file_fhs_preproc: Path):
    with open(demo_file_fhs_preproc) as file:
        InputFHS.model_validate_json(file.read())
