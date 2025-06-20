from pathlib import Path
import sys

PATH_ROOT = Path(__file__).parent.parent
PATH_SCHEMAS = PATH_ROOT / "schemas"
PATH_SRC = PATH_ROOT / "src"

sys.path.append(str(PATH_SRC))

from hem_core.schema_utils import write_schema_files  # noqa: E402  # Needs sys.path altered first


if __name__ == "__main__":
    write_schema_files(schema_path=PATH_SCHEMAS)
