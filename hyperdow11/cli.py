"""HyperDow11 Main Terminal CLI (Zero-UI): Interactive Granular Option Selector & CLI Flags."""

from __future__ import annotations

import argparse
import datetime
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from hyperdow11 import __app_name__, __version__
from hyperdow11.core import (
    backup_system_state,
    configure_logger,
    get_latest_backup_path,
    get_logger,
    restore_system_state,
)
from hyperdow11.modules.better_skill import run_selected_better_skill_options
from hyperdow11.modules.preflight import (
    check_preflight,
    get_required_services_snapshot,
    get_store_blocking_policies_snapshot,
    get_system_environment,
    remove_store_blocking_policies,
    repair_required_services,
)
from hyperdow11.modules.store import get_store_status, install_microsoft_store
from hyperdow11.modules.windows_apps import install_selected_windows_options
from hyperdow11.modules.winget import get_winget_status, install_winget, resolve_winget_executable
from hyperdow11.selector import OptionSelector, load_catalog, resolve_cli_selection
from hyperdow11.verify import run_verification

REPO_ROOT = Path(__file__).resolve().parent.parent


def _print_banner(env_info: Dict[str, Any], wg_status: Dict[str, Any], st_status: Dict[str, Any], log_path: Path) -> None:
    print()
    print("=" * 74)
    print(f"  {__app_name__} v{__version__} - Windows 11 LTSC 2024 Restorer & Modular Better-Skill CLI")
    print("  Zero-UI Python Terminal Tool | Granular Option Selector | Official Sources")
    print("=" * 74)
    admin_str = "YES (Elevated)" if env_info["is_admin"] else "NO (User Mode)"
    ltsc_str = "LTSC" if env_info["is_ltsc"] else "Non-LTSC"
    wg_str = f"INSTALLED ({wg_status['version']})" if wg_status["installed"] else "NOT INSTALLED"
    st_str = f"INSTALLED ({st_status['store_version']})" if st_status["store_installed"] else "NOT INSTALLED"

    print(
        f"  OS       : {env_info['os_caption']} ({env_info['display_version']}, "
        f"Build {env_info['build_number']}, {env_info['architecture']}, {ltsc_str})"
    )
    print(f"  Admin    : {admin_str}")
    print(f"  WinGet   : {wg_str}")
    print(f"  MS Store : {st_str}")
    print(f"  Log File : {log_path}")
    print("-" * 74)


