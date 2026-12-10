"""Preflight environment inspection, selection-aware guard, Windows Services & Store policies."""

from __future__ import annotations

import ctypes
import json
import os
import platform
import shutil
from typing import Any, Dict, List, Sequence

from hyperdow11.core import (
    delete_registry_value,
    get_logger,
    read_registry_value,
    run_powershell,
)


def is_administrator() -> bool:
    if os.name != "nt":
        return False
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())  # type: ignore[attr-defined]
    except Exception:
        return False


def get_normalized_architecture() -> str:
    raw = (
        os.environ.get("PROCESSOR_ARCHITEW6432")
        or os.environ.get("PROCESSOR_ARCHITECTURE")
        or platform.machine()
        or "AMD64"
    ).upper()
    if raw in ("AMD64", "X86_64", "X64"):
        return "x64"
    if raw in ("ARM64", "AARCH64"):
        return "arm64"
    if raw in ("X86", "I386", "I686"):
        return "x86"
    return "x64"


def get_system_environment() -> Dict[str, Any]:
    """Reads Windows OS edition, Build, DisplayVersion, Architecture, Admin status & Free Disk GB."""
    os_caption = f"{platform.system()} {platform.release()}"
    build_number = 0
    display_version = ""

    _, reg_product, _ = read_registry_value("HKLM", r"SOFTWARE\Microsoft\Windows NT\CurrentVersion", "ProductName")
    _, reg_build, _ = read_registry_value("HKLM", r"SOFTWARE\Microsoft\Windows NT\CurrentVersion", "CurrentBuildNumber")
    _, reg_dv, _ = read_registry_value("HKLM", r"SOFTWARE\Microsoft\Windows NT\CurrentVersion", "DisplayVersion")

    if reg_product:
        os_caption = str(reg_product)
    if reg_build and str(reg_build).isdigit():
        build_number = int(reg_build)
    if reg_dv:
        display_version = str(reg_dv)

    # Fix Windows 11 caption where registry ProductName still says "Windows 10" on some builds
    if build_number >= 22000 and "Windows 10" in os_caption:
        os_caption = os_caption.replace("Windows 10", "Windows 11")

    try:
        sys_drive = os.environ.get("SystemDrive", "C:") + "\\"
        free_gb = round(shutil.disk_usage(sys_drive).free / (1024**3), 2)
    except Exception:
        free_gb = 0.0

    arch = get_normalized_architecture()
    is_ltsc = ("LTSC" in os_caption.upper()) or ("LTSB" in os_caption.upper())

    return {
        "os_caption": os_caption,
        "build_number": build_number,
        "display_version": display_version,
        "architecture": arch,
        "is_ltsc": is_ltsc,
        "is_admin": is_administrator(),
        "free_disk_gb": free_gb,
    }


def check_preflight(
    env_info: Dict[str, Any],
    selected_options: Sequence[Dict[str, Any]],
    mode: str = "install",
    min_build_number: int = 26100,
    min_free_disk_gb: float = 2.0,
    force: bool = False,
) -> Dict[str, Any]:
    """Selection-aware preflight check: enforces Admin/Build strictly for options that require them."""
    errors: List[str] = []
    warnings: List[str] = []

    read_only = mode in ("dry_run", "verify")
    needs_admin = (mode == "rollback") or any(bool(opt.get("requires_admin", False)) for opt in selected_options)
    needs_ltsc_build = any(bool(opt.get("requires_ltsc_build", False)) for opt in selected_options)

    if not read_only and needs_admin and not env_info.get("is_admin", False):
        errors.append(
            "Administrator privileges are required for the selected system options. "
            "Run Terminal as Administrator or launch via run.cmd."
        )

    if env_info.get("architecture") == "x86" and needs_ltsc_build:
        msg = "32-bit (x86) Windows is not supported for Windows 11 Enterprise LTSC 2024."
        (warnings if read_only else errors).append(msg)

    build_num = int(env_info.get("build_number", 0))
    if needs_ltsc_build and build_num < min_build_number:
        build_msg = (
            f"Detected Windows Build {build_num} ({env_info.get('os_caption', 'Windows')}). "
            f"LTSC Core target is Windows 11 LTSC 2024 (Build {min_build_number}+)."
        )
        if read_only:
            warnings.append(build_msg)
        elif force:
            warnings.append(build_msg + " Proceeding because --force was specified.")
        else:
            errors.append(build_msg + " Re-run with --force to override, or select only user-level options.")

    if needs_ltsc_build and not env_info.get("is_ltsc", False):
        warnings.append(
            f"Edition '{env_info.get('os_caption')}' is not LTSC. Operations stay idempotent and skip installed apps."
        )

    free_gb = float(env_info.get("free_disk_gb", 0.0))
    if not read_only and free_gb > 0 and free_gb < min_free_disk_gb:
        warnings.append(f"Low free disk space ({free_gb:.2f} GB). At least {min_free_disk_gb:.1f} GB is recommended.")

    return {
        "can_proceed": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "needs_admin": needs_admin,
        "needs_ltsc_build": needs_ltsc_build,
        "mode": mode,
    }


