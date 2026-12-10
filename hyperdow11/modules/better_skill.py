"""Modular Better-Skill Engine for HyperDow11 (Python 3 Standard Library).
Splits Better-Skill into independently selectable options:
  - bs.skills   : Antigravity Global Skills (26), Plugins (5), Rules (10), AGENTS.md (+ optional --workspace .agents/)
  - bs.git      : Git for Windows
  - bs.wt       : Windows Terminal 1.25.3131.0 (msixbundle + winget fallback) + safe merge '/~' profile
  - bs.pwsh7    : PowerShell 7.7.0 (msixbundle + winget fallback)
  - bs.omp      : Oh My Posh + custom.omp.json + PowerShell 5.1/7 $PROFILE marker merge + RemoteSigned policy
  - bs.font     : Restart-persistent FiraCode Nerd Font (binary TTF Name ID 4 parser + HKLM/HKCU + SID ACL + Win32)
  - bs.ide_font : Safe JSONC merge of FiraCode Nerd Font into VS Code & Antigravity IDE settings.json
"""

from __future__ import annotations

import ctypes
import json
import os
import re
import shutil
import struct
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from hyperdow11.core import (
    backup_file_if_changed,
    delete_registry_value,
    extract_zip_safe,
    get_logger,
    read_registry_value,
    run_command,
    run_powershell,
    safe_download_file,
    verify_microsoft_signature,
    write_registry_string,
)
from hyperdow11.modules.preflight import is_administrator
from hyperdow11.modules.winget import install_appx_package_safe, resolve_winget_executable

WT_BUNDLE_URL = "https://github.com/microsoft/terminal/releases/download/v1.25.3131.0/Microsoft.WindowsTerminal_1.25.3131.0_8wekyb3d8bbwe.msixbundle"
PWSH_BUNDLE_URL = "https://github.com/PowerShell/PowerShell/releases/download/v7.7.0/PowerShell-7.7.0.msixbundle"
FIRACODE_ZIP_URL = "https://github.com/ryanoasis/nerd-fonts/releases/latest/download/FiraCode.zip"

OMP_START_MARKER = "# >>> Better-Skill Oh My Posh >>>"
OMP_END_MARKER = "# <<< Better-Skill Oh My Posh <<<"
PWSH_PROFILE_GUID = "{574e775e-4f2a-5b96-ac1e-a2962a402336}"


def _copy_tree(src: Path, dst: Path, dry_run: bool = False) -> None:
    if dry_run:
        return
    dst.mkdir(parents=True, exist_ok=True)
    for item in src.iterdir():
        target = dst / item.name
        if item.is_dir():
            _copy_tree(item, target, dry_run=False)
        else:
            shutil.copy2(item, target)


def _write_utf8_no_bom(path: Path, content: str, dry_run: bool = False) -> None:
    if dry_run:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="")


# ---------------- Option 1: bs.skills ----------------