def execute_selected_options(
    catalog: Dict[str, Any],
    env_info: Dict[str, Any],
    selected_ids: Sequence[str],
    source_root: Path,
    backup_root: Path,
    work_root: Path,
    workspace: Optional[Path] = None,
    dry_run: bool = False,
    force: bool = False,
) -> int:
    """Executes ONLY the specific granular options selected by the user."""
    logger = get_logger()
    if not selected_ids:
        logger.log("WARN", "No options selected. Nothing to execute.")
        return 0

    opt_map = {opt["id"]: opt for opt in catalog["options"]}
    selected_options = [opt_map[oid] for oid in selected_ids if oid in opt_map]
    mode = "dry_run" if dry_run else "install"

    logger.section(f"PREFLIGHT CHECK ({len(selected_options)} option(s) selected | Mode: {mode})")
    logger.log("INFO", "Selected options: " + ", ".join(selected_ids))

    pf = check_preflight(
        env_info=env_info,
        selected_options=selected_options,
        mode=mode,
        min_build_number=int(catalog.get("min_build_number", 26100)),
        force=force,
    )
    for w in pf["warnings"]:
        logger.log("WARN", w)
    if not pf["can_proceed"]:
        for err in pf["errors"]:
            logger.log("ERROR", err)
        return 1

    # 1. Preflight Services & Store Blocking Policies (only if ltsc.preflight selected)
    if "ltsc.preflight" in selected_ids:
        logger.section("PHASE: PREFLIGHT SERVICES, STORE POLICIES & BACKUP")
        svc_snap = get_required_services_snapshot(catalog["required_services"])
        pol_snap = get_store_blocking_policies_snapshot(catalog["store_blocking_policies"])
        if dry_run:
            logger.log("DRYRUN", f"Would save rollback snapshot under '{backup_root}'.")
        else:
            saved = backup_system_state(backup_root, svc_snap, pol_snap)
            logger.log("OK", f"Saved rollback snapshot: {saved}")

        remove_store_blocking_policies(catalog["store_blocking_policies"], dry_run=dry_run)
        repair_required_services(catalog["required_services"], dry_run=dry_run)

    # 2. WinGet Provisioner (only if ltsc.winget selected)
    winget_exe: Optional[str] = resolve_winget_executable()
    if "ltsc.winget" in selected_ids:
        logger.section("PHASE: WINGET (DESKTOP APP INSTALLER) PROVISIONING")
        wg_res = install_winget(
            architecture=env_info["architecture"],
            work_dir=work_root,
            dry_run=dry_run,
            force=force,
        )
        if not wg_res.get("success"):
            logger.log("ERROR", "WinGet installation failed.")
            return 1
        winget_exe = wg_res.get("executable") or winget_exe

    # 3. Microsoft Store 2-Tier Provisioner (only if ltsc.store selected)
    if "ltsc.store" in selected_ids:
        logger.section("PHASE: MICROSOFT STORE PROVISIONING (2-TIER)")
        st_res = install_microsoft_store(
            architecture=env_info["architecture"],
            work_dir=work_root,
            dry_run=dry_run,
            force=force,
        )
        if not st_res.get("success"):
            logger.log("ERROR", "Microsoft Store installation failed across Tier 1 and Tier 2.")
            return 1

    # 4. Selected Windows Apps, Codecs, Xbox, Runtimes & System Features
    win_kinds = {"store_core", "store_app", "runtime_vcredist", "winget_app", "system_tweaks", "optional_features"}
    win_selected = [opt for opt in selected_options if opt.get("kind") in win_kinds]
    restart_needed = False
    if win_selected:
        logger.section(f"PHASE: SELECTED WINDOWS APPS, CODECS & SYSTEM FEATURES ({len(win_selected)} item(s))")
        win_results = install_selected_windows_options(
            selected_options=win_selected,
            architecture=env_info["architecture"],
            winget_exe=winget_exe,
            work_dir=work_root,
            dry_run=dry_run,
        )
        restart_needed = any(bool(r.get("restart_needed", False)) for r in win_results)

    # 5. Selected Better-Skill Individual Options
    bs_selected_ids = [opt["id"] for opt in selected_options if opt.get("kind") == "better_skill"]
    if bs_selected_ids:
        logger.section(f"PHASE: BETTER-SKILL MODULAR OPTIONS ({', '.join(bs_selected_ids)})")
        run_selected_better_skill_options(
            selected_ids=bs_selected_ids,
            source_root=source_root,
            work_dir=work_root,
            winget_exe=winget_exe,
            workspace=workspace,
            dry_run=dry_run,
        )

    # 6. Summary / Post-Verification
    if dry_run:
        logger.log("DRYRUN", f"Dry-Run completed for {len(selected_ids)} selected option(s) with ZERO system changes.")
    else:
        run_verification(catalog=catalog, env_info=env_info)
        if restart_needed:
            logger.log("WARN", "Restart recommended to finish activating optional Windows features (WSL2).")
        else:
            logger.log("OK", "All selected HyperDow11 operations finished cleanly.")

    return 0


