"""Unit tests for HyperDow11 LTSC 2024 Python modules: Preflight, WinGet, Store (FE3), WindowsApps (AC-04..AC-07)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from hyperdow11.selector import load_catalog


class TestPreflightSelectionAware(unittest.TestCase):
    """AC-04: Smart preflight validation tailored to the user's selected options."""

    def test_preflight_blocks_ltsc_install_without_admin_or_old_build_but_allows_user_better_skill(self) -> None:
        from hyperdow11.modules.preflight import check_preflight

        catalog = load_catalog()
        ltsc_selected = [opt for opt in catalog["options"] if opt["id"] in ("ltsc.winget", "ltsc.store")]
        bs_selected = [opt for opt in catalog["options"] if opt["id"] in ("bs.skills", "bs.font")]

        win11_admin = {
            "os_caption": "Microsoft Windows 11 Enterprise LTSC",
            "build_number": 26100,
            "display_version": "24H2",
            "architecture": "x64",
            "is_ltsc": True,
            "is_admin": True,
            "free_disk_gb": 40.0,
        }
        res_ok = check_preflight(win11_admin, selected_options=ltsc_selected, mode="install")
        self.assertTrue(res_ok["can_proceed"])
        self.assertEqual(res_ok["errors"], [])

        # Missing Admin must block LTSC core install
        win11_non_admin = dict(win11_admin, is_admin=False)
        res_no_admin = check_preflight(win11_non_admin, selected_options=ltsc_selected, mode="install")
        self.assertFalse(res_no_admin["can_proceed"])
        self.assertTrue(any("Administrator" in err for err in res_no_admin["errors"]))

        # Old build must block LTSC core unless force=True
        win10_admin = dict(win11_admin, os_caption="Microsoft Windows 10 Pro", build_number=19045, is_ltsc=False)
        res_old = check_preflight(win10_admin, selected_options=ltsc_selected, mode="install", force=False)
        self.assertFalse(res_old["can_proceed"])

        res_forced = check_preflight(win10_admin, selected_options=ltsc_selected, mode="install", force=True)
        self.assertTrue(res_forced["can_proceed"])
        self.assertGreater(len(res_forced["warnings"]), 0)

        # User-scoped Better-Skill options ONLY should be allowed even on Win 10 non-admin!
        win10_user = dict(win10_admin, is_admin=False)
        res_bs = check_preflight(win10_user, selected_options=bs_selected, mode="install")
        self.assertTrue(res_bs["can_proceed"])

        # DryRun and VerifyOnly are always allowed
        res_dry = check_preflight(win10_user, selected_options=ltsc_selected, mode="dry_run")
        self.assertTrue(res_dry["can_proceed"])


