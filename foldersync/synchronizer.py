from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import os
import shutil
import tempfile
from typing import List, Optional
from .scanner import sha256_file
from .comparator import Comparison


@dataclass
class SyncResult:
    copied_files: List[str]
    backup_files: List[str]
    errors: List[str]


def _safe_destination_path(destination_root: Path, relative: str) -> Path:
    """Reject paths that could escape the destination directory."""
    target = (destination_root / Path(relative)).resolve()
    root = destination_root.resolve()

    if target != root and root not in target.parents:
        raise ValueError(f"Unsafe relative path rejected: {relative}")

    return target


def synchronize(source: Path, destination: Path, comparison: Comparison,
                backup_root: Path) -> SyncResult:
    """
    Copy only files identified as new/modified.
    Existing destination files are backed up before replacement.
    Each copy uses a temporary file and os.replace for safer writes.
    """
    copied: List[str] = []
    backups: List[str] = []
    errors: List[str] = []

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_run = backup_root / timestamp

    for relative in comparison.update_files:
        source_file = source / Path(relative)
        destination_file = _safe_destination_path(destination, relative)

        try:
            # Re-hash source immediately before copying. If it changed since
            # comparison, stop for this file instead of copying an unreviewed version.
            expected_hash = comparison.source_files[relative]
            if sha256_file(source_file) != expected_hash:
                errors.append(f"{relative}: source changed after analysis; skipped")
                continue

            destination_file.parent.mkdir(parents=True, exist_ok=True)

            if destination_file.exists():
                backup_file = backup_run / Path(relative)
                backup_file.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(destination_file, backup_file)
                backups.append(str(backup_file))

            # Write to a temp file in the destination directory, then atomically replace.
            fd, temp_name = tempfile.mkstemp(
                prefix=".foldersync_", suffix=".tmp",
                dir=str(destination_file.parent)
            )
            os.close(fd)
            temp_file = Path(temp_name)

            try:
                shutil.copy2(source_file, temp_file)
                if sha256_file(temp_file) != expected_hash:
                    raise RuntimeError("copied file hash did not match analyzed source")
                os.replace(temp_file, destination_file)
            finally:
                if temp_file.exists():
                    temp_file.unlink()

            copied.append(relative)

        except Exception as exc:
            errors.append(f"{relative}: {exc}")

    return SyncResult(copied_files=copied, backup_files=backups, errors=errors)
