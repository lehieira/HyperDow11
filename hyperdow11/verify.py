"""Post-installation health verification and structured Terminal summary for HyperDow11."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from hyperdow11.core import get_logger
from hyperdow11.modules.preflight import (
    get_required_services_snapshot,
    get_store_blocking_policies_snapshot,
)
from hyperdow11.modules.store import get_store_status
from hyperdow11.modules.windows_apps import is_package_installed
from hyperdow11.modules.winget import get_winget_status


def run_verification(
    catalog: Dict[str, Any],
    env_info: Dict[str, Any],
    target_home: Optional[Path] = None,
) -> Dict[str, Any]:
    logger = get_logger()
    home = Path(target_home) if target_home else Path.home()
    checks: List[Dict[str, str]] = []

    # 1. WinGet
    wg = get_winget_status()
    if wg["installed"]:
        srcs = ", ".join(wg["sources"]) if wg["sources"] else "none detected"
        has_both = "winget" in wg["sources"] and "msstore" in wg["sources"]
        checks.append(
            {
                "component": "WinGet CLI",
                "status": "PASS" if has_both else "WARN",
                "detail": f"{wg['version']} | Sources: {srcs}",
            }
        )
    else:
        checks.append({"component": "WinGet CLI", "status": "FAIL", "detail": "winget.exe not installed"})

    # 2. Microsoft Store + Core
    st = get_store_status()
    checks.append(
        {
            "component": "Microsoft Store",
            "status": "PASS" if st["store_installed"] else "FAIL",
            "detail": f"Installed ({st['store_version']})" if st["store_installed"] else "Microsoft.WindowsStore missing",
        }
    )
    checks.append(
        {
            "component": "Store Purchase App",
            "status": "PASS" if st["purchase_installed"] else "WARN",
            "detail": "Installed" if st["purchase_installed"] else "Missing (needed for Store downloads)",
        }
    )
    checks.append(
        {
            "component": "Xbox Identity Provider",
            "status": "PASS" if st["xbox_id_installed"] else "WARN",
            "detail": "Installed" if st["xbox_id_installed"] else "Missing (needed for MSA sign-in)",
        }
    )

    # 3. Required Services
    svc_snap = get_required_services_snapshot(catalog["required_services"])
    disabled_svcs = [s["name"] for s in svc_snap if s.get("start_type") == "Disabled"]
    missing_svcs = [s["name"] for s in svc_snap if not s.get("exists")]
    if not disabled_svcs and not missing_svcs:
        checks.append({"component": "Windows Services", "status": "PASS", "detail": f"All {len(svc_snap)} required services enabled"})
    else:
        bad = [f"{n}(Disabled)" for n in disabled_svcs] + [f"{n}(Missing)" for n in missing_svcs]
        checks.append({"component": "Windows Services", "status": "WARN", "detail": ", ".join(bad)})

    # 4. Store Policies
    pol_snap = get_store_blocking_policies_snapshot(catalog["store_blocking_policies"])
    active_blocks = [p for p in pol_snap if p["is_blocking"]]
    checks.append(
        {
            "component": "Store Policies",
            "status": "PASS" if not active_blocks else "WARN",
            "detail": "No blocking policies active" if not active_blocks else f"{len(active_blocks)} blocking policy key(s) active",
        }
    )

    # 5. Standard Win 11 Apps & Codecs Coverage
    app_opts = [opt for opt in catalog["options"] if opt["group"] in ("apps", "codecs") and opt.get("check_type") == "appx"]
    present = sum(1 for opt in app_opts if is_package_installed("appx", opt.get("package_pattern", "")))
    cov_status = "PASS" if present == len(app_opts) else ("WARN" if present > 0 else "FAIL")
    checks.append(
        {
            "component": "Win 11 Apps & Codecs",
            "status": cov_status,
            "detail": f"{present} / {len(app_opts)} everyday Store apps & codecs detected",
        }
    )

    # 6. Better-Skill Global Skills check
    bs_skills_dir = home / ".gemini" / "config" / "skills"
    bs_count = len([p for p in bs_skills_dir.iterdir() if p.is_dir()]) if bs_skills_dir.exists() else 0
    checks.append(
        {
            "component": "Better-Skill Assets",
            "status": "PASS" if bs_count > 0 else "WARN",
            "detail": f"{bs_count} skills synced in ~/.gemini/config/skills" if bs_count > 0 else "Not installed yet (optional)",
        }
    )

    # Render crisp terminal table
    logger.section("VERIFICATION SUMMARY (HyperDow11)")
    logger.log("STEP", f"{'COMPONENT':<24} {'STATUS':<8} DETAILS")
    logger.log("STEP", f"{'-' * 24} {'-' * 8} {'-' * 40}")

    pass_cnt = warn_cnt = fail_cnt = 0
    for c in checks:
        st_code = c["status"]
        if st_code == "PASS":
            lvl = "OK"
            pass_cnt += 1
        elif st_code == "WARN":
            lvl = "WARN"
            warn_cnt += 1
        else:
            lvl = "ERROR"
            fail_cnt += 1
        logger.log(lvl, f"{c['component']:<24} [{st_code:<4}]   {c['detail']}")

    overall = "PASS" if (fail_cnt == 0 and warn_cnt == 0) else ("PASS_WITH_WARNINGS" if fail_cnt == 0 else "INCOMPLETE")
    logger.log("STEP", "-" * 74)
    logger.log("STEP", f"Result: {overall} (PASS={pass_cnt}, WARN={warn_cnt}, FAIL={fail_cnt})")

    return {
        "overall": overall,
        "pass_count": pass_cnt,
        "warn_count": warn_cnt,
        "fail_count": fail_cnt,
        "checks": checks,
    }