def install_antigravity_skills(
    source_root: Path,
    target_home: Optional[Path] = None,
    workspace: Optional[Path] = None,
    dry_run: bool = False,
    run_validator: bool = True,
) -> Dict[str, Any]:
    """Syncs Antigravity Global Skills, Rules, Plugins, AGENTS.md and optional workspace .agents/."""
    logger = get_logger()
    ag_src = Path(source_root) / "antigravity"
    if not ag_src.exists():
        raise FileNotFoundError(f"Antigravity assets folder not found: {ag_src}")

    home = Path(target_home) if target_home else Path.home()
    gemini_root = home / ".gemini"
    config_root = gemini_root / "config"

    skills_src = ag_src / "skills"
    rules_src = ag_src / "rules"
    plugins_src = ag_src / "plugins"

    skill_dirs = sorted(p for p in skills_src.iterdir() if p.is_dir()) if skills_src.exists() else []
    plugin_dirs = sorted(p for p in plugins_src.iterdir() if p.is_dir()) if plugins_src.exists() else []
    rule_files = sorted(rules_src.glob("*.md")) if rules_src.exists() else []

    if dry_run:
        logger.log(
            "DRYRUN",
            f"[bs.skills] Would sync {len(skill_dirs)} Global Skills, {len(plugin_dirs)} Plugins, "
            f"{len(rule_files)} Rules & AGENTS.md into '{gemini_root}'"
            + (f" and workspace '{workspace}'" if workspace else ""),
        )
        return {
            "success": True,
            "action": "DRYRUN",
            "skills_count": len(skill_dirs),
            "plugins_count": len(plugin_dirs),
            "rules_count": len(rule_files),
        }

    gemini_root.mkdir(parents=True, exist_ok=True)
    config_root.mkdir(parents=True, exist_ok=True)

    agents_src = ag_src / "AGENTS.md"
    if agents_src.exists():
        backup_file_if_changed(gemini_root / "AGENTS.md", agents_src.read_text(encoding="utf-8"))
        shutil.copy2(agents_src, gemini_root / "AGENTS.md")

    readme_src = ag_src / "README.md"
    if readme_src.exists():
        shutil.copy2(readme_src, gemini_root / "README.md")

    # Sync rules to ~/.gemini/config/rules and ~/.gemini/rules
    if rules_src.exists():
        _copy_tree(rules_src, config_root / "rules")
        _copy_tree(rules_src, gemini_root / "rules")

    # Sync skills to ~/.gemini/config/skills/<name>/SKILL.md and mirror ~/.gemini/skills/<name>/skill.md
    dst_cfg_skills = config_root / "skills"
    dst_cli_skills = gemini_root / "skills"
    dst_cfg_skills.mkdir(parents=True, exist_ok=True)
    dst_cli_skills.mkdir(parents=True, exist_ok=True)

    for sd in skill_dirs:
        _copy_tree(sd, dst_cfg_skills / sd.name)
        cli_target = dst_cli_skills / sd.name
        _copy_tree(sd, cli_target)
        upper_md = cli_target / "SKILL.md"
        lower_md = cli_target / "skill.md"
        if upper_md.exists():
            # Two-step rename safely handles case-insensitive NTFS
            tmp_md = cli_target / "skill.md.tmp"
            upper_md.replace(tmp_md)
            tmp_md.replace(lower_md)

    # Sync plugins to ~/.gemini/config/plugins/
    if plugins_src.exists():
        _copy_tree(plugins_src, config_root / "plugins")

    if workspace:
        ws_agents = Path(workspace) / ".agents"
        ws_agents.mkdir(parents=True, exist_ok=True)
        if agents_src.exists():
            shutil.copy2(agents_src, ws_agents / "AGENTS.md")
        if rules_src.exists():
            _copy_tree(rules_src, ws_agents / "rules")
        if skills_src.exists():
            _copy_tree(skills_src, ws_agents / "skills")
        if plugins_src.exists():
            _copy_tree(plugins_src, ws_agents / "plugins")
        logger.log("OK", f"[bs.skills] Synced workspace .agents/ into '{ws_agents}'.")

    logger.log(
        "OK",
        f"[bs.skills] Installed {len(skill_dirs)} Global Skills, {len(plugin_dirs)} Plugins, {len(rule_files)} Rules -> {gemini_root}",
    )

    if run_validator:
        validator = dst_cfg_skills / "skill-architect-generator" / "scripts" / "validate_skills.ps1"
        if validator.exists():
            esc = str(validator).replace("'", "''")
            c_esc = str(dst_cfg_skills).replace("'", "''")
            m_esc = str(dst_cli_skills).replace("'", "''")
            p_esc = str(config_root / "plugins").replace("'", "''")
            proc = run_powershell(
                f"& '{esc}' -PrimaryRoot '{c_esc}' -MirrorRoot '{m_esc}' -PluginsRoot '{p_esc}' -BuiltinRoot ''",
                timeout=90,
            )
            if proc.returncode == 0:
                logger.log("OK", "[bs.skills] Post-install skill & plugin validation passed.")
            else:
                logger.log("WARN", f"[bs.skills] Skill validation warning: {(proc.stderr or proc.stdout).strip()}")

    return {
        "success": True,
        "action": "INSTALLED",
        "skills_count": len(skill_dirs),
        "plugins_count": len(plugin_dirs),
        "rules_count": len(rule_files),
    }


# ---------------- Option 2: bs.git ----------------


