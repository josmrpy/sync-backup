from pathlib import Path
import shutil
import subprocess


class SevenZipError(RuntimeError):
    """Raised when a 7-Zip operation fails."""


def find_executable() -> Path:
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

    raise SevenZipError(
        "7-Zip executable (7z.exe / 7za.exe) not found. "
        "Install 7-Zip or add it to PATH."
    )


def create_zip(
    source: Path,
    output: Path,
    compression_level: str = "5",
    threads: str = "on",
    exclude: tuple[str, ...] = (),
) -> None:
    executable = find_executable()

    command = [
        str(executable),
        "a",
        "-tzip",
        f"-mx={compression_level}",
        f"-mmt={threads}",
        "-bb0",
        str(output),
        ".",
        *(f"-x!{name}" for name in exclude),  # sin "r": solo el primer nivel
    ]

    creationflags = (
        subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") else 0
    )

    try:
        result = subprocess.run(
            command,
            cwd=source,
            capture_output=True,
            text=True,
            errors="replace",
            check=False,
            creationflags=creationflags,
        )
    except OSError as e:
        raise SevenZipError(f"Unable to execute 7-Zip: {e}") from e

    if result.returncode != 0:
        details = (result.stderr or result.stdout).strip()
        raise SevenZipError(f"7-Zip failed ({result.returncode}): {details}")
