# Tasks: HyperDow11 Fluent Desktop UI (`PySide6-Fluent-Widgets`)

## Phase A: Dependencies & TDD Red Tests
- [x] T001 [Foundation] Tạo `requirements.txt` và cài đặt `PySide6-Fluent-Widgets` trên Python 3.15 cục bộ
- [x] T002 [AC-01..AC-05] Viết unittest headless Qt `tests/test_gui_headless.py` kiểm thử `FluentWindow`, đồng bộ Preset/Switch 2 chiều, 4 trạng thái UI (Loading/Empty+CTA/Error+Retry/Data), chống double-submit và stream log (kỳ vọng FAIL)

## Phase B: Core Log Hook, Workers & Reusable Fluent Widgets (TDD Green)
- [x] T003 [AC-05] Bổ sung cơ chế `log_listener` tương thích ngược 100% vào `ToolLogger` trong `hyperdow11/core.py`
- [x] T004 [AC-03, AC-04, AC-05] Cài đặt `hyperdow11/gui/__init__.py`, `hyperdow11/gui/workers.py` và `hyperdow11/gui/widgets.py` (`OptionToggleCard`, `EmptyStateCard`, `ErrorBannerCard`, `SkeletonCard`, `StatusBadge`)

## Phase C: Fluent Pages, Main `FluentWindow` & Entrypoints
- [x] T005 [AC-01..AC-05] Cài đặt `hyperdow11/gui/pages.py` và `hyperdow11/gui/window.py` (`HyperDow11Window(FluentWindow)` chuẩn `pyBlackPearl` + `ui-ux-pro-architect`) để PASS T002
- [x] T006 [AC-06] Tạo `app.py`, `setup_gui.cmd`, `run_gui.cmd`, `build.bat`, `build.spec`, nâng version `1.2.0` và cập nhật `README.md`

## Phase D: Full Verification, Security Audit & GitHub Push
- [x] T007 [AC-01..AC-06] Chạy toàn bộ Python unittest (gồm `test_gui_headless.py` offscreen) + Pester `BetterSkill.Tests.ps1`, chạy smoke check `app.py`, quét Secret/PII, cập nhật Memory Bank và commit + push lên `https://github.com/lehieira/HyperDow11` (`main`)