def install_git_tool(winget_exe: Optional[str] = None, dry_run: bool = False) -> Dict[str, Any]:
    logger = get_logger()
    if shutil.which("git"):
        logger.log("OK", "[bs.git] Git is already installed (SKIPPED).")
        return {"success": True, "action": "SKIPPED"}

    if dry_run:
        logger.log("DRYRUN", "[bs.git] Would install Git.Git via winget.")
        return {"success": True, "action": "DRYRUN"}

    wg = winget_exe or resolve_winget_executable()
    if not wg:
        logger.log("WARN", "[bs.git] winget.exe not found; select ltsc.winget first to auto-install Git.")
        return {"success": False, "action": "FAILED", "detail": "winget unavailable"}

    proc = run_command(
        [wg, "install", "--id", "Git.Git", "-e", "--source", "winget", "--accept-source-agreements", "--accept-package-agreements", "--silent"],
        timeout=300,
    )
    if proc.returncode in (0, -1978335189):
        logger.log("OK", "[bs.git] Git installed successfully.")
        return {"success": True, "action": "INSTALLED"}
    logger.log("WARN", f"[bs.git] Git install exited with code {proc.returncode}.")
    return {"success": False, "action": "FAILED", "detail": f"exit={proc.returncode}"}


# ---------------- Option 3 & 4: bs.wt & bs.pwsh7 ----------------


def _parse_ver_tuple(ver_str: str) -> Tuple[int, ...]:
    nums = [int(x) for x in re.findall(r"\d+", ver_str)[:4]]
    while len(nums) < 4:
        nums.append(0)
    return tuple(nums)


def _get_installed_appx_version(appx_name: str) -> Optional[Tuple[int, ...]]:
    esc = appx_name.replace("'", "''")
    proc = run_powershell(
        f"$p = Get-AppxPackage -Name '{esc}' -ErrorAction SilentlyContinue | Sort-Object {{ [version]$_.Version }} -Descending | Select-Object -First 1; "
        "if ($p) { [string]$p.Version }",
        timeout=30,
    )
    val = proc.stdout.strip()
    return _parse_ver_tuple(val) if val else None


def _install_msix_or_winget(
    tag: str,
    display_name: str,
    appx_name: str,
    min_version: Tuple[int, ...],
    bundle_url: str,
    winget_id: str,
    work_dir: Path,
    winget_exe: Optional[str] = None,
    dry_run: bool = False,
) -> Dict[str, Any]:
    logger = get_logger()
    cur_ver = _get_installed_appx_version(appx_name)
    if cur_ver and cur_ver >= min_version:
        ver_str = ".".join(str(x) for x in cur_ver)
        logger.log("OK", f"[{tag}] {display_name} ({ver_str}) already installed (SKIPPED).")
        return {"success": True, "action": "SKIPPED", "version": ver_str}

    if dry_run:
        logger.log("DRYRUN", f"[{tag}] Would install/upgrade {display_name} from official MSIX bundle (fallback: {winget_id}).")
        return {"success": True, "action": "DRYRUN"}

    stage_dir = Path(work_dir) / tag.replace(".", "_")
    stage_dir.mkdir(parents=True, exist_ok=True)
    try:
        filename = Path(bundle_url.split("?")[0]).name
        bundle_path = stage_dir / filename
        logger.log("INFO", f"[{tag}] Downloading {display_name}...")
        safe_download_file(bundle_url, bundle_path)

        if not verify_microsoft_signature(bundle_path):
            raise ValueError(f"Authenticode check failed for {bundle_path.name}")

        install_appx_package_safe(bundle_path, require_ms_signature=True)
        logger.log("OK", f"[{tag}] Installed {display_name} via MSIX bundle.")
        return {"success": True, "action": "INSTALLED"}
    except Exception as exc:
        logger.log("WARN", f"[{tag}] MSIX install warning ({exc}); trying winget fallback ({winget_id})...")
        wg = winget_exe or resolve_winget_executable()
        if not wg:
            return {"success": False, "action": "FAILED", "detail": str(exc)}
        proc = run_command(
            [wg, "install", "--id", winget_id, "-e", "--source", "winget", "--accept-source-agreements", "--accept-package-agreements", "--silent"],
            timeout=300,
        )
        if proc.returncode in (0, -1978335189):
            logger.log("OK", f"[{tag}] Installed {display_name} via winget.")
            return {"success": True, "action": "INSTALLED"}
        return {"success": False, "action": "FAILED", "detail": f"winget exit={proc.returncode}"}
    finally:
        shutil.rmtree(stage_dir, ignore_errors=True)


