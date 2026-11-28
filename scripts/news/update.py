"""Create the initial News data document (source parsing is not implemented)."""

from pathlib import Path
import sys

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from scripts.common.filesystem import write_json
from scripts.common.utils import utc_now_iso


def main() -> None:
    """Write an empty News payload to the repository data directory."""
    output_path = REPOSITORY_ROOT / "data" / "news.json"
    write_json(output_path, {"updated_at": utc_now_iso(), "items": []})


if __name__ == "__main__":
    main()
