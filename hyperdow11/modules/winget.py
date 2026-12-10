"""WinGet (Microsoft.DesktopAppInstaller) Provisioner for Windows 11 Enterprise LTSC 2024."""

from __future__ import annotations

import json
import os
import re
import shutil
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from hyperdow11.core import (
    extract_zip_safe,
    get_logger,
    is_allowed_download_url,
    run_command,
    run_powershell,
    safe_download_file,
    safe_http_request,
    verify_microsoft_signature,
)

WINGET_LATEST_RELEASE_API = "https://api.github.com/repos/microsoft/winget-cli/releases/latest"


def resolve_winget_executable() -> Optional[str]:
    """Resolves winget.exe across PATH, WindowsApps App Execution Alias, and Appx InstallLocation."""
    found = shutil.which("winget.exe") or shutil.which("winget")
    if found:
        return found

    local_app = os.environ.get("LOCALAPPDATA", "")
    if local_app:
        alias = Path(local_app) / "Microsoft" / "WindowsApps" / "winget.exe"
        if alias.exists():
            return str(alias)

    ps_cmd = (
        "$p = Get-AppxPackage -Name 'Microsoft.DesktopAppInstaller' -ErrorAction SilentlyContinue "
        "| Sort-Object Version -Descending | Select-Object -First 1; "
        "if ($p -and $p.InstallLocation) { $p.InstallLocation }"
    )
    proc = run_powershell(ps_cmd, timeout=30)
    loc = proc.stdout.strip()
    if loc:
        for candidate in ("winget.exe", "AppInstallerCLI.exe"):
            exe = Path(loc) / candidate
            if exe.exists():
                return str(exe)

    return None


def get_winget_status() -> Dict[str, Any]:
    exe = resolve_winget_executable()
    installed = False
    version: Optional[str] = None
    sources: List[str] = []

    if exe:
        try:
            ver_proc = run_command([exe, "--version"], timeout=30)
            if ver_proc.returncode == 0 and ver_proc.stdout.strip():
                version = ver_proc.stdout.strip().splitlines()[0].strip()
                installed = True
        except Exception:
            installed = False

    if installed and exe:
        try:
            src_proc = run_command([exe, "source", "list"], timeout=30)
            if src_proc.returncode == 0:
                if re.search(r"(?m)^\s*winget\b", src_proc.stdout):
                    sources.append("winget")
                if re.search(r"(?m)^\s*msstore\b", src_proc.stdout):
                    sources.append("msstore")
        except Exception:
            pass

    return {
        "installed": installed,
        "executable": exe,
        "version": version,
        "sources": sources,
    }


def select_winget_assets(release_data: Dict[str, Any]) -> Dict[str, Any]:
    """Selects official bundle, Dependencies.zip, and License1.xml from GitHub release JSON."""
    assets = release_data.get("assets")
    if not isinstance(assets, list):
        raise ValueError("Invalid GitHub release payload: missing assets list.")

    bundle = next((a for a in assets if re.match(r"^Microsoft\.DesktopAppInstaller.*\.msixbundle$", a.get("name", ""))), None)
    deps_zip = next((a for a in assets if re.match(r"^DesktopAppInstaller_Dependencies\.zip$", a.get("name", ""))), None)
    license_xml = next((a for a in assets if re.search(r"License1\.xml$", a.get("name", ""))), None)

    if not bundle:
        raise ValueError("Could not locate Microsoft.DesktopAppInstaller .msixbundle in release.")

    for asset in (bundle, deps_zip, license_xml):
        if asset is None:
            continue
        url = str(asset.get("browser_download_url", ""))
        if not is_allowed_download_url(url):
            raise ValueError(f"Blocked untrusted WinGet asset URL: '{url}'")

    return {
        "tag_name": str(release_data.get("tag_name", "")),
        "bundle": bundle,
        "dependencies_zip": deps_zip,
        "license_xml": license_xml,
    }


def _framework_order_key(path: Path) -> tuple[int, str]:
    name = path.name
    if "VCLibs" in name:
        return (1, name)
    if "NET.Native.Framework" in name:
        return (2, name)
    if "NET.Native.Runtime" in name:
        return (3, name)
    if "UI.Xaml" in name:
        return (4, name)
    if "WindowsAppRuntime" in name:
        return (5, name)
    return (9, name)


def select_arch_dependencies(extracted_dir: Path, architecture: str = "x64") -> List[Path]:
    """Filters dependency .appx/.msix packages for target architecture and orders frameworks cleanly."""
    root = Path(extracted_dir)
    if not root.exists():
        return []

    arch = architecture.lower()
    matched: List[Path] = []
    other_arch_dirs = {"x86", "x64", "arm64", "arm"} - {arch}

    for path in root.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in (".appx", ".msix"):
            continue
        parts_lower = [p.lower() for p in path.relative_to(root).parts[:-1]]
        name_lower = path.name.lower()

        in_target_dir = arch in parts_lower
        in_other_dir = any(o in parts_lower for o in other_arch_dirs)
        has_target_name = f"_{arch}_" in name_lower or "_neutral_" in name_lower

        if in_target_dir or (has_target_name and not in_other_dir):
            matched.append(path)

    return sorted(matched, key=_framework_order_key)


def install_appx_package_safe(package_path: Path, require_ms_signature: bool = True) -> bool:
    """Verifies Microsoft Authenticode signature and installs an Appx/Msix package idempotently."""
    logger = get_logger()
    path = Path(package_path)
    if require_ms_signature and not verify_microsoft_signature(path):
        raise ValueError(f"Authenticode verification failed for package: {path}")

    escaped = str(path).replace("'", "''")
    proc = run_powershell(f"Add-AppxPackage -Path '{escaped}' -ErrorAction Stop", timeout=180)
    if proc.returncode == 0:
        return True

    combined = f"{proc.stdout}\n{proc.stderr}"
    if "0x80073D06" in combined or "higher version" in combined.lower():
        logger.log("INFO", f"Skipping '{path.name}' (equal or higher version already installed).")
        return True

    raise RuntimeError(f"Add-AppxPackage failed for '{path.name}': {combined.strip()}")


