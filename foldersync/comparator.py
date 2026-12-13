from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List
from .scanner import scan_folder
import pathspec


@dataclass
class Comparison:
    source_files: Dict[str, str]
    destination_files: Dict[str, str]
    new_files: List[str]
    modified_files: List[str]
    identical_files: List[str]
    destination_only_files: List[str]
    ignored_source: int
    ignored_destination: int

    @property
    def update_files(self) -> List[str]:
        return sorted(self.new_files + self.modified_files)


def compare_folders(source: Path, destination: Path,
                    ignore_rules: pathspec.PathSpec) -> Comparison:
    source_files, ignored_source = scan_folder(source, ignore_rules)
    destination_files, ignored_destination = scan_folder(destination, ignore_rules)

    new_files = sorted(p for p in source_files if p not in destination_files)
    modified_files = sorted(
        p for p in source_files
        if p in destination_files and source_files[p] != destination_files[p]
    )
    identical_files = sorted(
        p for p in source_files
        if p in destination_files and source_files[p] == destination_files[p]
    )
    destination_only = sorted(p for p in destination_files if p not in source_files)

    return Comparison(
        source_files=source_files,
        destination_files=destination_files,
        new_files=new_files,
        modified_files=modified_files,
        identical_files=identical_files,
        destination_only_files=destination_only,
        ignored_source=ignored_source,
        ignored_destination=ignored_destination,
    )
