"""Core utilities for HyperDow11: ANSI logging, HTTPS domain whitelist, retry download,
safe zip extraction (anti Zip-Slip), Authenticode verification, registry helpers & backup/rollback.
Zero third-party dependencies (Python 3.9+ Standard Library only).
"""

from __future__ import annotations

import ctypes
import datetime
import json
import os
import shutil
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

try:
    import winreg
except ImportError:  # pragma: no cover - non-Windows fallback
    winreg = None  # type: ignore[assignment]


USER_AGENT = "HyperDow11-CLI/1.0 (+https://github.com/lehieira/HyperDow11)"

ALLOWED_EXACT_HOSTS = frozenset(
    {
        "api.github.com",
        "github.com",
        "objects.githubusercontent.com",
        "release-assets.githubusercontent.com",
        "displaycatalog.mp.microsoft.com",
        "fe3.delivery.mp.microsoft.com",
        "storeedgefd.dsx.mp.microsoft.com",
        "aka.ms",
    }
)

ALLOWED_SUFFIX_HOSTS = (
    ".delivery.mp.microsoft.com",
    ".windowsupdate.com",
    ".microsoft.com",
    ".msedge.net",
)

ANSI_COLORS = {
    "INFO": "\033[37m",
    "OK": "\033[92m",
    "WARN": "\033[93m",
    "ERROR": "\033[91m",
    "DRYRUN": "\033[96m",
    "STEP": "\033[97;1m",
    "RESET": "\033[0m",
}


class ToolLogger:
    """Clean terminal & file logger (no PII, Windows ANSI safe)."""

    def __init__(self, log_path: Optional[Path] = None, quiet: bool = False) -> None:
        self.log_path = Path(log_path) if log_path else None
        self.quiet = quiet
        self._ansi_enabled = self._enable_windows_ansi()
        self._listeners: List[Any] = []
        if self.log_path:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def add_listener(self, callback: Any) -> None:
        if callback not in self._listeners:
            self._listeners.append(callback)

    def remove_listener(self, callback: Any) -> None:
        if callback in self._listeners:
            self._listeners.remove(callback)

    @staticmethod
    def _enable_windows_ansi() -> bool:
        if os.name != "nt":
            return True
        try:
            kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
            handle = kernel32.GetStdHandle(-11)  # STD_OUTPUT_HANDLE
            mode = ctypes.c_uint32()
            if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
                kernel32.SetConsoleMode(handle, mode.value | 0x0004)  # ENABLE_VIRTUAL_TERMINAL_PROCESSING
                return True
        except Exception:
            pass
        return False

    def log(self, level: str, message: str) -> None:
        lvl = level.upper()
        ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        tag = f"[{lvl}]"
        plain_line = f"{ts} {tag:<8} {message}"

        if self.log_path:
            try:
                with self.log_path.open("a", encoding="utf-8") as fh:
                    fh.write(plain_line + "\n")
            except OSError:
                pass

        for cb in list(self._listeners):
            try:
                cb(lvl, message)
            except Exception:
                pass

        if self.quiet:
            return

        if self._ansi_enabled and lvl in ANSI_COLORS:
            color = ANSI_COLORS[lvl]
            reset = ANSI_COLORS["RESET"]
            print(f"{color}{tag:<8} {message}{reset}", flush=True)
        else:
            print(f"{tag:<8} {message}", flush=True)

    def section(self, title: str) -> None:
        bar = "=" * 74
        self.log("STEP", bar)
        self.log("STEP", f"  {title}")
        self.log("STEP", bar)


_DEFAULT_LOGGER = ToolLogger(quiet=False)


def configure_logger(log_path: Optional[Path] = None, quiet: bool = False) -> ToolLogger:
    global _DEFAULT_LOGGER
    _DEFAULT_LOGGER = ToolLogger(log_path=log_path, quiet=quiet)
    return _DEFAULT_LOGGER


def get_logger() -> ToolLogger:
    return _DEFAULT_LOGGER


def is_allowed_download_url(url: str) -> bool:
    """Strictly validates HTTPS scheme and official Microsoft/GitHub host whitelist."""
    if not url or not isinstance(url, str):
        return False

    try:
        parsed = urllib.parse.urlparse(url.strip())
    except ValueError:
        return False

    if parsed.scheme.lower() != "https":
        return False

    host = (parsed.hostname or "").lower()
    if not host:
        return False

    if host in ALLOWED_EXACT_HOSTS:
        return True

    for suffix in ALLOWED_SUFFIX_HOSTS:
        if host.endswith(suffix):
            return True

    return False


