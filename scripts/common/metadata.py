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


def validate_metadata(api_dir: Path | str) -> dict[str, Any]:
    """Validate metadata and require timestamps for all active API modules."""
    metadata = read_json(Path(api_dir) / "metadata.json")
    if (
        not isinstance(metadata, dict)
        or type(metadata.get("api_version")) is not int
        or metadata["api_version"] != API_VERSION
    ):
        raise ValueError("metadata.json has an invalid API version")
    if (
        not isinstance(metadata.get("generated_at"), str)
        or not metadata["generated_at"].strip()
    ):
        raise ValueError("metadata.json has no generated_at timestamp")
    modules = metadata.get("modules")
    if not isinstance(modules, dict):
        raise ValueError("metadata.json has no modules object")
    for module in DEFAULT_MODULES:
        if not isinstance(modules.get(module), str):
            raise ValueError(f"metadata.json has an invalid timestamp for {module}")
    for module in ("news", "boosted", "rashid"):
        if not modules[module].strip():
            raise ValueError(f"metadata.json has no timestamp for {module}")
    return metadata
