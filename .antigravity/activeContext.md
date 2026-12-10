# Active Context — HyperDow11 (Python 3 Terminal CLI)

## Current Focus
- Đã hoàn chỉnh và đẩy **HyperDow11 v1.0.0** (viết 100% bằng **Python 3 Standard Library**, Zero-UI) lên nhánh `main` của `https://github.com/lehieira/HyperDow11.git`, giữ nguyên toàn bộ tài nguyên Better-Skill (`antigravity/`, `terminal/`, `scripts/`, `install.ps1`, `install.sh`).
- Tính năng đã triển khai & kiểm định:
  - **Hệ thống chọn option riêng biệt (Granular Option Selector)** với 35 tùy chọn độc lập chia thành 7 nhóm + slot nhóm 8 (`debloat.placeholder`).
  - **Windows 11 Enterprise LTSC 2024 Core**: Preflight thông minh theo option + Auto-Backup/Rollback, WinGet (`microsoft/winget-cli`), Microsoft Store 2 tầng (`wsreset -i` + FE3 SOAP API thuần Python), từng ứng dụng mặc định Win 11, Media Codecs, Xbox/Gaming, Runtimes, System Tweaks & WSL2.
  - **Better-Skill dạng option riêng biệt**: `bs.skills` (+ `--workspace`), `bs.git`, `bs.wt`, `bs.pwsh7`, `bs.omp`, `bs.font` (pure Python binary TTF Name ID 4 parser + HKLM/HKCU + SID ACL + Win32), `bs.ide_font`.
  - **Debloat Scaffold**: `hyperdow11/modules/debloat.py` sẵn sàng gắn danh sách tweak khi bàn bạc bước tiếp theo.
- Kiểm định: **22/22 Python `unittest` PASS**, **12/12 Pester `BetterSkill.Tests.ps1` PASS**, `SECRET_PII_HITS=0`.

## Hot Files
- `hyperdow11.py`, `run.cmd`, `pyproject.toml`
- `hyperdow11/catalog.json`, `hyperdow11/core.py`, `hyperdow11/selector.py`, `hyperdow11/cli.py`, `hyperdow11/verify.py`
- `hyperdow11/modules/{preflight,winget,store,windows_apps,better_skill,debloat}.py`
- `tests/{test_core_and_selector,test_ltsc_modules,test_better_skill_and_cli}.py`, `tests/BetterSkill.Tests.ps1`

## Next Steps
1. Thảo luận và chốt danh sách các tùy chọn **Windows 11 Debloat** an toàn, có thể hoàn tác (`reversible=True`) để triển khai vào `hyperdow11/modules/debloat.py` và `hyperdow11/catalog.json`.