def _create_tls_context() -> ssl.SSLContext:
    ctx = ssl.create_default_context()
    if hasattr(ssl, "TLSVersion"):
        ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    return ctx


class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Validates every HTTP redirect destination against the HTTPS domain whitelist."""

    def redirect_request(self, req: Any, fp: Any, code: int, msg: str, headers: Any, newurl: str) -> Any:
        if not is_allowed_download_url(newurl):
            raise ValueError(f"Blocked untrusted redirect destination: {newurl}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _build_safe_opener() -> urllib.request.OpenerDirector:
    https_handler = urllib.request.HTTPSHandler(context=_create_tls_context())
    return urllib.request.build_opener(_SafeRedirectHandler(), https_handler)


def safe_http_request(
    url: str,
    method: str = "GET",
    body: Optional[bytes] = None,
    headers: Optional[Dict[str, str]] = None,
    max_retries: int = 3,
    timeout: int = 60,
) -> bytes:
    """Performs a whitelisted HTTPS request with retry + exponential backoff."""
    if not is_allowed_download_url(url):
        raise ValueError(f"Blocked untrusted API endpoint URL: {url}")

    req_headers = {"User-Agent": USER_AGENT}
    if headers:
        req_headers.update(headers)

    opener = _build_safe_opener()
    last_err: Optional[Exception] = None

    for attempt in range(1, max_retries + 1):
        try:
            req = urllib.request.Request(url=url, data=body, headers=req_headers, method=method.upper())
            with opener.open(req, timeout=timeout) as resp:
                return resp.read()
        except Exception as exc:
            last_err = exc
            if attempt < max_retries:
                delay = 2**attempt
                get_logger().log("WARN", f"HTTP attempt {attempt}/{max_retries} failed ({exc}). Retrying in {delay}s...")
                time.sleep(delay)

    raise RuntimeError(f"HTTP request failed after {max_retries} attempts to '{url}': {last_err}") from last_err


def safe_download_file(
    url: str,
    destination: Path,
    max_retries: int = 3,
    timeout: int = 180,
) -> Path:
    """Downloads a file strictly from whitelisted HTTPS endpoints with redirect checks & retry."""
    if not is_allowed_download_url(url):
        raise ValueError(f"Blocked untrusted download URL: {url}")

    dest = Path(destination)
    dest.parent.mkdir(parents=True, exist_ok=True)
    opener = _build_safe_opener()
    last_err: Optional[Exception] = None

    for attempt in range(1, max_retries + 1):
        try:
            if dest.exists():
                dest.unlink()
            req = urllib.request.Request(url=url, headers={"User-Agent": USER_AGENT}, method="GET")
            with opener.open(req, timeout=timeout) as resp, dest.open("wb") as out_fh:
                shutil.copyfileobj(resp, out_fh, length=1024 * 256)

            if dest.exists() and dest.stat().st_size > 0:
                return dest
            raise IOError(f"Downloaded file is empty: {dest}")
        except Exception as exc:
            last_err = exc
            if attempt < max_retries:
                delay = 2**attempt
                get_logger().log("WARN", f"Download attempt {attempt}/{max_retries} failed ({exc}). Retrying in {delay}s...")
                time.sleep(delay)

    raise RuntimeError(f"Failed to download '{url}' after {max_retries} attempts: {last_err}") from last_err


def extract_zip_safe(archive_path: Path, destination_dir: Path) -> Path:
    """Two-pass atomic ZIP extraction with strict Zip-Slip path traversal protection."""
    archive = Path(archive_path)
    dest = Path(destination_dir)
    if not archive.exists():
        raise FileNotFoundError(f"Archive not found: {archive}")

    dest.mkdir(parents=True, exist_ok=True)
    dest_resolved = dest.resolve()

    with zipfile.ZipFile(archive, "r") as zf:
        # Pass 1: Validate every archive member BEFORE writing any bytes to disk
        for info in zf.infolist():
            member_path = (dest_resolved / info.filename).resolve()
            try:
                member_path.relative_to(dest_resolved)
            except ValueError as exc:
                raise ValueError(f"Zip-Slip path traversal detected in archive entry: '{info.filename}'") from exc

        # Pass 2: Extract validated members cleanly
        for info in zf.infolist():
            target = (dest_resolved / info.filename).resolve()
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info, "r") as src_fh, target.open("wb") as dst_fh:
                shutil.copyfileobj(src_fh, dst_fh, length=1024 * 256)

    return dest_resolved


def run_command(
    args: Sequence[str],
    timeout: int = 300,
    check: bool = False,
) -> subprocess.CompletedProcess:
    """Executes an external command cleanly without shell injection."""
    return subprocess.run(
        list(args),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=check,
    )


def run_powershell(command: str, timeout: int = 300) -> subprocess.CompletedProcess:
    """Runs a Windows PowerShell command safely via -NoProfile -NonInteractive."""
    ps_exe = shutil.which("powershell.exe") or str(
        Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
    )
    return run_command(
        [ps_exe, "-NoLogo", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", command],
        timeout=timeout,
    )


def get_authenticode_info(file_path: Path) -> Dict[str, str]:
    """Queries Windows Authenticode signature status and signer subject."""
    escaped = str(file_path).replace("'", "''")
    ps_cmd = (
        f"$s = Get-AuthenticodeSignature -FilePath '{escaped}'; "
        "$subj = if ($s.SignerCertificate) { $s.SignerCertificate.Subject } else { '' }; "
        "[PSCustomObject]@{ Status = [string]$s.Status; Subject = [string]$subj } | ConvertTo-Json -Compress"
    )
    proc = run_powershell(ps_cmd, timeout=60)
    if proc.returncode != 0 or not proc.stdout.strip():
        return {"Status": "Error", "Subject": ""}
    try:
        data = json.loads(proc.stdout.strip())
        return {
            "Status": str(data.get("Status", "")),
            "Subject": str(data.get("Subject", "")),
        }
    except json.JSONDecodeError:
        return {"Status": "Error", "Subject": ""}


def verify_microsoft_signature(file_path: Path) -> bool:
    """Verifies that a Windows installer package carries a Valid Microsoft Authenticode signature."""
    path = Path(file_path)
    if not path.exists():
        return False

    info = get_authenticode_info(path)
    if info.get("Status") != "Valid":
        return False

    subject = info.get("Subject", "")
    return (
        "CN=Microsoft Corporation" in subject
        or "CN=Microsoft Windows" in subject
        or "O=Microsoft Corporation" in subject
    )


def _resolve_hive(hive_name: str) -> Any:
    if winreg is None:
        raise RuntimeError("Windows Registry (winreg) is unavailable on this OS.")
    mapping = {
        "HKLM": winreg.HKEY_LOCAL_MACHINE,
        "HKCU": winreg.HKEY_CURRENT_USER,
    }
    key = hive_name.upper().rstrip(":")
    if key not in mapping:
        raise ValueError(f"Unsupported registry hive: {hive_name}")
    return mapping[key]


def read_registry_value(hive_name: str, subkey: str, value_name: str) -> Tuple[bool, Any, Optional[int]]:
    """Reads a Windows Registry value safely; returns (exists, value, reg_type)."""
    if winreg is None:
        return (False, None, None)
    try:
        hive = _resolve_hive(hive_name)
        with winreg.OpenKey(hive, subkey, 0, winreg.KEY_READ) as key:
            val, reg_type = winreg.QueryValueEx(key, value_name)
            return (True, val, reg_type)
    except FileNotFoundError:
        return (False, None, None)
    except OSError:
        return (False, None, None)


def write_registry_dword(hive_name: str, subkey: str, value_name: str, value: int) -> None:
    """Creates key if needed and writes a REG_DWORD value."""
    hive = _resolve_hive(hive_name)
    with winreg.CreateKeyEx(hive, subkey, 0, winreg.KEY_SET_VALUE) as key:
        winreg.SetValueEx(key, value_name, 0, winreg.REG_DWORD, int(value))


def write_registry_string(hive_name: str, subkey: str, value_name: str, value: str) -> None:
    """Creates key if needed and writes a REG_SZ value."""
    hive = _resolve_hive(hive_name)
    with winreg.CreateKeyEx(hive, subkey, 0, winreg.KEY_SET_VALUE) as key:
        winreg.SetValueEx(key, value_name, 0, winreg.REG_SZ, str(value))


def delete_registry_value(hive_name: str, subkey: str, value_name: str) -> bool:
    """Deletes a Windows Registry value if present; returns True if deleted."""
    if winreg is None:
        return False
    try:
        hive = _resolve_hive(hive_name)
        with winreg.OpenKey(hive, subkey, 0, winreg.KEY_SET_VALUE) as key:
            winreg.DeleteValue(key, value_name)
            return True
    except FileNotFoundError:
        return False


def backup_file_if_changed(path: Path, new_content: Optional[str] = None, dry_run: bool = False) -> Optional[Path]:
    """Creates a timestamped .bak.<timestamp> backup before modifying an existing config file."""
    target = Path(path)
    if dry_run or not target.exists():
        return None
    if new_content is not None:
        try:
            if target.read_text(encoding="utf-8") == new_content:
                return None
        except OSError:
            pass
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    bak_path = target.with_name(f"{target.name}.bak.{stamp}")
    shutil.copy2(target, bak_path)
    get_logger().log("OK", f"Backed up {target.name} -> {bak_path.name}")
    return bak_path


def backup_system_state(
    backup_root: Path,
    services_state: List[Dict[str, Any]],
    policies_state: List[Dict[str, Any]],
) -> Path:
    """Persists pre-change services & store policies snapshot into backups/<timestamp>/backup-state.json."""
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_dir = Path(backup_root) / stamp
    backup_dir.mkdir(parents=True, exist_ok=True)

    payload = {
        "schema_version": "1.0",
        "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "services": services_state,
        "policies": policies_state,
    }
    backup_file = backup_dir / "backup-state.json"
    backup_file.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return backup_file


def get_latest_backup_path(backup_root: Path) -> Optional[Path]:
    """Finds the newest backup-state.json file under backup_root."""
    root = Path(backup_root)
    if not root.exists():
        return None
    dirs = sorted((p for p in root.iterdir() if p.is_dir()), key=lambda p: p.name, reverse=True)
    for d in dirs:
        candidate = d / "backup-state.json"
        if candidate.exists():
            return candidate
    return None


def restore_system_state(backup_file: Path, dry_run: bool = False) -> Dict[str, Any]:
    """Restores backed-up Windows Services and Registry Store Policies from backup-state.json."""
    path = Path(backup_file)
    if not path.exists():
        raise FileNotFoundError(f"Backup file not found: {path}")

    snapshot = json.loads(path.read_text(encoding="utf-8"))
    restored_services: List[Dict[str, Any]] = []
    restored_policies: List[Dict[str, Any]] = []
    errors: List[str] = []
    logger = get_logger()

    for svc in snapshot.get("services", []):
        name = svc.get("name", "")
        start_type = svc.get("start_type", "")
        if not name or not start_type or start_type == "Unknown":
            continue
        if dry_run:
            logger.log("DRYRUN", f"Would restore service '{name}' to StartType='{start_type}'")
            restored_services.append({"name": name, "target_start_type": start_type, "action": "DRYRUN_RESTORE"})
            continue

        proc = run_powershell(f"Set-Service -Name '{name}' -StartupType '{start_type}' -ErrorAction Stop")
        if proc.returncode == 0:
            logger.log("OK", f"Restored service '{name}' to StartType='{start_type}'.")
            restored_services.append({"name": name, "target_start_type": start_type, "action": "RESTORED"})
        else:
            err = proc.stderr.strip() or proc.stdout.strip()
            errors.append(f"Service '{name}': {err}")
            logger.log("WARN", f"Could not restore service '{name}': {err}")

    for pol in snapshot.get("policies", []):
        hive = pol.get("hive", "")
        subkey = pol.get("subkey", "")
        name = pol.get("name", "")
        existed = bool(pol.get("existed", False))
        value = pol.get("value")
        if not hive or not subkey or not name:
            continue

        if dry_run:
            desc = f"set {hive}:\\{subkey}\\{name}={value}" if existed else f"delete {hive}:\\{subkey}\\{name}"
            logger.log("DRYRUN", f"Would restore registry policy: {desc}")
            restored_policies.append({"hive": hive, "subkey": subkey, "name": name, "action": "DRYRUN_RESTORE"})
            continue

        try:
            if existed and value is not None:
                write_registry_dword(hive, subkey, name, int(value))
            else:
                delete_registry_value(hive, subkey, name)
            logger.log("OK", f"Restored registry policy '{hive}:\\{subkey}\\{name}'.")
            restored_policies.append({"hive": hive, "subkey": subkey, "name": name, "action": "RESTORED"})
        except Exception as exc:
            errors.append(f"Policy '{hive}:\\{subkey}\\{name}': {exc}")
            logger.log("WARN", f"Could not restore policy '{hive}:\\{subkey}\\{name}': {exc}")

    return {
        "backup_file": str(path),
        "dry_run": dry_run,
        "restored_services": restored_services,
        "restored_policies": restored_policies,
        "errors": errors,
    }
