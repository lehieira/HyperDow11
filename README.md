# HyperDow11 — Windows 11 Enterprise LTSC 2024 Restorer, Modular Better-Skill & Debloat

Bộ công cụ **2 chế độ** (**WinUI 3 Fluent Desktop UI** bằng `PySide6-Fluent-Widgets` theo phong cách `pyBlackPearl` **+** **Terminal TUI/CLI** thuần Python Standard Library) dành cho **Windows 11 Enterprise LTSC 2024 (24H2 / Build 26100+)** với hệ thống **chọn từng tính năng / option riêng biệt**:

1. **Khôi phục trọn bộ Windows 11 tiêu chuẩn trên LTSC 2024**:
   - Sửa 9 Windows Services thiết yếu & gỡ Group Policy/Registry chặn Store (tự động Backup JSON + hỗ trợ `--rollback`).
   - Cài **WinGet** toàn hệ thống từ bản phát hành chính chủ `microsoft/winget-cli` (dependencies theo `x64`/`arm64`, offline license, `Add-AppxProvisionedPackage`, kích hoạt nguồn `winget` & `msstore`).
   - Cài **Microsoft Store 2 tầng**: Tầng 1 `wsreset -i` + Tầng 2 tự động fallback sang **Microsoft DisplayCatalog & FE3 SOAP API** (`fe3.delivery.mp.microsoft.com`) thuần Python.
   - Chọn riêng lẻ từng ứng dụng mặc định Win 11 (**Photos, Snipping Tool, Calculator, Notepad, Paint, Clock, Camera, Sound Recorder, Media Player, Windows Terminal**), từng **Media Codec** (**HEIF/HEIC, WebP, RAW, AV1, VP9, Web Media, MPEG-2**), **Xbox/Gaming**, **VC++/.NET Runtimes**, **Standard Win 11 UX** (`Win+V`, Sideloading, MSA sign-in) và **WSL2**.
2. **Better-Skill nâng cấp — Chọn từng option riêng biệt** *(giữ nguyên toàn bộ tài nguyên `antigravity/`, `terminal/`, `scripts/`)*:
   - `bs.skills`: Đồng bộ 27 Global Core Skills (gồm `windows-disk-cleanup`), 7 Plugins (42 skills — bổ sung `security-audit-ops` & `artifact-static-audit`), 10 Rules & `AGENTS.md` vào `~/.gemini/` (+ tùy chọn `--workspace <dir>` đồng bộ `.agents/`).
   - `bs.git`: Cài Git for Windows (`Git.Git`).
   - `bs.wt`: Cài Windows Terminal `1.25.3131.0` & merge an toàn profile `/~` (kèm `.bak.<timestamp>`).
   - `bs.pwsh7`: Cài PowerShell `7.7.0` (`msixbundle` + fallback `winget`).
   - `bs.omp`: Cài Oh My Posh + `custom.omp.json` + merge an toàn khối đánh dấu vào PowerShell 5.1/7 `$PROFILE` + cấu hình `CurrentUser = RemoteSigned`.
   - `bs.font`: Cài **FiraCode Nerd Font bền vững sau Restart** (bộ đọc binary TrueType Name ID 4 thuần Python, HKLM/HKCU, cấp SID ACL `S-1-15-2-1`/`S-1-15-2-2`/`S-1-5-19`, Win32 `WM_FONTCHANGE`).
   - `bs.ide_font`: Merge an toàn `FiraCode Nerd Font` vào VS Code & Antigravity IDE `settings.json`.
3. **Windows 11 LTSC Debloat**:
   - Đã chuẩn bị sẵn khung mô-đun mở rộng (`hyperdow11/modules/debloat.py`) để bổ sung các tùy chọn Debloat ở phiên bản tiếp theo.

---

## Cách sử dụng

### 1. Chế độ Fluent Desktop UI (Windows 11 WinUI 3 — phong cách `pyBlackPearl`)
Cửa sổ `FluentWindow` bo góc mềm, tự đồng bộ **Dark/Light Mode + màu Accent Windows 11**, Sidebar 7 trang (`Dashboard & LTSC`, `Apps & Codecs`, `Gaming & System`, `Better-Skill`, `Debloat`, `Console & Verify`, `Cài đặt`), công tắc `SwitchButton` riêng từng tính năng, tìm kiếm nhanh, chọn Workspace, hộp xác nhận 2 bước và khung Console stream log thời gian thực:

```powershell
# PowerShell: cài dependency 1 lần (PySide6-Fluent-Widgets) và mở giao diện Desktop (có tự nâng quyền Admin)
.\setup_gui.cmd
.\run_gui.cmd

# Hoặc chạy nhanh không bật UAC (để xem giao diện / chạy Better-Skill User mode / Dry-Run)
py -3 .\app.py
```

#### Đóng gói thành file độc lập `HyperDow11.exe` (PyInstaller)
```powershell
.\build.bat
# File xuất ra tại: dist\HyperDow11.exe
```

### 2. Chế độ Modern Tabbed Terminal TUI (Zero-GUI, không cần cài thư viện ngoài)
```powershell
git clone https://github.com/lehieira/HyperDow11.git
cd HyperDow11
.\run.cmd
```
Hoặc chạy trực tiếp trong đúng tab PowerShell hiện tại:
```powershell
py -3 .\hyperdow11.py
```

Giao diện **Tabbed Terminal TUI v1.1** (thuần Python Standard Library `msvcrt` + khung bo góc Unicode, không cần `pip install`) hiển thị gọn trong 1 màn hình với 8 Tab theo nhóm, badge trạng thái thực (`INSTALLED`/`MISSING`/`ADMIN`/`USER`) và khung mô tả chi tiết tiếng Việt:
- `↑` / `↓` (hoặc `k` / `j`): Di chuyển giữa các option trong Tab đang mở.
- `Space`: Bật/tắt `[✓]` / `[ ]` từng tính năng riêng biệt.
- `←` / `→` / `Tab` / phím số `1..8`: Chuyển nhanh qua lại giữa 8 Tab nhóm.
- `A`: Chọn / bỏ chọn toàn bộ option trong Tab hiện tại.
- `P`: Mở hộp chọn nhanh **Preset** (`Minimal`, `Standard`, `Full`, `Better-Skill`, `Select All`, `Clear All`).
- `S`: Xem màn hình tóm tắt toàn bộ các mục đã tick.
- `W`: Đặt thư mục project (`--workspace`) để sync `.agents/` cho `bs.skills`.
- `R`: Xác nhận & chạy cài đặt | `D`: Chạy thử `--dry-run` | `V`: Kiểm tra sức khỏe | `U`: Rollback | `Q` / `Esc`: Thoát.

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
