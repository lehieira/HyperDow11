"""Granular Windows 11 Apps, Codecs, Xbox, Runtimes, Standard UX Tweaks & WSL2 Installer."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from hyperdow11.core import (
    get_logger,
    read_registry_value,
    run_command,
    run_powershell,
    write_registry_dword,
)
from hyperdow11.modules.store import install_store_product_via_fe3


def is_package_installed(check_type: str, identifier: str, winget_exe: Optional[str] = None) -> bool:
    if check_type == "appx":
        if not identifier:
            return False
        esc = identifier.replace("'", "''")
        proc = run_powershell(
            f"if (Get-AppxPackage -Name '{esc}' -ErrorAction SilentlyContinue) {{ 'YES' }} else {{ 'NO' }}",
            timeout=30,
        )
        return proc.stdout.strip() == "YES"

    if check_type == "winget" and winget_exe:
        try:
            proc = run_command([winget_exe, "list", "--id", identifier, "--exact", "--accept-source-agreements"], timeout=45)
            return proc.returncode == 0 and identifier.lower() in proc.stdout.lower()
        except Exception:
            return False

    return False


def run_winget_install(winget_exe: str, pkg_id: str, source: str) -> Tuple[int, str]:
    args = [
        winget_exe,
        "install",
        "--id",
        pkg_id,
        "--exact",
        "--source",
        source,
        "--accept-package-agreements",
        "--accept-source-agreements",
        "--silent",
    ]
    proc = run_command(args, timeout=300)
    return (proc.returncode, (proc.stdout or proc.stderr or "").strip())


def _install_single_package(
    name: str,
    pkg_id: str,
    source: str,
    check_type: str,
    check_target: str,
    winget_exe: Optional[str],
    architecture: str,
    work_dir: Path,
    required_fe3_fallback: bool = False,
    dry_run: bool = False,
) -> Dict[str, Any]:
    logger = get_logger()

    if is_package_installed(check_type, check_target, winget_exe=winget_exe):
        logger.log("OK", f"{name} ({pkg_id}) -> Already installed (SKIPPED).")
        return {"name": name, "pkg_id": pkg_id, "action": "SKIPPED", "detail": "Already installed"}

    if dry_run:
        logger.log("DRYRUN", f"{name} ({pkg_id}) -> Would install via winget (--source {source}).")
        return {"name": name, "pkg_id": pkg_id, "action": "DRYRUN_INSTALL", "detail": f"source={source}"}

    installed = False
    detail = ""

    if winget_exe:
        for attempt in range(1, 3):
            logger.log("INFO", f"{name} ({pkg_id}) -> Installing via winget (attempt {attempt}/2)...")
            code, _ = run_winget_install(winget_exe, pkg_id, source)
            # 0 = OK, -1978335189 (0x8A15002B) = already installed / no applicable update
            if code in (0, -1978335189):
                installed = True
                detail = f"winget exit={code}"
                break
            detail = f"winget exit={code}"
            if attempt < 2:
                time.sleep(3)
    else:
        detail = "winget.exe unavailable"

    if not installed and required_fe3_fallback and source == "msstore":
        logger.log("WARN", f"{name} ({pkg_id}) -> winget failed ({detail}). Trying official FE3 fallback...")
        try:
            fe3 = install_store_product_via_fe3(pkg_id, architecture=architecture, work_dir=work_dir)
            if fe3.get("success"):
                installed = True
                detail = "Installed via FE3 fallback"
        except Exception as exc:
            detail = f"FE3 error: {exc}"

    if installed:
        logger.log("OK", f"{name} ({pkg_id}) -> Installed ({detail}).")
        return {"name": name, "pkg_id": pkg_id, "action": "INSTALLED", "detail": detail}

    logger.log("WARN", f"{name} ({pkg_id}) -> Failed ({detail}).")
    return {"name": name, "pkg_id": pkg_id, "action": "FAILED", "detail": detail}


def apply_standard_system_tweaks(dry_run: bool = False) -> List[Dict[str, Any]]:
    logger = get_logger()
    tweaks = [
        ("Enable Trusted App Sideloading (AppModelUnlock)", "HKLM", r"SOFTWARE\Microsoft\Windows\CurrentVersion\AppModelUnlock", "AllowAllTrustedApps", 1),
        ("Enable Windows 11 Clipboard History (Win+V)", "HKCU", r"Software\Microsoft\Clipboard", "EnableClipboardHistory", 1),
        ("Allow Microsoft Account Sign-In for Store & Apps", "HKLM", r"SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System", "NoConnectedUser", 0),
    ]

    results: List[Dict[str, Any]] = []
    for label, hive, subkey, name, val in tweaks:
        if dry_run:
            logger.log("DRYRUN", f"Would apply standard Win 11 setting: {label} ({hive}:\\{subkey}\\{name}={val})")
            results.append({"label": label, "action": "DRYRUN"})
            continue

        existed, cur_val, _ = read_registry_value(hive, subkey, name)
        if existed and str(cur_val) == str(val):
            logger.log("OK", f"{label} -> Already configured.")
            results.append({"label": label, "action": "SKIPPED"})
            continue

        try:
            write_registry_dword(hive, subkey, name, val)
            logger.log("OK", f"{label} -> Applied.")
            results.append({"label": label, "action": "APPLIED"})
        except Exception as exc:
            logger.log("WARN", f"{label} -> Failed: {exc}")
            results.append({"label": label, "action": "FAILED", "detail": str(exc)})

    return results


def enable_optional_windows_features(feature_names: Sequence[str], dry_run: bool = False) -> Dict[str, Any]:
    logger = get_logger()
    results: List[Dict[str, Any]] = []
    restart_needed = False

    for feat in feature_names:
        if dry_run:
            logger.log("DRYRUN", f"Would enable Windows optional feature: {feat}")
            results.append({"feature": feat, "action": "DRYRUN"})
            continue

        esc = feat.replace("'", "''")
        ps_cmd = (
            f"$f = Get-WindowsOptionalFeature -Online -FeatureName '{esc}' -ErrorAction Stop; "
            "if ([string]$f.State -eq 'Enabled') { 'SKIPPED' } "
            f"else {{ $r = Enable-WindowsOptionalFeature -Online -FeatureName '{esc}' -All -NoRestart -ErrorAction Stop; "
            "if ($r.RestartNeeded) { 'ENABLED_RESTART' } else { 'ENABLED' } }"
        )
        proc = run_powershell(ps_cmd, timeout=300)
        out = proc.stdout.strip()
        if proc.returncode == 0 and out in ("SKIPPED", "ENABLED", "ENABLED_RESTART"):
            if out == "ENABLED_RESTART":
                restart_needed = True
            logger.log("OK", f"Windows optional feature '{feat}' -> {out}.")
            results.append({"feature": feat, "action": out})
        else:
            err = proc.stderr.strip() or out
            logger.log("WARN", f"Could not enable feature '{feat}': {err}")
            results.append({"feature": feat, "action": "FAILED", "detail": err})

    return {"features": results, "restart_needed": restart_needed}


def install_selected_windows_options(
    selected_options: Sequence[Dict[str, Any]],
    architecture: str,
    winget_exe: Optional[str],
    work_dir: Path,
    dry_run: bool = False,
) -> List[Dict[str, Any]]:
    """Executes ONLY the specific Windows Store/Apps/Codecs/Runtimes/System options chosen by the user."""
    results: List[Dict[str, Any]] = []

    for opt in selected_options:
        oid = opt["id"]
        kind = opt.get("kind", "")

        if kind == "store_core":
            sub_actions = []
            for pkg in opt.get("packages", []):
                res = _install_single_package(
                    name=pkg["name"],
                    pkg_id=pkg["id"],
                    source=pkg["source"],
                    check_type=pkg["check_type"],
                    check_target=pkg["package_pattern"],
                    winget_exe=winget_exe,
                    architecture=architecture,
                    work_dir=work_dir,
                    required_fe3_fallback=bool(pkg.get("required", True)),
                    dry_run=dry_run,
                )
                sub_actions.append(res["action"])
            overall = "FAILED" if "FAILED" in sub_actions else (sub_actions[0] if len(set(sub_actions)) == 1 else "INSTALLED")
            results.append({"id": oid, "action": overall, "details": sub_actions})

        elif kind == "store_app":
            res = _install_single_package(
                name=opt["label"],
                pkg_id=opt["store_id"],
                source=opt.get("source", "msstore"),
                check_type=opt.get("check_type", "appx"),
                check_target=opt.get("package_pattern", ""),
                winget_exe=winget_exe,
                architecture=architecture,
                work_dir=work_dir,
                required_fe3_fallback=False,
                dry_run=dry_run,
            )
            results.append({"id": oid, "action": res["action"], "detail": res["detail"]})

        elif kind == "runtime_vcredist":
            vcredist_ids = (
                ["Microsoft.VCRedist.2015+.arm64"]
                if architecture.lower() == "arm64"
                else ["Microsoft.VCRedist.2015+.x64", "Microsoft.VCRedist.2015+.x86"]
            )
            sub_actions = []
            for vid in vcredist_ids:
                res = _install_single_package(
                    name=f"Visual C++ Redistributable ({vid.split('.')[-1]})",
                    pkg_id=vid,
                    source="winget",
                    check_type="winget",
                    check_target=vid,
                    winget_exe=winget_exe,
                    architecture=architecture,
                    work_dir=work_dir,
                    dry_run=dry_run,
                )
                sub_actions.append(res["action"])
            overall = "FAILED" if "FAILED" in sub_actions else ("SKIPPED" if all(a == "SKIPPED" for a in sub_actions) else sub_actions[0])
            results.append({"id": oid, "action": overall})

        elif kind == "winget_app":
            res = _install_single_package(
                name=opt["label"],
                pkg_id=opt["winget_id"],
                source=opt.get("source", "winget"),
                check_type="winget",
                check_target=opt["winget_id"],
                winget_exe=winget_exe,
                architecture=architecture,
                work_dir=work_dir,
                dry_run=dry_run,
            )
            results.append({"id": oid, "action": res["action"], "detail": res["detail"]})

        elif kind == "system_tweaks":
            tw_res = apply_standard_system_tweaks(dry_run=dry_run)
            overall = "DRYRUN" if dry_run else ("FAILED" if any(t["action"] == "FAILED" for t in tw_res) else "APPLIED")
            results.append({"id": oid, "action": overall, "tweaks": tw_res})

        elif kind == "optional_features":
            feat_res = enable_optional_windows_features(opt.get("features", []), dry_run=dry_run)
            overall = "DRYRUN" if dry_run else ("FAILED" if any(f["action"] == "FAILED" for f in feat_res["features"]) else "ENABLED")
            results.append({"id": oid, "action": overall, "restart_needed": feat_res["restart_needed"]})

    return results