class TestWinGetModule(unittest.TestCase):
    """AC-05: WinGet release asset selection, arch dependency filtering, idempotency & dry-run."""

    def test_select_winget_assets_valid_and_blocks_untrusted(self) -> None:
        from hyperdow11.modules.winget import select_winget_assets

        mock_release = {
            "tag_name": "v1.9.25200",
            "assets": [
                {
                    "name": "Microsoft.DesktopAppInstaller_8wekyb3d8bbwe.msixbundle",
                    "browser_download_url": "https://github.com/microsoft/winget-cli/releases/download/v1.9.25200/Microsoft.DesktopAppInstaller_8wekyb3d8bbwe.msixbundle",
                },
                {
                    "name": "DesktopAppInstaller_Dependencies.zip",
                    "browser_download_url": "https://github.com/microsoft/winget-cli/releases/download/v1.9.25200/DesktopAppInstaller_Dependencies.zip",
                },
                {
                    "name": "e53e159d_License1.xml",
                    "browser_download_url": "https://github.com/microsoft/winget-cli/releases/download/v1.9.25200/e53e159d_License1.xml",
                },
            ],
        }
        selected = select_winget_assets(mock_release)
        self.assertEqual(selected["tag_name"], "v1.9.25200")
        self.assertEqual(selected["bundle"]["name"], "Microsoft.DesktopAppInstaller_8wekyb3d8bbwe.msixbundle")
        self.assertEqual(selected["dependencies_zip"]["name"], "DesktopAppInstaller_Dependencies.zip")
        self.assertEqual(selected["license_xml"]["name"], "e53e159d_License1.xml")

        evil_release = {
            "tag_name": "v1.9.25200",
            "assets": [
                {
                    "name": "Microsoft.DesktopAppInstaller_8wekyb3d8bbwe.msixbundle",
                    "browser_download_url": "https://evil.example.com/fake.msixbundle",
                }
            ],
        }
        with self.assertRaisesRegex(ValueError, "untrusted"):
            select_winget_assets(evil_release)

    def test_select_arch_dependencies_orders_frameworks(self) -> None:
        from hyperdow11.modules.winget import select_arch_dependencies

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for arch in ("x64", "arm64", "x86"):
                (root / arch).mkdir()
            (root / "x64" / "Microsoft.WindowsAppRuntime.1.5.appx").write_bytes(b"a")
            (root / "x64" / "Microsoft.UI.Xaml.2.8.appx").write_bytes(b"b")
            (root / "x64" / "Microsoft.VCLibs.140.00.UWPDesktop.appx").write_bytes(b"c")
            (root / "arm64" / "Microsoft.VCLibs.140.00.UWPDesktop.appx").write_bytes(b"d")

            x64_deps = select_arch_dependencies(root, "x64")
            self.assertEqual(len(x64_deps), 3)
            self.assertIn("VCLibs", x64_deps[0].name)
            self.assertIn("UI.Xaml", x64_deps[1].name)
            self.assertIn("WindowsAppRuntime", x64_deps[2].name)

            arm_deps = select_arch_dependencies(root, "arm64")
            self.assertEqual(len(arm_deps), 1)
            self.assertEqual(arm_deps[0].parent.name, "arm64")

    def test_install_winget_idempotent_skip_and_dry_run(self) -> None:
        from hyperdow11.modules.winget import install_winget

        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch(
                "hyperdow11.modules.winget.get_winget_status",
                return_value={
                    "installed": True,
                    "executable": r"C:\Fake\winget.exe",
                    "version": "v1.9.25200",
                    "sources": ["winget", "msstore"],
                },
            ), mock.patch("hyperdow11.modules.winget.initialize_winget_sources", return_value=True):
                res = install_winget(architecture="x64", work_dir=Path(tmp), dry_run=False)
                self.assertTrue(res["success"])
                self.assertEqual(res["action"], "SKIPPED")

            with mock.patch(
                "hyperdow11.modules.winget.get_winget_status",
                return_value={"installed": False, "executable": None, "version": None, "sources": []},
            ):
                dry_res = install_winget(architecture="x64", work_dir=Path(tmp), dry_run=True)
                self.assertTrue(dry_res["success"])
                self.assertEqual(dry_res["action"], "DRYRUN")