def run_rollback_workflow(
    catalog: Dict[str, Any],
    env_info: Dict[str, Any],
    backup_root: Path,
    backup_path: Optional[Path] = None,
    dry_run: bool = False,
    force: bool = False,
) -> int:
    logger = get_logger()
    mode = "dry_run" if dry_run else "rollback"
    pf = check_preflight(env_info=env_info, selected_options=[], mode=mode, force=force)
    for w in pf["warnings"]:
        logger.log("WARN", w)
    if not pf["can_proceed"]:
        for err in pf["errors"]:
            logger.log("ERROR", err)
        return 1

    target = Path(backup_path) if backup_path else get_latest_backup_path(backup_root)
    if not target or not target.exists():
        logger.log("ERROR", f"No backup snapshot found in '{backup_root}'. Nothing to rollback.")
        return 1

    logger.section(f"ROLLBACK SYSTEM STATE ({target})")
    res = restore_system_state(target, dry_run=dry_run)
    logger.log(
        "OK",
        f"Rollback complete: Services={len(res['restored_services'])}, "
        f"Policies={len(res['restored_policies'])}, Errors={len(res['errors'])}",
    )
    return 1 if res["errors"] else 0


def run_interactive_menu(
    catalog: Dict[str, Any],
    source_root: Path,
    backup_root: Path,
    work_root: Path,
    log_path: Path,
    initial_workspace: Optional[Path] = None,
    force: bool = False,
) -> int:
    selector = OptionSelector(catalog, initial_preset="standard")
    workspace: Optional[Path] = initial_workspace

    while True:
        env_info = get_system_environment()
        wg_status = get_winget_status()
        st_status = get_store_status()
        _print_banner(env_info, wg_status, st_status, log_path)

        for line in selector.render_menu_lines():
            print(line)

        print("-" * 74)
        print(f"  Selected: {len(selector.selected_ids())} / {len(selector.selectable_options)} option(s)"
              + (f"  |  Workspace: {workspace}" if workspace else ""))
        print("  Commands:")
        print("    <nums>    Toggle individual options (e.g. 1,3,5-8)")
        print("    g <name>  Toggle entire group (ltsc_core|apps|codecs|xbox|runtimes|system|better_skill)")
        print("    p <name>  Load preset (minimal|standard|full|better_skill)")
        print("    w <path>  Set Better-Skill project workspace folder (or 'w clear')")
        print("    all|none  Select all / Clear all")
        print("    r | d     [r] Run selected options   |   [d] Dry-Run selected options")
        print("    v | u | q [v] Verify health          |   [u] Rollback backup   |   [q] Quit")
        print()

        try:
            raw = input("  HyperDow11> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0

        if not raw:
            continue

        cmd = raw.lower()
        if cmd in ("q", "quit", "exit", "0"):
            return 0
        if cmd == "all":
            selector.select_all()
            continue
        if cmd == "none":
            selector.clear()
            continue
        if cmd == "v":
            run_verification(catalog=catalog, env_info=env_info)
            input("\n  Press Enter to return to checklist...")
            continue
        if cmd == "u":
            run_rollback_workflow(catalog, env_info, backup_root, dry_run=False, force=force)
            input("\n  Press Enter to return to checklist...")
            continue
        if cmd in ("r", "d"):
            execute_selected_options(
                catalog=catalog,
                env_info=env_info,
                selected_ids=selector.selected_ids(),
                source_root=source_root,
                backup_root=backup_root,
                work_root=work_root,
                workspace=workspace,
                dry_run=(cmd == "d"),
                force=force,
            )
            input("\n  Press Enter to return to checklist...")
            continue
        if cmd.startswith("g "):
            try:
                selector.toggle_group(raw[2:].strip())
            except ValueError as exc:
                get_logger().log("WARN", str(exc))
            continue
        if cmd.startswith("p "):
            try:
                selector.apply_preset(raw[2:].strip())
            except ValueError as exc:
                get_logger().log("WARN", str(exc))
            continue
        if cmd.startswith("w "):
            val = raw[2:].strip().strip('"')
            workspace = None if val.lower() == "clear" else Path(val)
            continue

        # Default: interpret as individual option indices / ranges like "1,3,5-8"
        try:
            selector.toggle_by_indices(raw)
        except ValueError as exc:
            get_logger().log("WARN", f"{exc} (Tip: enter numbers like 1,3,5-8 or 'r' to run)")


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="hyperdow11",
        description="HyperDow11 - Zero-UI Terminal CLI for Windows 11 LTSC 2024 Full Restorer & Modular Better-Skill",
    )
    parser.add_argument("--profile", choices=["minimal", "standard", "full", "better_skill"], help="Load a preset profile")
    parser.add_argument("--select", help="Comma-separated option IDs or groups (e.g. ltsc.winget,bs.skills,bs.font,group:codecs)")
    parser.add_argument("--skip", help="Comma-separated option IDs or groups to exclude from selection")
    parser.add_argument("--list-options", action="store_true", help="List all granular selectable options and presets")
    parser.add_argument("--workspace", help="Optional target project directory for Better-Skill .agents/ sync (bs.skills)")
    parser.add_argument("--dry-run", action="store_true", help="Simulate selected actions without modifying the system")
    parser.add_argument("--verify", action="store_true", help="Run read-only health verification and exit")
    parser.add_argument("--rollback", action="store_true", help="Restore Services & Store Policies from latest backup")
    parser.add_argument("--backup-path", help="Explicit backup-state.json path for --rollback")
    parser.add_argument("--force", action="store_true", help="Override Windows Build 26100+ guard or reinstall existing items")
    parser.add_argument("--log-path", help="Custom log file path")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    # Ensure UTF-8 console output on Windows terminals
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    if args.log_path:
        log_path = Path(args.log_path)
    else:
        ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        log_path = REPO_ROOT / "logs" / f"hyperdow11-{ts}.log"

    configure_logger(log_path=log_path)
    catalog = load_catalog()
    backup_root = REPO_ROOT / "backups"
    work_root = REPO_ROOT / "temp"
    workspace = Path(args.workspace) if args.workspace else None

    try:
        if args.list_options:
            selector = OptionSelector(catalog, initial_preset=None)
            print(f"{__app_name__} v{__version__} - Available Granular Options:")
            print("=" * 74)
            for line in selector.render_menu_lines():
                print(line)
            print("\nPresets (--profile <name>):")
            for pname, pmeta in catalog["presets"].items():
                print(f"  - {pname:<14} {pmeta['label']}")
            return 0

        env_info = get_system_environment()

        if args.verify:
            _print_banner(env_info, get_winget_status(), get_store_status(), log_path)
            run_verification(catalog=catalog, env_info=env_info)
            return 0

        if args.rollback:
            _print_banner(env_info, get_winget_status(), get_store_status(), log_path)
            return run_rollback_workflow(
                catalog=catalog,
                env_info=env_info,
                backup_root=backup_root,
                backup_path=Path(args.backup_path) if args.backup_path else None,
                dry_run=args.dry_run,
                force=args.force,
            )

        if args.profile or args.select or args.dry_run:
            profile_name = args.profile or (None if args.select else "standard")
            try:
                selected_ids = resolve_cli_selection(
                    catalog=catalog,
                    profile=profile_name,
                    select_expr=args.select,
                    skip_expr=args.skip,
                )
            except ValueError as exc:
                get_logger().log("ERROR", str(exc))
                return 2

            _print_banner(env_info, get_winget_status(), get_store_status(), log_path)
            return execute_selected_options(
                catalog=catalog,
                env_info=env_info,
                selected_ids=selected_ids,
                source_root=REPO_ROOT,
                backup_root=backup_root,
                work_root=work_root,
                workspace=workspace,
                dry_run=args.dry_run,
                force=args.force,
            )

        # Default: launch Zero-UI Interactive Terminal Multi-Select Menu
        return run_interactive_menu(
            catalog=catalog,
            source_root=REPO_ROOT,
            backup_root=backup_root,
            work_root=work_root,
            log_path=log_path,
            initial_workspace=workspace,
            force=args.force,
        )
    except KeyboardInterrupt:
        get_logger().log("WARN", "Interrupted by user.")
        return 130
    except Exception as exc:
        get_logger().log("ERROR", f"Fatal error: {exc}")
        return 1
    finally:
        if work_root.exists():
            shutil.rmtree(work_root, ignore_errors=True)
