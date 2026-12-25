from datetime import datetime
from pathlib import Path
import configparser
import shutil
import sys

MAX_BACKUPS = 3  # default is 3, must be 1 or more (or def validate raises systemExit)
PREFIX = "backup_"  # "backup_2026-12-25_15-17-07.zip"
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
        raise SystemExit(msg)  # formatter's fault
    return Path(source), Path(destination)


def validate(source: Path, destination: Path):
    if MAX_BACKUPS < 1:  # check 1
        raise SystemExit("error: MAX_BACKUPS must be 1 or more.")
    if not source.is_dir() or not any(source.iterdir()):  # check 2
        raise SystemExit(f"error: Source folder is missing or empty: {source}")
    if destination.resolve().is_relative_to(source.resolve()):  # check 3
        raise SystemExit("error: Destination cannot be inside the source folder.")


def createBackup(source: Path, destination: Path) -> Path:
    # YYYY-MM-DD_HH-MM-SS time format
    # zip is made outside the destination so Syncthing never sends a partial zip
    destination.mkdir(parents=True, exist_ok=True)
    zip_name = PREFIX + datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    temp_dir = destination.parent / "_backup_temp"
    temp_dir.mkdir(exist_ok=True)
    try:
        temp_zip = Path(shutil.make_archive(str(temp_dir / zip_name), "zip", source))
        # move the completed zip into destination (rename/replace)
        final_zip = destination / temp_zip.name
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
        print(f"Deleted: {old.name}")


if __name__ == "__main__":
    source, destination = readPaths()
    validate(source, destination)
    print(f"Created: {createBackup(source, destination)}")
    deleteOldBackups(destination)  # only runs if the new zip succeeded
