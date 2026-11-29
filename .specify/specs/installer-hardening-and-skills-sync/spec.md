# Feature Spec: Installer Hardening (ExecutionPolicy & Persistent Font) + New Skills Sync

## 1. Mục tiêu & Phạm vi
- **Mục tiêu nghiệp vụ**: Khắc phục triệt để 2 lỗi thực tế của bộ cài Windows `install.ps1` (crash `ExecutionPolicy = Restricted` khi chạy one-liner `irm ... | iex`, và lỗi font `FiraCode Nerd Font` biến mất sau khi restart Windows), đồng thời đồng bộ các Skill & Rule mới (`ponytail`, `ponytail-review`, `ponytail.md`) vào repository `Better-Skill`.
- **In-Scope**:
  - Chạy `scripts/detect-antigravity.ps1` và `validate_skills.ps1` trong `install.ps1` an toàn dưới mọi `ExecutionPolicy` (kể cả `Restricted` và file dính Zone.Identifier).
  - Tự động cấu hình `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned -Force` (best-effort) khi cài đặt terminal để `$PROFILE` Oh My Posh tự nạp khi mở lại PowerShell.
  - Viết lại hoàn toàn `Install-FiraCodeNerdFont` trên Windows: tải trực tiếp `FiraCode.zip` từ Nerd Fonts official release, đọc **TrueType Internal Full Font Name (Name ID 4)** từ binary `.ttf`, tự chọn System-wide (`C:\Windows\Fonts` + `HKLM`) khi là Admin hoặc Per-User (`%LOCALAPPDATA%\Microsoft\Windows\Fonts` + `HKCU` full path + `Unblock-File` + quyền `ALL APPLICATION PACKAGES` `S-1-15-2-1`) khi là Standard User, dọn key Registry sai tên cũ, gọi Win32 `AddFontResourceW` + `SendMessageTimeoutW(WM_FONTCHANGE)`, và tự kiểm tra/sửa Registry (self-healing).
  - Đồng bộ 2 Global Core Skills mới (`ponytail`, `ponytail-review` -> tổng **26**) và 1 Rule mới (`ponytail.md` -> tổng **10**) vào `antigravity/`, cập nhật log đếm động trong `install.ps1`/`install.sh`, tài liệu `README.md`/`antigravity/README.md` và bộ tests Windows/Linux.
- **Out-of-Scope**:
  - Không thay đổi cơ chế cài Linux font trong `install.sh` (đã dùng `fc-cache` chuẩn Linux).
  - Không thêm hộp thoại UAC bắt buộc nâng quyền Admin khi user chạy Standard User.
  - Không thay đổi danh sách 5 Plugins (17 skills) hiện có.

## 2. Actors & User Flows
- **Actor**: Người dùng cài đặt `Better-Skill` trên Windows 10/11 (PowerShell 5.1 hoặc PowerShell 7, cả quyền Standard User lẫn Administrator, kể cả máy mới cài mặc định `ExecutionPolicy = Restricted`) và người dùng Linux (`bash`).
- **Luồng chính (Happy Path)**:
  1. Người dùng chạy `irm https://raw.githubusercontent.com/lehieira/Better-Skill/main/install.ps1 | iex`.
  2. `install.ps1` tải và giải nén bundle, `Unblock-File`, chạy `detect-antigravity.ps1` in-memory không dính `ExecutionPolicy`.
  3. Đồng bộ đủ 26 Global Core Skills, 5 Plugins (17 skills), 10 Rules và `AGENTS.md`.
  4. Cài công cụ terminal & cài đặt bền vững `FiraCode Nerd Font` (tự chọn HKLM hoặc HKCU chuẩn TTF Full Name + ACL + broadcast), thiết lập `CurrentUser` ExecutionPolicy = `RemoteSigned` (best-effort).
  5. Chạy hậu kiểm `validate_skills.ps1` trong subshell bypass ExecutionPolicy và báo hoàn tất (0 errors).
