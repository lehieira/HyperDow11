# Active Context — HyperDow11 v1.2.0 (Fluent Desktop UI + Terminal TUI/CLI)

## Current Focus
- Đã hoàn thành và đẩy **HyperDow11 v1.2.0** với giao diện **Windows 11 WinUI 3 Fluent Desktop UI** (`PySide6-Fluent-Widgets` theo phong cách `cheesyserg/pyBlackPearl`) song song cùng chế độ Terminal TUI/CLI lên nhánh `main` của `https://github.com/lehieira/HyperDow11.git`.
- Thành phần Fluent Desktop UI (`app.py`, `hyperdow11/gui/`):
  - `HyperDow11Window(FluentWindow)`: 7 trang Sidebar (`Dashboard & LTSC`, `Apps & Codecs`, `Gaming & System`, `Better-Skill`, `Debloat`, `Console & Verify`, `Cài đặt`), tự đồng bộ Dark/Light Theme + màu Accent Windows (`getSystemAccentColor()`), Action Bar cố định dưới đáy.
  - Tuân thủ 100% `ui-ux-pro-architect`: 4 trạng thái UI (`SkeletonCard` Loading, `EmptyStateCard` + CTA xóa bộ lọc, `ErrorBannerCard` + Retry, Data với `StatusBadge` WCAG AA), Anti Double-Submit trong khi `QThread` workers chạy nền, `MessageBox` xác nhận 2 bước cho Cài đặt & Rollback, `InfoBar` toast tức thì và stream log màu thời gian thực.
  - Launchers & Packaging: `setup_gui.cmd`, `run_gui.cmd` (tự nâng quyền Admin, hỗ trợ `--user`), `build.spec` & `build.bat` (đóng gói `dist\HyperDow11.exe` bằng PyInstaller).
- Kiểm định: **30/30 Python `unittest` PASS** (gồm 3 bài test headless Qt offscreen), **12/12 Pester `BetterSkill.Tests.ps1` PASS**, `GUI_SMOKE_OK pages=7 cards=36`, `SECRET_PII_HITS=0`.

## Hot Files
- `app.py`, `run_gui.cmd`, `setup_gui.cmd`, `build.spec`, `build.bat`, `requirements.txt`
- `hyperdow11/gui/{window,pages,widgets,workers}.py`, `hyperdow11/core.py`
- `hyperdow11.py`, `run.cmd`, `hyperdow11/tui.py`, `hyperdow11/catalog.json`
- `tests/test_gui_headless.py`, `tests/test_tui.py`, `tests/test_core_and_selector.py`, `tests/test_ltsc_modules.py`, `tests/test_better_skill_and_cli.py`

## Next Steps
1. Thảo luận và triển khai danh sách các tùy chọn **Windows 11 LTSC Debloat** (gắn vào `hyperdow11/modules/debloat.py` + `DebloatPage` trên Fluent UI & Tab 8 trên Terminal TUI).
