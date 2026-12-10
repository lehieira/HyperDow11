# Architectural Plan: HyperDow11 (Python 3 Terminal CLI)

## 1. Tổng Quan Kiến Trúc Mô-đun
```text
run.cmd (Auto-detect py/python + UTF-8 chcp 65001 + Smart UAC Elevation)
   |
   v
hyperdow11.py (Argparse CLI / Interactive Terminal Multi-Select Menu)
   |
   +--> hyperdow11/catalog.json          Single source of truth for all granular options, groups & presets
   +--> hyperdow11/core.py               ANSI Terminal Logger, HTTPS Domain Whitelist, Retry Downloader,
   |                                     Safe Zip (Anti Zip-Slip), Authenticode Verify, Backup & Rollback
   +--> hyperdow11/selector.py           Granular Option Selector (indices/ranges 1,3,5-8, group toggle,
   |                                     preset + --select/--skip resolution, dependency awareness)
   +--> hyperdow11/modules/preflight.py  OS/Build/Arch/Admin detection, selection-aware guard,
   |                                     Windows Services repair & Store Blocking Policies unblock
   +--> hyperdow11/modules/winget.py     Official microsoft/winget-cli GitHub asset fetch, arch deps,
   |                                     Add-AppxProvisionedPackage provisioning & sources init
   +--> hyperdow11/modules/store.py      Tier 1: wsreset -i | Tier 2: Pure Python DisplayCatalog + FE3 SOAP API
   +--> hyperdow11/modules/windows_apps.py Granular idempotent installer for Apps, Codecs, Xbox, Runtimes,
   |                                     System Tweaks & WSL2
   +--> hyperdow11/modules/better_skill.py Modular Better-Skill options:
   |                                     bs.skills (antigravity/ + optional workspace .agents/),
   |                                     bs.git, bs.wt (settings merge), bs.pwsh7, bs.omp (profile merge),
   |                                     bs.font (pure Python TTF Name ID 4 parser + HKLM/HKCU + SID ACL + Win32),
   |                                     bs.ide_font (VS Code & Antigravity IDE settings.json merge)
   +--> hyperdow11/modules/debloat.py    Clean plugin scaffold for Windows 11 Debloat (next discussion)
   +--> hyperdow11/verify.py             Structured post-install Terminal Verification Summary
```

## 2. Danh Sách File Tác Động
- `[*]` `.gitignore` — Bổ sung chặn `*.appx*`, `*.msix*`, `*.reg`, `*.zip`, `__pycache__/`, `*.pyc`, `.venv/`, `dist/`, `build/`, `*.egg-info/`.
- `[+]` `pyproject.toml` — Khai báo package `hyperdow11` chuẩn Python 3.9+ (zero external runtime dependencies).
- `[+]` `hyperdow11.py` — Entrypoint CLI chính (Interactive Terminal Checklist + Argparse non-interactive flags).
- `[+]` `run.cmd` — Launcher CMD tự tìm `py` / `python`, bật UTF-8 và chỉ nâng quyền Admin khi cần thiết.
- `[+]` `hyperdow11/__init__.py` — Package version & metadata.
- `[+]` `hyperdow11/catalog.json` — Định nghĩa đầy đủ toàn bộ options riêng biệt, groups, presets (`minimal`, `standard`, `full`, `better_skill`), required services, store blocking policies.
- `[+]` `hyperdow11/core.py` — Các hàm cốt lõi & bảo mật.
- `[+]` `hyperdow11/selector.py` — Bộ chọn option riêng biệt.
- `[+]` `hyperdow11/modules/__init__.py`
- `[+]` `hyperdow11/modules/preflight.py`
- `[+]` `hyperdow11/modules/winget.py`
- `[+]` `hyperdow11/modules/store.py`
- `[+]` `hyperdow11/modules/windows_apps.py`
- `[+]` `hyperdow11/modules/better_skill.py`
- `[+]` `hyperdow11/modules/debloat.py`
- `[+]` `hyperdow11/verify.py`
- `[+]` `tests/test_core_and_selector.py` (AC-01, AC-02, AC-03)
- `[+]` `tests/test_ltsc_modules.py` (AC-04, AC-05, AC-06, AC-07)
- `[+]` `tests/test_better_skill_and_cli.py` (AC-08, AC-09, AC-10)
- `[*]` `README.md` — Cập nhật tài liệu tổng thể cho **HyperDow11 (Python CLI)** kết hợp hướng dẫn chọn option riêng biệt cho cả LTSC 2024 và Better-Skill.

## 3. Thiết Kế Tương Tác Chọn Option Riêng Biệt (Zero-UI Terminal)
- Mọi option trong `hyperdow11/catalog.json` đều có:
  - `id` (vd: `ltsc.winget`, `app.photos`, `codec.heif`, `bs.skills`, `bs.font`, `bs.omp`, `bs.wt`...)
  - `group` (`ltsc_core`, `apps`, `codecs`, `xbox`, `runtimes`, `system`, `better_skill`, `debloat`)
  - `requires_admin` (`true`/`false`) và `requires_ltsc_build` (`true`/`false`) -> giúp Preflight kiểm tra quyền & Build **chính xác theo đúng những mục người dùng tick chọn**!
- Trong chế độ Interactive Menu (`py hyperdow11.py`):
  - Hiển thị đánh số rõ ràng từng option với trạng thái `[x]` / `[ ]`, phân tách rõ theo nhóm.
  - Người dùng gõ các lệnh ngắn trên 1 dòng:
    - `1,2,5-9` -> Toggle chọn/bỏ chọn các mục theo số thứ tự.
    - `g <group>` -> Toggle toàn bộ một nhóm (vd `g apps`, `g codecs`, `g better_skill`).
    - `p <preset>` -> Nạp preset (`minimal`, `standard`, `full`, `better_skill`) rồi tiếp tục tinh chỉnh tự do.
    - `w <path>` -> Đặt thư mục `--workspace` cho `bs.skills` (tùy chọn).
    - `all` / `none` -> Chọn tất cả (trừ placeholder Debloat) / Bỏ chọn tất cả.
    - `r` -> Chạy cài đặt các mục đã tick `[x]`.
    - `d` -> Chạy thử `--dry-run` đúng các mục đã tick `[x]`.
    - `v` -> Chạy kiểm định hệ thống (`--verify`).
    - `u` -> Hoàn tác bản backup gần nhất (`--rollback`).
    - `q` -> Thoát.

## 4. Chiến Lược Kiểm Thử TDD (`py -m unittest`)
- Sử dụng `unittest` tích hợp sẵn của Python Standard Library (chạy nhanh bằng `py -m unittest discover -s tests -p "test_*.py" -v`) + chạy lại `Invoke-Pester .\tests\BetterSkill.Tests.ps1` đảm bảo 0 hồi quy cho Better-Skill gốc.
- Toàn bộ bài test sử dụng `unittest.mock.patch` và `tempfile.TemporaryDirectory`, hoàn toàn cô lập, không chỉnh sửa hệ thống thật.
