"""Unit & Integration tests for Modular Better-Skill options, Debloat scaffold, and HyperDow11 CLI (AC-08, AC-09, AC-10)."""

from __future__ import annotations

import json
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def _build_synthetic_ttf(full_font_name: str) -> bytes:
    """Builds a minimal valid SFNT TrueType binary containing a Windows UTF-16BE Name ID 4 record."""
    encoded = full_font_name.encode("utf-16-be")
    # name table header: format(0), count(1), stringOffset(6 + 12 = 18)
    name_header = struct.pack(">HHH", 0, 1, 18)
    # name record: platformId=3, encodingId=1, languageId=0x0409, nameId=4, length, offset=0
    name_record = struct.pack(">HHHHHH", 3, 1, 0x0409, 4, len(encoded), 0)
    name_table = name_header + name_record + encoded

    # SFNT offset table (12 bytes) + 1 table directory record (16 bytes) => name table at offset 28
    sfnt_header = struct.pack(">IHHHH", 0x00010000, 1, 16, 0, 0)
    table_dir = b"name" + struct.pack(">III", 0, 28, len(name_table))
    return sfnt_header + table_dir + name_table


class TestModularBetterSkillOptions(unittest.TestCase):
    """AC-08: Every Better-Skill feature works independently when individually selected."""

    def test_bs_skills_syncs_antigravity_and_optional_workspace_only(self) -> None:
        from hyperdow11.modules.better_skill import install_antigravity_skills

        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp) / "home"
            fake_ws = Path(tmp) / "workspace"
            fake_home.mkdir()
            fake_ws.mkdir()

            res = install_antigravity_skills(
                source_root=REPO_ROOT,
                target_home=fake_home,
                workspace=fake_ws,
                dry_run=False,
                run_validator=False,
            )
            self.assertTrue(res["success"])
            self.assertGreaterEqual(res["skills_count"], 20)
            self.assertGreaterEqual(res["plugins_count"], 5)
            self.assertGreaterEqual(res["rules_count"], 10)

            # Verify both ~/.gemini/config/skills/<x>/SKILL.md and ~/.gemini/skills/<x>/skill.md mirror
            self.assertTrue((fake_home / ".gemini" / "AGENTS.md").exists())
            self.assertTrue((fake_home / ".gemini" / "config" / "skills" / "grill-me" / "SKILL.md").exists())
            self.assertTrue((fake_home / ".gemini" / "skills" / "grill-me" / "skill.md").exists())
            self.assertTrue((fake_home / ".gemini" / "config" / "rules" / "ponytail.md").exists())
            self.assertTrue((fake_home / ".gemini" / "rules" / "ponytail.md").exists())
            self.assertTrue((fake_home / ".gemini" / "config" / "plugins" / "fullstack-web-pro").exists())

            # Verify workspace .agents/ injection
            self.assertTrue((fake_ws / ".agents" / "AGENTS.md").exists())
            self.assertTrue((fake_ws / ".agents" / "skills" / "grill-me" / "SKILL.md").exists())

            # Must NOT touch terminal/profile configs when only bs.skills runs
            self.assertFalse((fake_home / ".config" / "oh-my-posh").exists())

    def test_packaged_curated_skills_and_blocked_skills_excluded(self) -> None:
        ag_root = REPO_ROOT / "antigravity"
        global_skills = {p.name for p in (ag_root / "skills").iterdir() if p.is_dir()}
        self.assertIn("windows-disk-cleanup", global_skills)
        self.assertGreaterEqual(len(global_skills), 27)

        plugins_root = ag_root / "plugins"
        sec_plugin = plugins_root / "security-audit-ops"
        art_plugin = plugins_root / "artifact-static-audit"
        self.assertTrue((sec_plugin / "plugin.json").exists())
        self.assertTrue((art_plugin / "plugin.json").exists())

        sec_skills = {p.name for p in (sec_plugin / "skills").iterdir() if p.is_dir()}
        art_skills = {p.name for p in (art_plugin / "skills").iterdir() if p.is_dir()}
        self.assertEqual(len(sec_skills), 12)
        self.assertEqual(len(art_skills), 13)

        all_packaged = global_skills | sec_skills | art_skills
        forbidden = {
            "dotnet-keygen", "dotnet-patcher", "binary-patcher", "binary-protection-bypass",
            "anti-debugging-techniques", "writerpro-pentest", "frida-hooker", "nuitka-decryptor",
        }
        self.assertEqual(all_packaged & forbidden, set())

    def test_bs_omp_merges_profile_idempotently_with_backup(self) -> None:
        from hyperdow11.modules.better_skill import merge_powershell_profile

        with tempfile.TemporaryDirectory() as tmp:
            profile_file = Path(tmp) / "Microsoft.PowerShell_profile.ps1"
            profile_file.write_text("# My custom alias\nSet-Alias ll Get-ChildItem\n", encoding="utf-8")
            template = REPO_ROOT / "terminal" / "powershell" / "Microsoft.PowerShell_profile.ps1"

            merge_powershell_profile(profile_file, template, dry_run=False)
            content1 = profile_file.read_text(encoding="utf-8")
            self.assertIn("Set-Alias ll Get-ChildItem", content1)
            self.assertIn("# >>> Better-Skill Oh My Posh >>>", content1)
            self.assertEqual(len(list(Path(tmp).glob("*.bak.*"))), 1)

            # Second run must be 100% idempotent (no duplicate block, no extra backup)
            merge_powershell_profile(profile_file, template, dry_run=False)
            content2 = profile_file.read_text(encoding="utf-8")
            self.assertEqual(content1, content2)
            self.assertEqual(content2.count("# >>> Better-Skill Oh My Posh >>>"), 1)
            self.assertEqual(len(list(Path(tmp).glob("*.bak.*"))), 1)

    def test_bs_wt_merges_terminal_settings_preserving_existing_profiles(self) -> None:
        from hyperdow11.modules.better_skill import merge_windows_terminal_settings

        with tempfile.TemporaryDirectory() as tmp:
            wt_file = Path(tmp) / "settings.json"
            existing = {
                "defaultProfile": "{11111111-1111-1111-1111-111111111111}",
                "profiles": {
                    "defaults": {},
                    "list": [
                        {"guid": "{11111111-1111-1111-1111-111111111111}", "name": "MyCustomShell"}
                    ],
                },
                "keybindings": [{"id": "User.Custom", "keys": "ctrl+shift+k"}],
            }
            wt_file.write_text(json.dumps(existing, indent=2), encoding="utf-8")
            template = REPO_ROOT / "terminal" / "windows-terminal" / "settings.template.json"

            merge_windows_terminal_settings(template, target_settings_path=wt_file, dry_run=False)
            merged = json.loads(wt_file.read_text(encoding="utf-8"))
            names = [p.get("name") for p in merged["profiles"]["list"]]
            self.assertIn("MyCustomShell", names)
            self.assertIn("/~", names)
            self.assertEqual(merged["profiles"]["defaults"]["font"]["face"], "FiraCode Nerd Font")
            self.assertTrue(any(kb.get("id") == "User.Custom" for kb in merged["keybindings"]))
            self.assertEqual(len(list(Path(tmp).glob("settings.json.bak.*"))), 1)

    def test_bs_font_parses_truetype_full_name_binary_table(self) -> None:
        from hyperdow11.modules.better_skill import parse_ttf_full_name

        with tempfile.TemporaryDirectory() as tmp:
            ttf_path = Path(tmp) / "FiraCodeNerdFontMono-SemiBold.ttf"
            ttf_path.write_bytes(_build_synthetic_ttf("FiraCode Nerd Font Mono SemiBold"))
            self.assertEqual(parse_ttf_full_name(ttf_path), "FiraCode Nerd Font Mono SemiBold")

    def test_bs_ide_font_merges_jsonc_preserving_existing_keys(self) -> None:
        from hyperdow11.modules.better_skill import merge_ide_user_settings

        with tempfile.TemporaryDirectory() as tmp:
            ide_settings = Path(tmp) / "settings.json"
            ide_settings.write_text('// user comment\n{\n  "editor.tabSize": 4\n}\n', encoding="utf-8")

            ok = merge_ide_user_settings(ide_settings, dry_run=False)
            self.assertTrue(ok)
            parsed = json.loads(ide_settings.read_text(encoding="utf-8"))
            self.assertEqual(parsed["editor.tabSize"], 4)
            self.assertEqual(parsed["terminal.integrated.fontFamily"], "FiraCode Nerd Font")


