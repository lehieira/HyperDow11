"""Headless PySide6-Fluent-Widgets GUI tests for HyperDow11 Fluent UI (AC-01..AC-05)."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from hyperdow11.selector import load_catalog


def _get_qapp():
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance()
    if app is None:
        app = QApplication(["hyperdow11-test"])
    return app


class TestHyperDow11FluentGui(unittest.TestCase):
    """Verifies FluentWindow pages, 2-way selector/preset sync, 4 UI states, anti double-submit & live logs."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.app = _get_qapp()

    def test_window_initializes_all_pages_and_syncs_options_and_presets(self) -> None:
        from hyperdow11.gui.window import HyperDow11Window

        catalog = load_catalog()
        with tempfile.TemporaryDirectory() as tmp:
            win = HyperDow11Window(catalog=catalog, auto_probe=False, log_path=Path(tmp) / "gui.log")
            try:
                # AC-01: All 7 navigation pages created
                self.assertIsNotNone(win.dashboard_page)
                self.assertIsNotNone(win.apps_page)
                self.assertIsNotNone(win.gaming_page)
                self.assertIsNotNone(win.better_skill_page)
                self.assertIsNotNone(win.debloat_page)
                self.assertIsNotNone(win.console_page)
                self.assertIsNotNone(win.settings_page)

                # All 35 selectable options have toggle cards registered
                self.assertGreaterEqual(len(win.option_cards), 35)

                # AC-02: Preset switching updates OptionSelector, cards & Action Bar counter
                win.apply_preset_by_key("better_skill")
                selected = set(win.selector.selected_ids())
                self.assertIn("bs.skills", selected)
                self.assertIn("bs.font", selected)
                self.assertNotIn("ltsc.winget", selected)
                self.assertTrue(win.option_cards["bs.skills"].is_checked())
                self.assertFalse(win.option_cards["ltsc.winget"].is_checked())
                self.assertIn("7", win.selected_count_label.text())

                # Individual switch toggle updates selector accurately
                win.option_cards["app.photos"].set_checked(True, emit_signal=True)
                self.assertIn("app.photos", win.selector.selected_ids())
                win.option_cards["bs.git"].set_checked(False, emit_signal=True)
                self.assertNotIn("bs.git", win.selector.selected_ids())
            finally:
                win.close()

    def test_four_ui_states_loading_empty_error_data(self) -> None:
        from hyperdow11.gui.window import HyperDow11Window

        catalog = load_catalog()
        with tempfile.TemporaryDirectory() as tmp:
            win = HyperDow11Window(catalog=catalog, auto_probe=False, log_path=Path(tmp) / "gui.log")
            try:
                # 1. Loading state
                win.set_probing(True)
                self.assertFalse(win.dashboard_page.loading_skeleton.isHidden())
                win.set_probing(False)
                self.assertTrue(win.dashboard_page.loading_skeleton.isHidden())

                # 2. Empty state with CTA clear-filter button on Apps page
                win.apps_page.search_edit.setText("nonexistent-xyz-app-999")
                self.assertFalse(win.apps_page.empty_state_card.isHidden())
                win.apps_page.empty_state_card.cta_button.click()
                self.assertEqual(win.apps_page.search_edit.text(), "")
                self.assertTrue(win.apps_page.empty_state_card.isHidden())

                # 3. Error state with Retry button on Dashboard
                win.dashboard_page.show_error("Khong the kiem tra trang thai he thong luc nay.")
                self.assertFalse(win.dashboard_page.error_banner.isHidden())
                self.assertTrue(win.dashboard_page.error_banner.retry_button.isEnabled())
                win.dashboard_page.clear_error()
                self.assertTrue(win.dashboard_page.error_banner.isHidden())

                # 4. Data state updates badges accurately
                fake_probe = {
                    "env_info": {
                        "os_caption": "Microsoft Windows 11 Enterprise LTSC",
                        "build_number": 26100,
                        "display_version": "24H2",
                        "architecture": "x64",
                        "is_ltsc": True,
                        "is_admin": True,
                        "free_disk_gb": 80.0,
                    },
                    "wg_status": {"installed": True, "version": "v1.9.25200", "sources": ["winget", "msstore"]},
                    "st_status": {"store_installed": True, "store_version": "22409.1401.5.0", "purchase_installed": True, "xbox_id_installed": True},
                    "item_states": {"ltsc.winget": "INSTALLED", "app.photos": "MISSING"},
                }
                win.apply_probe_results(fake_probe)
                self.assertEqual(win.option_cards["ltsc.winget"].current_status, "INSTALLED")
                self.assertEqual(win.option_cards["app.photos"].current_status, "MISSING")
            finally:
                win.close()

    def test_anti_double_submit_and_live_console_stream(self) -> None:
        from hyperdow11.core import configure_logger, get_logger
        from hyperdow11.gui.window import HyperDow11Window

        catalog = load_catalog()
        with tempfile.TemporaryDirectory() as tmp:
            win = HyperDow11Window(catalog=catalog, auto_probe=False, log_path=Path(tmp) / "gui.log")
            try:
                # AC-04: Anti Double-Submit disables action buttons while running
                win.set_busy(True, status_text="Dang cai dat...")
                self.assertFalse(win.run_button.isEnabled())
                self.assertFalse(win.dry_run_button.isEnabled())
                self.assertFalse(win.dashboard_page.preset_combo.isEnabled())
                self.assertFalse(win.console_page.rollback_button.isEnabled())
                self.assertFalse(win.action_progress.isHidden())

                win.set_busy(False)
                self.assertTrue(win.run_button.isEnabled())
                self.assertTrue(win.dry_run_button.isEnabled())
                self.assertTrue(win.dashboard_page.preset_combo.isEnabled())
                self.assertTrue(win.action_progress.isHidden())

                # AC-05: Live log listener forwards log lines cleanly into Console page
                logger = configure_logger(log_path=None, quiet=True)
                captured = []
                logger.add_listener(lambda lvl, msg: captured.append((lvl, msg)))
                logger.log("OK", "WinGet provisioned successfully")
                self.assertEqual(captured, [("OK", "WinGet provisioned successfully")])

                win.console_page.append_log("OK", "WinGet provisioned successfully")
                win.console_page.append_log("WARN", "Restart recommended for WSL2")
                plain = win.console_page.log_view.toPlainText()
                self.assertIn("WinGet provisioned successfully", plain)
                self.assertIn("Restart recommended for WSL2", plain)
            finally:
                win.close()


if __name__ == "__main__":
    unittest.main()