class TestStoreTwoTierAndFe3(unittest.TestCase):
    """AC-06: DisplayCatalog WuCategoryId, FE3 SOAP XML parser, package selection, 2-tier failover."""

    def test_extract_wu_category_id_and_fe3_xml_parsing(self) -> None:
        from hyperdow11.modules.store import (
            build_fe3_extended_info_soap,
            build_fe3_get_cookie_soap,
            build_fe3_sync_updates_soap,
            extract_wu_category_id_from_payload,
            parse_fe3_sync_xml,
            select_fe3_packages,
        )

        dc_payload = {
            "Products": [
                {
                    "DisplaySkuAvailabilities": [
                        {
                            "Sku": {
                                "Properties": {
                                    "FulfillmentData": '{"WuCategoryId":"64293252-5926-453c-9494-2d4021f1c78d"}'
                                }
                            }
                        }
                    ]
                }
            ]
        }
        self.assertEqual(extract_wu_category_id_from_payload(dc_payload), "64293252-5926-453c-9494-2d4021f1c78d")

        self.assertIn("GetCookie", build_fe3_get_cookie_soap())
        self.assertIn("64293252-5926-453c-9494-2d4021f1c78d", build_fe3_sync_updates_soap("COOKIE==", "64293252-5926-453c-9494-2d4021f1c78d"))
        self.assertIn("GetExtendedUpdateInfo2", build_fe3_extended_info_soap("COOKIE==", "11111111-2222-3333-4444-555555555555", "1"))

        sync_xml = (
            '<SyncUpdatesResult><NewUpdates><UpdateInfo><ID>7</ID>'
            '<Xml>&lt;UpdateIdentity UpdateID="aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee" RevisionNumber="2" /&gt;</Xml>'
            '</UpdateInfo></NewUpdates><ExtendedUpdateInfo><Updates><Update><ID>7</ID>'
            '<Xml>&lt;Files&gt;&lt;File FileName="store.msixbundle" Digest="d1=" '
            'InstallerSpecificIdentifier="Microsoft.WindowsStore_22409.1401.5.0_neutral_~_8wekyb3d8bbwe" /&gt;&lt;/Files&gt;</Xml>'
            '</Update></Updates></ExtendedUpdateInfo></SyncUpdatesResult>'
        )
        entries = parse_fe3_sync_xml(sync_xml)
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["file_name"], "Microsoft.WindowsStore_22409.1401.5.0_neutral_~_8wekyb3d8bbwe.msixbundle")

        mixed = [
            {"file_name": "Microsoft.WindowsStore_22401.1401.1.0_neutral_~_8wekyb3d8bbwe.msixbundle", "update_id": "u1", "revision_number": "1"},
            {"file_name": "Microsoft.WindowsStore_22409.1401.5.0_neutral_~_8wekyb3d8bbwe.msixbundle", "update_id": "u2", "revision_number": "1"},
            {"file_name": "Microsoft.WindowsStore_22409.1401.5.0_neutral_~_8wekyb3d8bbwe.BlockMap", "update_id": "u3", "revision_number": "1"},
            {"file_name": "Microsoft.WindowsStore_22409.1401.5.0_neutral_~_8wekyb3d8bbwe.emsixbundle", "update_id": "u4", "revision_number": "1"},
            {"file_name": "Microsoft.VCLibs.140.00_14.0.33519.0_x64__8wekyb3d8bbwe.appx", "update_id": "u5", "revision_number": "1"},
            {"file_name": "Microsoft.VCLibs.140.00_14.0.33519.0_arm64__8wekyb3d8bbwe.appx", "update_id": "u6", "revision_number": "1"},
            {"file_name": "Microsoft.UI.Xaml.2.8_8.2310.30001.0_x64__8wekyb3d8bbwe.appx", "update_id": "u7", "revision_number": "1"},
        ]
        chosen = select_fe3_packages(mixed, architecture="x64")
        self.assertEqual(len(chosen), 3)
        self.assertIn("VCLibs", chosen[0]["file_name"])
        self.assertIn("UI.Xaml", chosen[1]["file_name"])
        self.assertIn("22409.1401.5.0", chosen[2]["file_name"])

    def test_store_failover_from_wsreset_to_fe3(self) -> None:
        from hyperdow11.modules.store import install_microsoft_store

        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch(
                "hyperdow11.modules.store.get_store_status",
                return_value={"store_installed": False, "store_version": None, "purchase_installed": False, "xbox_id_installed": False},
            ), mock.patch(
                "hyperdow11.modules.store.invoke_wsreset_install",
                return_value={"success": False, "method": "wsreset", "error": "timeout"},
            ) as m_ws, mock.patch(
                "hyperdow11.modules.store.install_store_product_via_fe3",
                return_value={"success": True, "method": "FE3", "installed_count": 3},
            ) as m_fe3:
                res = install_microsoft_store(architecture="x64", work_dir=Path(tmp), dry_run=False)
                self.assertTrue(res["success"])
                self.assertEqual(res["method"], "FE3")
                m_ws.assert_called_once()
                m_fe3.assert_called_once()


class TestGranularWindowsApps(unittest.TestCase):
    """AC-07: Installs only specifically selected Windows apps/codecs/features idempotently."""

    def test_install_only_selected_subset_and_skip_installed(self) -> None:
        from hyperdow11.modules.windows_apps import install_selected_windows_options

        catalog = load_catalog()
        subset = [opt for opt in catalog["options"] if opt["id"] in ("app.photos", "codec.heif", "sys.tweaks")]

        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch(
                "hyperdow11.modules.windows_apps.is_package_installed",
                side_effect=lambda check_type, pattern, winget_exe=None: pattern == "Microsoft.Windows.Photos",
            ), mock.patch(
                "hyperdow11.modules.windows_apps.run_winget_install",
                return_value=(0, "Installed"),
            ) as m_wg, mock.patch(
                "hyperdow11.modules.windows_apps.apply_standard_system_tweaks",
                return_value=[{"label": "tweak", "action": "APPLIED"}],
            ) as m_tw:
                results = install_selected_windows_options(
                    selected_options=subset,
                    architecture="x64",
                    winget_exe=r"C:\Fake\winget.exe",
                    work_dir=Path(tmp),
                    dry_run=False,
                )
                actions = {r["id"]: r["action"] for r in results}
                self.assertEqual(actions["app.photos"], "SKIPPED")
                self.assertEqual(actions["codec.heif"], "INSTALLED")
                self.assertEqual(actions["sys.tweaks"], "APPLIED")
                m_wg.assert_called_once()
                m_tw.assert_called_once()


if __name__ == "__main__":
    unittest.main()
