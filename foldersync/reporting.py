from datetime import datetime
from pathlib import Path
from typing import Optional
import zipfile
from .comparator import Comparison
from .synchronizer import SyncResult


def write_report(report_dir: Path, source: Path, destination: Path,
                 direction: str, comparison: Comparison,
                 sync_result: Optional[SyncResult] = None) -> Path:
    report_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    report_path = report_dir / f"sync_{timestamp}.txt"

    lines = [
        "FOLDERSYNC - SYNCHRONIZATION REPORT",
        "=" * 65,
        f"Date: {datetime.now().astimezone().isoformat(timespec='seconds')}",
        f"Direction: {direction}",
        f"Source folder: {source}",
        f"Destination folder: {destination}",
        "",
        "ANALYSIS SUMMARY",
        "-" * 65,
        f"Source files scanned: {len(comparison.source_files)}",
        f"Destination files scanned: {len(comparison.destination_files)}",
        f"Ignored source files: {comparison.ignored_source}",
        f"Ignored destination files: {comparison.ignored_destination}",
        f"New files to copy: {len(comparison.new_files)}",
        f"Modified files to replace: {len(comparison.modified_files)}",
        f"Identical files: {len(comparison.identical_files)}",
        f"Destination-only files (not deleted): {len(comparison.destination_only_files)}",
        "",
        "NEW FILES",
        "-" * 65,
    ]
    
    lines.extend(["(none)"] if not comparison.new_files else [
        f"[NEW] {relative}"
        f"\n     SOURCE: {source / Path(relative)}"
        f"\n     DESTINATION: {destination / Path(relative)}"
        for relative in comparison.new_files
    ])

    lines.extend(["", "MODIFIED FILES", "-" * 65])

    lines.extend(["(none)"] if not comparison.modified_files else [
        f"[MODIFIED] {relative}"
        f"\n     SOURCE: {source / Path(relative)}"
        f"\n     DESTINATION: {destination / Path(relative)}"
        for relative in comparison.modified_files
    ])

    lines.extend(["", "DESTINATION-ONLY FILES (LEFT UNCHANGED)", "-" * 65])
    lines.extend(comparison.destination_only_files or ["(none)"])

    if sync_result is not None:
        lines.extend([
            "", "SYNCHRONIZATION RESULT", "-" * 65,
            f"Files copied successfully: {len(sync_result.copied_files)}",
            f"Existing files backed up: {len(sync_result.backup_files)}",
            f"Errors: {len(sync_result.errors)}",
            "", "COPIED FILES",
            "-" * 65,
        ])
        lines.extend(sync_result.copied_files or ["(none)"])
        lines.extend(["", "ERRORS", "-" * 65])
        lines.extend(sync_result.errors or ["(none)"])
        lines.extend(["", "BACKUP FILES", "-" * 65])
        lines.extend(sync_result.backup_files or ["(none)"])

    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report_path


def create_updated_files_zip(export_dir: Path, source_root: Path,
                             relative_paths: list[str]) -> Path:
    export_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    zip_path = export_dir / f"updated_files_{timestamp}.zip"

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for relative in relative_paths:
            file_path = source_root / Path(relative)
            if file_path.is_file():
                archive.write(file_path, arcname=relative)

    return zip_path
