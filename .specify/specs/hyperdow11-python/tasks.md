# Tasks: HyperDow11 — Python 3 Terminal CLI

## Phase A: Foundation, Catalog, Core & Granular Selector (TDD Red -> Green)
- [x] T001 [Foundation, AC-10] Cập nhật `.gitignore` (chặn artifacts Python, packages `.appx*`/`.msix*`, `.reg`, logs/backups) và tạo `pyproject.toml` + `hyperdow11/__init__.py`
- [x] T002 [AC-01, AC-02, AC-03] Viết unittest `tests/test_core_and_selector.py` cho schema `catalog.json`, HTTPS domain whitelist, Anti Zip-Slip, Authenticode verify, Backup/Rollback và Granular Selector (`1,3,5-7`, group toggle, preset + `--skip`, invalid ID error) (kỳ vọng FAIL)
- [x] T003 [AC-01, AC-02, AC-03] Cài đặt `hyperdow11/catalog.json`, `hyperdow11/core.py` và `hyperdow11/selector.py` để PASS T002

## Phase B: Windows 11 LTSC 2024 Modules in Python (TDD Red -> Green)
- [x] T004 [AC-04, AC-05, AC-06, AC-07] Viết unittest `tests/test_ltsc_modules.py` cho Preflight thông minh theo option, WinGet release/arch deps/idempotency, Store 2 tầng (`wsreset -i` + FE3 SOAP parser) và WindowsApps/SystemFeatures cài đúng mục được chọn (kỳ vọng FAIL)
- [x] T005 [AC-04] Cài đặt `hyperdow11/modules/preflight.py` (OS/Build/Arch/Admin detection, selection-aware guard, Services repair & Store Blocking Policies unblock)
- [x] T006 [AC-05] Cài đặt `hyperdow11/modules/winget.py` (GitHub `microsoft/winget-cli`, verify Authenticode, arch deps, `Add-AppxProvisionedPackage`, `winget` & `msstore` sources)
- [x] T007 [AC-06] Cài đặt `hyperdow11/modules/store.py` (`wsreset -i` + thuần Python DisplayCatalog & FE3 SOAP API client)
- [x] T008 [AC-07] Cài đặt `hyperdow11/modules/windows_apps.py` (cài idempotent từng App/Codec/Xbox/Runtime/Tweaks/WSL2 theo danh sách đã chọn) để PASS T004

## Phase C: Modular Better-Skill, Debloat Scaffold, Verify & CLI (TDD Red -> Green)
- [x] T009 [AC-08, AC-09, AC-10] Viết unittest `tests/test_better_skill_and_cli.py` cho từng option Better-Skill độc lập (`bs.skills` + workspace, `bs.omp` profile merge, `bs.wt` settings merge, `bs.font` binary TTF Name ID 4 parser, `bs.ide_font`), Debloat scaffold và CLI E2E (`--list-options`, `--verify`, `--profile standard --dry-run`, `--select bs.skills,bs.font --dry-run`) (kỳ vọng FAIL)
- [x] T010 [AC-08] Cài đặt `hyperdow11/modules/better_skill.py` với từng option độc lập (`bs.skills`, `bs.git`, `bs.wt`, `bs.pwsh7`, `bs.omp`, `bs.font`, `bs.ide_font`)
- [x] T011 [AC-09] Cài đặt `hyperdow11/modules/debloat.py` (khung plugin mở rộng sạch cho Debloat Windows 11) và `hyperdow11/verify.py`
- [x] T012 [AC-10] Cài đặt `hyperdow11.py` (Interactive Terminal Checklist + CLI flags), `run.cmd` và cập nhật `README.md` để PASS T009

## Phase D: Convergence, Zero-Regression & Memory Bank
- [x] T013 [AC-01..AC-10] Chạy toàn bộ Python unittest (`py -m unittest discover`), chạy lại Pester `tests/BetterSkill.Tests.ps1`, chạy live smoke tests (`run.cmd --verify`, `run.cmd --list-options`, `run.cmd --profile standard --dry-run`), đối soát 100% AC, quét secret/PII (`secret-leak-prevention`) và cập nhật `.antigravity/activeContext.md` + `.antigravity/progress.md`
