import json
from datetime import datetime
from pathlib import Path
from typing import Any


def append_history(history_file: Path, record: dict[str, Any]) -> None:
    history_file.parent.mkdir(parents=True, exist_ok=True)

    records = []
    if history_file.exists():
        try:
            records = json.loads(history_file.read_text(encoding="utf-8"))
            if not isinstance(records, list):
                records = []
        except (json.JSONDecodeError, OSError):
            # Preserve a damaged history file rather than silently overwriting it.
            damaged = history_file.with_suffix(".corrupt.json")
            if not damaged.exists():
                history_file.replace(damaged)
            records = []

    record["timestamp"] = datetime.now().astimezone().isoformat(timespec="seconds")
    records.append(record)

    temp_file = history_file.with_suffix(".tmp")
    temp_file.write_text(json.dumps(records, indent=2), encoding="utf-8")
    temp_file.replace(history_file)
