# Architectural Plan: HyperDow11 Fluent Desktop UI (`PySide6-Fluent-Widgets`)

## 1. Tổng Quan Luồng Dữ Liệu & Luồng Nền (60fps Non-Blocking)
```text
app.py (QApplication + Theme.AUTO + Windows System Accent Color + AppUserModelID)
   |
   v
HyperDow11Window(FluentWindow)
   |-- [Left Navigation Sidebar] (FluentIcon: Home, Application, Game, CommandPrompt, Broom, DeveloperTools, Setting)
   |-- [Central Stacked Pages]   (SmoothScrollArea + CardWidget / SimpleCardWidget + OptionToggleCard)
   |-- [Bottom Action Bar]       (Selected Count Pill + Admin Indicator + ProgressBar + Dry-Run + Primary Run Button)
   |
   +--> Background QThreads (hyperdow11/gui/workers.py):
          |-- ProbeWorker    -> get_system_environment + get_winget_status + get_store_status + probe_installed_states
          |-- ExecuteWorker  -> execute_selected_options() with live ToolLogger sink hook -> Qt Signal -> ConsoleVerifyPage
          |-- VerifyWorker   -> run_verification() -> visual status cards + InfoBar toast
          +-- RollbackWorker -> run_rollback_workflow() -> InfoBar toast + auto re-probe
```

## 2. Thiết Kế Hook Log Thời Gian Thực (`hyperdow11/core.py`)
- Bổ sung tham số tùy chọn `sink: Optional[Callable[[str, str], None]] = None` (hoặc `add_log_listener` / `remove_log_listener`) trong `ToolLogger` để `ExecuteWorker` bắt toàn bộ log từ các module lõi (`preflight`, `winget`, `store`, `windows_apps`, `better_skill`) mà **không sửa đổi hành vi CLI/TUI hiện có** (100% tương thích ngược!).

## 3. Danh Sách File Tác Động
- `[+]` `requirements.txt` — `PySide6-Fluent-Widgets` & `pyinstaller`.
- `[*]` `hyperdow11/core.py` — Thêm cơ chế `log_listener` nhẹ vào `ToolLogger` để GUI nhận stream log real-time an toàn thread.
- `[+]` `hyperdow11/gui/__init__.py`
- `[+]` `hyperdow11/gui/workers.py` — `ProbeWorker`, `ExecuteWorker`, `VerifyWorker`, `RollbackWorker` kế thừa `QThread` dùng `Signal` an toàn đa luồng.
- `[+]` `hyperdow11/gui/widgets.py` — `StatusBadge`, `OptionToggleCard` (`SimpleCardWidget` + `SwitchButton` + status/role pills + tooltip), `EmptyStateCard` (icon + thông điệp + nút CTA), `ErrorBannerCard` (thông báo thân thiện + nút Retry), `SkeletonCard` (loading placeholder cố định chiều cao tránh CLS).
- `[+]` `hyperdow11/gui/pages.py` — `DashboardPage`, `OptionListPage`, `DebloatPage`, `ConsoleVerifyPage`, `SettingsPage`.
- `[+]` `hyperdow11/gui/window.py` — `HyperDow11Window(FluentWindow)` kết nối toàn bộ trang, Action Bar, đồng bộ 2 chiều `OptionSelector`, Windows Dark/Light Theme & Accent Color hook giống `pyBlackPearl`, `MessageBox` xác nhận 2 bước, `InfoBar` toast và chống double-submit.
- `[+]` `app.py` — Entrypoint chạy Desktop Fluent UI (`py -3 app.py`).
- `[+]` `setup_gui.cmd`, `run_gui.cmd`, `build.bat`, `build.spec` — Launcher chạy 1 click & đóng gói `HyperDow11.exe` bằng PyInstaller.
- `[+]` `tests/test_gui_headless.py` — Bộ test PySide6 offscreen kiểm chứng AC-01..AC-05.
- `[*]` `hyperdow11/__init__.py`, `pyproject.toml`, `README.md` — Nâng phiên bản `1.2.0` và cập nhật hướng dẫn chạy Desktop Fluent UI + build `.exe`.
