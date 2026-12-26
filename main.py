from datetime import datetime
from pathlib import Path
import configparser
import os
import shutil
import subprocess
import sys

PER_FOLDER = True  # True: one zip per subfolder, False: one zip of the whole source
MAX_BACKUPS = 1  # per history, must be 1 or more (or def validate raises systemExit)
PREFIX = "backup_"  # "backup_2026-12-25_15-17-07.zip"
SEVEN_ZIP_LEVEL = "5"  # 0=store, 1=fastest, 5=normal, 9=ultra
SEVEN_ZIP_THREADS = "on"  # "on" or integer string like "4"

isFrozen = getattr(sys, "frozen", False)
BASE_DIR = Path(sys.executable if isFrozen else __file__).resolve().parent
CONFIG_FILE = BASE_DIR / "config.ini"


def readPaths() -> tuple[Path, Path]:
    config = configparser.ConfigParser(interpolation=None)
    if not config.read(CONFIG_FILE, encoding="utf-8-sig"):
        raise SystemExit(f"error: Config file not found: {CONFIG_FILE}")
    # now get the source and destinations paths
    source = config.get("paths", "source", fallback="").strip().strip('"')
    destination = config.get("paths", "destination", fallback="").strip().strip('"')
    if not source or not destination:
        msg = f"error: Set 'source' and 'destination' under [paths] in {CONFIG_FILE}"
        raise SystemExit(msg)
    return Path(source), Path(destination)


def validate(source: Path, destination: Path):
    if MAX_BACKUPS < 1:  # check 1
        raise SystemExit("error: MAX_BACKUPS must be 1 or more.")
    if not source.is_dir() or not any(source.iterdir()):  # check 2
        raise SystemExit(f"error: Source folder is missing or empty: {source}")
    if destination.resolve().is_relative_to(source.resolve()):  # check 3
        raise SystemExit("error: Destination cannot be inside the source folder.")


def findSevenZip() -> Path:
    candidates = [
        shutil.which("7z"),
        shutil.which("7za"),
        r"C:\Program Files\7-Zip\7z.exe",
        r"C:\Program Files (x86)\7-Zip\7z.exe",
    ]
    for candidate in candidates:
        if candidate:
            path = Path(candidate)
            if path.is_file():
                return path
    raise RuntimeError(
        "error: 7-Zip executable (7z.exe / 7za.exe) not found. Install 7-Zip or add it to PATH."
    )


def createBackup(source: Path, destination: Path, temp_dir: Path) -> Path:
    # YYYY-MM-DD_HH-MM-SS time format
    # zip is made outside the destination so Syncthing never sends a partial zip
    # destination is where this history lives: the root or backups-history/NAME
    seven_zip = findSevenZip()
    destination.mkdir(parents=True, exist_ok=True)
    zip_name = PREFIX + datetime.now().strftime("%Y-%m-%d_%H-%M-%S") + ".zip"
    temp_dir.mkdir(exist_ok=True)
    temp_zip = temp_dir / zip_name
    final_zip = destination / zip_name

    cmd = [
        str(seven_zip),
        "a",
        "-tzip",
        f"-mx={SEVEN_ZIP_LEVEL}",
        f"-mmt={SEVEN_ZIP_THREADS}",
        "-bb0",
        str(temp_zip),
        ".",
    ]

    creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    try:
        result = subprocess.run(
            cmd,
            cwd=source,
            capture_output=True,
            text=True,
            errors="replace",
            check=False,
            creationflags=creationflags,
        )
        if result.returncode != 0:
            details = (result.stderr or result.stdout).strip()
            raise RuntimeError(f"error: 7-Zip failed ({result.returncode}): {details}")
        # move the completed zip into destination (rename/replace)
        temp_zip.replace(final_zip)
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)

    if not final_zip.exists() or final_zip.stat().st_size == 0:
        raise RuntimeError(f"error: Backup zip is empty or missing: {final_zip}")
    return final_zip


def deleteOldBackups(destination: Path):
    # Delete older matching zip archives in destination, keeping the newest MAX_BACKUPS.
    backups = sorted(destination.glob(f"{PREFIX}*.zip"))
    for old in backups[:-MAX_BACKUPS]:
        old.unlink()
        print(f"Deleted: {destination.name}/{old.name}")


def backupFolders(source: Path, destination: Path, temp_dir: Path):
    # one zip history per folder inside source (one folder per pendrive)
    folders = sorted(p for p in source.iterdir() if p.is_dir())
    if not folders:
        raise SystemExit(f"error: No folders to back up in: {source}")

    failed = []
    for folder in folders:
        try:
            if not any(folder.iterdir()):
                print(f"Skipped (empty): {folder.name}")
                continue
            history = destination / folder.name
            print(f"Created: {createBackup(folder, history, temp_dir)}")
            deleteOldBackups(history)  # only runs if the new zip succeeded
        except (OSError, RuntimeError) as e:
            print(f"Failed: {folder.name}: {e}")
            failed.append(folder.name)

    if failed:  # non-zero exit code so Task Scheduler shows the failure
        raise SystemExit(f"error: Backup failed for: {', '.join(failed)}")


def backupWhole(source: Path, destination: Path, temp_dir: Path):
    # a single zip history for the entire source folder
    print(f"Created: {createBackup(source, destination, temp_dir)}")
    deleteOldBackups(destination)  # only runs if the new zip succeeded


if __name__ == "__main__":
    source, destination = readPaths()
    validate(source, destination)
    temp_dir = destination.parent / "_backup_temp"  # outside the synced folder
    if PER_FOLDER:
        backupFolders(source, destination, temp_dir)
    else:
        backupWhole(source, destination, temp_dir)
