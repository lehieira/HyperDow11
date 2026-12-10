# Project Progress — HyperDow11

## Completed
- [x] Better-Skill legacy baseline — giữ nguyên 100% tương thích ngược
- [x] HyperDow11 v1.0.0: Python 3 CLI, Granular Selector, LTSC 2024 Core, Modular Better-Skill, Debloat Scaffold (`6d29d60`)
- [x] HyperDow11 v1.1.0: Modern Tabbed Terminal TUI (`e817d45`)
- [x] HyperDow11 v1.2.0: Windows 11 WinUI 3 Fluent Desktop UI (`PySide6-Fluent-Widgets` giống `pyBlackPearl`) + PyInstaller `build.bat`/`build.spec` (`d237eb7`)
- [x] Curated Skills Expansion (`ptn1411/skill` — 26 clean skills, 8 bypass/keygen skills excluded):
  - [x] Global Skill mới: `windows-disk-cleanup` (tổng 27 Global Core Skills)
  - [x] 2 Plugin Packs mới: `security-audit-ops` (12 skills) & `artifact-static-audit` (13 skills) (tổng 7 Plugins / 42 plugin skills)
  - [x] Đồng bộ `~/.gemini/` cục bộ & kiểm định `validate_skills.ps1` (`0 errors`, SHA-256 parity 100%)
  - [x] Pass 100%: 31/31 Python `unittest` + 12/12 Pester `BetterSkill.Tests.ps1` (gồm Secret/PII Hygiene Scan) & push lên `lehieira/HyperDow11` (`main`)

## Next / Pending Discussion
- [ ] Thiết kế & triển khai chi tiết các option **Windows 11 LTSC Debloat** cho cả Fluent UI (`DebloatPage`) và Terminal TUI (Tab 8)
