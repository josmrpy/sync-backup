# sync-backup

A small Python script that archives a backup folder using 7-Zip with a timestamp and keeps only the latest copies.
This repository is primarily intended to showcase my work and development process.

## Why I built it

I wanted a recent copy of my backup partition on another device, in case something happens to my computer. Instead of syncing the whole folder, this script archives it with a timestamp, keeps only the latest copies, and lets [Syncthing](https://syncthing.net/) send them over.

## How it evolved

1. A simple script that zips a folder and rotates old copies.
2. Paths moved to `config.ini`, so I can change them without touching the code.
3. The default dropped to 3 copies, since my backup folder is about 10 GB.
4. Switched archive creation from `shutil.make_archive` to 7-Zip (`7z.exe` / `7za.exe`) for faster multi-threaded backups.

## Features

- **Dated archives**, such as `backup_2026-12-25_15-17-07.zip`
- **Automatic rotation:** keeps the newest 3 by default
- **7-Zip backend:** auto-detects `7z` / `7za` in `PATH` or standard Windows install paths
- **Sync-friendly:** each archive is built in `_backup_temp` outside the destination folder, then moved in with `replace()`
- **Integrity & safety checks:** stops if the source is missing or empty, if the destination is inside the source, if 7-Zip fails, or if the resulting archive is missing or empty

## How to run it

### Requirements

- Python 3.9 or newer
- [7-Zip](https://www.7-zip.org/) (`7z.exe` or `7za.exe` in `PATH` or default `Program Files` locations)
- Windows, if you want to schedule it with Task Scheduler
- Syncthing (optional), for syncing to other devices

### Configure

Create a `config.ini` file next to `main.py`. It is listed in `.gitignore`, so your local paths are not committed.

```ini
[paths]
source = D:\Backups
destination = D:\backups-history
```

### Run

```bash
python main.py
```

```text
Created: D:\backups-history\backup_2026-12-25_15-17-07.zip
Deleted: backup_2026-12-04_15-00-00.zip
```

The `Deleted` line appears only once there are more archives than the limit.

### Settings

Edit these constants at the top of [`main.py`](main.py):

| Constant            | Default   | Description                                                                     |
| ------------------- | --------- | ------------------------------------------------------------------------------- |
| `MAX_BACKUPS`       | `3`       | Number of archives to keep (1 or more)                                          |
| `PREFIX`            | `backup_` | Filename prefix. Rotation only deletes `.zip` files that start with it          |
| `SEVEN_ZIP_LEVEL`   | `"1"`     | 7-Zip compression level (`0` = store, `1` = fastest, `5` = normal, `9` = ultra) |
| `SEVEN_ZIP_THREADS` | `"on"`    | 7-Zip thread count (`"on"` or a thread count string such as `"4"`)              |

> [!NOTE]
> Every run creates a full archive. Allow free space for `MAX_BACKUPS + 1` copies on the computer (plus temporary space in `_backup_temp` next to `destination`).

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
pyinstaller --onefile --noconsole --name backups-history main.py
```

Copy `config.ini` next to the generated `dist/backups-history.exe`.

## Sync with Syncthing

Share only the destination folder. Set it to **Send Only** on the computer and **Receive Only** on the phone, so rotated archives are also removed from the phone.

## Contributions

This project does not currently maintain separate contribution guidelines or accept guaranteed contributions.

## License

No open-source license has been selected. Viewing the source does not grant permission to reuse, modify, or distribute it. All rights remain with the author unless otherwise stated.

## Maintainer

Created and maintained by [Josimar M. (@josmrpy)](https://github.com/josmrpy).
