# Feature Spec: HyperDow11 — Windows 11 LTSC 2024 Full Restorer & Modular Better-Skill Python CLI

## 1. Mục tiêu & Phạm vi
- **Mục tiêu nghiệp vụ**: Xây dựng bộ công cụ **HyperDow11** viết hoàn toàn bằng **Python 3 Standard Library** (Zero-UI, chạy thuần trên Terminal, không cần `pip install`), kết nối trực tiếp nhánh `main` của repo `https://github.com/lehieira/HyperDow11`, cho phép người dùng **Windows 11 Enterprise LTSC 2024 (24H2 / Build 26100+)** chọn **từng tính năng / option riêng biệt** để cài đặt WinGet, Microsoft Store, ứng dụng/codecs Win 11 tiêu chuẩn và từng thành phần độc lập của **Better-Skill**, đồng thời chuẩn bị sẵn kiến trúc mô-đun cho phần **Windows 11 Debloat**.
- **In-Scope**:
  - Thuần Python 3 Standard Library (`urllib.request`, `zipfile`, `json`, `xml.etree.ElementTree`, `struct`, `ctypes`, `winreg`, `subprocess`, `argparse`, `unittest`), chạy trực tiếp qua `py` hoặc `python`, kèm launcher `run.cmd`.
  - **Hệ thống chọn Option riêng biệt (Granular Selector)**:
    - Hỗ trợ chọn/bỏ chọn **từng hạng mục riêng lẻ** hoặc **theo nhóm** trong Menu Terminal tương tác bằng số/dải (`1,3,5-8`), tên nhóm (`group:codecs`, `group:better_skill`), nạp nhanh Preset (`preset:minimal`, `preset:standard`, `preset:full`, `preset:better_skill`), `all`, `none`.
    - Hỗ trợ CLI flags đầy đủ: `--list-options`, `--select <ids/groups>`, `--skip <ids/groups>`, `--profile minimal|standard|full|better_skill`, `--workspace <dir>`, `--dry-run`, `--verify`, `--rollback [--backup-path <file>]`, `--force`, `--log-path <file>`.
  - **Nhóm 1 — Windows 11 LTSC 2024 Core** (chọn riêng được từng mục):
    - `ltsc.preflight`: Kiểm tra OS/Build/Arch/Admin, sao lưu & sửa 9 Windows Services thiết yếu, gỡ Store Blocking Policies.
    - `ltsc.winget`: Cài WinGet từ GitHub chính chủ `microsoft/winget-cli` (dependencies theo kiến trúc + offline license + `Add-AppxProvisionedPackage` + kích hoạt `winget` & `msstore`).
    - `ltsc.store`: Cài Microsoft Store 2 tầng (`wsreset -i` + Fallback thuần Python truy vấn Microsoft DisplayCatalog & FE3 SOAP API chính chủ).
    - `ltsc.store_core`: Cài `Microsoft.StorePurchaseApp` (`9NBLGGH4LS1F`) và `Microsoft.XboxIdentityProvider` (`9WZDNCRD1HKW`).
  - **Nhóm 2 — Ứng dụng, Codecs, Xbox, Runtimes & Tính năng Win 11 thường** (chọn cả nhóm hoặc tick từng mục riêng):
    - `apps` (10 ứng dụng mặc định: Photos, Snipping Tool, Calculator, Notepad, Paint, Clock, Camera, Sound Recorder, Media Player, Windows Terminal).
    - `codecs` (7 Media Codecs: HEIF, WebP, RAW, AV1, VP9, Web Media, MPEG-2).
    - `xbox` (3 mục: Gaming Services, Xbox App, Game Bar).
    - `runtimes` (VC++ 2015–2022 Redistributable theo kiến trúc, .NET Desktop Runtime 8).
    - `system` (`sys.tweaks`: AppModelUnlock sideloading, Clipboard History Win+V, MSA Sign-in; `sys.wsl2`: WSL + VirtualMachinePlatform).
  - **Nhóm 3 — Better-Skill Nâng Cấp (chọn từng option riêng biệt, giữ trọn tài nguyên `antigravity/`, `terminal/`, `scripts/`)**:
    - `bs.skills`: Đồng bộ 26 Global Core Skills, 5 Plugins, 10 Rules, `AGENTS.md` vào `~/.gemini/` (+ tùy chọn `--workspace <dir>` đồng bộ `.agents/`) kèm tự động kiểm định `validate_skills.ps1`.
    - `bs.git`: Cài đặt Git for Windows (`Git.Git`).
    - `bs.wt`: Cài Windows Terminal `1.25.3131.0` (`msixbundle` + winget fallback) và merge an toàn profile `/~` vào `settings.json` (kèm `.bak.<timestamp>`).
    - `bs.pwsh7`: Cài PowerShell `7.7.0` (`msixbundle` + winget fallback).
    - `bs.omp`: Cài Oh My Posh + đồng bộ `custom.omp.json` + merge an toàn khối đánh dấu vào PowerShell 5.1/7 `$PROFILE` + cấu hình CurrentUser `RemoteSigned`.
    - `bs.font`: Cài **FiraCode Nerd Font** bền vững sau restart bằng bộ phân tích nhị phân TrueType `name` table (Name ID 4) viết thuần Python, tự chọn System-wide (HKLM) hoặc Per-User (HKCU + `icacls` SID `S-1-15-2-1`/`S-1-15-2-2`/`S-1-5-19`), `ctypes` `AddFontResourceW` + `WM_FONTCHANGE`.
    - `bs.ide_font`: Merge an toàn `terminal.integrated.fontFamily = "FiraCode Nerd Font"` vào VS Code & Antigravity IDE `settings.json`.
  - **Nhóm 4 — Windows 11 Debloat (Khung mô-đun chờ bàn bạc)**:
    - Định nghĩa interface chuẩn (`DebloatModule` / `hyperdow11/modules/debloat.py`) để gắn thêm danh sách tùy chọn Debloat ở phiên kế tiếp mà không phá vỡ kiến trúc.
  - **Kiểm định & Hoàn tác**: `--verify` xuất bảng trạng thái Terminal chuẩn; `--rollback` phục hồi Services & Store Policies từ `backups/<timestamp>/backup-state.json`.