- **Luồng phụ & Edge Cases**:
  - Máy đang để `ExecutionPolicy = Restricted` hoặc GPO chặn `Set-ExecutionPolicy`: `install.ps1` vẫn chạy hoàn tất `detect-antigravity.ps1` và `validate_skills.ps1`, chỉ cảnh báo mềm nếu không thể đổi `CurrentUser` policy.
  - Máy đã có file `.ttf` trên đĩa từ lần cài lỗi trước (nhưng thiếu Registry hoặc Registry ghi sai tên kiểu `FiraCodeNerdFontMono-SemiBold (TrueType)`): self-healing phát hiện, dọn key lỗi, đăng ký lại bằng đúng Full Font Name.
  - File `.ttf` đang bị lock bởi tiến trình terminal đang mở: nếu byte giống nhau hoặc không ghi đè được file đang tồn tại hợp lệ, vẫn giữ file và sửa Registry + ACL + `AddFontResourceW` không bị crash.
  - Sandbox tests (`-TargetHome <temp> -SkipPackageInstall`): không sửa Registry thật hoặc ExecutionPolicy thật của máy host.

## 3. Ràng Buộc Kỹ Thuật Bắt Buộc
- Tương thích 100% cả **Windows PowerShell 5.1** lẫn **PowerShell 7** (TLS 1.2, UTF-8 no BOM, tránh lỗi scalar `.Count`, truyền tham số subshell an toàn qua env vars + `-EncodedCommand` chống command injection).
- Tuân thủ `secret-leak-prevention`: không rò rỉ đường dẫn user thật, token, key, PII, hoặc file DB/log.
- Tuân thủ `ponytail`: giải pháp gọn tối thiểu nhưng trọn vẹn, không phụ thuộc thư viện bên ngoài, tái sử dụng helper có sẵn.

## 4. Tiêu Chí Nghiệm Thu (Acceptance Criteria)
- **AC-01**: Given tiến trình `powershell.exe -NoProfile -ExecutionPolicy Restricted`, When chạy `install.ps1` qua `Invoke-Expression` (`iex`) trong sandbox, Then `detect-antigravity.ps1` và `validate_skills.ps1` đều thực thi thành công với exit code `0`, không phát sinh `PSSecurityException` và không bị thoát sớm trước thông điệp `Done!`.
- **AC-02**: Given `install.ps1` chạy cấu hình terminal (không `-SkillsOnly`, không `-DryRun`, không `-SkipPackageInstall`), When `CurrentUser` ExecutionPolicy đang `Restricted`/`Undefined`, Then hàm `Ensure-CurrentUserExecutionPolicy` đặt `CurrentUser = RemoteSigned` (best-effort, không crash nếu bị từ chối).
- **AC-03**: Given file TrueType `.ttf` hợp lệ trên Windows (ví dụ `C:\Windows\Fonts\consola.ttf` và mẫu `.ttf` synthetic có bảng `name` ID 4 UTF-16BE), When gọi `Get-TrueTypeFontFullName`, Then trả về chính xác Full Font Name nội bộ (không phải filename `BaseName`).
- **AC-04**: Given thư mục font sandbox & nhánh Registry tạm (`HKCU:\Software\BetterSkillTest-*`), When chạy `Register-FontFiles` và `Test-FiraCodeFontRegistered`, Then: (a) file thiếu Registry được phát hiện là chưa hoàn chỉnh (`$false`), (b) key lỗi dạng filename (`FiraCodeNerdFontMono-Regular (TrueType)`) bị dọn sạch, (c) key chuẩn `<FullName> (TrueType)` được ghi đúng giá trị (full path cho per-user / filename cho system-wide), (d) chạy lại lần 2 idempotent và verify trả `$true`.
- **AC-05**: Given repo `antigravity/` đã đồng bộ `ponytail`, `ponytail-review`, `rules/ponytail.md`, When chạy `validate_skills.ps1` và chạy cả `install.ps1` (Windows) + `install.sh` (Linux) trong sandbox, Then cài đặt và kiểm định đủ **26 global skills + 17 plugin skills (5 plugins) + 10 rules** với **0 errors**.
- **AC-06**: Given toàn bộ test suite (`tests/BetterSkill.Tests.ps1` và `tests/test_linux.sh`), When chạy sau lần chỉnh sửa cuối cùng trên Windows PowerShell 5.1, PowerShell 7 (nếu có) và WSL Ubuntu `bash`, Then 100% test cases PASS (Zero Regression).
- **AC-07**: Given toàn bộ file thay đổi chuẩn bị commit & push lên GitHub, When quét bằng `secret-leak-prevention` & `AC-08` hygiene test, Then phát hiện 0 secrets, 0 PII, 0 đường dẫn user cá nhân, 0 file dữ liệu bị cấm.