def resolve_pwsh_commandline(local_appdata: Optional[Path] = None) -> str:
    found = shutil.which("pwsh")
    if found:
        return f'"{found}" -NoLogo'
    lad = Path(local_appdata) if local_appdata else Path(os.environ.get("LOCALAPPDATA", ""))
    store_pwsh = lad / "Microsoft" / "WindowsApps" / "Microsoft.PowerShell_8wekyb3d8bbwe" / "pwsh.exe"
    if store_pwsh.exists():
        return f'"{store_pwsh}" -NoLogo'
    prog_pwsh = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "PowerShell" / "7" / "pwsh.exe"
    if prog_pwsh.exists():
        return f'"{prog_pwsh}" -NoLogo'
    return "pwsh.exe -NoLogo"


def resolve_wt_settings_path(local_appdata: Optional[Path] = None) -> Path:
    lad = Path(local_appdata) if local_appdata else Path(os.environ.get("LOCALAPPDATA", ""))
    candidates = [
        lad / "Packages" / "Microsoft.WindowsTerminal_8wekyb3d8bbwe" / "LocalState" / "settings.json",
        lad / "Packages" / "Microsoft.WindowsTerminalPreview_8wekyb3d8bbwe" / "LocalState" / "settings.json",
        lad / "Microsoft" / "Windows Terminal" / "settings.json",
    ]
    for c in candidates:
        if c.exists():
            return c
    return candidates[0]