class TestDebloatScaffold(unittest.TestCase):
    """AC-09: Debloat module provides clean extensible interface without performing unplanned edits."""

    def test_debloat_scaffold_reports_coming_soon_safely(self) -> None:
        from hyperdow11.modules.debloat import get_debloat_status

        info = get_debloat_status()
        self.assertEqual(info["status"], "COMING_SOON")
        self.assertEqual(info["registered_tweaks"], [])


class TestHyperDow11CliEndToEnd(unittest.TestCase):
    """AC-10: End-to-end execution of hyperdow11.py CLI flags."""

    def _run_cli(self, *cli_args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(REPO_ROOT / "hyperdow11.py"), *cli_args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
        )

    def test_list_options_and_verify_and_granular_dry_run(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log1 = str(Path(tmp) / "list.log")
            p_list = self._run_cli("--list-options", "--log-path", log1)
            self.assertEqual(p_list.returncode, 0, p_list.stderr)
            self.assertIn("ltsc.winget", p_list.stdout)
            self.assertIn("ltsc.store", p_list.stdout)
            self.assertIn("bs.skills", p_list.stdout)
            self.assertIn("bs.font", p_list.stdout)
            self.assertIn("debloat.placeholder", p_list.stdout)

            log2 = str(Path(tmp) / "verify.log")
            p_ver = self._run_cli("--verify", "--log-path", log2)
            self.assertEqual(p_ver.returncode, 0, p_ver.stderr)
            self.assertIn("VERIFICATION SUMMARY", p_ver.stdout)

            log3 = str(Path(tmp) / "std-dry.log")
            p_std = self._run_cli("--profile", "standard", "--dry-run", "--log-path", log3)
            self.assertEqual(p_std.returncode, 0, p_std.stderr)
            self.assertIn("DRYRUN", p_std.stdout)

            # Granular selection: ONLY bs.skills and bs.font (must NOT execute WinGet/Store phases!)
            log4 = str(Path(tmp) / "bs-only.log")
            p_bs = self._run_cli("--select", "bs.skills,bs.font", "--dry-run", "--log-path", log4)
            self.assertEqual(p_bs.returncode, 0, p_bs.stderr)
            self.assertIn("bs.skills", p_bs.stdout)
            self.assertIn("bs.font", p_bs.stdout)
            self.assertNotIn("PHASE: WINGET", p_bs.stdout)
            self.assertNotIn("PHASE: MICROSOFT STORE", p_bs.stdout)


if __name__ == "__main__":
    unittest.main()
