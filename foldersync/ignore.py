from pathlib import Path
import pathspec


def load_ignore_rules(ignore_file: Path) -> pathspec.PathSpec:
    """Load .gitignore-style patterns from the configured ignore file."""
    if not ignore_file.exists():
        return pathspec.PathSpec.from_lines("gitwildmatch", [])

    lines = ignore_file.read_text(encoding="utf-8-sig").splitlines()
    return pathspec.PathSpec.from_lines("gitwildmatch", lines)


def is_ignored(relative_path: str, rules: pathspec.PathSpec) -> bool:
    # GitWildMatch expects forward-slash paths.
    return rules.match_file(relative_path.replace("\\", "/"))
