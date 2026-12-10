# HyperDow11 — Windows 11 Enterprise LTSC 2024 Restorer, Modular Better-Skill & Debloat CLI

Công cụ **thuần Terminal (Zero-UI)** viết hoàn toàn bằng **Python 3 Standard Library** (không cần `pip install`), dành cho **Windows 11 Enterprise LTSC 2024 (24H2 / Build 26100+)** với hệ thống **chọn từng tính năng / option riêng biệt**:

1. **Khôi phục trọn bộ Windows 11 tiêu chuẩn trên LTSC 2024**:
   - Sửa 9 Windows Services thiết yếu & gỡ Group Policy/Registry chặn Store (tự động Backup JSON + hỗ trợ `--rollback`).
   - Cài **WinGet** toàn hệ thống từ bản phát hành chính chủ `microsoft/winget-cli` (dependencies theo `x64`/`arm64`, offline license, `Add-AppxProvisionedPackage`, kích hoạt nguồn `winget` & `msstore`).
   - Cài **Microsoft Store 2 tầng**: Tầng 1 `wsreset -i` + Tầng 2 tự động fallback sang **Microsoft DisplayCatalog & FE3 SOAP API** (`fe3.delivery.mp.microsoft.com`) thuần Python.
   - Chọn riêng lẻ từng ứng dụng mặc định Win 11 (**Photos, Snipping Tool, Calculator, Notepad, Paint, Clock, Camera, Sound Recorder, Media Player, Windows Terminal**), từng **Media Codec** (**HEIF/HEIC, WebP, RAW, AV1, VP9, Web Media, MPEG-2**), **Xbox/Gaming**, **VC++/.NET Runtimes**, **Standard Win 11 UX** (`Win+V`, Sideloading, MSA sign-in) và **WSL2**.
2. **Better-Skill nâng cấp — Chọn từng option riêng biệt** *(giữ nguyên toàn bộ tài nguyên `antigravity/`, `terminal/`, `scripts/`)*:
   - `bs.skills`: Đồng bộ 26 Global Core Skills, 5 Plugins (17 skills), 10 Rules & `AGENTS.md` vào `~/.gemini/` (+ tùy chọn `--workspace <dir>` đồng bộ `.agents/`).
   - `bs.git`: Cài Git for Windows (`Git.Git`).
   - `bs.wt`: Cài Windows Terminal `1.25.3131.0` & merge an toàn profile `/~` (kèm `.bak.<timestamp>`).
   - `bs.pwsh7`: Cài PowerShell `7.7.0` (`msixbundle` + fallback `winget`).
   - `bs.omp`: Cài Oh My Posh + `custom.omp.json` + merge an toàn khối đánh dấu vào PowerShell 5.1/7 `$PROFILE` + cấu hình `CurrentUser = RemoteSigned`.
   - `bs.font`: Cài **FiraCode Nerd Font bền vững sau Restart** (bộ đọc binary TrueType Name ID 4 thuần Python, HKLM/HKCU, cấp SID ACL `S-1-15-2-1`/`S-1-15-2-2`/`S-1-5-19`, Win32 `WM_FONTCHANGE`).
   - `bs.ide_font`: Merge an toàn `FiraCode Nerd Font` vào VS Code & Antigravity IDE `settings.json`.
3. **Windows 11 LTSC Debloat**:
   - Đã chuẩn bị sẵn khung mô-đun mở rộng (`hyperdow11/modules/debloat.py`) để bổ sung các tùy chọn Debloat ở phiên bản tiếp theo.

---

## Cách sử dụng trên Terminal (Zero-UI)

### 1. Chế độ Menu tương tác chọn option riêng biệt
```cmd
git clone https://github.com/lehieira/HyperDow11.git
cd HyperDow11
run.cmd
```
Hoặc chạy trực tiếp bằng Python:
```cmd
py -3 hyperdow11.py
```

Trong Menu tương tác chữ của **HyperDow11**, bạn có thể tinh chỉnh tự do từng mục:
- Nhập số hoặc dải số như `1,3,5-8` để bật/tắt `[x]`/`[ ]` từng tính năng riêng biệt.
- `g <nhóm>` (vd: `g apps`, `g codecs`, `g better_skill`) để bật/tắt cả nhóm.
- `p <preset>` (`minimal`, `standard`, `full`, `better_skill`) để nạp nhanh bộ mẫu rồi tùy biến tiếp.
- `w <đường_dẫn>` để chọn thư mục dự án sync `.agents/` cho `bs.skills`.
- `r` để chạy cài đặt các mục đã chọn | `d` để chạy thử `--dry-run` | `v` để kiểm tra sức khỏe | `u` để Rollback | `q` để thoát.

### 2. Chế độ dòng lệnh tự động (Granular CLI Flags)
```cmd
:: Xem toàn bộ danh sách ID option riêng biệt & presets
run.cmd --list-options

:: Cài Preset Standard (WinGet + MS Store + Apps mặc định Win 11 + Codecs)
run.cmd --profile standard

:: Cài Preset Standard nhưng BỎ BỚT Camera và Clock
run.cmd --profile standard --skip app.camera,app.clock

:: CHỈ chọn riêng các mục bạn muốn (vd: WinGet + Store + Photos + Snipping Tool + Better-Skill Skills & Font)
run.cmd --select ltsc.preflight,ltsc.winget,ltsc.store,ltsc.store_core,app.photos,app.snipping,bs.skills,bs.font

:: Chỉ chạy riêng Better-Skill với 2 tùy chọn Skills + Oh My Posh kèm Workspace dự án
run.cmd --select bs.skills,bs.omp --workspace "D:\Projects\MyApp"

:: Chạy mô phỏng Dry-Run (KHÔNG chỉnh sửa hệ thống, không cần Admin)
run.cmd --profile standard --dry-run

:: Kiểm tra sức khỏe WinGet / MS Store / Services / Apps / Better-Skill
run.cmd --verify

:: Hoàn tác Services & Store Policies về bản sao lưu gần nhất
run.cmd --rollback
```

---

## Bảo mật & Toàn vẹn
- **Zero third-party binaries / Zero `pip` dependencies**: 100% Python Standard Library.
- **HTTPS Domain Whitelist chặt chẽ** (kiểm tra cả redirect): chỉ tải từ `github.com`, `api.github.com`, `objects.githubusercontent.com`, `release-assets.githubusercontent.com`, `*.microsoft.com`, `*.delivery.mp.microsoft.com`, `*.windowsupdate.com`.
- **Xác minh chữ ký Microsoft Authenticode** trước khi cài `.msixbundle`/`.appxbundle`/`.appx` và **chống Zip-Slip** (kiểm tra 2 pha nguyên tử trước khi giải nén).
- **Backup & Rollback tự động**: lưu snapshot trước khi thay đổi vào `backups/<timestamp>/backup-state.json` và tạo `.bak.<timestamp>` trước khi merge file cấu hình Terminal/IDE.

---

## Kiểm thử tự động
```powershell
# Bộ kiểm thử Python (HyperDow11 Core, Granular Selector, LTSC Modules, Better-Skill Options & CLI)
py -3 -m unittest discover -s tests -p "test_*.py" -v

# Bộ kiểm thử tương thích ngược Better-Skill PowerShell gốc
Invoke-Pester .\tests\BetterSkill.Tests.ps1
```

*(Các script legacy `install.ps1` / `install.sh` của Better-Skill vẫn được giữ nguyên trong repo để đảm bảo tương thích ngược.)*
