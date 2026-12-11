"""Permission-bounded Android app management over an already-authorized ADB connection.

This module never exposes arbitrary shell execution or other apps' private data.
Destructive operations are restricted to third-party packages and require an
explicit confirmation phrase from the UI.
"""
from pathlib import Path
import os
import re
import sqlite3
import subprocess
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/device", tags=["device-management"])
PACKAGE_RE = re.compile(r"^[A-Za-z0-9_]+(?:\\.[A-Za-z0-9_]+)+$")
ADB = os.getenv("ADB_PATH", "adb")
DB_PATH = Path(os.getenv("DARK_DB_PATH", "dark_ai.db"))
if not DB_PATH.is_absolute():
    DB_PATH = Path(__file__).resolve().parent.parent / DB_PATH


class InstallInput(BaseModel):
    path: str = Field(min_length=1, max_length=500)
    confirm: str = Field(min_length=1, max_length=100)


class PackageAction(BaseModel):
    package: str = Field(min_length=3, max_length=255)
    confirm: str = Field(min_length=1, max_length=300)


def _adb(*args: str, timeout: int = 25) -> str:
    try:
        p = subprocess.run([ADB, *args], capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        raise HTTPException(503, "ADB is not installed or not in PATH.")
    except subprocess.TimeoutExpired:
        raise HTTPException(504, "ADB command timed out. Check Wireless debugging.")
    if p.returncode != 0:
        detail = (p.stderr or p.stdout or "ADB command failed").strip()[-1200:]
        raise HTTPException(502, detail)
    return p.stdout.strip()


def _serial() -> str:
    output = _adb("devices")
    devices = []
    for line in output.splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 2 and parts[1] == "device":
            devices.append(parts[0])
    wanted = os.getenv("ADB_SERIAL", "").strip()
    if wanted:
        if wanted not in devices:
            raise HTTPException(503, "Configured ADB_SERIAL is not connected.")
        return wanted
    if len(devices) != 1:
        raise HTTPException(503, f"Expected one authorized ADB device; found {len(devices)}. Connect the phone and retry.")
    return devices[0]


def _phone(*args: str, timeout: int = 25) -> str:
    return _adb("-s", _serial(), "shell", *args, timeout=timeout)


def _package(value: str) -> str:
    value = value.strip()
    if not PACKAGE_RE.fullmatch(value):
        raise HTTPException(400, "Invalid Android package name.")
    return value


def _third_party_packages() -> set[str]:
    output = _phone("pm", "list", "packages", "-3")
    return {line.removeprefix("package:").strip() for line in output.splitlines() if line.startswith("package:")}


def _require_third_party(package: str) -> str:
    package = _package(package)
    if package not in _third_party_packages():
        raise HTTPException(403, "Changes are limited to third-party apps. System packages are protected.")
    return package


def _audit(action: str, target: str, outcome: str) -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS device_actions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            action TEXT NOT NULL, target TEXT NOT NULL,
            outcome TEXT NOT NULL, created_at TEXT NOT NULL
        )""")
        conn.execute(
            "INSERT INTO device_actions(action,target,outcome,created_at) VALUES(?,?,?,?)",
            (action, target, outcome[:500], datetime.now(timezone.utc).isoformat()),
        )


@router.get("/status")
def device_status():
    serial = _serial()
    return {"connected": True, "serial": serial, "mode": "authorized wireless ADB; not root"}


@router.get("/apps")
def list_apps():
    serial = _serial()
    all_output = _phone("pm", "list", "packages")
    third = _third_party_packages()
    packages = sorted(
        line.removeprefix("package:").strip()
        for line in all_output.splitlines() if line.startswith("package:")
    )
    return {
        "serial": serial,
        "count": len(packages),
        "apps": [{"package": p, "kind": "user" if p in third else "system"} for p in packages],
    }


@router.get("/apps/{package}/info")
def inspect_app(package: str):
    package = _package(package)
    output = _phone("dumpsys", "package", package, timeout=35)
    if not output:
        raise HTTPException(404, "Package information is empty or package was not found.")
    # Return package metadata and permission declarations, not app-private files/data.
    keep = []
    for line in output.splitlines():
        s = line.strip()
        if any(key in s for key in (
            "versionCode=", "versionName=", "targetSdk=", "minSdk=",
            "requested permissions:", "install permissions:", "runtime permissions:",
            "granted=true", "granted=false",
        )):
            keep.append(s[:500])
    return {"package": package, "metadata": keep[:250], "note": "Package metadata only; no private app data is accessed."}


@router.post("/apps/{package}/launch")
def launch_app(package: str):
    package = _require_third_party(package)
    result = _phone("monkey", "-p", package, "1", timeout=20)
    _audit("launch", package, "requested")
    return {"launched": True, "package": package, "details": result[-500:]}


@router.post("/apps/{package}/disable")
def disable_app(package: str, payload: PackageAction):
    package = _require_third_party(package)
    if payload.package != package or payload.confirm != f"DISABLE {package}":
        raise HTTPException(400, f"Confirmation must be: DISABLE {package}")
    result = _phone("pm", "disable-user", "--user", "0", package)
    _audit("disable", package, result or "disabled")
    return {"disabled": True, "package": package, "details": result}


@router.post("/apps/{package}/enable")
def enable_app(package: str, payload: PackageAction):
    package = _require_third_party(package)
    if payload.package != package or payload.confirm != f"ENABLE {package}":
        raise HTTPException(400, f"Confirmation must be: ENABLE {package}")
    result = _phone("pm", "enable", "--user", "0", package)
    _audit("enable", package, result or "enabled")
    return {"enabled": True, "package": package, "details": result}


@router.delete("/apps/{package}")
def uninstall_app(package: str, payload: PackageAction):
    package = _require_third_party(package)
    if payload.package != package or payload.confirm != f"UNINSTALL {package}":
        raise HTTPException(400, f"Confirmation must be: UNINSTALL {package}")
    result = _adb("-s", _serial(), "uninstall", package, timeout=90)
    _audit("uninstall", package, result or "uninstalled")
    return {"uninstalled": True, "package": package, "details": result}


@router.post("/install")
def install_apk(payload: InstallInput):
    if payload.confirm != "INSTALL APK":
        raise HTTPException(400, "Confirmation must be exactly: INSTALL APK")
    candidate = Path(payload.path).expanduser().resolve()
    allowed = Path("/storage/emulated/0/Download").resolve()
    if not candidate.is_file() or candidate.suffix.lower() != ".apk":
        raise HTTPException(400, "Select an existing .apk file.")
    if allowed not in candidate.parents:
        raise HTTPException(403, "For safety, APK installation is limited to /storage/emulated/0/Download.")
    result = _adb("-s", _serial(), "install", "-r", str(candidate), timeout=180)
    _audit("install", str(candidate), result or "installed")
    return {"installed": True, "path": str(candidate), "details": result}


@router.get("/audit")
def action_audit(limit: int = 50):
    limit = max(1, min(limit, 100))
    if not DB_PATH.exists():
        return {"actions": []}
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        try:
            rows = conn.execute(
                "SELECT action,target,outcome,created_at FROM device_actions ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        except sqlite3.OperationalError:
            return {"actions": []}
    return {"actions": [dict(row) for row in rows]}
