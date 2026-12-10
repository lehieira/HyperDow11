# Project Progress — HyperDow11

## Completed
- [x] Better-Skill legacy baseline (26 global skills, 5 plugins / 17 skills, 10 rules, terminal themes, persistent FiraCode font) — giữ nguyên 100% tương thích ngược (`BetterSkill.Tests.ps1`: 12/12 PASS)
- [x] HyperDow11 v1.0.0: Python 3 Standard Library CLI, Granular Selector (35 options), LTSC 2024 Core (Preflight/WinGet/Store 2-Tier FE3/WindowsApps), Modular Better-Skill (7 options), Debloat Scaffold (`6d29d60`)
- [x] HyperDow11 v1.1.0: Modern Tabbed Terminal TUI (`hyperdow11/tui.py` dùng `msvcrt` + ANSI + Unicode box-drawing) (`e817d45`)
- [x] HyperDow11 v1.2.0: Windows 11 WinUI 3 Fluent Desktop UI (`PySide6-Fluent-Widgets` theo phong cách `pyBlackPearl`):
  - [x] Spec Kit `.specify/specs/hyperdow11-fluent-gui/{spec.md, plan.md, tasks.md}`
  - [x] Hook stream log real-time trên `ToolLogger` (`hyperdow11/core.py`)
  - [x] `hyperdow11/gui/{workers,widgets,pages,window}.py` (7 trang FluentWindow, 36 cards, 4 UI states, Anti Double-Submit, 2-step MessageBox, Windows Accent/Dark-Light auto sync)
  - [x] `app.py`, `requirements.txt`, `setup_gui.cmd`, `run_gui.cmd`, `build.spec`, `build.bat`, `README.md`
  - [x] Pass 100%: 30/30 Python `unittest` (gồm headless Qt) + 12/12 Pester `BetterSkill.Tests.ps1` + `SECRET_PII_HITS=0`, pushed to `lehieira/HyperDow11` (`main`)

## Next / Pending Discussion
- [ ] Thiết kế & triển khai chi tiết các option **Windows 11 LTSC Debloat** (phân loại mức rủi ro, Backup/Rollback) cho cả Fluent UI (`DebloatPage`) và Terminal TUI (Tab 8)
