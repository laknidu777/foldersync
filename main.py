from pathlib import Path
import sys

from foldersync.ignore import load_ignore_rules
from foldersync.comparator import compare_folders
from foldersync.synchronizer import synchronize
from foldersync.reporting import write_report, create_updated_files_zip
from foldersync.history import append_history


APP_DIR = Path(__file__).resolve().parent
CONFIG_DIR = APP_DIR / "config"
REPORT_DIR = APP_DIR / "reports"
HISTORY_FILE = APP_DIR / "history" / "sync_history.json"
BACKUP_DIR = APP_DIR / "backups"
EXPORT_DIR = APP_DIR / "exports"
IGNORE_FILE = CONFIG_DIR / ".foldersyncignore"


def ask_folder(prompt: str) -> Path:
    while True:
        raw = input(prompt).strip().strip('"').strip("'")
        if not raw:
            print("Please enter a folder path.")
            continue

        path = Path(raw).expanduser()
        if not path.exists():
            print("That path does not exist. Check that the network drive is connected.")
            continue
        if not path.is_dir():
            print("That path is not a directory.")
            continue

        return path.resolve()


def validate_folders(source: Path, destination: Path) -> bool:
    if source == destination:
        print("ERROR: Source and destination must be different folders.")
        return False

    # Prevent a source/destination nested inside the other. This avoids confusing
    # recursive comparisons and accidental copying into the source tree.
    if source in destination.parents or destination in source.parents:
        print("ERROR: Source and destination cannot contain one another.")
        return False

    return True


def display_comparison(source: Path, destination: Path, direction: str, result) -> None:
    print("\n" + "=" * 68)
    print("FOLDERSYNC - ANALYSIS")
    print("=" * 68)
    print(f"Direction:    {direction}")
    print(f"SOURCE:       {source}")
    print(f"DESTINATION:  {destination}")
    print("-" * 68)
    print(f"Source files scanned:       {len(result.source_files)}")
    print(f"Destination files scanned:  {len(result.destination_files)}")
    print(f"Ignored source files:        {result.ignored_source}")
    print(f"Ignored destination files:   {result.ignored_destination}")
    print(f"New files to copy:           {len(result.new_files)}")
    print(f"Modified files to replace:   {len(result.modified_files)}")
    print(f"Identical files:             {len(result.identical_files)}")
    print(f"Destination-only files:      {len(result.destination_only_files)}")

    print("\nFILES THAT WILL BE COPIED")
    print("-" * 68)
    for relative in result.new_files:
        print(f"[NEW]      {relative}")
    for relative in result.modified_files:
        print(f"[MODIFIED] {relative}")

    if not result.update_files:
        print("No updates required.")

    print("\nDESTINATION-ONLY FILES (WILL NOT BE DELETED)")
    print("-" * 68)
    for relative in result.destination_only_files:
        print(f"[EXTRA]    {relative}")
    if not result.destination_only_files:
        print("(none)")
    print("=" * 68)


def main() -> int:
    print("\n" + "=" * 48)
    print("             FOLDERSYNC v1.0")
    print("       Directional Folder Synchronizer")
    print("=" * 48)
    print("\nChoose synchronization direction:")
    print("1. Push (your local folder -> network folder)")
    print("2. Pull (network folder -> your local folder)")
    choice = input("\nChoice (1/2): ").strip()

    if choice == "1":
        direction = "Push"
        source_label = "LOCAL / DESKTOP SOURCE"
        destination_label = "NETWORK DESTINATION"
    elif choice == "2":
        direction = "Pull"
        source_label = "NETWORK SOURCE"
        destination_label = "LOCAL / DESKTOP DESTINATION"
    else:
        print("Invalid choice.")
        return 1

    print("\nEnter the two folder locations.")
    source = ask_folder(f"\n{source_label} path: ")
    destination = ask_folder(f"\n{destination_label} path: ")

    if not validate_folders(source, destination):
        return 1

    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    ignore_rules = load_ignore_rules(IGNORE_FILE)

    print("\nAnalyzing folders. Large projects may take a little while...")
    try:
        comparison = compare_folders(source, destination, ignore_rules)
    except (OSError, RuntimeError) as exc:
        print(f"\nAnalysis failed: {exc}")
        print("Check folder permissions and network availability.")
        return 1

    display_comparison(source, destination, direction, comparison)

    # Save a preview report before asking for the copy confirmation.
    preview_report = write_report(
        REPORT_DIR, source, destination, direction, comparison
    )
    print(f"\nAnalysis report saved: {preview_report}")

    if not comparison.update_files:
        print("\nNothing needs to be copied.")
        append_history(HISTORY_FILE, {
            "direction": direction,
            "source": str(source),
            "destination": str(destination),
            "status": "no_changes",
            "copied_files": [],
        })
        return 0

    print("\nOnly the listed NEW and MODIFIED files will be copied.")
    print("Destination-only files will NOT be deleted.")
    confirm = input("Continue and update the destination? (Y/N): ").strip().lower()

    if confirm not in ("y", "yes"):
        print("Synchronization cancelled. No files were copied.")
        append_history(HISTORY_FILE, {
            "direction": direction,
            "source": str(source),
            "destination": str(destination),
            "status": "cancelled",
            "planned_files": comparison.update_files,
            "copied_files": [],
        })
        return 0

    print("\nCopying files...")
    result = synchronize(source, destination, comparison, BACKUP_DIR)

    print("\n" + "=" * 60)
    print("SYNCHRONIZATION FINISHED")
    print("=" * 60)
    print(f"Successfully copied: {len(result.copied_files)}")
    print(f"Backups created:     {len(result.backup_files)}")
    print(f"Errors:              {len(result.errors)}")

    if result.errors:
        print("\nERRORS:")
        for error in result.errors:
            print(f"- {error}")

    final_report = write_report(
        REPORT_DIR, source, destination, direction, comparison, result
    )
    print(f"\nTXT report: {final_report}")

    export_choice = input(
        "\nCreate a ZIP containing successfully updated files? (Y/N): "
    ).strip().lower()

    zip_path = None
    if export_choice in ("y", "yes"):
        try:
            zip_path = create_updated_files_zip(
                EXPORT_DIR, source, result.copied_files
            )
            print(f"Updated files ZIP: {zip_path}")
        except OSError as exc:
            print(f"Could not create ZIP export: {exc}")

    status = "success" if not result.errors else "partial_success"
    append_history(HISTORY_FILE, {
        "direction": direction,
        "source": str(source),
        "destination": str(destination),
        "status": status,
        "planned_files": comparison.update_files,
        "copied_files": result.copied_files,
        "errors": result.errors,
        "report": str(final_report),
        "zip_export": str(zip_path) if zip_path else None,
        "backup_files": result.backup_files,
    })

    print(f"\nHistory updated: {HISTORY_FILE}")
    print("\nFolderSync operation complete.")
    return 0 if not result.errors else 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\n\nOperation interrupted by user.")
        raise SystemExit(130)
