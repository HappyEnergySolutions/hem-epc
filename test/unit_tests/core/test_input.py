from pathlib import Path
from core import input


def test_demo_file(demo_file: Path, path_demo_files: Path):
    with open(path_demo_files / demo_file) as file:
        input.Input.model_validate_json(file.read())
