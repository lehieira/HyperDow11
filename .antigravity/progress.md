# Project Progress — HyperDow11

## Completed
- [x] Better-Skill legacy baseline (26 global skills, 5 plugins / 17 skills, 10 rules, terminal themes, persistent FiraCode font) — giữ nguyên 100% tương thích ngược (`BetterSkill.Tests.ps1`: 12/12 PASS)
- [x] HyperDow11 v1.0.0: Python 3 Standard Library CLI, Granular Selector (35 options), LTSC 2024 Core (Preflight/WinGet/Store 2-Tier FE3/WindowsApps), Modular Better-Skill (7 options), Debloat Scaffold, pushed to `lehieira/HyperDow11` (`main` @ `6d29d60`)
- [x] HyperDow11 v1.1.0 Modern Tabbed Terminal TUI:
  - [x] Spec Kit `.specify/specs/hyperdow11-tui/{spec.md, plan.md, tasks.md}`
  - [x] Bổ sung `tab_title`, `short_label`, `badge`, và `description` tiếng Việt cho 8 groups & 36 options trong `hyperdow11/catalog.json`
  - [x] Xây dựng `hyperdow11/tui.py` (ANSI-aware exact width box renderer, 8-Tab bar, `msvcrt` arrow-key/Space interactive loop, batch live status probe, Preset/Summary/Confirm overlays)
  - [x] Nâng cấp khung hộp bo góc có màu cho `hyperdow11/cli.py` (`--list-options`, banner) và `hyperdow11/verify.py`
  - [x] Pass 100%: 27/27 Python `unittest` + 12/12 Pester `BetterSkill.Tests.ps1` + `SECRET_PII_HITS=0`, pushed to `lehieira/HyperDow11` (`main`)

## Next / Pending Discussion
- [ ] Thiết kế & triển khai chi tiết các option **Windows 11 LTSC Debloat** vào Tab 8 (`hyperdow11/modules/debloat.py`)