- **Out-of-Scope**:
  - Chưa triển khai các thao tác xóa/gỡ bỏ bloatware Windows 11 (sẽ thảo luận & chốt danh sách an toàn ở lượt sau).
  - Không dựng giao diện đồ họa (Tkinter/PyQt/Web UI).
  - Không thêm dependency ngoài Python Standard Library.

## 2. Actors & User Flows
- **Actor**: Quản trị viên hoặc người dùng chạy Windows 11 Enterprise LTSC 2024 (hoặc Windows 10/11 với Better-Skill) qua Terminal (`run.cmd` hoặc `py hyperdow11.py`).
- **Luồng 1 — Interactive Terminal Option Selector**:
  1. Mở `run.cmd` hoặc `py hyperdow11.py`.
  2. Màn hình Terminal hiển thị Banner HyperDow11 + trạng thái máy (OS, Build, Arch, Admin, WinGet, Store) + bảng danh sách các option được đánh số `[1..N]` theo từng nhóm kèm dấu `[x]` / `[ ]`.
  3. Người dùng nhập lệnh nhanh:
     - `1,3,5-8` để đảo trạng thái `[x]`/`[ ]` các mục tương ứng.
     - `g <tên_nhóm>` (vd `g codecs`, `g better_skill`) để bật/tắt cả nhóm.
     - `p minimal` / `p standard` / `p full` / `p better_skill` để nạp nhanh preset rồi tiếp tục chọn/bỏ từng mục riêng.
     - `all` / `none` để chọn hết hoặc bỏ chọn hết.
     - `r` để chạy cài đặt các mục đã chọn; `d` để chạy thử Dry-Run các mục đã chọn; `v` để Verify; `u` để Rollback; `q` để thoát.
- **Luồng 2 — Non-Interactive CLI Flags**:
  - Ví dụ: `py hyperdow11.py --select ltsc.winget,ltsc.store,app.photos,app.snipping,bs.skills,bs.font`
  - Ví dụ: `py hyperdow11.py --profile standard --skip app.camera,app.clock --dry-run`
  - Ví dụ: `py hyperdow11.py --select bs.skills,bs.omp,bs.font --workspace "D:\Projects\Demo"`