def merge_windows_terminal_settings(
    template_path: Path,
    target_settings_path: Optional[Path] = None,
    local_appdata: Optional[Path] = None,
    dry_run: bool = False,
) -> Path:
    """Safely merges Better-Skill '/~' PowerShell profile & FiraCode font into Windows Terminal settings.json."""
    logger = get_logger()
    target = Path(target_settings_path) if target_settings_path else resolve_wt_settings_path(local_appdata)
    tpl = json.loads(Path(template_path).read_text(encoding="utf-8"))
    pwsh_cmd = resolve_pwsh_commandline(local_appdata)

    tpl_pwsh = next((p for p in tpl.get("profiles", {}).get("list", []) if p.get("guid") == PWSH_PROFILE_GUID), None)
    if tpl_pwsh is not None:
        tpl_pwsh["commandline"] = pwsh_cmd

    if not target.exists():
        out = json.dumps(tpl, indent=2, ensure_ascii=False) + "\r\n"
        if dry_run:
            logger.log("DRYRUN", f"[bs.wt] Would create Windows Terminal settings at '{target}'.")
            return target
        _write_utf8_no_bom(target, out, dry_run=False)
        logger.log("OK", f"[bs.wt] Created Windows Terminal settings: {target}")
        return target

    try:
        wt = json.loads(target.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        logger.log("WARN", f"[bs.wt] Existing '{target}' is non-standard JSON; backing up and writing clean template.")
        backup_file_if_changed(target, dry_run=dry_run)
        out = json.dumps(tpl, indent=2, ensure_ascii=False) + "\r\n"
        _write_utf8_no_bom(target, out, dry_run=dry_run)
        return target

    wt["defaultProfile"] = PWSH_PROFILE_GUID
    wt["copyFormatting"] = "none"
    profiles = wt.setdefault("profiles", {})
    defaults = profiles.setdefault("defaults", {})
    defaults.setdefault("font", {})["face"] = "FiraCode Nerd Font"

    prof_list: List[Dict[str, Any]] = list(profiles.get("list") or [])
    found = False
    for item in prof_list:
        if item.get("guid") == PWSH_PROFILE_GUID or item.get("source") == "Windows.Terminal.PowershellCore":
            item["guid"] = PWSH_PROFILE_GUID
            item["name"] = "/~"
            if tpl_pwsh and "icon" in tpl_pwsh:
                item["icon"] = tpl_pwsh["icon"]
            item["commandline"] = pwsh_cmd
            item["hidden"] = False
            item["source"] = "Windows.Terminal.PowershellCore"
            item["font"] = {"face": "FiraCode Nerd Font Mono", "size": 10, "weight": "semi-bold"}
            found = True
            break
    if not found and tpl_pwsh is not None:
        prof_list.append(tpl_pwsh)
    profiles["list"] = prof_list

    existing_kbs: List[Dict[str, Any]] = list(wt.get("keybindings") or [])
    for tkb in tpl.get("keybindings") or []:
        if not any(e.get("keys") == tkb.get("keys") or (tkb.get("id") and e.get("id") == tkb.get("id")) for e in existing_kbs):
            existing_kbs.append(tkb)
    wt["keybindings"] = existing_kbs

    merged_out = json.dumps(wt, indent=2, ensure_ascii=False) + "\r\n"
    if dry_run:
        logger.log("DRYRUN", f"[bs.wt] Would merge '/~' profile & FiraCode font into '{target}'.")
        return target

    backup_file_if_changed(target, new_content=merged_out, dry_run=False)
    _write_utf8_no_bom(target, merged_out, dry_run=False)
    logger.log("OK", f"[bs.wt] Merged Windows Terminal profile '/~' -> {target}")
    return target


def install_windows_terminal_option(
    source_root: Path,
    work_dir: Path,
    winget_exe: Optional[str] = None,
    local_appdata: Optional[Path] = None,
    dry_run: bool = False,
) -> Dict[str, Any]:
    pkg_res = _install_msix_or_winget(
        tag="bs.wt",
        display_name="Windows Terminal 1.25.3131.0",
        appx_name="Microsoft.WindowsTerminal",
        min_version=(1, 25, 3131, 0),
        bundle_url=WT_BUNDLE_URL,
        winget_id="Microsoft.WindowsTerminal",
        work_dir=work_dir,
        winget_exe=winget_exe,
        dry_run=dry_run,
    )
    tpl = Path(source_root) / "terminal" / "windows-terminal" / "settings.template.json"
    if tpl.exists():
        merge_windows_terminal_settings(tpl, local_appdata=local_appdata, dry_run=dry_run)
    return pkg_res


def install_powershell7_option(
    work_dir: Path,
    winget_exe: Optional[str] = None,
    dry_run: bool = False,
) -> Dict[str, Any]:
    return _install_msix_or_winget(
        tag="bs.pwsh7",
        display_name="PowerShell 7.7.0",
        appx_name="Microsoft.PowerShell",
        min_version=(7, 7, 0, 0),
        bundle_url=PWSH_BUNDLE_URL,
        winget_id="Microsoft.PowerShell",
        work_dir=work_dir,
        winget_exe=winget_exe,
        dry_run=dry_run,
    )


# ---------------- Option 5: bs.omp ----------------


def merge_powershell_profile(profile_path: Path, template_path: Path, dry_run: bool = False) -> bool:
    """Idempotently merges Better-Skill Oh My Posh marker block into a PowerShell $PROFILE with backup."""
    logger = get_logger()
    block = Path(template_path).read_text(encoding="utf-8").rstrip()
    target = Path(profile_path)

    if not target.exists():
        content = block + "\r\n"
        if dry_run:
            logger.log("DRYRUN", f"[bs.omp] Would create PowerShell profile '{target}'.")
            return True
        _write_utf8_no_bom(target, content, dry_run=False)
        logger.log("OK", f"[bs.omp] Created PowerShell profile: {target}")
        return True

    current = target.read_text(encoding="utf-8")
    pattern = re.compile(re.escape(OMP_START_MARKER) + r".*?" + re.escape(OMP_END_MARKER), flags=re.DOTALL)
    if pattern.search(current):
        updated = pattern.sub(lambda _: block, current)
    else:
        updated = current.rstrip() + "\r\n\r\n" + block + "\r\n"

    if updated == current:
        logger.log("OK", f"[bs.omp] PowerShell profile already up to date: {target}")
        return True

    if dry_run:
        logger.log("DRYRUN", f"[bs.omp] Would merge Oh My Posh block into '{target}'.")
        return True

    backup_file_if_changed(target, new_content=updated, dry_run=False)
    _write_utf8_no_bom(target, updated, dry_run=False)
    logger.log("OK", f"[bs.omp] Merged Oh My Posh block into: {target}")
    return True


def install_oh_my_posh_option(
    source_root: Path,
    target_home: Optional[Path] = None,
    winget_exe: Optional[str] = None,
    dry_run: bool = False,
) -> Dict[str, Any]:
    logger = get_logger()
    home = Path(target_home) if target_home else Path.home()
    term_src = Path(source_root) / "terminal"

    omp_bin = shutil.which("oh-my-posh")
    if not omp_bin:
        local_omp = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "oh-my-posh" / "bin" / "oh-my-posh.exe"
        if local_omp.exists():
            omp_bin = str(local_omp)

    if not omp_bin:
        if dry_run:
            logger.log("DRYRUN", "[bs.omp] Would install JanDeDobbeleer.OhMyPosh via winget.")
        else:
            wg = winget_exe or resolve_winget_executable()
            if wg:
                run_command(
                    [wg, "install", "--id", "JanDeDobbeleer.OhMyPosh", "-e", "--source", "winget", "--accept-source-agreements", "--accept-package-agreements", "--silent"],
                    timeout=240,
                )
            else:
                logger.log("WARN", "[bs.omp] winget unavailable to install Oh My Posh binary; syncing theme & profiles anyway.")

    # Copy custom.omp.json
    omp_src = term_src / "oh-my-posh" / "custom.omp.json"
    omp_dst = home / ".config" / "oh-my-posh" / "custom.omp.json"
    if omp_src.exists():
        content = omp_src.read_text(encoding="utf-8")
        if dry_run:
            logger.log("DRYRUN", f"[bs.omp] Would install Oh My Posh theme -> {omp_dst}")
        else:
            backup_file_if_changed(omp_dst, new_content=content, dry_run=False)
            _write_utf8_no_bom(omp_dst, content, dry_run=False)
            logger.log("OK", f"[bs.omp] Installed Oh My Posh theme -> {omp_dst}")

    # Merge PowerShell 7 and Windows PowerShell 5.1 profiles
    pwsh_tpl = term_src / "powershell" / "Microsoft.PowerShell_profile.ps1"
    winps_tpl = term_src / "windows-powershell" / "Microsoft.PowerShell_profile.ps1"
    if pwsh_tpl.exists():
        merge_powershell_profile(home / "Documents" / "PowerShell" / "Microsoft.PowerShell_profile.ps1", pwsh_tpl, dry_run=dry_run)
    if winps_tpl.exists():
        merge_powershell_profile(home / "Documents" / "WindowsPowerShell" / "Microsoft.PowerShell_profile.ps1", winps_tpl, dry_run=dry_run)

    # Ensure CurrentUser ExecutionPolicy allows loading local $PROFILE
    if dry_run:
        logger.log("DRYRUN", "[bs.omp] Would ensure CurrentUser PowerShell ExecutionPolicy = RemoteSigned.")
    else:
        try:
            existed, cur_ep, _ = read_registry_value("HKCU", r"Software\Microsoft\PowerShell\1\ShellIds\Microsoft.PowerShell", "ExecutionPolicy")
            if not existed or str(cur_ep).lower() in ("", "restricted", "undefined"):
                write_registry_string("HKCU", r"Software\Microsoft\PowerShell\1\ShellIds\Microsoft.PowerShell", "ExecutionPolicy", "RemoteSigned")
                logger.log("OK", "[bs.omp] Configured CurrentUser ExecutionPolicy -> RemoteSigned.")
        except Exception as exc:
            logger.log("WARN", f"[bs.omp] Could not set CurrentUser ExecutionPolicy: {exc}")

    return {"success": True, "action": "DRYRUN" if dry_run else "INSTALLED"}


# ---------------- Option 6: bs.font (Restart-Persistent FiraCode Nerd Font) ----------------


def parse_ttf_full_name(font_path: Path) -> str:
    """Pure Python binary TrueType/OpenType 'name' table parser extracting Name ID 4 (Full Font Name)."""
    path = Path(font_path)
    fallback = path.stem
    if not path.exists():
        return fallback

    try:
        data = path.read_bytes()
        if len(data) < 12:
            return fallback

        _, num_tables = struct.unpack_from(">IH", data, 0)
        name_offset = 0
        for i in range(num_tables):
            off = 12 + i * 16
            if off + 16 > len(data):
                break
            tag = data[off : off + 4]
            _, tbl_offset, _ = struct.unpack_from(">III", data, off + 4)
            if tag == b"name":
                name_offset = tbl_offset
                break

        if name_offset == 0 or name_offset + 6 > len(data):
            return fallback

        _, count, string_offset = struct.unpack_from(">HHH", data, name_offset)
        storage_base = name_offset + string_offset

        best_name: Optional[str] = None
        best_priority = 99

        for i in range(count):
            rec_pos = name_offset + 6 + i * 12
            if rec_pos + 12 > len(data):
                break
            platform_id, encoding_id, language_id, name_id, str_len, str_off = struct.unpack_from(">HHHHHH", data, rec_pos)
            if name_id != 4 or str_len == 0:
                continue

            priority = 99
            codec: Optional[str] = None
            if platform_id == 3 and encoding_id == 1 and language_id == 0x0409:
                priority, codec = 1, "utf-16-be"
            elif platform_id == 3 and encoding_id in (1, 10):
                priority, codec = 2, "utf-16-be"
            elif platform_id == 1 and encoding_id == 0:
                priority, codec = 3, "ascii"

            if codec and priority < best_priority:
                pos = storage_base + str_off
                if pos + str_len <= len(data):
                    decoded = data[pos : pos + str_len].decode(codec, errors="ignore").strip("\x00 ")
                    if decoded:
                        best_name = decoded
                        best_priority = priority
                        if best_priority == 1:
                            break

        return best_name or fallback
    except Exception:
        return fallback


def _broadcast_win32_font_change(installed_paths: Sequence[Path]) -> None:
    if os.name != "nt":
        return
    try:
        gdi32 = ctypes.windll.gdi32  # type: ignore[attr-defined]
        user32 = ctypes.windll.user32  # type: ignore[attr-defined]
        for fp in installed_paths:
            gdi32.AddFontResourceW(str(fp))
        result = ctypes.c_size_t()
        # HWND_BROADCAST (0xFFFF), WM_FONTCHANGE (0x001D), SMTO_ABORTIFHUNG (0x0002), timeout 5000ms
        user32.SendMessageTimeoutW(0xFFFF, 0x001D, 0, 0, 0x0002, 5000, ctypes.byref(result))
    except Exception:
        pass


def install_firacode_nerd_font_option(work_dir: Path, dry_run: bool = False) -> Dict[str, Any]:
    """Installs restart-persistent FiraCode Nerd Font (HKLM if Admin, else HKCU + SID ACL + Win32 broadcast)."""
    logger = get_logger()
    admin = is_administrator()
    sys_dir = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "Fonts"
    user_dir = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "Windows" / "Fonts"

    hive = "HKLM" if admin else "HKCU"
    reg_subkey = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts" if admin else r"Software\Microsoft\Windows NT\CurrentVersion\Fonts"
    target_dir = sys_dir if admin else user_dir
    scope_label = "System-wide (HKLM)" if admin else "Per-User (HKCU + AppContainer/FontCache SID ACL)"

    required_core = ("FiraCodeNerdFont-Regular.ttf", "FiraCodeNerdFontMono-Regular.ttf", "FiraCodeNerdFontMono-SemiBold.ttf")
    if all((sys_dir / f).exists() for f in required_core):
        logger.log("OK", "[bs.font] FiraCode Nerd Font core faces already present in Windows\\Fonts (SKIPPED).")
        return {"success": True, "action": "SKIPPED", "scope": "System-wide"}

    if dry_run:
        logger.log("DRYRUN", f"[bs.font] Would download & register persistent FiraCode Nerd Font -> {scope_label} ({target_dir}).")
        return {"success": True, "action": "DRYRUN", "scope": scope_label}

    stage_dir = Path(work_dir) / "firacode_font"
    stage_dir.mkdir(parents=True, exist_ok=True)
    try:
        zip_path = stage_dir / "FiraCode.zip"
        extract_dir = stage_dir / "extracted"
        logger.log("INFO", f"[bs.font] Downloading official FiraCode Nerd Font ({scope_label})...")
        safe_download_file(FIRACODE_ZIP_URL, zip_path)
        extract_zip_safe(zip_path, extract_dir)

        ttf_files = sorted(extract_dir.rglob("*.ttf"))
        if not ttf_files:
            raise RuntimeError("No .ttf files found inside FiraCode.zip")

        target_dir.mkdir(parents=True, exist_ok=True)
        registered_paths: List[Path] = []
        for sf in ttf_files:
            dst = target_dir / sf.name
            try:
                if not dst.exists() or dst.stat().st_size != sf.stat().st_size:
                    shutil.copy2(sf, dst)
            except OSError:
                if not (dst.exists() and dst.stat().st_size > 0):
                    raise

            # Remove Mark-of-the-Web Zone.Identifier ADS if present
            try:
                Path(str(dst) + ":Zone.Identifier").unlink(missing_ok=True)
            except OSError:
                pass

            full_name = parse_ttf_full_name(dst)
            reg_val = dst.name if admin else str(dst)
            write_registry_string(hive, reg_subkey, f"{full_name} (TrueType)", reg_val)
            registered_paths.append(dst)

        if not admin:
            # Language-independent SIDs: ALL APPLICATION PACKAGES, RESTRICTED APP PACKAGES, LOCAL SERVICE (FontCache)
            run_command(
                [
                    "icacls.exe",
                    str(target_dir),
                    "/grant", "*S-1-15-2-1:(OI)(CI)(RX)",
                    "/grant", "*S-1-15-2-2:(OI)(CI)(RX)",
                    "/grant", "*S-1-5-19:(OI)(CI)(RX)",
                    "/T", "/Q",
                ],
                timeout=60,
            )

        _broadcast_win32_font_change(registered_paths)
        logger.log("OK", f"[bs.font] Installed & registered {len(registered_paths)} FiraCode Nerd Font faces -> {scope_label}.")
        return {"success": True, "action": "INSTALLED", "count": len(registered_paths), "scope": scope_label}
    finally:
        shutil.rmtree(stage_dir, ignore_errors=True)


# ---------------- Option 7: bs.ide_font ----------------


def merge_ide_user_settings(settings_path: Path, dry_run: bool = False) -> bool:
    """Safely merges terminal.integrated.fontFamily='FiraCode Nerd Font' into VS Code / Antigravity IDE settings.json."""
    logger = get_logger()
    target = Path(settings_path)
    if not target.parent.exists():
        return False

    data: Dict[str, Any] = {}
    if target.exists():
        raw = target.read_text(encoding="utf-8")
        if raw.strip():
            # Strip full-line // comments cleanly for standard VS Code JSONC
            cleaned = re.sub(r"(?m)^\s*//.*$", "", raw)
            try:
                data = json.loads(cleaned)
            except json.JSONDecodeError:
                logger.log("WARN", f"[bs.ide_font] Skipped non-standard JSONC file: {target}")
                return False

    data["terminal.integrated.fontFamily"] = "FiraCode Nerd Font"
    if shutil.which("pwsh"):
        data["terminal.integrated.defaultProfile.windows"] = "PowerShell"

    out = json.dumps(data, indent=2, ensure_ascii=False) + "\r\n"
    if dry_run:
        logger.log("DRYRUN", f"[bs.ide_font] Would merge FiraCode Nerd Font into IDE settings '{target}'.")
        return True

    backup_file_if_changed(target, new_content=out, dry_run=False)
    _write_utf8_no_bom(target, out, dry_run=False)
    logger.log("OK", f"[bs.ide_font] Merged IDE terminal font -> {target}")
    return True


def install_ide_font_option(appdata_dir: Optional[Path] = None, dry_run: bool = False) -> Dict[str, Any]:
    logger = get_logger()
    appdata = Path(appdata_dir) if appdata_dir else Path(os.environ.get("APPDATA", ""))
    candidates = [
        appdata / "Code" / "User" / "settings.json",
        appdata / "Antigravity" / "User" / "settings.json",
    ]
    merged_count = 0
    for path in candidates:
        if path.parent.exists():
            if merge_ide_user_settings(path, dry_run=dry_run):
                merged_count += 1
    if merged_count == 0:
        logger.log("INFO", "[bs.ide_font] No VS Code or Antigravity User settings folder detected (SKIPPED).")
        return {"success": True, "action": "SKIPPED", "merged_count": 0}
    return {"success": True, "action": "DRYRUN" if dry_run else "INSTALLED", "merged_count": merged_count}


def run_selected_better_skill_options(
    selected_ids: Sequence[str],
    source_root: Path,
    work_dir: Path,
    winget_exe: Optional[str] = None,
    workspace: Optional[Path] = None,
    dry_run: bool = False,
) -> List[Dict[str, Any]]:
    """Dispatches ONLY the individual Better-Skill options ticked by the user."""
    results: List[Dict[str, Any]] = []
    for oid in selected_ids:
        if oid == "bs.skills":
            res = install_antigravity_skills(source_root=source_root, workspace=workspace, dry_run=dry_run)
        elif oid == "bs.git":
            res = install_git_tool(winget_exe=winget_exe, dry_run=dry_run)
        elif oid == "bs.wt":
            res = install_windows_terminal_option(source_root=source_root, work_dir=work_dir, winget_exe=winget_exe, dry_run=dry_run)
        elif oid == "bs.pwsh7":
            res = install_powershell7_option(work_dir=work_dir, winget_exe=winget_exe, dry_run=dry_run)
        elif oid == "bs.omp":
            res = install_oh_my_posh_option(source_root=source_root, winget_exe=winget_exe, dry_run=dry_run)
        elif oid == "bs.font":
            res = install_firacode_nerd_font_option(work_dir=work_dir, dry_run=dry_run)
        elif oid == "bs.ide_font":
            res = install_ide_font_option(dry_run=dry_run)
        else:
            continue
        results.append({"id": oid, **res})
    return results
