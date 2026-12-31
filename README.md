# sync-backup

A small Python script that uses 7-Zip to archive a source folder, either each subfolder separately or as a whole, with a timestamp, and keeps only the latest copies.
This repository is primarily intended to showcase my work and development process.

## Why I built it

I wanted a recent copy of my backup partition on another device, in case something happens to my computer. Instead of syncing the whole folder, this script archives each pendrive's folder with a timestamp, keeps only the latest copies, and lets [Syncthing](https://syncthing.net/) send them over.

## How it evolved

1. A simple script that zips a folder and rotates old copies.
2. Paths moved to `config.ini`, so I can change them without touching the code.
3. The default dropped to 3 copies, since my backup folder is about 10 GB.
4. Switched archive creation from `shutil.make_archive` to 7-Zip (`7z.exe` / `7za.exe`) for faster multi-threaded backups.
5. One archive history per subfolder (one per pendrive) instead of a single zip of everything.
6. The default dropped to 1 copy per folder.
7. Added `PER_FOLDER` to switch between per-folder and whole-directory backups.
8. Top-level folders starting with `_` are now skipped in both modes.

## Features

- **Two modes:** one history per subfolder, or a single archive of the whole `source`
- **Skip folders with `_`:** in both modes, top-level folders in `source` whose names start with `_` (such as `_manual_backup`) are not backed up by the script
- **Dated archives**, such as `backup_2026-12-25_15-17-07.zip`
- **Automatic rotation:** keeps only the newest copy in each history by default
- **7-Zip backend:** auto-detects `7z` / `7za` in `PATH` or standard Windows install paths
- **Sync-friendly:** each archive is built in `_backup_temp` outside the destination folder, then moved in with `replace()`
- **Safety checks:** validates the settings and paths before running: paths must be absolute, the source must exist and not be empty, and the source, destination and temporary folder must not overlap dangerously
- **Failure isolation:** empty folders are skipped, and if one folder fails, the others are still backed up

## How to run it

### Requirements

- Python 3.9 or newer
- [7-Zip](https://www.7-zip.org/) (`7z.exe` or `7za.exe` in `PATH` or default `Program Files` locations)
- Windows, if you want to schedule it with Task Scheduler
- Syncthing (optional), for syncing to other devices

### Configure

Create a `config.ini` file next to `main.py`. It is listed in `.gitignore`, so your local paths are not committed.
Both paths must be absolute, and `destination` can't be a drive root such as `G:\`.

```ini
[paths]
source = K:\00 BACKUPS
destination = K:\backups-history
```

### Choose a mode

Set `PER_FOLDER` at the top of [`main.py`](main.py).

| Mode                 | `PER_FOLDER` | Archives are saved in        | Files directly in `source` | Folders starting with `_` |
| -------------------- | ------------ | ---------------------------- | -------------------------- | ------------------------- |
| Per folder (default) | `True`       | `destination\<folder name>\` | Not included               | Skipped                   |
| Whole directory      | `False`      | `destination\`               | Included                   | Skipped                   |

Switching modes does not delete the other mode's archives, so remove those by hand.

> [!IMPORTANT]
> Skipped folders are **not backed up**. If you need a copy of them, make it yourself.

Per-folder layout:

```text
K:\00 BACKUPS\              K:\backups-history\
├── BLUEBERRY-USB\          ├── BLUEBERRY-USB\
│                           │   └── backup_2026-12-25_15-17-07.zip
└── HIPPO-USB\              └── HIPPO-USB\
                                └── backup_2026-12-25_15-17-09.zip
```

### Run

```bash
python main.py
```

```text
Created: K:\backups-history\BLUEBERRY-USB\backup_2026-12-25_15-17-07.zip
Deleted: BLUEBERRY-USB/backup_2026-12-04_15-00-00.zip
```

The `Deleted` line appears only once there are more archives than the limit.

### Settings

Edit these constants at the top of [`main.py`](main.py):

| Constant            | Default   | Description                                                                     |
| ------------------- | --------- | ------------------------------------------------------------------------------- |
| `PER_FOLDER`        | `True`    | `True` for one history per subfolder, `False` for the whole directory           |
| `MAX_BACKUPS`       | `1`       | Archives to keep in each history (1 or more)                                    |
| `PREFIX`            | `backup_` | Filename prefix. Rotation only deletes `.zip` files that start with it          |
| `SZIP_LEVEL`        | `"5"`     | 7-Zip compression level (`0` = store, `1` = fastest, `5` = normal, `9` = ultra) |
| `SZIP_THREADS`      | `"on"`    | 7-Zip thread count (`"on"` or a positive number as a string, such as `"4"`)     |

> [!NOTE]
> Every run creates full archives. Allow free space for all kept copies, plus one extra copy of the largest archive while it is being built in `_backup_temp` (next to `destination`).

## Automate it

In Windows Task Scheduler:

1. Select **Create Basic Task** (or **Create Task**) and choose how often to run it.
2. Choose **Start a program** and select `pythonw.exe` (runs without a console window) or `python.exe`.
3. In **Add arguments**, enter the full path to `main.py` in quotes.
4. Set **Start in** to the folder containing `main.py` and `config.ini`.
5. In the task properties, enable **Run task as soon as possible after a scheduled start is missed**, and set concurrent instance handling to **Do not start a new instance**.

With `pythonw.exe` you won't see messages, so check **Last Run Result** in Task Scheduler (`0x0` means success).

### Optional: build an executable

```bash
pip install pyinstaller
pyinstaller --onefile --noconsole --name sync-backup main.py
```

Copy `config.ini` next to the generated `dist/sync-backup.exe`.

## Sync with Syncthing

Share only the destination folder. Set it to **Send Only** on the computer and **Receive Only** on the phone, so rotated archives are also removed from the phone.

## Contributions

This project does not currently maintain separate contribution guidelines or accept guaranteed contributions.

## License

No open-source license has been selected. Viewing the source does not grant permission to reuse, modify, or distribute it. All rights remain with the author unless otherwise stated.

## Maintainer

Created and maintained by [Josimar M. (@josmrpy)](https://github.com/josmrpy).
