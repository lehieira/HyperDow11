# Architectural Plan: Installer Hardening & New Skills Sync

## 1. Tổng Quan Luồng Dữ Liệu & Kiến Trúc
1. **ExecutionPolicy-Proof Invocation trong `install.ps1`**:
   - Kích hoạt `[Net.ServicePointManager]::SecurityProtocol` bật TLS 1.2 ngay đầu script để hỗ trợ Windows PowerShell 5.1 sạch.
   - Sau khi giải nén repo zip (khi chạy qua `irm ... | iex`), gọi `Unblock-File` cho toàn bộ tệp trong `$tempBootstrapDir`.
   - **`Invoke-ScriptInMemory`** (dùng cho `scripts/detect-antigravity.ps1`): đọc UTF-8 raw text -> `[scriptblock]::Create($code)` -> `& $sb @Arguments` -> trả thẳng `PSCustomObject`, bỏ qua hoàn toàn ExecutionPolicy & Zone.Identifier.
   - **`Invoke-ExternalScriptBypassPolicy`** (dùng cho `validate_skills.ps1` vốn gọi `exit 0/1`): khởi chạy subshell PowerShell cùng edition với tiến trình cha (`-NoProfile -NonInteractive -EncodedCommand`), truyền đường dẫn script và JSON arguments qua biến môi trường tạm (`BS_EXEC_SCRIPT`, `BS_EXEC_ARGS_JSON`), đọc script vào `[scriptblock]::Create(...)` -> cô lập hoàn toàn exit code vào `$LASTEXITCODE`, không bị chặn bởi `Restricted` hay GPO.
   - **`Ensure-CurrentUserExecutionPolicy`**: chạy best-effort khi cài terminal thật (`-not $SkipPackageInstall -and -not $DryRun`), thử `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned -Force`, có fallback an toàn nếu module `Microsoft.PowerShell.Security` không thể autoload, và chỉ cảnh báo mềm nếu bị GPO khóa.

2. **Persistent FiraCode Nerd Font Installer trên Windows**:
   - **`Test-IsAdministrator`**: kiểm tra `WindowsPrincipal.IsInRole(Administrator)`.
   - **`Get-TrueTypeFontFullName -FontPath`**: parser nhị phân gọn nhẹ (~45 dòng) đọc OpenType/TrueType `name` table (Name ID `4` = Full Font Name; ưu tiên Platform `3`/Encoding `1`/Lang `0x0409` UTF-16BE -> Platform `3` any lang -> Platform `1` ASCII -> fallback `BaseName`).
   - **`Test-FiraCodeFontRegistered -FontDir -RegistryPath -ExpectFullPath`**: xác minh đồng thời cả **3 file cốt lõi** (`FiraCodeNerdFont-Regular.ttf`, `FiraCodeNerdFontMono-Regular.ttf`, `FiraCodeNerdFontMono-SemiBold.ttf`) tồn tại trên đĩa VÀ có ít nhất 3 key Registry hợp lệ trỏ đúng tới các file đó với tên chuẩn có dấu cách (`FiraCode Nerd Font*`). Trả `$false` nếu thiếu file hoặc thiếu/lỗi Registry -> kích hoạt self-healing.
   - **`Grant-AppContainerFontReadAcl -Path`**: cấp quyền `ReadAndExecute` cho SID `S-1-15-2-1` (`ALL APPLICATION PACKAGES`) trên thư mục/file User Fonts (best-effort) để app MSIX như Windows Terminal luôn đọc được sau reboot.
   - **`Register-FontFiles`**:
     - Copy/install danh sách `.ttf` (kiểm tra byte giống nhau hoặc file đang bị lock để tránh crash `IOException`), `Unblock-File`, áp dụng ACL AppContainer nếu Per-User.
     - Xóa các key Registry lỗi cũ có tên kiểu `FiraCodeNerdFont*` (không dấu cách).
     - Ghi Registry `<FullFontName> (TrueType)` -> giá trị là **tên file** (nếu `HKLM` System-wide) hoặc **đường dẫn tuyệt đối** (nếu `HKCU` Per-User).
     - Gọi Win32 `AddFontResourceW` + `SendMessageTimeoutW(HWND_BROADCAST, WM_FONTCHANGE, 0, 0, SMTO_ABORTIFHUNG, 5000)` (bọc trong `Add-Type` chống trùng type).
   - **`Install-FiraCodeNerdFont`**:
     - Chọn đích: nếu Admin -> `C:\Windows\Fonts` + `HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts` (và dọn key `FiraCode*` trùng/cũ trong `HKCU`); nếu Standard User -> `%LOCALAPPDATA%\Microsoft\Windows\Fonts` + `HKCU:\Software\Microsoft\Windows NT\CurrentVersion\Fonts`.
     - Kiểm tra `Test-FiraCodeFontRegistered` (kiểm tra cả HKLM và đích hiện tại). Nếu đã chuẩn -> `[OK]` và return.
     - Nếu file đã có đủ nhưng chỉ thiếu Registry -> repair trực tiếp từ file hiện có; nếu thiếu file -> tải `https://github.com/ryanoasis/nerd-fonts/releases/latest/download/FiraCode.zip` bằng `curl.exe` (fallback `Invoke-WebRequest`), giải nén, gọi `Register-FontFiles`, và verify lại bằng `Test-FiraCodeFontRegistered`.
   - Hỗ trợ dot-source/import kiểm thử đơn vị gọn sạch bằng cờ `-LoadFunctionsOnly` (hoặc kiểm thử trực tiếp hàm qua AST/dot-source) để Pester test được các hàm font nội bộ trong sandbox.

