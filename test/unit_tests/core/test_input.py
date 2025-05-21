from pathlib import Path
from core.input import Input


def test_demo_file(demo_file_core: Path):
    with open(demo_file_core) as file:
        Input.model_validate_json(file.read())