def get_required_services_snapshot(service_specs: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    names_ps = ",".join("'" + s["name"].replace("'", "''") + "'" for s in service_specs)
    ps_cmd = (
        f"$names = @({names_ps}); "
        "$out = foreach ($n in $names) { "
        "  $s = Get-Service -Name $n -ErrorAction SilentlyContinue; "
        "  if ($null -eq $s) { [PSCustomObject]@{ name=$n; exists=$false; status='Missing'; start_type='Unknown' } } "
        "  else { "
        "    $st = if ($s.PSObject.Properties['StartType']) { [string]$s.StartType } else { 'Unknown' }; "
        "    [PSCustomObject]@{ name=$n; exists=$true; status=[string]$s.Status; start_type=$st } "
        "  } "
        "}; "
        "@($out) | ConvertTo-Json -Compress"
    )
    proc = run_powershell(ps_cmd, timeout=60)
    if proc.returncode != 0 or not proc.stdout.strip():
        return [{"name": s["name"], "exists": False, "status": "Unknown", "start_type": "Unknown"} for s in service_specs]

    data = json.loads(proc.stdout.strip())
    if isinstance(data, dict):
        return [data]
    return list(data)


def repair_required_services(service_specs: Sequence[Dict[str, Any]], dry_run: bool = False) -> List[Dict[str, Any]]:
    logger = get_logger()
    snapshot = get_required_services_snapshot(service_specs)
    snap_by_name = {row["name"]: row for row in snapshot}
    results: List[Dict[str, Any]] = []

    for spec in service_specs:
        name = spec["name"]
        row = snap_by_name.get(name, {"exists": False, "status": "Missing", "start_type": "Unknown"})
        if not row.get("exists", False):
            logger.log("WARN", f"Service '{name}' not found on this system.")
            results.append({"name": name, "action": "MISSING", "detail": "Service not present"})
            continue

        cur_start = str(row.get("start_type", "Unknown"))
        cur_status = str(row.get("status", "Stopped"))
        needs_enable = cur_start == "Disabled"
        needs_start = bool(spec.get("must_start", False)) and cur_status != "Running"

        if not needs_enable and not needs_start:
            results.append({"name": name, "action": "OK", "detail": f"StartType={cur_start}, Status={cur_status}"})
            continue

        desired = str(spec.get("desired_start_type", "Manual"))
        if dry_run:
            logger.log("DRYRUN", f"Would repair service '{name}' (StartType: {cur_start} -> {desired}, Start={needs_start})")
            results.append({"name": name, "action": "DRYRUN_REPAIR", "detail": f"StartType->{desired}, Start={needs_start}"})
            continue

        cmds: List[str] = []
        if needs_enable:
            cmds.append(f"Set-Service -Name '{name}' -StartupType '{desired}' -ErrorAction Stop")
        if needs_start:
            cmds.append(f"Start-Service -Name '{name}' -ErrorAction Stop")

        proc = run_powershell("; ".join(cmds), timeout=60)
        if proc.returncode == 0:
            logger.log("OK", f"Repaired service '{name}' ({desired}).")
            results.append({"name": name, "action": "REPAIRED", "detail": f"StartType={desired}, Started={needs_start}"})
        else:
            err = proc.stderr.strip() or proc.stdout.strip()
            logger.log("WARN", f"Could not repair service '{name}': {err}")
            results.append({"name": name, "action": "FAILED", "detail": err})

    return results


def get_store_blocking_policies_snapshot(policy_specs: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    snapshot: List[Dict[str, Any]] = []
    for pol in policy_specs:
        existed, value, _ = read_registry_value(pol["hive"], pol["subkey"], pol["name"])
        is_blocking = existed and str(value) == str(pol["blocking_value"])
        snapshot.append(
            {
                "hive": pol["hive"],
                "subkey": pol["subkey"],
                "name": pol["name"],
                "existed": existed,
                "value": value,
                "blocking_value": pol["blocking_value"],
                "is_blocking": is_blocking,
            }
        )
    return snapshot


def remove_store_blocking_policies(policy_specs: Sequence[Dict[str, Any]], dry_run: bool = False) -> List[Dict[str, Any]]:
    logger = get_logger()
    snapshot = get_store_blocking_policies_snapshot(policy_specs)
    results: List[Dict[str, Any]] = []

    for row in snapshot:
        if not row["is_blocking"]:
            continue
        full_key = f"{row['hive']}:\\{row['subkey']}\\{row['name']}"
        if dry_run:
            logger.log("DRYRUN", f"Would remove blocking Store policy '{full_key}' (value={row['value']}).")
            results.append({"key": full_key, "action": "DRYRUN_UNBLOCK"})
            continue

        try:
            delete_registry_value(row["hive"], row["subkey"], row["name"])
            logger.log("OK", f"Removed blocking Store policy '{full_key}'.")
            results.append({"key": full_key, "action": "UNBLOCKED"})
        except Exception as exc:
            logger.log("WARN", f"Failed to remove Store policy '{full_key}': {exc}")
            results.append({"key": full_key, "action": "FAILED", "detail": str(exc)})

    return results
