"""Unit tests for HyperDow11 v1.1 Modern Tabbed Terminal TUI (AC-01..AC-05)."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from hyperdow11.selector import load_catalog

REPO_ROOT = Path(__file__).resolve().parent.parent


class TestCatalogTuiMetadata(unittest.TestCase):
    """AC-05: Every group and option in catalog.json has crisp TUI labels, badges, and descriptions."""

    def test_all_groups_and_options_have_tui_metadata(self) -> None:
        catalog = load_catalog()
        for grp in catalog["groups"]:
            self.assertTrue(grp.get("tab_title"), f"Group '{grp['id']}' missing tab_title")
        for opt in catalog["options"]:
            self.assertTrue(opt.get("short_label"), f"Option '{opt['id']}' missing short_label")
            self.assertTrue(opt.get("badge"), f"Option '{opt['id']}' missing badge")
            self.assertTrue(opt.get("description"), f"Option '{opt['id']}' missing description")


class TestTuiWidthAndBoxAlignment(unittest.TestCase):
    """AC-01 & AC-02: Exact ANSI-aware width alignment at 80 and 110 cols, plus Unicode/ASCII fallback."""

    def test_ansi_width_and_truncation(self) -> None:
        from hyperdow11.tui import pad_right, strip_ansi, truncate_visible, visible_width

        colored = "\033[96mHyperDow11\033[0m \033[92m[OK]\033[0m"
        self.assertEqual(strip_ansi(colored), "HyperDow11 [OK]")
        self.assertEqual(visible_width(colored), len("HyperDow11 [OK]"))

        padded = pad_right(colored, 20)
        self.assertEqual(visible_width(padded), 20)

        truncated = truncate_visible("Tieng Viet mo ta rat dai de kiem tra cat chuoi", 15)
        self.assertLessEqual(visible_width(truncated), 15)
        self.assertTrue(truncated.endswith("..."))

    def test_render_frame_exact_width_unicode_and_ascii(self) -> None:
        from hyperdow11.tui import TUIState, render_tui_frame, visible_width

        catalog = load_catalog()
        env_info = {
            "os_caption": "Windows 11 Enterprise LTSC",
            "build_number": 26100,
            "display_version": "24H2",
            "architecture": "x64",
            "is_ltsc": True,
            "is_admin": True,
            "free_disk_gb": 50.0,
        }
        wg_status = {"installed": True, "version": "v1.9.25200", "sources": ["winget", "msstore"]}
        st_status = {"store_installed": True, "store_version": "22409.1401.5.0"}
        item_states = {"ltsc.winget": "INSTALLED", "ltsc.store": "MISSING"}

        state = TUIState(catalog, initial_preset="standard")

        for width in (80, 108):
            frame_uni = render_tui_frame(
                state=state,
                env_info=env_info,
                wg_status=wg_status,
                st_status=st_status,
                item_states=item_states,
                width=width,
                unicode_box=True,
                use_color=True,
            )
            lines = frame_uni.splitlines()
            self.assertGreater(len(lines), 10)
            self.assertIn("╭", lines[0])
            self.assertIn("╰", lines[-1])
            for line in lines:
                self.assertEqual(visible_width(line), width, f"Misaligned line at width={width}: {line!r}")

        frame_ascii = render_tui_frame(
            state=state,
            env_info=env_info,
            wg_status=wg_status,
            st_status=st_status,
            item_states=item_states,
            width=84,
            unicode_box=False,
            use_color=False,
        )
        self.assertIn("+", frame_ascii.splitlines()[0])
        self.assertNotIn("╭", frame_ascii)
        self.assertNotIn("\033[", frame_ascii)


class TestTuiKeyDecoderAndStateMachine(unittest.TestCase):
    """AC-03 & AC-04: Windows msvcrt key decoding and Tab/Cursor/Toggle/Preset state machine."""

    def test_decode_windows_msvcrt_keys(self) -> None:
        from hyperdow11.tui import decode_key_sequence

        self.assertEqual(decode_key_sequence("\xe0", "H"), "UP")
        self.assertEqual(decode_key_sequence("\xe0", "P"), "DOWN")
        self.assertEqual(decode_key_sequence("\xe0", "K"), "LEFT")
        self.assertEqual(decode_key_sequence("\xe0", "M"), "RIGHT")
        self.assertEqual(decode_key_sequence("\x00", "H"), "UP")
        self.assertEqual(decode_key_sequence(" "), "SPACE")
        self.assertEqual(decode_key_sequence("\r"), "ENTER")
        self.assertEqual(decode_key_sequence("\t"), "TAB")
        self.assertEqual(decode_key_sequence("\x1b"), "ESC")
        self.assertEqual(decode_key_sequence("7"), "DIGIT:7")
        self.assertEqual(decode_key_sequence("r"), "RUN")
        self.assertEqual(decode_key_sequence("R"), "RUN")
        self.assertEqual(decode_key_sequence("p"), "PRESET")

    def test_tui_state_navigation_toggle_preset_and_non_selectable_guard(self) -> None:
        from hyperdow11.tui import TUIState

        catalog = load_catalog()
        state = TUIState(catalog, initial_preset="standard")

        # Initial tab is 0 (ltsc_core)
        self.assertEqual(state.current_group()["id"], "ltsc_core")
        first_opt = state.current_option()["id"]
        self.assertIn(first_opt, state.selector.selected_ids())

        # Space toggles focused item off and back on
        state.handle_key("SPACE")
        self.assertNotIn(first_opt, state.selector.selected_ids())
        state.handle_key("SPACE")
        self.assertIn(first_opt, state.selector.selected_ids())

        # Move down / up stays within bounds
        state.handle_key("DOWN")
        self.assertEqual(state.cursor_index, 1)
        state.handle_key("UP")
        self.assertEqual(state.cursor_index, 0)
        state.handle_key("UP")
        self.assertEqual(state.cursor_index, 0)

        # Jump directly to Tab 7 (better_skill) and toggle entire tab ON
        state.handle_key("DIGIT:7")
        self.assertEqual(state.current_group()["id"], "better_skill")
        self.assertEqual(state.tab_selected_count("better_skill")[0], 0)
        state.handle_key("TOGGLE_TAB")
        sel_cnt, total_cnt = state.tab_selected_count("better_skill")
        self.assertEqual(sel_cnt, total_cnt)
        self.assertEqual(total_cnt, 7)

        # Jump to Tab 8 (debloat) and press Space -> guarded cleanly with toast
        state.handle_key("DIGIT:8")
        self.assertEqual(state.current_group()["id"], "debloat")
        state.handle_key("SPACE")
        self.assertNotIn("debloat.placeholder", state.selector.selected_ids())
        self.assertTrue(len(state.toast) > 0)

        # Open Preset picker modal and select 'better_skill' preset
        state.handle_key("PRESET")
        self.assertEqual(state.overlay, "preset")
        # Preset list: minimal(0), standard(1), full(2), better_skill(3)
        state.preset_cursor = 3
        state.handle_key("ENTER")
        self.assertEqual(state.overlay, "none")
        self.assertEqual(state.active_preset_label, "Better-Skill")
        self.assertNotIn("ltsc.winget", state.selector.selected_ids())
        self.assertIn("bs.skills", state.selector.selected_ids())


if __name__ == "__main__":
    unittest.main()
