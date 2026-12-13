from pathlib import Path
import hashlib
from typing import Dict, Tuple
import pathspec


CHUNK_SIZE = 1024 * 1024


def sha256_file(path: Path) -> str:
    """Hash a file incrementally so large files do not fill memory."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(CHUNK_SIZE)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def scan_folder(folder: Path, ignore_rules: pathspec.PathSpec) -> Tuple[Dict[str, str], int]:
    """
    Return {relative_posix_path: sha256} and the number of ignored files.
    Symlinks are skipped to avoid following links outside the selected tree.
    """
    results: Dict[str, str] = {}
    ignored_count = 0

    for path in folder.rglob("*"):
        try:
            if path.is_symlink():
                continue
            if not path.is_file():
                continue

            relative = path.relative_to(folder).as_posix()

            if ignore_rules.match_file(relative):
                ignored_count += 1
                continue

            results[relative] = sha256_file(path)
        except (PermissionError, OSError) as exc:
            raise RuntimeError(f"Could not read '{path}': {exc}") from exc

    return results, ignored_count
