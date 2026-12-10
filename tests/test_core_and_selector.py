"""Unit tests for HyperDow11 Catalog, Core security, Backup/Rollback, and Granular Option Selector (AC-01, AC-02, AC-03)."""

from __future__ import annotations

import ast
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
CATALOG_PATH = REPO_ROOT / "hyperdow11" / "catalog.json"


class TestSyntaxAndCatalog(unittest.TestCase):
    """AC-01: Python AST syntax & catalog.json schema validation."""

    def test_all_python_files_parse_cleanly(self) -> None:
        py_files = list(REPO_ROOT.glob("*.py"))
        pkg_dir = REPO_ROOT / "hyperdow11"
        if pkg_dir.exists():
            py_files.extend(pkg_dir.rglob("*.py"))
        py_files.extend((REPO_ROOT / "tests").glob("test_*.py"))

        self.assertGreater(len(py_files), 0)
        for path in py_files:
            source = path.read_text(encoding="utf-8")
            ast.parse(source, filename=str(path))

    def test_catalog_schema_and_unique_option_ids(self) -> None:
        self.assertTrue(CATALOG_PATH.exists(), f"Missing {CATALOG_PATH}")
        catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))

        for key in ("version", "min_build_number", "required_services", "store_blocking_policies", "groups", "options", "presets"):
            self.assertIn(key, catalog)

        option_ids = [opt["id"] for opt in catalog["options"]]
        self.assertEqual(len(option_ids), len(set(option_ids)), "Duplicate option IDs found in catalog.json")

        group_ids = {grp["id"] for grp in catalog["groups"]}
        for required_group in ("ltsc_core", "apps", "codecs", "xbox", "runtimes", "system", "better_skill", "debloat"):
            self.assertIn(required_group, group_ids)

        for opt in catalog["options"]:
            self.assertIn(opt["group"], group_ids)
            self.assertIn("label", opt)
            self.assertIn("requires_admin", opt)
            self.assertIn("requires_ltsc_build", opt)

        for preset_name in ("minimal", "standard", "full", "better_skill"):
            self.assertIn(preset_name, catalog["presets"])
            for oid in catalog["presets"][preset_name]["options"]:
                self.assertIn(oid, option_ids, f"Preset '{preset_name}' references unknown option '{oid}'")


class TestCoreSecurityAndBackup(unittest.TestCase):
    """AC-02: HTTPS Domain Whitelist, Anti Zip-Slip, Authenticode Verify, and Backup/Rollback."""

    def test_domain_whitelist_allows_official_and_blocks_untrusted(self) -> None:
        from hyperdow11.core import is_allowed_download_url

        # Allowed official HTTPS endpoints
        self.assertTrue(is_allowed_download_url("https://api.github.com/repos/microsoft/winget-cli/releases/latest"))
        self.assertTrue(is_allowed_download_url("https://github.com/microsoft/terminal/releases/download/v1.25.3131.0/Microsoft.WindowsTerminal.msixbundle"))
        self.assertTrue(is_allowed_download_url("https://github.com/ryanoasis/nerd-fonts/releases/latest/download/FiraCode.zip"))
        self.assertTrue(is_allowed_download_url("https://objects.githubusercontent.com/github-production-release-asset/test.zip"))
        self.assertTrue(is_allowed_download_url("https://displaycatalog.mp.microsoft.com/v7.0/products?bigIds=9WZDNCRFJBMP"))
        self.assertTrue(is_allowed_download_url("https://fe3.delivery.mp.microsoft.com/ClientWebService/client.asmx"))
        self.assertTrue(is_allowed_download_url("https://tlu.dl.delivery.mp.microsoft.com/filestreamingservice/files/abc"))

        # Blocked HTTP, file://, untrusted domains & domain-spoofing
        self.assertFalse(is_allowed_download_url("http://github.com/microsoft/winget-cli/releases/latest"))
        self.assertFalse(is_allowed_download_url("http://fe3.delivery.mp.microsoft.com/ClientWebService/client.asmx"))
        self.assertFalse(is_allowed_download_url("file:///C:/Windows/System32/cmd.exe"))
        self.assertFalse(is_allowed_download_url("https://evil.example.com/payload.msixbundle"))
        self.assertFalse(is_allowed_download_url("https://microsoft.com.evil.com/store.appx"))
        self.assertFalse(is_allowed_download_url("https://github.com.attacker.net/winget.zip"))
        self.assertFalse(is_allowed_download_url("https://raw.githubusercontent.com/random/repo/main/x.ps1"))
        self.assertFalse(is_allowed_download_url("not-a-url"))

    def test_extract_zip_safe_extracts_valid_and_blocks_zip_slip(self) -> None:
        from hyperdow11.core import extract_zip_safe

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            good_zip = tmp_path / "good.zip"
            good_out = tmp_path / "out_good"
            with zipfile.ZipFile(good_zip, "w") as zf:
                zf.writestr("x64/test.txt", "safe-content")

            extract_zip_safe(good_zip, good_out)
            self.assertEqual((good_out / "x64" / "test.txt").read_text(encoding="utf-8"), "safe-content")

            evil_zip = tmp_path / "evil.zip"
            evil_out = tmp_path / "out_evil"
            with zipfile.ZipFile(evil_zip, "w") as zf:
                zf.writestr("../../escaped.txt", "pwned")

            with self.assertRaisesRegex(ValueError, "Zip-Slip"):
                extract_zip_safe(evil_zip, evil_out)
            self.assertFalse((tmp_path / "escaped.txt").exists())

    def test_verify_microsoft_signature(self) -> None:
        from hyperdow11.core import verify_microsoft_signature

        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp) / "pkg.msixbundle"
            sample.write_bytes(b"dummy")

            with mock.patch(
                "hyperdow11.core.get_authenticode_info",
                return_value={"Status": "Valid", "Subject": "CN=Microsoft Corporation, O=Microsoft Corporation, C=US"},
            ):
                self.assertTrue(verify_microsoft_signature(sample))

            with mock.patch(
                "hyperdow11.core.get_authenticode_info",
                return_value={"Status": "NotSigned", "Subject": ""},
            ):
                self.assertFalse(verify_microsoft_signature(sample))

            with mock.patch(
                "hyperdow11.core.get_authenticode_info",
                return_value={"Status": "Valid", "Subject": "CN=Random Untrusted Corp, C=US"},
            ):
                self.assertFalse(verify_microsoft_signature(sample))

    def test_backup_and_restore_system_state_roundtrip(self) -> None:
        from hyperdow11.core import backup_system_state, get_latest_backup_path, restore_system_state

        with tempfile.TemporaryDirectory() as tmp:
            backup_root = Path(tmp) / "backups"
            services = [{"name": "wuauserv", "start_type": "Disabled", "status": "Stopped"}]
            policies = [
                {
                    "hive": "HKLM",
                    "subkey": r"SOFTWARE\Policies\Microsoft\WindowsStore",
                    "name": "RemoveWindowsStore",
                    "existed": True,
                    "value": 1,
                }
            ]

            backup_file = backup_system_state(backup_root, services, policies)
            self.assertTrue(backup_file.exists())
            self.assertEqual(get_latest_backup_path(backup_root), backup_file)

            dry_res = restore_system_state(backup_file, dry_run=True)
            self.assertTrue(dry_res["dry_run"])
            self.assertEqual(len(dry_res["restored_services"]), 1)
            self.assertEqual(len(dry_res["restored_policies"]), 1)


