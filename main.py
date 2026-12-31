from datetime import datetime
from pathlib import Path
import configparser
import shutil
import sys

from seven_zip import create_zip

PER_FOLDER = True  # True: one zip per subfolder, False: one zip of the whole source
MAX_BACKUPS = 1  # per history, must be 1 or more (or validate raises SystemExit)
PREFIX = "backup_"  # "backup_YYYY-MM-DD_HH-MM-SS.zip"
SZIP_LEVEL = "5"  # 0=store, 1=fastest, 5=normal, 9=ultra
SZIP_THREADS = "on"  # "on" or integer string like "4"

is_frozen = getattr(sys, "frozen", False)
BASE_DIR = Path(sys.executable if is_frozen else __file__).resolve().parent
CONFIG_FILE = BASE_DIR / "config.ini"


def abort(msg: str):
    raise SystemExit(f"error: {msg!r}")


def readPaths() -> tuple[Path, Path]:
    config = configparser.ConfigParser(interpolation=None)
    if not config.read(CONFIG_FILE, encoding="utf-8-sig"):
        abort(f"Config file not found: {CONFIG_FILE}")
    # now get the source and destinations paths
    source = config.get("paths", "source", fallback="").strip().strip('"')
    destination = config.get("paths", "destination", fallback="").strip().strip('"')
    if not source or not destination:
        abort(f"Set 'source' and 'destination' under [paths] in {CONFIG_FILE}")
    return Path(source), Path(destination)


def validate(source: Path, destination: Path, temp_dir: Path):
    if MAX_BACKUPS < 1:
        abort("MAX_BACKUPS must be 1 or more.")
    if SZIP_LEVEL not in set("0123456789"):
        abort(f"SZIP_LEVEL must be 0-9, got: {SZIP_LEVEL}")
    threads = SZIP_THREADS
    if threads != "on" and not (threads.isdecimal() and int(threads) > 0):
        abort(f"SZIP_THREADS must be 'on' or a positive integer, got: {threads}")
    for name, path in (("Source", source), ("Destination", destination)):
        if not path.is_absolute():
            abort(f"{name} must be an absolute path: {path}")
    if not source.is_dir():
        abort(f"Source folder not found: {source}")
    try:
        if not any(source.iterdir()):
            abort(f"Source folder is empty: {source}")
    except OSError as e:
        abort(f"Cannot read source folder: {e}")
    if destination.exists() and not destination.is_dir():
        abort(f"Destination is not a directory: {destination}")
    src, dst, tmp = (p.resolve() for p in (source, destination, temp_dir))
    if dst.is_relative_to(src) or src.is_relative_to(dst):
        abort("Source and destination cannot contain each other.")
    if tmp.is_relative_to(src) or src.is_relative_to(tmp):
        abort(f"Source overlaps the temp folder, which gets deleted: {temp_dir}")
    if tmp.is_relative_to(dst):
        abort("Temp folder would be inside the destination. Don't use a drive root.")


def createBackup(
    source: Path, destination: Path, temp_dir: Path, exclude: tuple[str, ...] = ()
) -> Path:
    # zip is made outside the synced destination
    destination.mkdir(parents=True, exist_ok=True)
    zip_name = PREFIX + datetime.now().strftime("%Y-%m-%d_%H-%M-%S") + ".zip"
    temp_dir.mkdir(parents=True, exist_ok=True)
    temp_zip = temp_dir / zip_name
    final_zip = destination / zip_name

    try:
        create_zip(source, temp_zip, SZIP_LEVEL, SZIP_THREADS, exclude)
        if not temp_zip.exists() or temp_zip.stat().st_size == 0:
            raise RuntimeError("Backup zip is empty or missing.")
        temp_zip.replace(final_zip)
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)
    return final_zip


def deleteOldBackups(destination: Path):
    # Delete older matching zip archives in destination, keeping the newest MAX_BACKUPS.
    backups = sorted(destination.glob(f"{PREFIX}*.zip"))
    for old in backups[:-MAX_BACKUPS]:
        old.unlink()
        print(f"Deleted: {destination.name}/{old.name}")


def backupFolders(source: Path, destination: Path, temp_dir: Path):
    # one zip history per folder inside source (one folder per pendrive)
    folders = sorted(
        p for p in source.iterdir() if p.is_dir() and not p.name.startswith("_")
    )
    if not folders:
        abort(f"No folders to back up in: {source}")

    failed = []
    for folder in folders:
        try:
            if not any(folder.iterdir()):
                print(f"Skipped (empty): {folder.name}")
                continue
            history = destination / folder.name
            print(f"Created: {createBackup(folder, history, temp_dir)}")
            deleteOldBackups(history)  # * only runs if the new zip succeeded
        except (OSError, RuntimeError) as e:
            print(f"Failed: {folder.name}: {e}")
            failed.append(folder.name)

    if failed:  # non-zero exit code so Task Scheduler shows the failure
        abort(f"Backup failed for: {', '.join(failed)}")


def backupWhole(source: Path, destination: Path, temp_dir: Path):
    # a single zip history for the entire source folder
    items = list(source.iterdir())
    excluded = tuple(p.name for p in items if p.is_dir() and p.name.startswith("_"))

    if len(excluded) == len(items):  # an empty zip would replace a good backup
        abort(f"Nothing to back up in: {source}")

    print(f"Created: {createBackup(source, destination, temp_dir, excluded)}")
    deleteOldBackups(destination)  # * only runs if the new zip succeeded


if __name__ == "__main__":
    source, destination = readPaths()
    temp_dir = destination.parent / "_backup_temp"  # outside the synced folder
    validate(source, destination, temp_dir)
    if PER_FOLDER:
        backupFolders(source, destination, temp_dir)
    else:
        backupWhole(source, destination, temp_dir)
