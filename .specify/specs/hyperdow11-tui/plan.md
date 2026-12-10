# Architectural Plan: HyperDow11 Modern Tabbed Terminal TUI (v1.1)

## 1. Kiến Trúc Hiển Thị & Điều Khiển
```text
hyperdow11.py -> cli.py
   |
   +--> Interactive TTY?
   |      |-- YES -> tui.py: HyperDow11TUI (Alternate Screen + Zero-Flicker ANSI + msvcrt.getwch)
   |      |             |-- Header Card (App Title, Version, OS/Build/Admin/WinGet/Store pills)
   |      |             |-- 8-Tab Bar (2 crisp rows, active tab highlighted Cyan + per-tab selected count)
   |      |             |-- Option Table (Cursor bar '▸', [✓]/[ ], short_label, option ID, badges, INSTALLED/MISSING)
   |      |             |-- Description Footer Card (Vietnamese detail for focused option + status toast)
   |      |             |-- Keybind Legend Bar (↑↓ Move | Space Toggle | ←→ Tab | P Preset | S Review | R Run | D Dry-Run | V Verify | U Rollback | Q Quit)
   |      |             +-- Modal Overlays: Preset Picker, Selected Summary Review, Confirm Execution, Workspace Input
   |      +-- NO  -> Classic bordered non-TTY text command fallback
   |
   +--> Non-Interactive CLI flags:
          |-- --list-options -> tui.render_catalog_overview() (bordered colored cards)
          +-- --verify       -> verify.py using tui box helpers (bordered colored VERIFICATION SUMMARY)
```

## 2. Danh Sách File Tác Động
- `[+]` `hyperdow11/tui.py` — Toàn bộ engine TUI:
  - `strip_ansi`, `visible_width`, `truncate_visible`, `pad_right`, `box_line`, `box_top`, `box_mid`, `box_bottom`
  - `Theme` & `BoxChars` (Unicode rounded + ASCII fallback)
  - `decode_key_sequence` & `read_key_windows` (`msvcrt.getwch`)
  - `probe_installed_states` (single fast batch check for Appx + WinGet + Store + Git/Pwsh7/OMP/Font/Skills)
  - `TUIState` (pure testable state machine: active tab, cursor index, overlay mode, toast message, preset picker, confirm gate)
  - `render_tui_frame` (returns exact aligned frame lines ready for single-write zero-flicker output)
  - `render_catalog_overview` (clean boxed tables for `--list-options`)
  - `HyperDow11TUI.run()` (interactive loop with safe alternate screen buffer & cursor restore)
- `[*]` `hyperdow11/catalog.json` — Thêm `tab_title`, `short_label`, `badge`, và `description` tiếng Việt cho từng group & option.
- `[*]` `hyperdow11/verify.py` — Dùng box helpers từ `hyperdow11/tui.py` để in bảng `VERIFICATION SUMMARY` bo góc có màu.
- `[*]` `hyperdow11/cli.py` — Gọi `HyperDow11TUI` cho chế độ tương tác, `render_catalog_overview` cho `--list-options`, và cập nhật version `1.1.0` trong `hyperdow11/__init__.py` & `pyproject.toml`.
- `[*]` `README.md` — Cập nhật ảnh minh họa Terminal TUI mới và bảng phím tắt (`↑/↓`, `←/→`, `Space`, `A`, `P`, `S`, `W`, `R`, `D`, `V`, `U`, `Q`).
- `[+]` `tests/test_tui.py` — Bộ test TDD đầy đủ cho AC-01..AC-06.
