"""Generate API metadata from module data documents."""

from pathlib import Path
from typing import Any

from scripts.common.filesystem import read_json, write_json
from scripts.common.utils import utc_now_iso

API_VERSION = 1
DEFAULT_MODULES = ("news", "boosted", "rashid", "worlds", "events")


def update_metadata(
    api_dir: Path | str,
    module: str,
    updated_at: str,
) -> dict[str, Any]:
    """Update a module timestamp and generate metadata.json."""
    directory = Path(api_dir)
    path = directory / "metadata.json"
    if path.exists():
        current = read_json(path)
        modules = current.get("modules", {})
    else:
        modules = {}
    for name in DEFAULT_MODULES:
        modules.setdefault(name, "")
    modules[module] = updated_at
    metadata = {
        "api_version": API_VERSION,
        "generated_at": utc_now_iso(),
        "modules": modules,
    }
    write_json(path, metadata)
    return metadata