- **Luồng phụ & Edge Cases**:
  - Nhập số/ID không hợp lệ trong menu hoặc `--select`: báo lỗi rõ ràng danh sách ID không tồn tại và không chạy cài đặt bừa.
  - Chọn riêng `bs.skills` hoặc `bs.omp` trên máy không phải Admin hay Build < 26100: hệ thống phân biệt thông minh quyền/Build theo **những mục thực sự được chọn** (không chặn nhầm người dùng chỉ muốn cài `bs.skills` / `bs.font`!).
  - Chọn cài app WinGet/Store nhưng chưa chọn `ltsc.winget` và máy chưa có WinGet: tự động cảnh báo hoặc xử lý rõ ràng.
  - Mạng lỗi, URL lạ, Zip-Slip, file sai chữ ký Microsoft: chặn tuyệt đối và báo lỗi an toàn.

## 3. Ràng Buộc Kỹ Thuật & Bảo Mật Bắt Buộc
- **Zero-Dependency Python 3**: Chỉ dùng Python Standard Library (đã kiểm chứng trên Python 3.15.3 cục bộ, tương thích Python 3.9+).
- **Supply-Chain Hardening**:
  - Chỉ cho phép HTTPS (`https://`) từ Domain Whitelist chính chủ (`api.github.com`, `github.com`, `objects.githubusercontent.com`, `release-assets.githubusercontent.com`, `displaycatalog.mp.microsoft.com`, `fe3.delivery.mp.microsoft.com`, `*.delivery.mp.microsoft.com`, `*.windowsupdate.com`, `*.microsoft.com`, `*.msedge.net`).
  - Xác minh chữ ký số **Microsoft Authenticode** cho mọi gói `.msixbundle`/`.appxbundle`/`.appx` Microsoft trước khi cài đặt.
  - Bảo vệ chống **Zip-Slip** (path traversal kiểm tra trước toàn bộ entry trước khi giải nén).
  - Không có `eval`/`exec` lên nội dung mạng, không có `TODO`/`FIXME` giữ chỗ, không lộ PII/secret trong log.
- **Không phá vỡ Better-Skill cũ**: Giữ nguyên `antigravity/`, `terminal/`, `scripts/`, `install.ps1`, `install.sh`, `tests/BetterSkill.Tests.ps1` hoạt động bình thường.

