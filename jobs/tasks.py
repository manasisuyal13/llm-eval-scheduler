import platform
import shutil
import subprocess
import sys
import zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def disk_usage():
    total, used, free = shutil.disk_usage(ROOT)
    return f"Disk {used / total:.0%} used, {free / 1024**3:.1f} GB free"


def backup_source():
    folder = ROOT / "backups"
    folder.mkdir(exist_ok=True)
    target = folder / f"source_{datetime.now():%Y%m%d_%H%M%S_%f}.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in ROOT.rglob("*.py"):
            relative = path.relative_to(ROOT)
            if not {".venv", "venv"} & set(relative.parts):
                archive.write(path, relative)
    for old in sorted(folder.glob("source_*.zip"))[:-5]:  # keep the latest 5
        old.unlink(missing_ok=True)
    return f"Backup created: {target.name}"


def system_info():
    return f"{platform.system()} {platform.release()}, Python {platform.python_version()}"


def script_task(path):
    def run():
        result = subprocess.run([sys.executable, path], capture_output=True,
                                text=True, timeout=60)
        if result.returncode:
            raise RuntimeError(result.stderr.strip()[-300:])
        return (result.stdout.strip().splitlines() or ["Script finished"])[-1]

    setattr(run, "task_name", f"script:{path}")  # used to save and reload the job
    return run


JOB_TYPES = {
    "Disk usage check": disk_usage,
    "Source code backup": backup_source,
    "System information": system_info,
    "Run Python script": None,  # the GUI asks for a file
}


def get_task(name):
    if name.startswith("script:"):
        return script_task(name[len("script:"):])
    return JOB_TYPES.get(name)