3. **Đồng Bộ 26 Global Core Skills + 10 Rules**:
   - Copy nguyên trạng từ `~/.gemini/config/` vào `antigravity/`:
     - `antigravity/skills/ponytail/SKILL.md`
     - `antigravity/skills/ponytail-review/SKILL.md`
     - `antigravity/rules/ponytail.md`
   - Đếm động số lượng skill/plugin/rule khi in log tổng kết trong `install.ps1` và `install.sh` (tránh lệch con số hardcode về sau).
   - Cập nhật tài liệu `README.md` và `antigravity/README.md`.

## 2. Danh Sách File Tác Động
- `[+]` `antigravity/skills/ponytail/SKILL.md` — Global Core Skill mới (#25)
- `[+]` `antigravity/skills/ponytail-review/SKILL.md` — Global Core Skill mới (#26)
- `[+]` `antigravity/rules/ponytail.md` — Rule mới (#10)
- `[*]` `install.ps1` — ExecutionPolicy-proof runner (`Invoke-ScriptInMemory`, `Invoke-ExternalScriptBypassPolicy`, `Ensure-CurrentUserExecutionPolicy`), viết lại `Install-FiraCodeNerdFont` với TTF binary parser + HKLM/HKCU + AppContainer ACL + self-healing + dynamic counts
- `[*]` `install.sh` — Dynamic counts trong log tổng kết (đồng bộ 26 skills, 10 rules)
- `[*]` `antigravity/README.md` — Cập nhật danh mục 10 Rules và 26 Global Core Skills
- `[*]` `README.md` — Cập nhật 26 Global Core Skills + 10 Rules và ghi chú ExecutionPolicy/Font bền vững
- `[*]` `tests/BetterSkill.Tests.ps1` — Cập nhật count 26/10 + thêm TDD tests cho `ExecutionPolicy = Restricted` (`iex`), TTF Full Font Name parser, Font Registry self-healing/stale cleanup/idempotency
- `[*]` `tests/test_linux.sh` — Cập nhật assert count 26 skills & 10 rules
- `[*]` `.antigravity/activeContext.md`, `.antigravity/progress.md` — Cập nhật Memory Bank cuối phiên

## 3. Chiến Lược Kiểm Thử (TDD Mapping)
- **Unit Tests (Pester)**:
  - `Get-TrueTypeFontFullName` trên file `.ttf` Windows thật (`consola.ttf`) và binary `.ttf` synthetic có Name ID 4 UTF-16BE (`FiraCode Nerd Font Mono SemiBold`) -> chứng minh AC-03.
  - `Register-FontFiles` + `Test-FiraCodeFontRegistered` trong thư mục sandbox + Registry key tạm `HKCU:\Software\BetterSkillTest-<guid>` (dọn sạch trong `finally`): test thiếu Registry -> FAIL check, test dọn key lỗi filename, test HKCU full path vs HKLM filename mode, test idempotency -> chứng minh AC-04.
- **Integration Tests (Pester)**:
  - Khởi chạy `powershell.exe -NoProfile -ExecutionPolicy Restricted` thực thi `install.ps1` qua `Invoke-Expression` (`iex`) với sandbox home -> chứng minh `detect-antigravity.ps1` và `validate_skills.ps1` chạy PASS 100% không `PSSecurityException` và kết thúc ở `Done!` -> chứng minh AC-01.
  - Validate 26 global skills + 5 plugins (17 skills) + 10 rules với 0 errors -> chứng minh AC-05.
  - Secret & PII scan (`AC-08`) -> chứng minh AC-07.
- **Cross-Platform Tests**:
  - Chạy `tests/BetterSkill.Tests.ps1` trên Windows PowerShell 5.1 & PowerShell 7 (nếu có) và chạy `tests/test_linux.sh` trên WSL Ubuntu `bash` -> chứng minh AC-06.