def initialize_winget_sources(winget_exe: str, dry_run: bool = False) -> bool:
    logger = get_logger()
    if dry_run:
        logger.log("DRYRUN", "Would refresh winget and msstore sources and accept agreements.")
        return True

    try:
        logger.log("INFO", "Refreshing WinGet sources (winget + msstore) and accepting agreements...")
        upd = run_command([winget_exe, "source", "update"], timeout=120)
        if upd.returncode != 0:
            logger.log("WARN", "winget source update returned non-zero; resetting sources...")
            run_command([winget_exe, "source", "reset", "--force"], timeout=120)
        run_command([winget_exe, "list", "--accept-source-agreements", "-n", "1"], timeout=90)
        return True
    except Exception as exc:
        logger.log("WARN", f"Could not refresh WinGet sources cleanly: {exc}")
        return False


def install_winget(
    architecture: str = "x64",
    work_dir: Path = Path("temp"),
    dry_run: bool = False,
    force: bool = False,
) -> Dict[str, Any]:
    """Installs & provisions WinGet globally from official microsoft/winget-cli GitHub releases."""
    logger = get_logger()
    status = get_winget_status()

    if status["installed"] and not force:
        logger.log("OK", f"WinGet is already installed ({status['version']} at {status['executable']}).")
        if not dry_run and status["executable"]:
            initialize_winget_sources(status["executable"])
        return {
            "success": True,
            "action": "SKIPPED",
            "version": status["version"],
            "executable": status["executable"],
        }

    if dry_run:
        logger.log(
            "DRYRUN",
            f"Would fetch latest microsoft/winget-cli release ({architecture}), verify Authenticode signatures, "
            "install dependencies, provision DesktopAppInstaller globally, and activate winget/msstore sources.",
        )
        return {"success": True, "action": "DRYRUN", "version": None, "executable": None}

    stage_dir = Path(work_dir) / "winget"
    stage_dir.mkdir(parents=True, exist_ok=True)
    try:
        logger.log("INFO", "Querying official microsoft/winget-cli latest GitHub release...")
        raw = safe_http_request(WINGET_LATEST_RELEASE_API, headers={"Accept": "application/vnd.github+json"})
        release_json = json.loads(raw.decode("utf-8"))
        assets = select_winget_assets(release_json)
        logger.log("INFO", f"Selected WinGet release: {assets['tag_name']}")

        bundle_path = stage_dir / assets["bundle"]["name"]
        logger.log("INFO", f"Downloading {bundle_path.name}...")
        safe_download_file(assets["bundle"]["browser_download_url"], bundle_path)

        if not verify_microsoft_signature(bundle_path):
            raise ValueError(f"Security check failed: '{bundle_path.name}' has invalid Microsoft signature.")
        logger.log("OK", "Verified Microsoft Authenticode signature on DesktopAppInstaller bundle.")

        license_path: Optional[Path] = None
        if assets["license_xml"]:
            license_path = stage_dir / assets["license_xml"]["name"]
            logger.log("INFO", f"Downloading offline license {license_path.name}...")
            safe_download_file(assets["license_xml"]["browser_download_url"], license_path)

        if assets["dependencies_zip"]:
            deps_zip = stage_dir / assets["dependencies_zip"]["name"]
            deps_out = stage_dir / "deps"
            logger.log("INFO", f"Downloading {deps_zip.name}...")
            safe_download_file(assets["dependencies_zip"]["browser_download_url"], deps_zip)
            extract_zip_safe(deps_zip, deps_out)

            arch_deps = select_arch_dependencies(deps_out, architecture=architecture)
            logger.log("INFO", f"Installing {len(arch_deps)} dependency package(s) for {architecture}...")
            for dep in arch_deps:
                install_appx_package_safe(dep, require_ms_signature=True)

        logger.log("INFO", "Provisioning Microsoft.DesktopAppInstaller globally (Add-AppxProvisionedPackage)...")
        b_esc = str(bundle_path).replace("'", "''")
        if license_path and license_path.exists():
            l_esc = str(license_path).replace("'", "''")
            prov_cmd = f"Add-AppxProvisionedPackage -Online -PackagePath '{b_esc}' -LicensePath '{l_esc}' -ErrorAction Stop | Out-Null"
        else:
            prov_cmd = f"Add-AppxProvisionedPackage -Online -PackagePath '{b_esc}' -SkipLicense -ErrorAction Stop | Out-Null"

        prov_proc = run_powershell(prov_cmd, timeout=240)
        if prov_proc.returncode == 0:
            logger.log("OK", "System-wide provisioning of DesktopAppInstaller succeeded.")
        else:
            logger.log("WARN", f"Provisioning warning ({prov_proc.stderr.strip()}); registering for current user.")

        install_appx_package_safe(bundle_path, require_ms_signature=True)
        time.sleep(2)

        post = get_winget_status()
        if not post["installed"] or not post["executable"]:
            raise RuntimeError("WinGet installed but winget.exe could not be executed in the current session.")

        initialize_winget_sources(post["executable"])
        logger.log("OK", f"WinGet ready: {post['version']} ({post['executable']})")
        return {
            "success": True,
            "action": "INSTALLED",
            "version": post["version"],
            "executable": post["executable"],
        }
    finally:
        shutil.rmtree(stage_dir, ignore_errors=True)
