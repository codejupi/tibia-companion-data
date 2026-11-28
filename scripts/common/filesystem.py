"""Safe filesystem helpers for published data files."""

from pathlib import Path
from typing import Any

import orjson


def write_json(path: Path | str, payload: Any, *, indent: int = 2) -> None:
    """Write JSON atomically, creating parent directories when needed."""
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(f".{destination.name}.tmp")
    options = orjson.OPT_INDENT_2 if indent == 2 else 0
    temporary.write_bytes(orjson.dumps(payload, option=options) + b"\n")
    temporary.replace(destination)


def read_json(path: Path | str) -> Any:
    """Read and decode a JSON file."""
    return orjson.loads(Path(path).read_bytes())
