from pathlib import Path
import json
import sys

PATH_ROOT = Path(__file__).parent.parent
PATH_SCHEMAS = PATH_ROOT / "schemas"
PATH_SRC = PATH_ROOT / "src"

sys.path.append(str(PATH_SRC))

from core.input import Input  # noqa: E402  # Needs sys.path altered first
from core.input_allowing_future_homes_standard_input import InputFHS  # noqa: E402


def write_schema_files():
    """
    Generate and write all JSON schema files.
    """
    for filename, schema in [
        ("core-input.json", Input.model_json_schema()),
        ("core-input-allowing-future-homes-standard-input.json", InputFHS.model_json_schema()),
    ]:
        with open(PATH_SCHEMAS / filename, "w") as file:
            json.dump(_format_json_schema(schema), file, indent=2)


def _format_json_schema(schema: dict) -> dict:
    # Format pydantic's JSON schema into a slightly more standard layout
    schema |= {
        "$schema": "https://json-schema.org/draft/2020-12/schema#",
        # TODO we can use the description to note the version and time of generation.
        # "description": f"Version {version_number}; generated {datetime.date.today()}"
    }
    key_order = [
        "$schema",
        "title",
        "description",
        "type",
        "required",
        "additionalProperties",
        "properties",
        "$defs",
    ]
    return {key: schema[key] for key in key_order if key in schema} | schema


if __name__ == "__main__":
    write_schema_files()
