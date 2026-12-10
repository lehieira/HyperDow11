# Tasks: HyperDow11 Modern Tabbed Terminal TUI (v1.1)

## Phase A: TDD Red Tests & Catalog Metadata
- [x] T001 [AC-01, AC-02, AC-03, AC-04, AC-05] Viết unittest `tests/test_tui.py` cho ANSI width/alignment, Unicode & ASCII fallback, `decode_key_sequence`, `TUIState` (Tab navigation, cursor bounds, Space toggle, toggle-tab, preset picker, non-selectable guard) và metadata `catalog.json` (kỳ vọng FAIL)
- [x] T002 [AC-05] Cập nhật `hyperdow11/catalog.json` bổ sung `tab_title`, `short_label`, `badge`, và `description` tiếng Việt cho toàn bộ 8 groups & 36 options

## Phase B: TUI Engine & Verify Box Upgrade (TDD Green)
- [x] T003 [AC-01, AC-02, AC-03, AC-04] Cài đặt `hyperdow11/tui.py` (ANSI theme, Unicode/ASCII box renderer, fast batch status probe, `TUIState`, `render_tui_frame`, `render_catalog_overview`, `msvcrt` interactive `HyperDow11TUI`) để PASS T001
- [x] T004 [AC-06] Nâng cấp `hyperdow11/verify.py` sử dụng bảng khung bo góc màu sắc từ `hyperdow11/tui.py`

## Phase C: CLI Integration, Docs & GitHub Release
- [x] T005 [AC-06] Tích hợp `HyperDow11TUI` và `render_catalog_overview` vào `hyperdow11/cli.py`, nâng version `1.1.0` (`__init__.py`, `pyproject.toml`) và cập nhật `README.md`
- [x] T006 [AC-01..AC-06] Chạy toàn bộ Python unittest + Pester `BetterSkill.Tests.ps1`, chạy live smoke test (`--list-options`, `--verify`, render preview frame 80/100 cols), quét Secret/PII, cập nhật Memory Bank và commit + push lên `https://github.com/lehieira/HyperDow11` (`main`)
