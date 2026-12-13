# FolderSync

A Windows-friendly, command-line, directional folder synchronizer.

## Features

- Push: local/Desktop folder -> network folder.
- Pull: network folder -> local/Desktop folder.
- Prompts for both folder paths on every run.
- SHA-256 content comparison (not just timestamps or file sizes).
- Git-style ignore patterns in `config/.foldersyncignore`.
- Shows new, modified, identical, and destination-only files.
- Requires confirmation before copying.
- Copies only new and modified files.
- Does not delete destination-only files.
- Backs up overwritten destination files.
- Writes TXT reports containing relative file paths and full source/destination roots.
- Optionally creates a ZIP containing successfully copied files.
- Records operations in JSON history.

## Requirements

- Python 3.10 or newer recommended.
- Access to the source and destination folders.
- For network shares, connect/map the network drive before starting FolderSync.

## Install on Windows

Open PowerShell in this project folder:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
```

If PowerShell blocks activation, you can skip activation and use:

```powershell
py -m pip install -r requirements.txt
```

## Run

```powershell
py main.py
```

Choose Push or Pull, then enter the source and destination paths when prompted.
You can paste paths with or without quotation marks.

Example Push:
- Source: `C:\Users\YourUser\Desktop\Project`
- Destination: `Z:\Project`

Example Pull:
- Source: `Z:\Project`
- Destination: `C:\Users\YourUser\Desktop\Project`

## Ignore rules

Edit `config/.foldersyncignore`. It uses Git-style patterns. Examples:

```gitignore
.env
.env.*
!.env.example
node_modules/
__pycache__/
*.log
```

Ignored files are excluded from comparison and copying. Ignore rules apply to both selected folders.

## Output folders

- `reports/`: comparison and synchronization TXT reports.
- `history/sync_history.json`: chronological operation history.
- `backups/`: copies of destination files before they are overwritten.
- `exports/`: optional ZIP files containing successfully copied files.

## Important behavior and safety

- FolderSync is directional: the source is authoritative for files it contains.
- A new source file is copied to the destination.
- A source file whose content differs is copied over the destination version.
- Files found only in the destination are reported but never deleted.
- It does not merge file contents.
- It does not perform true two-way conflict detection.
- Existing destination files are backed up before replacement.
- The source file is re-hashed before copying to detect changes made after analysis.
- Do not run two FolderSync operations against the same destination simultaneously.
- For a network share, ensure the mapped drive is visible to the same Windows account/session running Python. UNC paths such as `\\server\share\folder` can also be entered directly.
- Test on copies of important data before using it on production/shared folders.

## Notes

This initial version keeps a history log of operations, but does not use the history as a three-way synchronization baseline. This is intentional because the selected workflow is manual directional Push/Pull.