## 4. Tiêu Chí Nghiệm Thu (Acceptance Criteria)
- **AC-01 (Cấu trúc Catalog & Python Syntax)**: Given toàn bộ file Python trong `hyperdow11/` và `hyperdow11.py` cùng `hyperdow11/catalog.json`, When biên dịch AST Python và kiểm tra schema `catalog.json`, Then 0 lỗi cú pháp, tất cả 4 nhóm option (`ltsc_core`, `windows_apps`, `better_skill`, `debloat`) và các profile đều có ID duy nhất, hợp lệ.
- **AC-02 (Bảo mật Whitelist URL, Anti Zip-Slip & Authenticode)**: Given URL hợp lệ/độc hại (HTTP, domain spoof), file zip có path traversal `../../evil.txt`, và kết quả xác minh chữ ký Microsoft, When gọi `is_allowed_download_url`, `extract_zip_safe`, `verify_microsoft_signature`, Then chặn 100% URL không tin cậy, chặn Zip-Slip trước khi ghi file, và chỉ chấp nhận chữ ký hợp lệ của Microsoft.
- **AC-03 (Granular Option Selector — Chọn Option Riêng Biệt)**: Given danh sách options trong `catalog.json`, When người dùng gọi `parse_selection_tokens` (vd `"1,3,5-7"`), toggle từng option riêng lẻ, toggle theo nhóm (`group:better_skill`), nạp preset rồi loại bỏ bằng `--skip`, hoặc truyền ID sai, Then tập option kết quả chính xác từng phần tử và ném `ValueError` rõ ràng khi gặp ID không tồn tại.
- **AC-04 (Preflight Thông Minh Theo Lựa Chọn & Backup/Rollback)**: Given thông tin OS/Build/Admin giả lập và danh sách option được chọn, When gọi `check_preflight`, `backup_system_state`, `restore_system_state`, Then chặn chế độ cài LTSC hệ thống khi thiếu Admin hoặc Build < 26100 (trừ `-force`), nhưng vẫn cho phép cài user-scope Better-Skill (`bs.skills`, `bs.omp`, `bs.font`, `bs.ide_font`) hoặc `--dry-run`/`--verify`; Backup/Rollback lưu và phục hồi chính xác JSON snapshot.
- **AC-05 (WinGet Provisioner Python)**: Given GitHub Release JSON của `microsoft/winget-cli` và thư mục dependency đa kiến trúc, When gọi `select_winget_assets`, `select_arch_dependencies`, `install_winget`, Then chọn đúng 3 asset chính chủ, chặn URL lạ, sắp xếp dependency đúng thứ tự (`VCLibs -> UI.Xaml -> WindowsAppRuntime`), bỏ qua idempotent khi đã có và hỗ trợ `--dry-run`.
- **AC-06 (Microsoft Store 2 Tầng + FE3 SOAP Python)**: Given `wsreset -i` thất bại và phản hồi mẫu DisplayCatalog JSON + FE3 SyncUpdates XML, When gọi `extract_wu_category_id`, `parse_fe3_sync_xml`, `select_fe3_packages`, `install_microsoft_store`, Then tự động chuyển sang FE3, lọc bỏ `.blockmap`/file mã hóa/sai kiến trúc, chọn phiên bản cao nhất và sắp xếp framework trước app chính.
- **AC-07 (Windows Apps, Codecs & System Features Riêng Biệt)**: Given một tập con option cụ thể (vd chỉ chọn `app.photos`, `codec.heif`, `sys.tweaks`), When chạy `install_selected_windows_items` và `apply_system_features`, Then chỉ xử lý đúng các mục được chọn, bỏ qua mục đã cài (`SKIPPED`), không cài lan sang các mục khác và tôn trọng `--dry-run`.
- **AC-08 (Better-Skill Tách Option Riêng Biệt)**: Given từng option Better-Skill (`bs.skills`, `bs.wt`, `bs.omp`, `bs.font`, `bs.ide_font`), When chạy độc lập từng option trong thư mục tạm cô lập (`tempfile.TemporaryDirectory`), Then:
  - `bs.skills` chỉ đồng bộ `~/.gemini/` (+ `.agents/` nếu có `--workspace`) mà không sửa Windows Terminal hay PowerShell profile.
  - `bs.omp` chỉ tạo/merge khối đánh dấu vào `$PROFILE` & copy `custom.omp.json` kèm backup `.bak.*`.
  - `bs.wt` chỉ merge an toàn profile `/~` & giữ nguyên profile/keybinding cũ của người dùng.
  - `bs.font` parse đúng binary TrueType Name ID 4 (`parse_ttf_full_name`) và đăng ký font không chạm phần khác.
  - `bs.ide_font` chỉ merge `terminal.integrated.fontFamily` vào `settings.json` giữ nguyên cấu hình cũ.
- **AC-09 (Debloat Module Scaffold)**: Given `hyperdow11/modules/debloat.py`, When liệt kê danh mục và chạy ở chế độ inspect/dry-run, Then trả về thông điệp rõ ràng trạng thái chờ chốt cấu hình Debloat, không thực hiện bất kỳ thao tác xóa/sửa hệ thống ngoài ý muốn nào.
- **AC-10 (CLI End-to-End, Launcher & Repo Hygiene)**: Given `py hyperdow11.py --list-options`, `--verify`, `--profile standard --dry-run`, `--select bs.skills,bs.font --dry-run`, và `run.cmd --verify`, When thực thi thực tế, Then tất cả trả exit code `0`, xuất giao diện chữ rõ ràng trên Terminal, `.gitignore` chặn đầy đủ logs/backups/packages/secrets và bộ test cũ `BetterSkill.Tests.ps1` vẫn pass 100%.