class TestGranularSelector(unittest.TestCase):
    """AC-03: Granular option selection (individual IDs, index ranges, groups, presets, skip)."""

    def test_parse_index_tokens_and_toggle_individual_options(self) -> None:
        from hyperdow11.selector import OptionSelector, load_catalog, parse_index_tokens

        self.assertEqual(parse_index_tokens("1,3,5-7", max_index=10), [1, 3, 5, 6, 7])
        with self.assertRaises(ValueError):
            parse_index_tokens("0,99", max_index=10)

        catalog = load_catalog(CATALOG_PATH)
        selector = OptionSelector(catalog)
        selector.clear()
        self.assertEqual(selector.selected_ids(), [])

        # Toggle individual options by 1-based index
        selector.toggle_by_indices("1,2")
        first_two = [selector.selectable_options[0]["id"], selector.selectable_options[1]["id"]]
        self.assertEqual(selector.selected_ids(), first_two)

        # Toggle index 1 off again
        selector.toggle_by_indices("1")
        self.assertEqual(selector.selected_ids(), [first_two[1]])

    def test_preset_group_select_and_skip_resolution(self) -> None:
        from hyperdow11.selector import load_catalog, resolve_cli_selection

        catalog = load_catalog(CATALOG_PATH)

        # Pick only two specific independent Better-Skill options
        picked = resolve_cli_selection(catalog, select_expr="bs.skills,bs.font")
        self.assertEqual(picked, ["bs.skills", "bs.font"])

        # Pick an entire group plus one individual option, skipping another
        picked_group = resolve_cli_selection(
            catalog,
            select_expr="group:better_skill,ltsc.winget",
            skip_expr="bs.git,bs.pwsh7",
        )
        self.assertIn("ltsc.winget", picked_group)
        self.assertIn("bs.skills", picked_group)
        self.assertIn("bs.font", picked_group)
        self.assertNotIn("bs.git", picked_group)
        self.assertNotIn("bs.pwsh7", picked_group)

        # Preset standard minus specific apps
        std_minus = resolve_cli_selection(catalog, profile="standard", skip_expr="app.camera,app.clock")
        self.assertIn("ltsc.winget", std_minus)
        self.assertIn("app.photos", std_minus)
        self.assertNotIn("app.camera", std_minus)
        self.assertNotIn("app.clock", std_minus)

        # Invalid option ID must raise ValueError clearly
        with self.assertRaisesRegex(ValueError, "Unknown option or group"):
            resolve_cli_selection(catalog, select_expr="does.not.exist")


if __name__ == "__main__":
    unittest.main()
